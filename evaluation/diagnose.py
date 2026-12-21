"""Post-score interventions. No ground truth ever reaches production search."""

import argparse
import json
from pathlib import Path

from detective.public import Rule, applicable, services

from .run import cases, load


def diagnose(root):
    split = json.loads((root / "freeze.json").read_text())["split"]
    scores = json.loads((root / "scores.json").read_text())
    app = services("evaluation-v1")
    report = []
    for c in cases(split):
        missed = [m for m, s in scores.items() if c["name"] in s["failures"]]
        if not missed:
            continue
        snap = load(app, c)
        clauses = snap["clauses"]
        ids = applicable(clauses, c["order"])

        def docs(keys):
            return [
                dict(
                    id=i,
                    text=clauses[i]["text"],
                    revision=snap["revision"],
                    project=snap["project"],
                    file=clauses[i]["file"],
                    start=clauses[i]["start"],
                    end=clauses[i]["end"],
                    path=[i],
                    method="diagnostic",
                )
                for i in keys
            ]

        def replay(keys, mode):
            return app.evaluate(
                snap, c["question"], c["order"], c["minute"], mode=mode, replay=docs(keys)
            )["verdict"]

        # All A/B/C model judges share the same prompt and schema.
        model = replay(c["relevant"], "B")
        parsed = replay(c["relevant"], "D")
        full = replay(ids, "D") if ids != c["relevant"] else parsed
        verified = {
            i: Rule(kind, c["order"], lo, hi) for i, (kind, lo, hi) in c["verified"].items()
        }
        if any(r.kind == "unclear" for r in verified.values()):
            formal = "clarify"
        elif any(ref not in clauses for i in verified for ref in clauses[i]["refs"]):
            formal = "incomplete"
        else:
            formal = app.proof(verified, c["minute"])["verdict"]
        report.append(
            dict(
                case=c["name"],
                missed=missed,
                expected=c["expected"],
                model_expected_ids=model,
                solver_expected_ids=parsed,
                solver_all_applicable=full,
                verified_fields=formal,
                disagreements=[i for i in ids if clauses[i]["status"] == "model disagreement"],
            )
        )
        (root / "diagnostics.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    diagnose(p.parse_args().folder)
