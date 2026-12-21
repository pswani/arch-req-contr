"""Source invariants. No file access here."""

import hashlib
import re


class InvalidSource(ValueError):
    code = "invalid_source"


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def parse(files):
    clauses = {}
    for name, raw in sorted(files.items()):
        heading = ""
        lines = raw.splitlines()
        i = 0
        before = len(clauses)
        while i < len(lines):
            line = lines[i].strip()
            i += 1
            if not line:
                continue
            if line.startswith("#"):
                heading = line.lstrip("# ").strip()
                continue
            start = i
            match = re.fullmatch(r"(R\d+)(?:\s*:\s*|\s+)([^:\s].*)", line)
            if not match:
                raise InvalidSource(f"{name}:{i} — expected R123 followed by text")
            cid, body = match.groups()
            if cid in clauses:
                raise InvalidSource(f"{name}:{i} — duplicate {cid}")
            while i < len(lines) and lines[i].strip() and not lines[i].startswith("#"):
                if re.match(r"\s*R\d+\b", lines[i]):
                    raise InvalidSource(f"{name}:{i + 1} — separate clauses with a blank line")
                body += "\n" + lines[i].rstrip()
                i += 1
            if len(body.split()) > 120 or len(clauses) >= 100:
                raise InvalidSource(
                    f"{name}:{start} — limit 120 words per clause and 100 clauses per pack"
                )
            clauses[cid] = dict(
                id=cid, text=body, file=name, start=start, end=i, heading=heading, hash=digest(body)
            )
        if len(clauses) == before:
            raise InvalidSource(f"{name}:1 — empty document")
    if not clauses:
        raise InvalidSource("Folder:1 — no Markdown clauses")
    return clauses


def edit(files, cid, body):
    clauses = parse(files)
    if cid not in clauses or not body.strip() or len(body.splitlines()) != 1:
        raise InvalidSource("Choose a known ID and enter one nonempty line")
    c = clauses[cid]
    lines = files[c["file"]].splitlines(keepends=True)
    lines[c["start"] - 1 : c["end"]] = [cid + " " + body.strip() + "\n"]
    result = {**files, c["file"]: "".join(lines)}
    parse(result)
    return result
