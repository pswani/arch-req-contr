"""Prepare and score human claim audits without inventing human judgments."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from .run import HERE


def audit(folder):
    file = folder / "claim-audit.csv"
    if not file.exists():
        with file.open("x", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(
                ["case", "mode", "claim", "quoted_ids", "source", "supported_yes_no", "reviewer"]
            )
            for line in (folder / "raw.jsonl").read_text().splitlines():
                result = json.loads(line)
                if result["repeat"]:
                    continue
                case = result["case"]
                for row in result["rows"]:
                    if row["empty"]:
                        continue
                    for finding in row["findings"]:
                        for claim in [
                            finding["verdict"],
                            *finding["summary"].split(" [")[0].split(". "),
                        ]:
                            if not claim or claim == "Model judgement":
                                continue
                            writer.writerow(
                                [
                                    case,
                                    row["mode"],
                                    claim,
                                    ",".join(finding["sources"]),
                                    str(HERE / "packs" / case / "orders.md"),
                                    "",
                                    "",
                                ]
                            )
        print("Prepared", file)
        return
    total = Counter()
    yes = Counter()
    with file.open(newline="") as source:
        for row in csv.DictReader(source):
            if not row["reviewer"].strip() or row["supported_yes_no"].lower() not in ("yes", "no"):
                raise SystemExit("Complete every human rating and reviewer field before scoring.")
            total[row["mode"]] += 1
            yes[row["mode"]] += row["supported_yes_no"].lower() == "yes"
    for mode, n in sorted(total.items()):
        print(f"{mode} {yes[mode]}/{n} ({yes[mode] / n:.1%})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    audit(parser.parse_args().folder)
