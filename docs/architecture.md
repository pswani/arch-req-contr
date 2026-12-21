# Requirements Detective architecture

Owner and operator — local reviewer. Design date 16 December 2026.

## Purpose and scenarios

Let a product owner challenge a cancellation promise against every legal dispatch schedule. Engineers need replayable evidence before rewriting a promise. The folder had no existing application or migrations.

| Actor and trigger | Command and outcome | Failure |
|---|---|---|
| Analyst selects Markdown | Stage clauses, verify spans and vectors, activate revision | Duplicate or truncated input leaves the pointer unchanged |
| Owner asks about minute ten | Resolve order, retrieve, verify, save cited finding | Missing dependency after one retry stops proof |
| Owner challenges a reading | Flag interpretation, repeat review | Affected evidence requires clarification |
| Engineer changes a deadline | Fork saved source and scan both copies | A gap means unassessed |
| Evaluator tests detection | Freeze cases, replay ordered evidence and score | Missing runs count as misses |

A revision is a complete immutable source snapshot. A clause is one identified paragraph. A rule is a validated obligation. A finding covers one decision, scope and request interval. A disposition records a human judgement about that finding. It never edits a rule. A case is an external test fixture, never evidence.

## Context map and decisions

**ADR 1 — Local modular monolith (DH-P1, DH-P2, DH-S1–3).** One operator, at most 100 clauses. Review owns interpretation, proof and history. The L2 core uses immutable rules, scope and proof policies. Import, search, dispositions and exports are L1 supporting workflows. Generic storage and inference use local packages and services. Review (upstream, reviewer) → Evaluation (downstream, evaluator) via synchronous Published Language v1, primitive run records with revision, evidence, checks and verdict. Evaluation owns labels and score records, calls only the public review surface and never supplies labels to retrieval. No distributed events, separate read store or service split since no other consumer requires asynchronous updates. A change to the run format requires updating the contract test.

**ADR 2 — Revision publication (DH-T4, DH-D3).** Content, source identity, lineage, interpretation version and model digests determine identity. Revision owns the unique clause set, links and spans. It becomes readable only as a whole. A single Neo4j transaction stages and checks the set and publishes the project pointer. An incomplete import rolls back. Private forks leave the pointer alone. This costs a larger transaction than incremental publication and fits the single-writer bound. Runs and decisions append by identity separately. Cancelled scans publish nothing. No event bus or outbox because there is no external subscriber.

**ADR 3 — Proof and explanation (DH-D1–3, DH-A1–2).** Application ports isolate folder reads, graph search, model proposals, history and verification. LangGraph drives plain application steps. The solver adapter compiles fixed predicates. Domain policy classifies witnesses and decides coverage. Free text cannot become executable constraints. A model selects structured cited statements from checked facts. This limits phrasing but makes unsupported claims rejectable. A review returns a read projection alongside its run id for immediate display (DH-A2 deviation to avoid a second read of a transient or failed run, revisit if multiple writers). Unit tests, adapter tests and a CI import check guard these boundaries.

## Operating assumptions

A clause begins with an uppercase R and digits. Timing is measured from placement, inclusive integer minutes 0–60. The grammar is deliberately closed. A soft promise, unknown trigger or exceptional cancellation stays unresolved. Other topics appear as exclusions. No assumption about which remedy the owner prefers. A schedule-dependent rejection requires a sourced schedule bound for a complete review. An independent solver experiment can explicitly relax that requirement to test necessity.

## Implementation review log

| Pass | Analysis | Write | Review and disposition |
|---|---|---|---|
| 1 · Corpus | A failed stage must preserve the prior revision. | Added source and span checks, private project keys and index preflight. | Found a storage key leaking through the read projection in graph.py. Removed it and retested rollback, uniqueness and historical reads. |
| 2 · Proof | Trigger wording can collapse into an unconditional rejection. | Added an explicit extraction label, a closed grammar and independent pair counts. | Sample proposals agree. Core reduction frees the schedule on deletion. Test-set disagreements stay unresolved. |
| 3 · Review | One missing dependency or incorrect citation invalidates a proof. | Added one bounded retry, verified source projections and a deadline around the graph. | Fake-port tests cover outage, corruption and cancellation. Live tests cover graph cycles, scope and private edits. |
| 4 · Evaluation | A comparison needs the same evidence in C and D. | Added ordered replay checks, hash guards, context control and separate diagnostics. | All 72 pairs preserved evidence. Error counts and deferred human scoring are in the report. |
| 5 · Final | Repeated scan seeds could duplicate explanations. | Reuse only verified selections for matching findings in the same run. | Scan tests, real-service smoke, browser checks and dependency checks passed. No outstanding architecture blocker or major finding. |

The architecture review covers the L2 review core and L1 supporting services. CI checks imports through tests/test_architecture.py. The plugin boundary scan also reported zero suspected violations. The consistency boundary is one staged revision or one completed review. Read projections stay in the application and command-line layers. ADR 3 describes returning the projection with the run. The outstanding release limits are empirical and are recorded in the [report](report.md).
