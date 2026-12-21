"""First pass for detection. All repetitions for timing. Never filter errors."""

import argparse
import json
import math
import statistics
from collections import Counter
from pathlib import Path

from detective.public import LABELS

from .run import cases

V = list(LABELS)[:5]
POS = {"conflict", "conditional"}


def metrics(raw, keys, mode, repeat):
    pairs = [
        (keys[r["case"]], row, r["repeat"]) for r in raw for row in r["rows"] if row["mode"] == mode
    ]
    assert len(pairs) == len(keys) * repeat
    assert len({(k["name"], n) for k, r, n in pairs}) == len(pairs)
    times = sorted(r["seconds"] for k, r, n in pairs)
    counts = Counter()
    matrix = {i: dict.fromkeys(V, 0) for i in V}
    failures = []
    for k, r, n in pairs:
        if n:
            continue
        a, b = k["expected"], r["verdict"]
        matrix[a][b] += 1
        counts[
            "tp" if b in POS and a in POS else "fp" if b in POS else "fn" if a in POS else "tn"
        ] += 1
        counts["top5"] += set(k["relevant"]) <= set(r["evidence"][:5])
        counts["final"] += set(k["relevant"]) <= set(r["evidence"])
        counts["uncertain_correct"] += a in ("clarify", "incomplete") and a == b
        counts["empty"] += r["empty"]
        counts["quotes"] += r["quote_count"]
        counts["valid"] += r["quote_count"] * r["valid"]
        counts["tokens"] += r["tokens"]
        counts["correct"] += a == b
        counts["fallback"] += any(
            f.get("explanation") == "Verified template fallback" for f in r["findings"]
        )
        if a != b:
            failures.append(k["name"])
    tp, fp, fn = (counts[k] for k in ("tp", "fp", "fn"))
    return dict(
        counts=counts,
        precision=tp / (tp + fp) if tp + fp else None,
        recall=tp / (tp + fn),
        f1=2 * tp / (2 * tp + fp + fn),
        median=statistics.median(times),
        p95=times[math.ceil(0.95 * len(times)) - 1],
        confusion=matrix,
        failures=failures,
        n_timings=len(times),
        mean_prompt_tokens=counts["tokens"] / len(keys),
    )


def report(root):
    freeze = json.loads((root / "freeze.json").read_text())
    keys = {k["name"]: k for k in cases(freeze["split"])}
    raw = [json.loads(line) for line in (root / "raw.jsonl").read_text().splitlines()]
    scores = {m: metrics(raw, keys, m, freeze["repeat"]) for m in ["A", "B", "B+", "C", "D"]}
    lines = [
        "# Measured " + freeze["split"] + " results",
        "",
        f"Detection uses the first run of each of {len(keys)} questions. Latency uses {len(raw)} runs per mode. Precision is undefined when there are no positive predictions.",
        "",
        "| Mode | All IDs at 5 / final | Exact | TP / FP / FN / TN | Precision | Recall | F1 | Clarify or incomplete correct | Valid locations | Empty | Mean prompt tokens | Median s | p95 s |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for m, s in scores.items():
        c = s["counts"]
        precision = "—" if s["precision"] is None else f"{s['precision']:.2f}"
        lines.append(
            f"| {m} | {c['top5']} / {c['final']} | {c['correct']} | {c['tp']} / {c['fp']} / {c['fn']} / {c['tn']} | {precision} | {s['recall']:.2f} | {s['f1']:.2f} | {c['uncertain_correct']} | {c['valid']} / {c['quotes']} | {c['empty']} | {s['mean_prompt_tokens']:.1f} | {s['median']:.2f} | {s['p95']:.2f} |"
        )
    for m, s in scores.items():
        lines += [
            "",
            f"## {m}",
            "",
            "| Expected ↓ / observed → | " + " | ".join(V) + " |",
            "|---|" + "---|" * 5,
        ]
        for key, row in s["confusion"].items():
            lines.append("| " + key + " | " + " | ".join(str(row[v]) for v in V) + " |")
        lines += ["", "Mismatches include " + (", ".join(s["failures"]) or "no cases") + "."]
    (root / "results.md").write_text("\n".join(lines) + "\n")
    (root / "scores.json").write_text(json.dumps(scores, indent=2))
    return scores


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    report(p.parse_args().folder)
