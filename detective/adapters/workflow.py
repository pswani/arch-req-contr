from concurrent.futures import ThreadPoolExecutor
from time import monotonic
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


def workflow(steps, initial, deadline, replay):
    graph = StateGraph(dict)

    def bind(step):
        def node(state):
            if monotonic() >= deadline:
                raise TimeoutError("45-second review limit. Retry.")
            changes = step(state)
            if monotonic() >= deadline:
                raise TimeoutError("45-second review limit. Retry.")
            return {**state, **changes}

        return node

    for name, step in steps.items():
        graph.add_node(name, bind(step))
    graph.add_edge(START, "scope")
    graph.add_conditional_edges("scope", lambda s: "verify" if s.get("verdict") else "retrieve")
    graph.add_conditional_edges(
        "retrieve", lambda s: "judge" if s["mode"] in ("A", "B") else "coverage"
    )
    graph.add_conditional_edges(
        "coverage",
        lambda s: "retry" if s["missing"] and not s["retries"] and not replay else "validate",
    )
    graph.add_edge("retry", "coverage")
    graph.add_conditional_edges(
        "validate",
        lambda s: "verify" if s["verdict"] else ("judge" if s["mode"] == "C" else "solve"),
    )
    graph.add_edge("solve", "explain")
    graph.add_edge("explain", "verify")
    graph.add_edge("judge", "verify")
    graph.add_edge("verify", END)
    # A slow third-party call cannot extend the caller's deadline. The worker
    # never writes a run, and the node guard prevents further work on return.
    runner = graph.compile(checkpointer=InMemorySaver())
    pool = ThreadPoolExecutor(max_workers=1)
    future = pool.submit(runner.invoke, initial, {"configurable": {"thread_id": uuid4().hex}})
    try:
        return future.result(timeout=max(0, deadline - monotonic()))
    except TimeoutError as exc:
        raise TimeoutError(str(exc) or "45-second review limit. Retry.") from None
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
