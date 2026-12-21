"""Deny non-loopback Python socket connections for the complete smoke run."""

import json
import sys
import time
from pathlib import Path
from uuid import uuid4

START = time.monotonic()
attempts = []


def local_only(event, args):
    if event in ("socket.connect", "socket.getaddrinfo", "socket.sendto"):
        dest = (
            args[1]
            if event == "socket.connect"
            else args[0]
            if event == "socket.getaddrinfo"
            else args[2]
        )
        if isinstance(dest, tuple):
            dest = dest[0]
        if isinstance(dest, str) and dest.startswith("/"):
            return
        if dest in ("localhost", "127.0.0.1", "::1", None):
            return
        attempts.append(str(dest))
        raise PermissionError("Non-local connection blocked")


sys.addaudithook(local_only)


def main():
    from shutil import copytree
    from tempfile import TemporaryDirectory

    from detective.public import ROOT, Cancelled, Changed, compare, services

    from .run import Memory

    mem = Memory()
    app = services("smoke-" + uuid4().hex)
    g = app.archive
    g.schema()
    out = dict(startup=time.monotonic() - START)
    with TemporaryDirectory() as tmp:
        folder = copytree(ROOT / "sample", Path(tmp) / "pack")
        start = time.monotonic()
        rev = app.imports.load(str(folder))
        out.update(index_seconds=time.monotonic() - start, index_peak=mem.peak.copy())

        def ask():
            return app.run(rev, "Can a standard customer cancel at minute ten?")

        a = ask()
        assert a["findings"][0]["verdict"] == "conflict"
        out["first_review"] = a["seconds"]
        out["warm"] = [ask()["seconds"] for _ in range(3)]
        g.decide(a["id"], 0, "accepted", "The two decisions conflict.")
        restored = g.reopen(a["id"])
        assert app.replay(restored, 0, 10)["core"] == ["R101", "R205", "R319"]
        md, raw = app.export(restored)
        assert "R205" in md and json.loads(raw)["decisions"][0]["status"] == "accepted"
        for ext, body in [("md", md), ("json", raw)]:
            file = Path(tmp) / ("report." + ext)
            file.write_text(body)
            assert file.read_text() == body
        print("import, analysis, decision, replay and offline export passed", flush=True)
        baseline = app.run(rev, scan=True)
        out["scan_seconds"] = baseline["seconds"]
        assert sum(r["failed"] for r in baseline["results"][0]["checks"]) == 171
        for lo, expected in [(30, "conditional"), (31, "clear")]:
            before = g.snapshot(rev)
            text = before["clauses"]["R205"]["text"].replace("0 and 5", f"{lo} and 60")
            child = app.imports.fork(rev, "R205", text, baseline["id"])
            run = app.run(child, scan=True, historical=True)
            assert run["results"][0]["checks"][30]["verdict"] == expected, run["findings"]
            assert g.snapshot()["revision"] == rev
            assert any(row["status"] == "changed" for row in compare(baseline, run))
            g.decide(run["id"], 0, "disputed", "Confirm fulfillment cost before agreeing.")
            assert g.reopen(run["id"])["decisions"][0]["status"] == "disputed"
            assert g.reopen(a["id"])["decisions"][0]["status"] == "accepted"
            assert g.snapshot(child)["clauses"]["R205"]["lo"] == lo
            print(lo, expected, flush=True)
        history = g.history()
        try:
            app.run(rev, scan=True, cancelled=lambda: True)
        except Cancelled:
            pass
        assert history == g.history()
        g.flag(rev, "R319", True)
        assert ask()["results"][0]["verdict"] == "clarify"
        (folder / "returns.md").write_text("R8 updated")
        try:
            ask()
        except Changed:
            pass
        else:
            raise AssertionError("stale source accepted")
        assert app.run(rev, "R319", historical=True)["historical"]
        out.update(peak=mem.peak, blocked_attempts=attempts, elapsed=time.monotonic() - START)
        print(json.dumps(out, indent=2))
        Path("exports").mkdir(exist_ok=True)
        Path("exports/smoke.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
