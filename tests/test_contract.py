from pathlib import Path

import pytest

from detective.adapters.proof import prove
from detective.domain.corpus import InvalidSource, edit, parse
from detective.domain.rules import interpret

PACK = {p.name: p.read_text() for p in Path("sample").glob("*.md")}


def test_exact_original_and_duplicate():
    clauses = parse(PACK)
    assert len(clauses) == 30
    for cid, line in [("R101", 3), ("R319", 4), ("R205", 8)]:
        c = clauses[cid]
        assert c["start"] == c["end"] == line
        assert PACK[c["file"]].splitlines()[line - 1] == cid + " " + c["text"]
    with pytest.raises(InvalidSource, match="extra.md|sales.md"):
        parse({**PACK, "extra.md": "R101 duplicate"})
    with pytest.raises(InvalidSource):
        parse({"x.md": "R1 " + "word " * 121})


def rules(window=(0, 5)):
    docs = edit(PACK, "R205", parse(PACK)["R205"]["text"].replace("0 and 5", "%d and %d" % window))
    return {i: interpret(parse(docs)[i]["text"]) for i in ["R101", "R205", "R319"]}


def test_relax_each_rule():
    rs = rules()
    result = prove(rs, 10)
    assert result["verdict"] == "conflict" and set(result["core"]) == set(rs)
    for cid in rs:
        r = prove({k: v for k, v in rs.items() if k != cid}, 10)
        assert r["passing"] is not None
        if cid == "R205":
            assert r["passing"] > 10


@pytest.mark.parametrize(
    "window,bad,total", [((0, 5), 171, 366), ((30, 60), 1, 1891), ((31, 60), 0, 1830)]
)
def test_all_legal_pairs(window, bad, total):
    checks = prove(rules(window), None)["checks"]
    assert sum(c["failed"] for c in checks) == bad
    assert sum(c["total"] for c in checks) == total


def test_tie():
    c = prove(rules((30, 60)), 30)
    assert (c["verdict"], c["failing"], c["passing"]) == ("conditional", 30, 31)
    assert set(c["core"]) == {"R101", "R319"}
    assert prove(rules((31, 31)), 30)["action"] == "accept"
    assert prove(rules((31, 31)), 31)["action"] == "reject"


def test_ranking_keeps_seed_and_breaks_ties_by_id():
    from detective.adapters.search import fuse

    assert fuse(["R2", "R1"], ["R1", "R2"], "R8") == ["R8", "R1", "R2"]
    assert len(fuse(list("abcdef"), [], "z")) == 5


def test_invalid_inputs_do_not_prove_a_conflict():
    for minute in [-1, 61, True]:
        with pytest.raises(ValueError):
            prove(rules(), minute)


def test_comparison_statuses():
    from detective.domain.review import compare

    def run(ids):
        return dict(
            findings=[
                dict(
                    decision="cancellation",
                    order="standard",
                    sources=[key],
                    start=0,
                    end=end,
                    verdict="clear",
                )
                for key, end in ids.items()
            ]
        )

    result = compare(run(dict(a=5, b=5, c=5)), run(dict(b=6, c=5, d=6)))
    assert [r["status"] for r in result] == ["absent", "changed", "unchanged", "new"]
