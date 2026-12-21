import argparse
import json
import sys
from pathlib import Path

from neo4j.exceptions import DriverError, Neo4jError

from .adapters.proof import prove
from .public import Rule, compare, services


def main():
    parser = argparse.ArgumentParser(prog="python -m detective")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("schema", "rebuild", "preflight", "history", "revisions"):
        sub.add_parser(name)
    load = sub.add_parser("import")
    load.add_argument("folder", nargs="?", default="sample")
    for name in ("ask", "scan", "coverage", "edit", "flag", "path"):
        p = sub.add_parser(name)
        p.add_argument("--revision")
        if name in ("ask", "scan"):
            p.add_argument("--historical", action="store_true")
        if name == "ask":
            p.add_argument("question")
            p.add_argument("--minute", type=int)
            p.add_argument("--order", choices=["standard", "express"], default="")
        if name in ("flag", "edit", "path"):
            p.add_argument("id")
        if name == "path":
            p.add_argument("--order", choices=["standard", "express"], default="standard")
        if name == "edit":
            p.add_argument("body")
            p.add_argument("--from-run", default="")
        if name == "flag":
            p.add_argument("--clear", action="store_true")
    for name in ("show", "export", "decide", "replay", "compare"):
        p = sub.add_parser(name)
        p.add_argument("run")
        if name == "export":
            p.add_argument("--out", type=Path, default=Path("exports"))
        if name == "compare":
            p.add_argument("other")
        if name == "decide":
            p.add_argument("index", type=int)
            p.add_argument("status", choices=["open", "accepted", "disputed"])
            p.add_argument("rationale")
        if name == "replay":
            p.add_argument("minute", type=int)
            p.add_argument("--index", type=int, default=0)
    a = parser.parse_args()
    cmd = a.command
    app = services()
    g = app.archive
    if cmd in ("schema", "rebuild"):
        return g.schema(cmd == "rebuild")
    if cmd == "preflight":
        return dict(
            environment=app.environment,
            indexes=g.ready(),
            models=app.models.identity(),
            dimensions=len(app.models.embed(["local check"])[0]),
            solver=prove({"a": Rule("accept", "standard")}, 1)["action"],
        )
    if cmd == "import":
        return app.imports.load(str(Path(a.folder).resolve()))
    if cmd == "history":
        return g.history()
    if cmd == "revisions":
        return g.revisions()
    if cmd == "coverage":
        snapshot = g.snapshot(a.revision)
        return dict(
            revision=snapshot["revision"],
            changed=app.imports.changed(snapshot),
            clauses=snapshot["clauses"],
        )
    if cmd == "ask":
        return app.run(a.revision, a.question, a.order, a.minute, historical=a.historical)
    if cmd == "scan":
        return app.run(
            a.revision,
            scan=True,
            historical=a.historical,
            progress=lambda n, total: print(f"{n}/{total}", file=sys.stderr),
        )
    if cmd in ("flag", "edit", "path"):
        rev = g.snapshot(a.revision)["revision"]
        if cmd == "edit":
            return app.imports.fork(rev, a.id, a.body, a.from_run)
        if cmd == "path":
            return app.path(rev, a.order, a.id)
        return g.flag(rev, a.id, not a.clear)
    run = app.saved(a.run)
    if cmd == "show":
        return run
    if cmd == "decide":
        return g.decide(a.run, a.index, a.status, a.rationale)
    if cmd == "compare":
        return compare(run, app.saved(a.other))
    if cmd == "replay":
        return app.replay(run, a.index, a.minute)
    md, raw = app.export(run)
    a.out.mkdir(exist_ok=True, parents=True)
    for ext, body in [("md", md), ("json", raw)]:
        (a.out / (run["id"] + "." + ext)).write_text(body)
    return str(a.out)


if __name__ == "__main__":
    try:
        print(json.dumps(main(), indent=2, ensure_ascii=False))
    except (Neo4jError, DriverError):
        sys.exit("Neo4j unavailable or query failed. Check local Bolt, credentials and schema.")
    except (ValueError, RuntimeError, OSError, IndexError) as e:
        sys.exit(str(e))
