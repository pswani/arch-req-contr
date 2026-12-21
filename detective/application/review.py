from time import monotonic
from uuid import uuid4

from detective.domain.review import checked_rules, exact, findings, resolve, scan_jobs
from detective.domain.rules import applicable, assess, gaps

from .ports import Archive, Cancelled, Models, Proof, Search, Unavailable


class Review:
    def __init__(
        self,
        archive: Archive,
        search: Search,
        models: Models,
        proof: Proof,
        imports,
        workflow,
        environment,
    ):
        self.archive, self.search, self.models, self.proof, self.imports = (
            archive,
            search,
            models,
            proof,
            imports,
        )
        self.workflow, self.environment = workflow, environment

    def steps(self, snap, replay=None, explanations=None):
        clauses = snap["clauses"]
        revision = snap["revision"]

        def scope(s):
            return resolve(s["question"], clauses, s["order"], s["minute"], s["seed"])

        def retrieve(s):
            before = monotonic()
            docs = (
                replay
                if replay is not None
                else self.search.retrieve(
                    revision, s["order"], s["question"], s["seed"], s["mode"], s["limit"]
                )
            )
            if not exact(snap, docs, s["order"]):
                raise Unavailable("Invalid source span, revision or scope")
            return dict(
                retrieval_seconds=monotonic() - before, evidence=docs, ids=[d["id"] for d in docs]
            )

        def coverage(s):
            missing = gaps(clauses, s["order"], s["ids"])
            return dict(missing=missing)

        def retry(s):
            extra = self.search.fetch(revision, s["order"], s["ids"], s["missing"])
            evidence = s["evidence"] + extra
            if not exact(snap, evidence, s["order"]):
                raise Unavailable("Invalid dependency citation")
            return dict(evidence=evidence, ids=[d["id"] for d in evidence], retries=1)

        def validate(s):
            ids = [i for i in applicable(clauses, s["order"]) if i in s["ids"]]
            verdict, reason = assess(clauses, s["order"], s["ids"])
            if verdict == "clarify" and s["mode"] == "C":
                verdict, reason = None, ""
            return dict(
                checked=ids,
                verdict=verdict,
                reason=reason,
                interpretations={
                    i: {
                        k: clauses[i][k]
                        for k in ("kind", "order", "lo", "hi", "excluded", "status", "proposal")
                    }
                    for i in ids
                },
            )

        def solve(s):
            try:
                rules = checked_rules(clauses, s["checked"])
            except ValueError:
                raise Unavailable("Rule validation failed. Reimport the source.") from None
            return self.proof(rules, s["minute"])

        def judge(s):
            citations = self.models.judge(
                s["question"], [[d["id"], d["text"]] for d in s["evidence"]]
            )
            ids = citations.get("ids", [])
            valid = bool(ids) and set(ids) <= set(s["ids"])
            return dict(
                verdict=citations["verdict"] if valid else "incomplete",
                checked=ids if valid else [],
                reason="Model judgement" if valid else "Empty or invalid model citation",
                citation_ok=valid,
                empty=not valid,
                tokens=citations.get("_tokens", 0),
                generated=citations,
            )

        def explain(s):
            rows = findings(s)
            tokens = 0
            evidence = [[d["id"], d["text"]] for d in s["evidence"]]
            for row in rows:
                key = (
                    row["order"],
                    row["decision"],
                    row["start"],
                    row["end"],
                    row["verdict"],
                    tuple(row["sources"]),
                )
                if explanations is not None and key in explanations:
                    row["explanation"] = explanations[key]
                    continue
                try:
                    answer = self.models.explain(
                        s["question"], evidence, row["verdict"], row["sources"]
                    )
                except Unavailable:
                    answer = {}
                tokens += answer.get("_tokens", 0)
                valid = (
                    answer.get("verdict") == row["verdict"]
                    and sorted(answer.get("ids", [])) == row["sources"]
                )
                row["explanation"] = (
                    "Model-selected citations" if valid else "Verified template fallback"
                )
                if explanations is not None:
                    explanations[key] = row["explanation"]
            return dict(findings=rows, tokens=tokens)

        def verify(s):
            if not exact(snap, s["evidence"], s["order"]) or not set(s.get("checked", [])) <= set(
                s.get("ids", [])
            ):
                raise Unavailable("Citation validation failed")
            return dict(
                citation_ok=s.get("citation_ok", True), findings=s.get("findings") or findings(s)
            )

        return {
            f.__name__: f
            for f in (scope, retrieve, coverage, retry, validate, solve, judge, explain, verify)
        }

    def evaluate(
        self,
        snap,
        question,
        order="",
        minute=None,
        seed="",
        mode="D",
        limit=5,
        replay=None,
        explanations=None,
    ):
        start = monotonic()
        state = dict(
            question=question,
            order=order,
            minute=minute,
            seed=seed,
            mode=mode,
            limit=limit,
            revision=snap["revision"],
            evidence=[],
            retries=0,
        )
        try:
            result = self.workflow(
                self.steps(snap, replay, explanations), state, start + 45, replay is not None
            )
        except (TimeoutError, Unavailable) as e:
            result = dict(
                **state, verdict="incomplete", reason=str(e), checked=[], citation_ok=False
            )
            result["findings"] = findings(result)
        result["seconds"] = monotonic() - start
        return result

    def run(
        self,
        revision=None,
        question="",
        order="",
        minute=None,
        seed="",
        historical=False,
        scan=False,
        progress=lambda n, total: None,
        cancelled=lambda: False,
    ):
        started = monotonic()
        snap = self.archive.snapshot(revision)
        self.imports.guard(snap, historical)
        clauses = snap["clauses"]
        if scan:
            jobs = list(scan_jobs(clauses))
            if not jobs:
                jobs = [("Check cancellation", order, None, "")]
        else:
            jobs = [(question or seed, order, minute, seed)]
        results = []
        combined = []
        explanations = {}
        for n, job in enumerate(jobs):
            if cancelled():
                raise Cancelled("Review cancelled")
            result = self.evaluate(snap, *job, explanations=explanations)
            results.append(result)
            for f in result["findings"]:
                if f not in combined:
                    combined.append(f)
            progress(n + 1, len(jobs))
        if cancelled():
            raise Cancelled("Review cancelled")
        run = dict(
            schema=1,
            id=uuid4().hex,
            revision=snap["revision"],
            project=snap.get("project"),
            hashes=snap["hashes"],
            models=snap["models"],
            settings=self.environment,
            historical=historical or bool(snap.get("parent")),
            scan=scan,
            results=results,
            findings=combined,
            excluded={i: c["status"] for i, c in clauses.items() if c["status"] != "verified"},
            assumptions="Placement at zero. Integer minutes 0–60 inclusive. Dispatch scheduled before cancellation.",
            seconds=monotonic() - started,
        )
        self.archive.record(run)
        return run

    def saved(self, run_id):
        run = self.archive.reopen(run_id)
        snap = self.archive.snapshot(run["revision"])
        if run["hashes"] != snap["hashes"] or any(
            not exact(snap, r["evidence"], r["order"]) for r in run["results"]
        ):
            raise Unavailable("Saved citations failed verification.")
        return run

    def replay(self, run, index, minute):
        from .records import replay

        return replay(run, self.archive.snapshot(run["revision"]), index, minute, self.proof)

    def export(self, run):
        from .records import exports

        return exports(run, self.archive.snapshot(run["revision"]))

    def path(self, revision, order, seed):
        return self.search.paths(revision, order, seed)
