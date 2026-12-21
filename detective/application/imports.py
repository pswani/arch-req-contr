import json
import math

from detective.domain.corpus import InvalidSource, digest, edit, parse
from detective.domain.rules import interpret, references

from .ports import Archive, Changed, Models, Sources


def hashes(files):
    return {name: digest(raw) for name, raw in files.items()}


class Importer:
    def __init__(self, archive: Archive, models: Models, sources: Sources, version: str):
        self.archive, self.models, self.sources, self.version = archive, models, sources, version

    def changed(self, snapshot):
        if not snapshot["folder"]:
            return False
        try:
            return hashes(self.sources.read(snapshot["folder"])) != snapshot["hashes"]
        except (InvalidSource, OSError):
            return True

    def guard(self, snapshot, historical):
        if not historical and self.changed(snapshot):
            raise Changed("Source files changed. Reimport or select historical review.")

    def load(self, folder):
        return self.stage(self.sources.read(folder), folder)

    def fork(self, revision, cid, body, run_id=""):
        snapshot = self.archive.snapshot(revision)
        return self.stage(edit(snapshot["files"], cid, body), "", revision, run_id)

    def stage(self, files, folder="", parent="", run_id=""):
        clauses = parse(files)
        models = self.models.identity()
        metadata = dict(
            folder=folder,
            parent=parent,
            origin=run_id,
            hashes=hashes(files),
            models=models,
            version=self.version,
        )
        revision = digest(json.dumps(metadata, sort_keys=True))
        for c in clauses.values():
            c["input_hash"] = digest(c["heading"] + "\n" + c["text"])
        cache = self.archive.cached(
            [c["input_hash"] for c in clauses.values()], models["embedding"]
        )
        for c in clauses.values():
            text = c["text"]
            vector = cache.get(c["input_hash"])
            if vector is None:
                try:
                    vector = self.models.embed([c["heading"] + "\n" + text])[0]
                except RuntimeError as e:
                    raise InvalidSource(f"{c['file']}:{c['start']} — {e}") from None
            if len(vector) != 384 or not all(math.isfinite(x) for x in vector) or not any(vector):
                raise InvalidSource(f"{c['file']}:{c['start']} — invalid embedding")
            rule = interpret(text)
            fields = rule.fields()
            proposal = {} if rule.kind == "other" else self.models.propose(text)
            status = rule.status(proposal)
            c.update(
                **fields,
                refs=references(text),
                proposal=json.dumps(proposal),
                status=status,
                vector=vector,
                embedding=models["embedding"],
                unit="minutes",
                origin="placement",
                operator=">=" if rule.kind == "trigger" else "inclusive",
                trigger="Dispatch" if rule.kind == "trigger" else "",
            )
        if models != self.models.identity():
            raise Changed("Model digest changed during import")
        return self.archive.publish(
            dict(**metadata, revision=revision, clauses=clauses, files=files), not parent
        )
