"""Read projections shared by the CLI and local browser."""

import json

from detective.domain.review import checked_rules, exact
from detective.domain.rules import LABELS


def exports(run, snap):
    if run["revision"] != snap["revision"] or run["hashes"] != snap["hashes"]:
        raise ValueError("Wrong revision for export")
    lines = [
        "# Cancellation review",
        f"Revision `{run['revision']}`",
        f"Run `{run['id']}`",
        "Historical snapshot" if run["historical"] else "Saved review",
        run["assumptions"],
    ]
    for n, f in enumerate(run["findings"]):
        lines.extend(
            [
                f"## {n + 1}. {LABELS[f['verdict']]}",
                f"{f['order']} · {f['decision']}"
                + (f" · minutes {f['start']}–{f['end']}" if f["start"] is not None else ""),
                f["summary"],
            ]
        )
        for d in run.get("decisions", []):
            if d["position"] == n:
                lines.append(f"Reviewer {d['status']} — {d['rationale']}")
    for r in run["results"]:
        if not exact(snap, r["evidence"], r["order"]):
            raise ValueError("Unverified citation")
        lines.extend(
            ["## " + r["question"], f"Checked {', '.join(r.get('checked', [])) or 'none'}"]
        )
        if r.get("ranges"):
            for item in r["ranges"]:
                lines.append(
                    f"Minutes {item['start']}–{item['end']} · {LABELS[item['verdict']]} · conflict set {', '.join(item['core']) or 'none'}"
                )
        for doc in r["evidence"]:
            lines.extend(
                [
                    f"### {doc['id']} · {doc['file']} L{doc['start']}–{doc['end']} · {doc['method']}",
                    " → ".join(doc["path"]),
                    "    " + doc["text"].replace("\n", "\n    "),
                ]
            )
    lines.extend(
        ["## Exclusions", ", ".join(f"{k} ({v})" for k, v in run["excluded"].items()) or "None"]
    )
    return "\n\n".join(lines) + "\n", json.dumps(run, ensure_ascii=False, indent=2)


def replay(run, snap, index, minute, proof):
    result = run["results"][index]
    if not result.get("checks") or not exact(snap, result["evidence"], result["order"]):
        raise ValueError("This review has no replayable proof")
    clauses = {k: {**snap["clauses"][k], **v} for k, v in result["interpretations"].items()}
    return proof(checked_rules(clauses, result["checked"]), minute)
