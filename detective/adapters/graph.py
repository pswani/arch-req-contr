import json

from neo4j import GraphDatabase

from detective.application.ports import Unavailable
from detective.domain.corpus import digest, parse

INDEXES = ("rd_vectors", "rd_words")
DDL = [
    "CREATE CONSTRAINT rd_project IF NOT EXISTS FOR (p:RDProject) REQUIRE p.project IS UNIQUE",
    *[
        f"CREATE CONSTRAINT rd_{label.lower()} IF NOT EXISTS FOR (n:RD{label}) REQUIRE (n.project,n.rev,n.id) IS UNIQUE"
        for label in ["Snapshot", "Document", "Clause", "Event", "Scope", "Run", "Finding"]
    ],
    """CREATE VECTOR INDEX rd_vectors IF NOT EXISTS FOR (c:RDClause) ON c.vector
          OPTIONS {indexConfig:{`vector.dimensions`:384,`vector.similarity_function`:'cosine'}}""",
    "CREATE FULLTEXT INDEX rd_words IF NOT EXISTS FOR (c:RDClause) ON EACH [c.heading,c.text]",
]
EDGES = {
    "accept": ["PERMITS"],
    "reject": ["PROHIBITS"],
    "trigger": ["PROHIBITS", "TRIGGERED_BY"],
    "schedule": ["BOUNDS"],
}


class Graph:
    def __init__(self, project, password):
        self.project = project
        self.driver = GraphDatabase.driver(
            "bolt://127.0.0.1:7687",
            auth=("neo4j", password),
            connection_timeout=3,
            max_transaction_retry_time=2,
            notifications_min_severity="OFF",
        )

    def query(self, statement, **params):
        return [
            r.data()
            for r in self.driver.execute_query(
                statement, parameters_=dict(p=self.project, **params), database_="neo4j"
            ).records
        ]

    def schema(self, rebuild=False):
        if rebuild:
            for index in INDEXES:
                self.query(f"DROP INDEX {index} IF EXISTS")
        for stmt in DDL:
            self.query(stmt)
        for name in INDEXES:
            self.query("CALL db.awaitIndex($name, 60)", name=name)
        return self.ready()

    def ready(self):
        rows = self.query(
            "SHOW INDEXES YIELD name,state,options,labelsOrTypes,properties WHERE name IN $names RETURN *",
            names=list(INDEXES),
        )
        if len(rows) != 2 or any(
            r["state"] != "ONLINE" or r["labelsOrTypes"] != ["RDClause"] for r in rows
        ):
            raise Unavailable("Search indexes unavailable. Run schema or rebuild.")
        config = next(r["options"]["indexConfig"] for r in rows if r["name"] == "rd_vectors")
        if (
            config.get("vector.dimensions") != 384
            or config.get("vector.similarity_function", "").lower() != "cosine"
        ):
            raise Unavailable("Wrong vector index configuration")
        return {r["name"]: r["state"] for r in rows}

    def cached(self, hashes, digest):
        return {
            r["h"]: r["v"]
            for r in self.query(
                "MATCH (c:RDClause {project:$p,embedding:$digest}) WHERE c.input_hash IN $hashes RETURN c.input_hash AS h,c.vector AS v",
                digest=digest,
                hashes=hashes,
            )
        }

    def publish(self, snapshot, activate):
        self.ready()
        rev = snapshot["revision"]
        clauses = snapshot["clauses"]
        docs = [dict(id=k, raw=v, hash=snapshot["hashes"][k]) for k, v in snapshot["files"].items()]
        metadata = json.dumps({k: v for k, v in snapshot.items() if k not in ("clauses", "files")})

        def write(tx):
            def run(q, **params):
                return tx.run(q, p=self.project, r=rev, **params)

            run("MERGE (p:RDProject {project:$p}) SET p.serial=coalesce(p.serial,0)+1").consume()
            existing = run("MATCH (s:RDSnapshot {project:$p,rev:$r}) RETURN s.id").single()
            if not existing:
                run(
                    """CREATE (s:RDSnapshot {project:$p,rev:$r,id:$r,metadata:$meta,created:datetime()})
                  WITH s UNWIND $docs AS doc CREATE (s)-[:CONTAINS]->(d:RDDocument {project:$p,rev:$r}) SET d+=doc""",
                    meta=metadata,
                    docs=docs,
                ).consume()
                run(
                    """UNWIND $rows AS row MATCH (d:RDDocument {project:$p,rev:$r,id:row.file})
                    CREATE (d)-[:CONTAINS]->(c:RDClause {project:$p,rev:$r}) SET c+=row SET c.project=$p,c.rev=$r
                    MERGE (o:RDScope {project:$p,rev:$r,id:row.order})
                    CREATE (c)-[:APPLIES_TO {file:c.file,start:c.start,end:c.end}]->(o)""",
                    rows=list(clauses.values()),
                ).consume()
                for rel in [
                    "PERMITS",
                    "PROHIBITS",
                    "TRIGGERED_BY",
                    "BOUNDS",
                    "REFERENCES",
                    "EXCEPTION_TO",
                    "EXCLUDES",
                ]:
                    rows = []
                    for i, c in clauses.items():
                        if rel in EDGES.get(c["kind"], []):
                            rows.append(
                                [
                                    i,
                                    "Cancellation"
                                    if rel in ("PERMITS", "PROHIBITS")
                                    else "Dispatch",
                                ]
                            )
                        if rel == (
                            "EXCEPTION_TO" if "exception to" in c["text"].lower() else "REFERENCES"
                        ):
                            rows.extend([i, k] for k in c["refs"] if k in clauses)
                        if rel == "EXCLUDES" and c["excluded"]:
                            rows.append([i, c["excluded"]])
                    if not rows:
                        continue
                    target = (
                        "MATCH (e:RDClause"
                        if rel in ("EXCEPTION_TO", "REFERENCES")
                        else ("MERGE (e:RDScope" if rel == "EXCLUDES" else "MERGE (e:RDEvent")
                    )
                    run(
                        f"""UNWIND $rows AS row MATCH (c:RDClause {{project:$p,rev:$r,id:row[0]}})
                        {target} {{project:$p,rev:$r,id:row[1]}})
                        CREATE (c)-[:{rel} {{file:c.file,start:c.start,end:c.end}}]->(e)""",
                        rows=rows,
                    ).consume()
                if snapshot["parent"]:
                    run(
                        """MATCH (s:RDSnapshot {project:$p,rev:$r}), (old:RDSnapshot {project:$p,rev:$old})
                        CREATE (s)-[:FORK_OF]->(old) WITH s OPTIONAL MATCH (run:RDRun {project:$p,rev:$old,id:$origin})
                        FOREACH (_ IN CASE WHEN run IS NULL THEN [] ELSE [1] END | CREATE (s)-[:PROPOSED_FROM]->(run))""",
                        old=snapshot["parent"],
                        origin=snapshot["origin"],
                    ).consume()
            rows = run("""MATCH (:RDSnapshot {project:$p,rev:$r})-[:CONTAINS]->(d:RDDocument {project:$p,rev:$r})-[:CONTAINS]->(c:RDClause {project:$p,rev:$r})
                RETURN d.id AS file,d.raw AS raw,c{.id,.file,.start,.end,.heading,.text,.hash} AS clause,size(c.vector) AS dim""").data()
            original = {r["file"]: r["raw"] for r in rows}
            expected = parse(original)
            if (
                original != snapshot["files"]
                or len(rows) != len(clauses)
                or len(expected) != len(rows)
                or any(
                    r["dim"] != 384
                    or r["clause"] != expected.get(r["clause"]["id"])
                    or r["file"] != r["clause"]["file"]
                    for r in rows
                )
            ):
                raise ValueError("Staged source validation failed")
            if snapshot["origin"]:
                linked = run(
                    """MATCH (:RDSnapshot {project:$p,rev:$r})-[:PROPOSED_FROM]->(a:RDRun {project:$p,rev:$old,id:$origin}) RETURN a.id""",
                    old=snapshot["parent"],
                    origin=snapshot["origin"],
                ).single()
                if not linked:
                    raise ValueError("The originating review must belong to the parent revision.")
            if activate:
                run("MATCH (p:RDProject {project:$p}) SET p.active=$r").consume()
            return rev

        with self.driver.session(database="neo4j") as session:
            return session.execute_write(write)

    def revisions(self):
        return self.query("""MATCH (p:RDProject {project:$p}), (s:RDSnapshot {project:$p})
           RETURN s.rev AS revision, s.rev=p.active AS active, toString(s.created) AS created,
           s.metadata AS metadata ORDER BY created DESC""")

    def snapshot(self, revision=None):
        rows = self.query(
            """MATCH (p:RDProject {project:$p}), (s:RDSnapshot {project:$p})
          WHERE s.rev=coalesce($rev,p.active)
          MATCH (s)-[:CONTAINS]->(d:RDDocument {project:$p})-[:CONTAINS]->(c:RDClause {project:$p})
          WHERE d.rev=s.rev AND c.rev=s.rev
          RETURN s.metadata AS meta,d.raw AS raw,c{.*,vector:null} AS clause ORDER BY c.id""",
            rev=revision,
        )
        if not rows:
            raise ValueError("No such revision. Import a folder first.")
        saved = json.loads(rows[0]["meta"])
        files = {r["clause"]["file"]: r["raw"] for r in rows}
        original = parse(files)
        if {k: digest(v) for k, v in files.items()} != saved["hashes"] or len(original) != len(
            rows
        ):
            raise ValueError("Source hash mismatch")
        clauses = {}
        for row in rows:
            c = row["clause"]
            if any(c[k] != v for k, v in original[c["id"]].items()):
                raise ValueError("Invalid citation span")
            if c.get("flagged"):
                c["status"] = "flagged"
            del c["vector"], c["project"], c["rev"]
            clauses[c["id"]] = c
        return dict(**saved, files=files, clauses=clauses, project=self.project)

    def flag(self, revision, cid, enabled):
        if not self.query(
            "MATCH (c:RDClause {project:$p,rev:$r,id:$i}) SET c.flagged=$flag RETURN c.id",
            i=cid,
            r=revision,
            flag=enabled,
        ):
            raise ValueError("Unknown clause")

    def record(self, run):
        rows = [
            dict(
                id=run["id"] + "-" + str(n), position=n, sources=f["sources"], payload=json.dumps(f)
            )
            for n, f in enumerate(run["findings"])
        ]

        def write(tx):
            result = tx.run(
                """MATCH (s:RDSnapshot {project:$p,rev:$r})
              CREATE (a:RDRun {project:$p,rev:$r,id:$id,payload:$body,created:datetime()})-[:REVIEWED]->(s)
              WITH a UNWIND $rows AS row
              CREATE (a)-[:FOUND]->(f:RDFinding {project:$p,rev:$r,id:row.id,position:row.position,payload:row.payload})
              WITH f,row UNWIND row.sources AS source MATCH (c:RDClause {project:$p,rev:$r,id:source})
              CREATE (f)-[:CITES]->(c) RETURN count(c) AS n""",
                p=self.project,
                r=run["revision"],
                id=run["id"],
                rows=rows,
                body=json.dumps(run),
            ).single()
            if result["n"] != sum(len(f["sources"]) for f in rows):
                raise ValueError("Missing citation target")

        with self.driver.session(database="neo4j") as session:
            session.execute_write(write)

    def history(self):
        return self.query(
            """MATCH (a:RDRun {project:$p}) RETURN a.id AS id,a.rev AS revision,toString(a.created) AS created ORDER BY created DESC"""
        )

    def decide(self, run_id, finding, status, rationale):
        if status not in ("open", "accepted", "disputed") or not rationale.strip():
            raise ValueError("Select a status and explain why")
        if not self.query(
            """MATCH (a:RDRun {project:$p,id:$run})-[:FOUND]->(f:RDFinding {project:$p,position:$pos})
            WHERE a.rev=f.rev CREATE (d:RDDecision {project:$p,rev:a.rev,status:$status,rationale:$why,created:datetime()})-[:ABOUT]->(f)
            CREATE (a)-[:RECORDED]->(d) RETURN f.id""",
            run=run_id,
            pos=int(finding),
            status=status,
            why=rationale,
        ):
            raise ValueError("Unknown finding")

    def reopen(self, run_id):
        rows = self.query(
            """MATCH (a:RDRun {project:$p,id:$run})
          OPTIONAL MATCH (a)-[:RECORDED]->(d:RDDecision)-[:ABOUT]->(f:RDFinding)
          WHERE a.rev=d.rev AND f.rev=a.rev AND f.project=$p AND d.project=$p
          RETURN a.payload AS payload,d.status AS status,d.rationale AS rationale,f.position AS position,toString(d.created) AS created ORDER BY created""",
            run=run_id,
        )
        if not rows:
            raise ValueError("Unknown run")
        run = json.loads(rows[0]["payload"])
        run["decisions"] = [
            {k: v for k, v in row.items() if k != "payload"} for row in rows if row["status"]
        ]
        return run

    def score(self, revision, key, payload):
        self.query(
            """MATCH (s:RDSnapshot {project:$p,rev:$r}) CREATE (e:RDEvaluation {project:$p,rev:$r,id:$key,payload:$body,created:datetime()})-[:SCORED]->(s)""",
            r=revision,
            key=key,
            body=json.dumps(payload),
        )
