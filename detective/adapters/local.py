from pathlib import Path

from detective.domain.corpus import InvalidSource


class MarkdownFolder:
    def read(self, path):
        folder = Path(path).expanduser()
        if not folder.is_dir():
            raise InvalidSource(f"{folder}:1 — folder unavailable")
        files = {}
        for file in sorted(folder.glob("*.md")):
            try:
                if file.is_symlink() or not file.is_file():
                    raise OSError
                files[file.name] = file.read_bytes().decode("utf-8")
            except UnicodeDecodeError as e:
                line = e.object[: e.start].count(b"\n") + 1
                raise InvalidSource(f"{file}:{line} — expected UTF-8") from None
            except OSError:
                raise InvalidSource(f"{file}:1 — unreadable source") from None
        return files
