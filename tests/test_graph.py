from uuid import uuid4

import pytest

from detective.bootstrap import ROOT, connect
from detective.domain.corpus import InvalidSource


@pytest.mark.live
def test_stage_and_rollback():
    g, m, loader = connect("test-" + uuid4().hex)
    g.schema()
    rev = loader.load(str(ROOT / "sample"))
    s = g.snapshot()
    assert len(s["clauses"]) == 30 and s["revision"] == rev
    assert s["clauses"]["R205"]["start"] == 8
    assert all(s["clauses"][i]["status"] == "verified" for i in ["R101", "R205", "R319"])
    with pytest.raises(InvalidSource):
        loader.stage({"broken.md": "R1 a\n\nR1 b"})
    s["revision"] = "broken"
    for c in s["clauses"].values():
        c["vector"] = [1.0] * 384
    s["clauses"]["R101"]["start"] = 99
    with pytest.raises(ValueError, match="Staged"):
        g.publish(s, True)
    assert g.snapshot()["revision"] == rev and len(g.revisions()) == 1


@pytest.mark.graph
def test_live_sample_path():
    from detective.adapters.search import ClauseRetriever

    g, m, loader = connect("path-" + uuid4().hex)
    g.schema()
    loader.load(str(ROOT / "sample"))
    s = g.snapshot()
    r = ClauseRetriever(graph=g, models=m, revision=s["revision"], order="standard")
    paths = r.expand(["R101"])
    assert paths["R205"] == [
        "R101",
        "PERMITS",
        "Cancellation",
        "PROHIBITS",
        "R319",
        "TRIGGERED_BY",
        "Dispatch",
        "BOUNDS",
        "R205",
    ]
    assert "R320" not in paths
    assert {d.metadata["id"] for d in r.invoke("standard cancellation")} >= {"R101", "R319", "R205"}


@pytest.mark.graph
def test_cycles_scope_exceptions_revision_filter_and_index_baseline():
    from detective.adapters.local import MarkdownFolder
    from detective.adapters.search import ClauseRetriever
    from detective.application.imports import Importer
    from detective.domain.rules import interpret

    g, models, _ = connect("graph-" + uuid4().hex)
    g.schema()

    class Proposals:
        identity = models.identity
        embed = models.embed

        def propose(self, text):
            r = interpret(text).fields()
            return {k: v for k, v in r.items() if k != "excluded"}

    loader = Importer(g, Proposals(), MarkdownFolder(), "graph-test")
    docs = {
        "test.md": """R1 For all orders except express orders, accept cancellation requests from minute 0 through minute 5 inclusive. See R2.

R2 For standard orders, reject cancellation requests from minute 4 through minute 6 inclusive. See R1.

R3 For express orders, reject cancellation requests from minute 4 through minute 6 inclusive. See R1.

R4 For standard orders, reject cancellation requests unless approved. Exception to R1."""
    }
    before = loader.stage(docs)
    rev = loader.stage(
        {"test.md": docs["test.md"].replace("through minute 5", "through minute 12")}
    )
    assert rev == loader.stage(
        {"test.md": docs["test.md"].replace("through minute 5", "through minute 12")}
    )
    assert len(g.revisions()) == 2
    assert g.snapshot(before)["clauses"]["R1"]["hi"] == 5
    retriever = ClauseRetriever(graph=g, models=models, revision=rev, order="standard")
    paths = retriever.expand(["R1"])
    assert list(paths) == ["R1", "R4", "R2"] and paths["R4"] == ["R1", "EXCEPTION_TO", "R4"]
    q = "standard cancellation"
    docs = retriever.invoke(q)
    expected = g.query(
        """MATCH (c:RDClause {project:$p,rev:$r}) WHERE c.order IN ['standard','all']
        RETURN c.id AS id,vector.similarity.cosine(c.vector,$v) AS score ORDER BY score DESC,id LIMIT 8""",
        r=rev,
        v=models.embed([q])[0],
    )
    assert {d.metadata["id"] for d in docs} == {r["id"] for r in expected}
    assert all(d.metadata["revision"] == rev and d.metadata["project"] == g.project for d in docs)
    assert g.query(
        "MATCH (c:RDClause {project:$p,rev:$r})-[:EXCLUDES]->(o) RETURN o.id AS id", r=rev
    ) == [{"id": "express"}]
