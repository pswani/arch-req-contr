import ast
import sys
from pathlib import Path


def test_dependency_direction():
    for folder in ("domain", "application"):
        for path in Path("detective", folder).glob("*.py"):
            tree = ast.parse(path.read_text())
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    if node.level:
                        assert node.level == 1, path
                        continue
                    names = [node.module]
                else:
                    continue
                for name in names:
                    if name.startswith("detective.domain."):
                        continue
                    assert name.split(".")[0] in sys.stdlib_module_names, path
                    assert name not in ("socket", "http", "subprocess", "sqlite3", "urllib"), path
                    if folder == "domain":
                        assert name not in (
                            "os",
                            "time",
                            "pathlib",
                            "random",
                            "uuid",
                            "datetime",
                        ), path
    for path in [Path("app.py"), *Path("evaluation").glob("*.py")]:
        for line in path.read_text().splitlines():
            if "from detective" in line:
                assert "from detective.public import" in line, path


def test_frozen_evaluation_split():
    from collections import Counter

    from detective.domain.corpus import parse
    from evaluation.run import cases

    development, held = list(cases("dev")), list(cases("test"))
    assert (len(development), len(held)) == (12, 24)
    assert set(Counter(c["category"] for c in held).values()) == {4}
    assert len({c["sha256"] for c in development + held}) == 36
    for case in development + held:
        pack = Path("evaluation/packs", case["name"], "orders.md").read_text()
        clauses = parse({"orders.md": pack})
        assert 8 <= len(clauses) <= 12 and set(case["relevant"]) <= set(clauses)
        assert not set(clauses) & {"R101", "R205", "R319"}
