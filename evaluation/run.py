"""Frozen, paired evaluation. Only packs and questions enter the review API."""

import argparse
import json
import platform
import threading
import time
from pathlib import Path

import psutil

from detective.public import ROOT, digest, exact, services

HERE = ROOT / "evaluation"


def cases(split):
    raw = (HERE / "key.json").read_text()
    if digest(raw) != (HERE / "frozen.sha256").read_text().split()[0]:
        raise ValueError("Key changed")
    for c in json.loads(raw):
        path = HERE / "packs" / c["name"]
        if (
            list(path.glob("*.md")) != [path / "orders.md"]
            or digest((path / "orders.md").read_text()) != c["sha256"]
        ):
            raise ValueError("Pack changed")
        if split == c["split"]:
            yield c


class Memory:
    def __init__(self):
        self.peak = {"python_rss": 0, "ollama_rss": 0, "host_used": 0}

        def monitor():
            while True:
                try:
                    samples = dict(
                        python_rss=psutil.Process().memory_info().rss,
                        host_used=psutil.virtual_memory().used,
                        ollama_rss=sum(
                            p.info["memory_info"].rss
                            for p in psutil.process_iter(["name", "memory_info"])
                            if p.info["memory_info"] and "ollama" in (p.info["name"] or "").lower()
                        ),
                    )
                    for k, v in samples.items():
                        self.peak[k] = max(v, self.peak[k])
                except psutil.Error:
                    pass
                time.sleep(0.5)

        threading.Thread(target=monitor, daemon=True).start()


def load(app, case):
    path = str(HERE / "packs" / case["name"])
    for rev in app.archive.revisions():
        meta = json.loads(rev["metadata"])
        if (
            meta["folder"] == path
            and meta["version"] == app.imports.version
            and meta["models"] == app.models.identity()
            and meta["hashes"] == {"orders.md": case["sha256"]}
        ):
            return app.archive.snapshot(rev["revision"])
    return app.archive.snapshot(app.imports.load(path))


def paired(app, snap, c):
    ordered = []
    question = c["question"]
    rows = []
    for mode in ("A", "B", "C", "D", "B+"):
        start = time.monotonic()
        kwargs = dict(mode=mode[0])
        if mode == "D":
            kwargs["replay"] = ordered
        if mode == "B+":
            kwargs["limit"] = len(ordered) or 5
        r = app.evaluate(snap, question, c["order"], c["minute"], **kwargs)
        docs = r["evidence"]
        if mode == "C":
            ordered = docs
            retrieval = r.get("retrieval_seconds", 0)
        if mode == "D" and docs != ordered:
            raise ValueError("Ordered evidence mismatch")
        ids = [d["id"] for d in docs]
        cites = r.get("checked", [])
        valid = exact(snap, docs, c["order"]) and set(cites) <= set(ids)
        rows.append(
            dict(
                mode=mode,
                verdict=r["verdict"],
                evidence=ids,
                paths=[d["path"] for d in docs],
                cites=cites,
                quote_count=len(cites),
                valid=valid,
                empty=r.get("empty", False),
                seconds=time.monotonic() - start + (retrieval if mode == "D" else 0),
                tokens=r.get("tokens", 0),
                reason=r.get("reason", ""),
                retries=r["retries"],
                findings=r["findings"],
            )
        )
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--split", choices=["dev", "test"], default="test")
    p.add_argument("--repeat", type=int, default=3)
    p.add_argument("--out", type=Path, default=Path("exports/benchmark"))
    args = p.parse_args()
    mem = Memory()
    app = services("evaluation-v1")
    app.archive.schema()
    packs = list(cases(args.split))
    root = args.out
    root.mkdir(parents=True, exist_ok=True)
    freeze = dict(
        key=digest((HERE / "key.json").read_text()),
        models=app.models.identity(),
        settings=app.environment,
        platform=platform.platform(),
        repeat=args.repeat,
        split=args.split,
    )
    (root / "freeze.json").write_text(json.dumps(freeze, indent=2))
    app.models.embed(["order review"])
    app.models.judge("Can I cancel?", [])
    with (root / "raw.jsonl").open("w") as log:
        for case in packs:
            snap = load(app, case)
            if app.models.identity() != freeze["models"]:
                raise RuntimeError("Digest changed")
            if any(c.get("flagged") for c in snap["clauses"].values()):
                raise RuntimeError("Flagged benchmark input")
            for repetition in range(args.repeat):
                rows = paired(app, snap, case)
                payload = dict(
                    case=case["name"],
                    repeat=repetition,
                    revision=snap["revision"],
                    rows=rows,
                    peak=mem.peak,
                )
                app.archive.score(snap["revision"], case["name"], payload)
                print(json.dumps(payload), file=log, flush=True)
                print(case["name"], repetition, [r["verdict"] for r in rows], flush=True)
    (root / "memory.json").write_text(json.dumps(mem.peak, indent=2))


if __name__ == "__main__":
    main()
