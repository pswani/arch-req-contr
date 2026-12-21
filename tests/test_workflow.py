from pathlib import Path

import pytest

from detective.adapters.proof import prove
from detective.adapters.workflow import workflow
from detective.application.ports import Cancelled, Unavailable
from detective.application.review import Review
from detective.domain.corpus import parse
from detective.domain.review import compare
from detective.domain.rules import Rule, interpret, references


class Fake:
    def __init__(self):
        self.clauses = parse({p.name: p.read_text() for p in Path("sample").glob("*.md")})
        for c in self.clauses.values():
            c.update(
                **interpret(c["text"]).fields(),
                refs=references(c["text"]),
                status="verified",
                proposal="{}",
            )
        self.saved = []
        self.ids = ["R101", "R205", "R319"]
        self.retries = 0
        self.broken = False

    def snapshot(self, rev=None):
        return dict(revision="saved", clauses=self.clauses, models={}, hashes={})

    def guard(self, *a):
        pass

    def record(self, run):
        self.saved.append(run)

    def explain(self, *a):
        return {"verdict": "clear", "ids": ["R999"]}

    def retrieve(self, *a):
        if self.broken:
            raise Unavailable("offline")
        return [
            dict(**self.clauses[i], revision="saved", method="direct", path=[i]) for i in self.ids
        ]

    def fetch(self, *a):
        self.retries += 1
        return []

    def app(self):
        return Review(self, self, self, prove, self, workflow, {})


def test_retry_once_missing_and_outage():
    f = Fake()
    f.ids = ["R101"]
    r = f.app().run(question="standard cancellation")["results"][0]
    assert r["verdict"] == "incomplete" and f.retries == r["retries"] == 1
    f.broken = True
    assert f.app().run(question="standard cancellation")["results"][0]["verdict"] == "incomplete"


def test_invalid_generated_citation_falls_back_and_flag_preempts_proof():
    f = Fake()
    a = f.app().run(question="standard cancellation at minute ten")
    assert a["findings"][0]["explanation"] == "Verified template fallback"
    assert "R999" not in str(a)
    f.clauses["R101"]["status"] = "flagged"
    b = f.app().run(question="standard cancellation at minute ten")
    assert b["findings"][0]["verdict"] == "clarify"
    assert all(c["status"] == "unassessed" for c in compare(a, b))


def test_cancel_preserves_last_complete():
    f = Fake()
    a = f.app().run(question="standard cancellation at minute ten")
    with pytest.raises(Cancelled):
        f.app().run(scan=True, cancelled=lambda: True)
    assert f.saved == [a]


@pytest.mark.parametrize(
    "question,verdict",
    [
        ("Can I cancel?", "clarify"),
        ("What does the law require?", "unsupported"),
        ("R777", "incomplete"),
    ],
)
def test_question_scope(question, verdict):
    assert Fake().app().run(question=question)["results"][0]["verdict"] == verdict


def test_irreconcilable_windows():
    r = prove({"x": Rule("schedule", "standard", 0, 4), "y": Rule("schedule", "standard", 5, 6)}, 2)
    assert r["decision"] == "schedule" and r["verdict"] == "conflict"


def test_grammar_fails_closed():
    for phrase in [
        "usually reject cancellation",
        "accept cancellation after release",
        "cancel unless exempt",
        "schedule dispatch within 2 hours",
    ]:
        assert interpret(phrase).kind == "unclear"
    assert (
        interpret(
            "For all orders except express orders, accept cancellation requests from minute 0 through minute 30 inclusive."
        ).excluded
        == "express"
    )
    assert (
        interpret(
            "For express orders, do not accept cancellation requests from minute 1 through minute 4 inclusive."
        ).kind
        == "reject"
    )


def test_solver_timeout_and_corrupt_citation_are_incomplete():
    f = Fake()
    app = f.app()

    def timeout(*args):
        raise TimeoutError("Solver limit")

    app.proof = timeout
    assert app.run(question="standard cancellation")["results"][0]["verdict"] == "incomplete"
    retrieve = f.retrieve
    f.retrieve = lambda *args: [{**d, "revision": "foreign"} for d in retrieve()]
    assert f.app().run(question="standard cancellation")["results"][0]["verdict"] == "incomplete"


def test_excluded_critical_rule_does_not_imply_fix():
    f = Fake()
    a = f.app().run(question="standard cancellation at minute ten")
    f.clauses["R319"]["kind"] = "other"
    f.clauses["R319"]["status"] = "excluded"
    b = f.app().run(question="standard cancellation at minute ten")
    assert all(row["status"] == "unassessed" for row in compare(a, b))


def test_scan_explains_each_distinct_finding_once():
    f = Fake()
    calls = []

    def explain(q, e, v, ids):
        calls.append((v, tuple(ids)))
        return dict(verdict=v, ids=ids)

    f.explain = explain
    f.retrieve = lambda rev, scope, *args: [
        dict(**c, revision="saved")
        for c in f.clauses.values()
        if c["order"] == scope and c["kind"] != "other"
    ]
    run = f.app().run(scan=True)
    assert len(run["results"]) == 4
    assert len(run["findings"]) == len(calls)
    assert {r["order"] for r in run["results"]} == {"standard", "express"}


def test_published_record_and_saved_replay():
    f = Fake()
    app = f.app()
    run = app.run(question="Can a standard customer cancel at minute ten?")
    assert run["schema"] == 1 and run["results"][0]["checks"]
    assert app.replay(run, 0, 10)["verdict"] == "conflict"
    assert "R319" in app.export(run)[0]
