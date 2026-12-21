import os
from pathlib import Path

from dotenv import load_dotenv

from .adapters.graph import Graph
from .adapters.local import MarkdownFolder
from .adapters.models import EXTRACT, LocalModels
from .application.imports import Importer
from .domain.corpus import digest

ROOT = Path(__file__).resolve().parent.parent


def connect(project=None):
    load_dotenv(ROOT / ".env", interpolate=False)
    graph = Graph(
        project or os.getenv("DETECTIVE_PROJECT", "orders"), os.environ.get("NEO4J_PASSWORD", "")
    )
    models = LocalModels(os.getenv("OLLAMA_PORT", "11435"))
    importer = Importer(graph, models, MarkdownFolder(), digest("grammar-v1" + EXTRACT))
    return graph, models, importer


def services(project=None):
    import importlib.metadata
    import platform

    from .adapters.models import EXPLAIN, JUDGE, SETTINGS
    from .adapters.proof import prove
    from .adapters.search import EvidenceSearch
    from .adapters.workflow import workflow
    from .application.review import Review

    g, m, loader = connect(project)
    env = dict(
        **SETTINGS,
        python=platform.python_version(),
        prompts=digest(EXTRACT + JUDGE + EXPLAIN),
        packages={
            k: importlib.metadata.version(k)
            for k in [
                "langgraph",
                "langchain-core",
                "langchain-ollama",
                "neo4j",
                "z3-solver",
                "streamlit",
                "pydantic",
            ]
        },
        database=g.query("CALL dbms.components() YIELD versions,edition RETURN versions,edition")[
            0
        ],
    )
    return Review(g, EvidenceSearch(g, m), m, prove, loader, workflow, env)
