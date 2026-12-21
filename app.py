"""Streamlit entry point. Run with streamlit run app.py."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event

import streamlit as st
from neo4j.exceptions import DriverError, Neo4jError

from detective.public import LABELS, ROOT, Cancelled, compare, services

st.set_page_config(page_title="Requirements Detective", page_icon="🔎", layout="wide")
st.markdown(
    """<style>
.block-container{max-width:1220px;padding-top:3.1rem} h1,h2,h3{letter-spacing:-.035em}
[data-testid="stSidebar"]{border-right:1px solid #dbe6e4}
[data-testid="stSidebar"] .block-container{padding-top:2rem}
[data-testid="stMetricValue"]{font-size:1.65rem;font-weight:650}
[data-testid="stExpander"]{background:white}
.eyebrow{color:#096b60;font:700 11px ui-monospace,monospace;letter-spacing:.16em;margin:10px 0 6px}
.ribbon{display:flex;gap:2px;margin:12px 0 5px}
.ribbon i{flex:1;height:23px;border-radius:3px}
.legend{display:flex;justify-content:space-between;color:#51636b;font:12px ui-monospace,monospace}
</style>""",
    unsafe_allow_html=True,
)
state = st.session_state


@st.cache_resource
def connect():
    return services()


def eyebrow(text):
    st.markdown(f'<div class="eyebrow">{text}</div>', unsafe_allow_html=True)


def source(c, snap):
    st.caption(f"{c['file']} · lines {c['start']}–{c['end']} · revision {snap['revision'][:10]}")
    st.text(c["text"])
    with st.expander("Open saved passage"):
        lines = snap["files"][c["file"]].splitlines()
        st.code(
            "\n".join(
                f"{n + 1:>3}  {line}"
                for n, line in enumerate(lines)
                if c["start"] - 3 <= n < c["end"] + 2
            ),
            language=None,
        )


def import_pack(app, path):
    with st.spinner("Validating clauses, local interpretations and search indexes…"):
        rev = app.imports.load(str(Path(path).expanduser().resolve()))
    state.next_rev = rev
    state.pop("current", None)
    st.rerun()


def inputs(app):
    with st.sidebar:
        eyebrow("REQUIREMENTS")
        st.title("Detective")
        st.caption("Order policy review")
        st.divider()
        rows = app.archive.revisions()
        if rows:
            active = next((r["revision"] for r in rows if r["active"]), None)
            revisions = [r["revision"] for r in rows]
            if "next_rev" in state:
                state.revision = state.pop("next_rev")
            if state.get("revision") not in revisions:
                state.revision = active or revisions[0]
            st.selectbox(
                "Saved revision",
                revisions,
                key="revision",
                format_func=lambda r: r[:10] + (" · Active" if r == active else " · Saved"),
            )
            st.caption("Active revision  " + (active or "none")[:10])
            page = st.radio(
                "Workspace",
                ["Investigate", "Source coverage", "Compare revisions", "Review history"],
            )
        with st.expander("Import Markdown", expanded=not rows):
            path = st.text_input("Local folder", str(ROOT / "sample"))
            if st.button("Import folder", type="primary", width="stretch"):
                import_pack(app, path)
            if st.button("Load sample pack", width="stretch"):
                import_pack(app, ROOT / "sample")
        st.caption("Local only · Neo4j  /  Ollama  /  Z3")
    if not rows:
        st.title("Find conflicting order promises")
        st.write("Load the 30-clause sample or select a local Markdown folder to begin.")
        st.stop()
    snap = app.archive.snapshot(state.revision)
    with st.sidebar:
        st.divider()
        counts = [c for c in snap["clauses"].values() if c["status"] == "verified"]
        st.write(
            f"**{len(counts)}** verified · **{len(snap['clauses']) - len(counts)}** excluded or unresolved"
        )
        with st.expander("Excluded clauses"):
            for i, c in snap["clauses"].items():
                if c["status"] != "verified":
                    st.caption(f"{i} · {c['status']}")
    historical = state.revision != active
    if app.imports.changed(snap):
        st.warning("Local source files have changed. The saved evidence is still available.")
        if st.button("Reimport changed folder"):
            import_pack(app, snap["folder"])
        historical = st.checkbox(
            "Review the historical snapshot", key="historical" + state.revision
        )
    elif historical:
        st.info("Viewing a saved revision. The active pack is unchanged.")
    return snap, page, historical


def coverage(app, snap):
    st.title("Source coverage")
    clauses = snap["clauses"]
    search = st.text_input("Filter clauses", placeholder="ID, text or status")
    subset = [
        c
        for c in clauses.values()
        if search.lower() in (c["id"] + " " + c["text"] + " " + c["status"]).lower()
    ]
    st.dataframe(
        [
            {
                k: c[k]
                for k in (
                    "id",
                    "file",
                    "start",
                    "end",
                    "order",
                    "kind",
                    "lo",
                    "hi",
                    "status",
                    "excluded",
                )
            }
            for c in subset
        ],
        hide_index=True,
        width="stretch",
        height=285,
    )
    if not subset:
        return
    cid = st.selectbox("Inspect interpretation", [c["id"] for c in subset])
    c = clauses[cid]
    with st.container(border=True):
        source(c, snap)
        st.write(
            "**Parser**",
            {
                k: c[k]
                for k in (
                    "kind",
                    "order",
                    "operator",
                    "trigger",
                    "lo",
                    "hi",
                    "excluded",
                    "origin",
                    "unit",
                )
            },
        )
        st.write("**Local proposal**", json.loads(c["proposal"]))
        flagged = c.get("flagged", False)
        if st.button("Clear flag" if flagged else "Flag incorrect interpretation"):
            app.archive.flag(snap["revision"], cid, not flagged)
            st.rerun()
    st.caption(
        "Flagging requires clarification on subsequent reviews. Historical results retain their original evidence."
    )


def summary(app, run):
    snap = app.archive.snapshot(run["revision"])
    st.caption(
        f"Saved {run['id'][:8]}  /  revision {run['revision'][:10]}  /  {run['seconds']:.2f} s"
        + ("  /  historical" if run["historical"] else "")
    )
    if run["scan"]:
        st.subheader("Scan results")
        st.dataframe(
            [
                dict(
                    Order=f["order"],
                    Minutes=f"{f['start']}–{f['end']}",
                    Outcome=LABELS[f["verdict"]],
                    Sources=", ".join(f["sources"]),
                )
                for f in run["findings"]
            ],
            hide_index=True,
            width="stretch",
        )
        st.caption("Skipped or unresolved — " + ", ".join(run["excluded"]))
    idx = (
        st.selectbox(
            "Starting rule",
            range(len(run["results"])),
            format_func=lambda n: run["results"][n]["question"],
            key="start" + run["id"],
        )
        if run["scan"]
        else 0
    )
    result = run["results"][idx]
    verdict = result["verdict"]
    with st.container(border=True):
        eyebrow(
            (result.get("order") or "ORDER").upper()
            + "  /  "
            + result.get("decision", "cancellation").upper()
        )
        st.subheader(LABELS[verdict])
        if result.get("reason"):
            st.write(result["reason"])
        for f in result["findings"]:
            if not result.get("reason"):
                st.write(f["summary"])
        if result.get("checks"):
            if len(result["checks"]) > 1:
                st.caption(
                    "All request minutes checked. Metrics show a representative minute with the most failing schedules."
                )
            c1, c2, c3 = st.columns(3)
            c1.metric("Request minute", result["minute"])
            c2.metric("Dispatch window", "–".join(map(str, result["window"])))
            c3.metric("Schedules in conflict", f"{result['failed']} / {result['total']}")
        st.caption(
            run["assumptions"] + " · " + result["findings"][0].get("explanation", "Saved evidence")
        )
    ids = result.get("checked", [])
    if any(snap["clauses"][i].get("flagged") for i in ids):
        st.warning(
            "A cited interpretation is flagged. This is a saved result. A fresh review requires clarification."
        )
    evidence, replay, record = st.tabs(["Evidence & paths", "Replay scenario", "Decision & export"])
    with evidence:
        if result.get("evidence"):
            if verdict == "clarify":
                for i, reading in result.get("interpretations", {}).items():
                    if reading["status"] != "verified":
                        st.text(i + " · " + snap["clauses"][i]["text"])
            checked = set(ids)
            for d in sorted(result["evidence"], key=lambda x: x["id"] not in checked):
                with st.container(border=True):
                    st.markdown(
                        f"**{d['id']}**  ·  {d['method']}  ·  "
                        + ("checked" if d["id"] in checked else "candidate")
                    )
                    source(d, snap)
                    if len(d["path"]) > 1:
                        st.code(" → ".join(d["path"]), language=None)
            if ids:
                seed = st.selectbox(
                    "Trace relationships from", ids, key="trace" + run["id"] + str(idx)
                )
                for path in app.path(run["revision"], result["order"], seed).values():
                    if len(path) > 1:
                        st.code(" → ".join(path), language=None)
        st.caption(f"Dependency retries {result['retries']} · checked " + ", ".join(ids))
    with replay:
        if result.get("checks"):
            t = st.slider(
                "Request minute from placement",
                0,
                60,
                result["minute"],
                key="time" + run["id"] + str(idx),
            )
            r = app.replay(run, idx, t)
            st.write("**" + LABELS[r["verdict"]] + "**")
            st.caption(
                "Dispatch minutes · red conflicts, teal permits a decision, gray outside the window"
            )
            lo, hi = r["window"]
            failed = r["failed"]
            marks = "".join(
                f'<i title="Minute {d}" style="background:{color}"></i>'
                for d in range(61)
                for color in [
                    "#dce4e6" if not lo <= d <= hi else "#c14c3d" if d < lo + failed else "#148578"
                ]
            )
            st.markdown(
                '<div class="ribbon">'
                + marks
                + '</div><div class="legend"><span>0</span><span>15</span><span>30</span><span>45</span><span>60</span></div>',
                unsafe_allow_html=True,
            )
            st.write(
                f"Failing dispatch **{r['failing'] if failed else 'none'}**  ·  Passing dispatch **{r['passing'] if r['passing'] is not None else 'none'}**  ·  Action **{r['action']}**"
            )
            st.caption("Rule checks at the failing example, or the passing example if none fail")
            for i, value in r["obligations"].items():
                st.write(f"**{i}**  ·  {value or 'does not apply'}")
            st.caption("Irreducible conflict set · " + (", ".join(r["core"]) or "none"))
            if r["verdict"] == "conditional":
                st.caption(
                    f"The conflict set assumes dispatch at {r['failing']}. Schedule bounds come from "
                    + ", ".join(r["bounds"])
                    + "."
                )
        else:
            st.info("Resolve the evidence or scope before replaying a cancellation.")
    with record:
        position = st.selectbox(
            "Finding",
            range(len(run["findings"])),
            format_func=lambda n: f"{n + 1} · {run['findings'][n]['summary']}",
            key="f" + run["id"],
        )
        for d in run.get("decisions", []):
            if d["position"] == position:
                st.text(f"{d['created'][:19]} · {d['status']} · {d['rationale']}")
        status = st.radio("Reviewer disposition", ["open", "accepted", "disputed"], horizontal=True)
        reason = st.text_area(
            "Rationale", placeholder="Accepting a conflict does not select a remedy."
        )
        if st.button("Save decision", type="primary", disabled=not reason.strip()):
            app.archive.decide(run["id"], position, status, reason)
            st.rerun()
        md, raw = app.export(run)
        a, b = st.columns(2)
        a.download_button(
            "Download Markdown", md, run["id"] + ".md", "text/markdown", width="stretch"
        )
        b.download_button(
            "Download JSON", raw, run["id"] + ".json", "application/json", width="stretch"
        )


def begin_scan(app, rev, historical):
    signal = Event()
    job = {"cancel": signal, "done": 0, "total": 1}

    def progress(n, total):
        job.update(done=n, total=total)

    job["future"] = ThreadPoolExecutor(max_workers=1).submit(
        app.run, rev, scan=True, historical=historical, progress=progress, cancelled=signal.is_set
    )
    state.job = job
    st.rerun()


@st.fragment(run_every=1.0)
def monitor():
    job = state.job
    st.progress(
        job["done"] / job["total"], text=f"Checking decisions · {job['done']} / {job['total']}"
    )
    if st.button("Cancel scan"):
        job["cancel"].set()
    if job["future"].done():
        del state.job
        try:
            state.current = job["future"].result()["id"]
        except Cancelled:
            state.notice = "Scan cancelled. Last complete result preserved."
        except Exception:
            state.notice = "Scan could not finish. Check local services and retry."
        st.rerun()


def investigate(app, snap, historical):
    st.title("Investigate a promise")
    with st.form("ask"):
        q = st.text_input("Question or clause ID", "Can a standard customer cancel at minute ten?")
        a, b, c = st.columns([2, 2, 1.5], vertical_alignment="bottom")
        order = a.selectbox(
            "Order type",
            ["", "standard", "express"],
            format_func=lambda o: o.capitalize() if o else "From question",
        )
        minute = b.number_input(
            "Request minute", 0, 60, value=None, placeholder="From question or 0–60"
        )
        ask = c.form_submit_button("Check rules", type="primary", width="stretch")
    if "notice" in state:
        st.info(state.pop("notice"))
    if "job" in state:
        monitor()
    elif st.button("Scan all decisions", icon=":material/radar:"):
        begin_scan(app, snap["revision"], historical)
    if ask:
        with st.spinner("Following dependencies and testing schedules…"):
            state.current = app.run(snap["revision"], q, order, minute, historical=historical)["id"]
    history = [h for h in app.archive.history() if h["revision"] == snap["revision"]]
    if history:
        run_id = state.get("current")
        if run_id not in [h["id"] for h in history]:
            run_id = history[0]["id"]
        run = app.saved(run_id)
        if not run["scan"]:
            st.text("Saved question · " + run["results"][0]["question"])
        summary(app, run)
    else:
        st.info(
            "Check a question or scan the pack to see evidence, replay minutes and record a decision."
        )


def versions(app, snap, historical):
    st.title("Compare revisions")
    st.write(
        "Change a single clause in a private copy. Both versions are checked across minutes 0–60."
    )
    ids = list(snap["clauses"])
    cid = st.selectbox(
        "Clause",
        ids,
        index=next((n for n, i in enumerate(ids) if snap["clauses"][i]["kind"] == "schedule"), 0),
    )
    c = snap["clauses"][cid]
    source(c, snap)
    body = st.text_area("Proposed wording", c["text"], key=cid + snap["revision"])
    if st.button("Create copy and compare", type="primary", disabled=body.strip() == c["text"]):
        with st.status("Reviewing both versions…") as status:
            st.write("Scanning the saved revision")
            a = app.run(snap["revision"], scan=True, historical=historical)
            st.write("Verifying the edited source and scanning the copy")
            rev = app.imports.fork(snap["revision"], cid, body, a["id"])
            b = app.run(rev, scan=True, historical=True)
            state.pair = (a["id"], b["id"])
            status.update(label="Comparison saved", state="complete")
    if "pair" in state:
        a, b = map(app.saved, state.pair)
        if a["revision"] != snap["revision"]:
            return
        st.subheader(f"{a['revision'][:10]} → {b['revision'][:10]}")
        st.caption(
            "A missing finding alone does not establish a fix. Later dispatch can cost fast fulfillment."
        )
        for row in compare(a, b):
            with st.container(border=True):
                st.write(
                    f"**{row['status'].upper()}** · {row['order']} · {row['decision']} · "
                    + ", ".join(row["sources"])
                )
                for label, key in [("Before", "before"), ("After", "after")]:
                    st.write(
                        label
                        + " · "
                        + (
                            "  /  ".join(f"{lo}–{hi} {LABELS[v]}" for lo, hi, v in row[key])
                            or "absent"
                        )
                    )
        if st.button("Select private copy"):
            state.next_rev = b["revision"]
            del state.pair
            st.rerun()


def main():
    app = connect()
    snap, page, historical = inputs(app)
    eyebrow("ORDER POLICIES   /   " + snap["revision"][:10].upper())
    if page == "Investigate":
        investigate(app, snap, historical)
    elif page == "Source coverage":
        coverage(app, snap)
    elif page == "Compare revisions":
        versions(app, snap, historical)
    else:
        st.title("Review history")
        runs = app.archive.history()
        if not runs:
            st.info("No saved runs yet.")
            return
        row = st.selectbox(
            "Saved run",
            runs,
            format_func=lambda r: (
                r["created"][:19] + " · " + r["revision"][:10] + " · " + r["id"][:8]
            ),
        )
        summary(app, app.saved(row["id"]))


try:
    main()
except (Neo4jError, DriverError):
    st.error(
        "Neo4j is unavailable. Check Bolt on 127.0.0.1:7687 and run preflight. Existing file exports remain readable."
    )
except (ValueError, RuntimeError, OSError) as error:
    st.error(str(error))
