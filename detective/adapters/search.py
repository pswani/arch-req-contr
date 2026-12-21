import re
from typing import Any

from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever

from detective.application.ports import Unavailable


def fuse(vector, words, seed="", limit=5):
    scores = {}
    for hits in (vector, words):
        for rank, i in enumerate(hits, 1):
            scores[i] = scores.get(i, 0) + 1 / (60 + rank)
    return ([seed] if seed else []) + [
        i for i in sorted(scores, key=lambda i: (-scores[i], i)) if i != seed
    ][: limit - int(bool(seed))]


class ClauseRetriever(BaseRetriever):
    graph: Any
    models: Any
    revision: str
    order: str
    mode: str = "D"
    seed: str = ""
    limit: int = 5

    def ranked(self, query, clauses):
        vector = self.models.embed([query])[0]
        needed = min(max(8, self.limit), len(clauses))
        total = self.graph.query("MATCH (c:RDClause) RETURN count(c) AS n")[0]["n"]
        size = min(total, 32)
        while True:
            rows = self.graph.query(
                """CALL db.index.vector.queryNodes('rd_vectors',$size,$vector) YIELD node,score
                 WHERE node.project=$p AND node.rev=$r AND node.order IN [$order,'all']
                 RETURN node.id AS id,score ORDER BY score DESC,id""",
                r=self.revision,
                order=self.order,
                vector=vector,
                size=size,
            )
            if len(rows) >= needed or size >= total:
                break
            size = min(total, size * 3)
        if len(rows) < needed:
            raise Unavailable("Vector index shortfall. Rebuild indexes and retry.")
        v = [r["id"] for r in rows[:needed]]
        words = []
        terms = re.findall(r"[a-z0-9]+", query.lower())
        if self.mode != "A" and terms:
            words = [
                r["id"]
                for r in self.graph.query(
                    """CALL db.index.fulltext.queryNodes('rd_words',$q) YIELD node,score
                WHERE node.project=$p AND node.rev=$r AND node.order IN [$order,'all']
                RETURN node.id AS id,score ORDER BY score DESC,id LIMIT $n""",
                    q=" OR ".join('"' + w + '"' for w in terms),
                    r=self.revision,
                    order=self.order,
                    n=needed,
                )
            ]
        return v, words

    def expand(self, seeds, limit=12):
        paths = {i: [i] for i in seeds}
        frontier = list(seeds)
        for depth in range(2):
            if not frontier or len(paths) >= limit:
                break
            rows = self.graph.query(
                """MATCH (a:RDClause {project:$p,rev:$rev})
              WHERE a.id IN $ids AND a.order IN ['all',$order]
              CALL (a) {
                MATCH (a)-[r:PERMITS|PROHIBITS|TRIGGERED_BY|BOUNDS]->(e:RDEvent {project:$p,rev:$rev})
                    <-[s:PERMITS|PROHIBITS|TRIGGERED_BY|BOUNDS]-(b:RDClause {project:$p,rev:$rev})
                RETURN b,[type(r),e.id,type(s)] AS path
                UNION
                MATCH (a)-[r:REFERENCES|EXCEPTION_TO]-(b:RDClause {project:$p,rev:$rev})
                RETURN b,[type(r)] AS path
              }
              WITH a,b,path WHERE b.order IN ['all',$order] AND NOT b.id IN $visited
              RETURN a.id AS src,b.id AS dst,path ORDER BY CASE WHEN 'EXCEPTION_TO' IN path OR b.excluded<>'' THEN 0 ELSE 1 END,dst,src""",
                rev=self.revision,
                order=self.order,
                ids=frontier,
                visited=list(paths),
            )
            frontier = []
            for row in rows:
                i = row["dst"]
                if i in paths or len(paths) >= limit:
                    continue
                paths[i] = paths[row["src"]] + row["path"] + [i]
                frontier.append(i)
        return paths

    def _get_relevant_documents(self, query, *, run_manager):
        self.graph.ready()
        snap = self.graph.snapshot(self.revision)
        if snap["models"] != self.models.identity():
            raise Unavailable("Model digests changed. Reimport to review.")
        clauses = {i: c for i, c in snap["clauses"].items() if c["order"] in ("all", self.order)}
        if self.seed and self.seed not in clauses:
            raise Unavailable("Requested ID missing or outside order scope")
        v, w = self.ranked(query, clauses)
        seeds = fuse(v, w, self.seed, self.limit)
        paths = self.expand(seeds) if self.mode in ("C", "D") else {i: [i] for i in seeds}
        return [
            Document(
                page_content=clauses[i]["text"],
                metadata=dict(
                    id=i,
                    revision=self.revision,
                    project=self.graph.project,
                    file=clauses[i]["file"],
                    start=clauses[i]["start"],
                    end=clauses[i]["end"],
                    rank=n,
                    vector=v.index(i) + 1 if i in v else None,
                    keyword=w.index(i) + 1 if i in w else None,
                    method="ID" if i == self.seed else ("direct" if i in seeds else "graph"),
                    path=path,
                ),
            )
            for n, (i, path) in enumerate(paths.items(), 1)
        ]


class EvidenceSearch:
    def __init__(self, graph, models):
        self.graph, self.models = graph, models

    def retrieve(self, revision, order, question, seed="", mode="D", limit=5):
        retriever = ClauseRetriever(
            graph=self.graph,
            models=self.models,
            revision=revision,
            order=order,
            seed=seed,
            mode=mode,
            limit=limit,
        )
        return [dict(**d.metadata, text=d.page_content) for d in retriever.invoke(question)]

    def fetch(self, revision, order, ids, missing):
        return self.graph.query(
            """MATCH (c:RDClause {project:$p,rev:$rev}) WHERE c.id IN $missing
            AND c.order IN ['all',$order] AND NOT c.id IN $ids
            RETURN c.id AS id,c.rev AS revision,c.project AS project,c.file AS file,c.start AS start,c.end AS end,
             c.text AS text, 'coverage' AS method,['scope',c.order,c.id] AS path ORDER BY id LIMIT $room""",
            rev=revision,
            order=order,
            missing=missing,
            ids=ids,
            room=max(0, 12 - len(ids)),
        )

    def paths(self, revision, order, seed):
        clause = self.graph.snapshot(revision)["clauses"].get(seed)
        if not clause or clause["order"] not in ("all", order):
            raise ValueError("Choose an in-scope starting clause")
        return ClauseRetriever(
            graph=self.graph, models=self.models, revision=revision, order=order
        ).expand([seed])
