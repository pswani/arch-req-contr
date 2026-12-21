# Codex handoff for AI Requirements Contradiction Detective

Target repository is `/Users/prashantwani/wrk/arch-req-contr`. The product and technical specification below is version 1.1, December 16, 2026. It supersedes the earlier SQLite design. This is an academic LangChain and LangGraph project with an original use case. The design and reference arithmetic are complete. No application implementation or measured benchmark results are included.

## Instructions for the next build request

When the owner asks for implementation, build the working application in the target folder. Respect existing files and local AGENTS.md instructions. Inspect the folder first. Use the supplied specification below for product behavior and acceptance. Keep GitHub publication, account changes and academic submission separate from local implementation.

1. Check Python 3.12, Neo4j Community Edition, its runtime and Ollama on the target Mac. Document exact tested versions, setup, an example environment without secrets, a lock file, schema initialization and a preflight command. Use a dedicated local project database or isolated project namespace. Never reset existing user data.
2. Start with a passing vertical slice for R101, R319 and R205. Write deterministic tests first, then implement the importer, model-assisted typed extraction, Neo4j retrieval, LangGraph workflow, Z3 check and cited UI. Preserve the difference between an earlier schedule that is possible and one forced by a rule. Test each removed clause by relaxing its constraint, without silently inheriting the deleted range.
3. Implement version comparison, full scan and export. Use one set of application services across UI and CLI. Add graph integration tests with revision, scope, exception, cycle and partial-import controls. Check that LangGraph retries at most once and that a model outage never produces a fabricated verdict.
4. Complete the four-mode benchmark with a frozen answer key kept outside the retrieval corpus. Report genuine measurements, missed goals and test limitations. Provide a concise README, documented commands for running and testing, a five-minute demo script and an academic report draft covering prompts, iterations, coding assistance and failure analysis.

## Critical implementation contracts

- Neo4j alone persists application data. Use its vector and full-text indexes with rank fusion. No secondary database, standalone search service or hosted inference. LangGraph orchestration and domain graph traversal are separate responsibilities.
- Keep graph imports idempotent. Stage a snapshot and validate counts, source spans, index status and dimensions before atomically changing the active pointer. Preserve previous versions even on failure. Scope all joins and traversals by project and snapshot. Exclude evaluation labels, history and findings from evidence.
- The key path is `(R101)-[:PERMITS]->(Cancellation)<-[:PROHIBITS]-(R319)-[:TRIGGERED_BY]->(Dispatch)<-[:BOUNDS]-(R205)`. These are logical names. Derive the edges from the text. Never hard-code IDs in the algorithm. One expansion step through a shared event takes two physical relationships. Two such steps require four relationships.
- For standard orders let t be request time, d the schedule, A acceptance. R101 means t ≤ 30 implies A, R205 means 0 ≤ d ≤ 5, R319 means t ≥ d implies rejection. Use integer minutes 0–60 inclusive. At t = 10, removing any single rule makes the rest satisfiable. For d in 30–60 at t = 30 only d = 30 fails. For d in 31–60 no input forces both actions.
- Include command-line unit tests runnable without model or database services as well as separately identified integration tests using real services. Never describe a mock run as a live result. Provide exact reproduction commands and disclose anything blocked.

## Complete specification in text form

The Word document contains the same product requirements and three diagrams. The text below includes the figure descriptions and equivalent workflow details.


## AI Requirements Contradiction Detective

PRODUCT VISION AND DESIGN     /     16 December 2026     /     GraphRAG academic release

A customer tries to cancel an order ten minutes after placing it. The store promises thirty minutes to cancel, schedules dispatch within five minutes and bars cancellation starting at the scheduled minute. What should the system do?

Each pair of rules can work together. All three leave the engineer with two incompatible instructions. A reviewer needs to see precisely which promises collide, under what conditions, and what a proposed change would cost.

## 1   Product vision

The local web app helps product owners and engineers find conflicting promises across 30 order requirements in three Markdown files, with a target of 95% of factual claims supported by cited text. Each finding shows the clauses involved and a scenario the reviewer can replay.

### The decision this product supports

Should the team revise the cancellation promise, delay dispatch or clarify which orders qualify? The detective explains the consequences of each proposed edit. The product owner decides which promise to change.

### First release

A single reviewer uses a local web app to investigate English order requirements, compare revisions and export a cited finding. The first release covers short, identified clauses in Markdown and a small set of decision and timing rules.

Research question. Does following relationships in Neo4j recover clauses that keyword and vector search miss? Once the evidence is fixed, does Z3 reduce false alarms? Four controlled runs separate these effects.

### How to use this specification

| Reader | Decision | Sections |
| --- | --- | --- |
| Product owner | Agree on scope, decisions and acceptance criteria. | 2–5 |
| Engineer | Implement retrieval, verification and local execution. | 6–10 |
| Evaluator | Reproduce the comparison and inspect failure cases. | 11–12 |

The project follows The Gen Academy, Week 2 Project Handout, December 2026, pp. 1–4 and 8. Performance and accuracy figures are proposed targets unless explicitly identified as worked checks.

## 2   High-level requirements

The unit of review is one decision about one order in one revision. A reviewer can start with a question, select a requirement or scan all supported decisions in the active snapshot.

| ID | User need | Observable result |
| --- | --- | --- |
| H1 | Trust the input | Before a run, detect changed source hashes. Offer reimport or a labeled historical review. Show the active revision and all excluded clauses. |
| H2 | Find connected rules | A reviewer can follow the path from a cancellation right through a restriction to a dispatch deadline in another file. |
| H3 | Distinguish a conflict from uncertainty | The result separates a rule conflict from unclear wording, incomplete coverage and rules about different orders. |
| H4 | Reproduce the finding | A reviewer can open the relevant passages, inspect assumptions and replay the triggering scenario without trusting the generated prose. |
| H5 | Test a resolution | The reviewer can change a clause in a private copy, compare both outcomes and record the decision without changing the original. |
| H6 | Review locally | The complete review, from import through export, works offline on one personal computer after setup. |
| H7 | Measure reliability | An evaluator can run the same cases through each design and attribute failures to retrieval, interpretation or verification. |

### People and responsibilities

Product owner. Owns the requirements, confirms intended meaning and chooses the trade-off. A recorded decision belongs to the reviewed revision.

Business analyst or engineer. Prepares the source pack, checks the extracted conditions and turns accepted findings into tests. The same person may perform both roles locally.

### Scope boundary

The release excludes scanned files, general legal interpretation, code analysis, automatic source edits, collaboration services and live backlog integrations. It makes no claim about consistency outside the rules and scenarios it actually checked.

### Supported rule language

The first pack covers standard and express orders, a scheduled dispatch time and a yes-or-no cancellation decision. A rule can require acceptance, require rejection or bound the schedule. Only explicit order-type exclusions override scope. Send soft goals, undefined events and free-form exceptions to the reviewer.

## 3   Product requirements document (PRD)

The academic release covers seven actions, from loading a sample or local Markdown folder to saving a decision record.

| ID | Capability | Acceptance criteria |
| --- | --- | --- |
| F1 | Import a revision | Load 1–100 uniquely identified English clauses. Reject duplicate IDs or unreadable files before activation. Keep the prior revision intact and identify the file and line to fix. |
| F2 | Inspect coverage | Show original text, source lines, interpreted conditions and exclusions. A reviewer can flag an incorrect interpretation. The affected result then requires clarification. |
| F3 | Ask or scan | Accept a question or a clause ID. A scan uses each supported decision rule as a starting point, merges repeated findings and reports progress and skipped clauses. |
| F4 | Explain the result | Show scope, verdict, quotes and explanation. Distinguish direct hits from graph matches. Show the path for each graph match. Open each quote in its saved revision. |
| F5 | Challenge a finding | Show the triggering input and the opposing decisions. Let the reviewer change the request minute, inspect the rule checks and see why the outcome changed. |
| F6 | Compare a revision | Edit one clause in a copy. Recheck the full pack and mark findings as new, changed, unchanged, absent or unassessed. Keep both versions accessible. |
| F7 | Record and export | Mark a finding open, accepted or disputed and save the rationale. Export Markdown with evidence and a JSON record with input hashes, settings, timings and checks. Reopening restores the review. |

### The reviewer’s first question

“Can a standard customer cancel at minute ten?” The reviewer follows the path to the shipping clause, edits the dispatch window and retests. Accepting a finding confirms the conflict. The remedy needs a separate decision.

### When a question is incomplete

If standard and express orders follow different rules and the question omits the order type, ask the reviewer to choose one. Never combine conditions from different order types to manufacture a conflict.

Comparison rule. Match findings by decision, order type and source IDs. Flag a changed outcome or minute range in the comparison. If evidence is missing after an edit, mark the result unassessed. A disappearing finding alone does not establish a successful fix.

## 4   Worked finding and boundary tests

Question. For a standard order placed at minute zero, must the store accept a cancellation request at minute ten? These are illustrative source records for the sample pack.

| Clause and location | Text in revision A |
| --- | --- |
| R101   sales.md, line 3 | For standard orders, accept cancellation requests from minute 0 through minute 30 inclusive. |
| R205   shipping.md, line 8 | Schedule every standard order for dispatch between minutes 0 and 5 inclusive, measured from placement. |
| R319   returns.md, line 4 | Reject a cancellation requested at or after the scheduled dispatch minute for a standard order. |

### How to reproduce the conflict

Let t be the request minute, d the scheduled dispatch minute before any cancellation, and A the decision to accept. Both times are integers from 0 through 60. A request at d counts as too late under R319. This convention is explicit in the source.

At t = 10, R101 requires A. R205 puts d at 5 or earlier, so R319 requires rejection. No permitted schedule allows a single decision that satisfies all three rules.

| Remove one rule | A feasible choice at minute 10 | Why it works |
| --- | --- | --- |
| R101 | Schedule at 5 and reject. | No acceptance obligation remains. |
| R205 | Schedule at 11 and accept. | The request precedes dispatch. |
| R319 | Schedule at 5 and accept. | The schedule alone imposes no ban. |

### What a proposed edit changes

Keep R101 and R319. Change only the allowed schedule in R205. Test each legal pair of request and dispatch minutes and count pairs for which neither decision works.

| Dispatch window | Conflicting pairs | Interpretation |
| --- | --- | --- |
| 0–5 minutes | 171 of 366 | All schedules conflict at request minute 10. |
| 30–60 minutes | 1 of 1,891 | Only the tie at minute 30 still fails. |
| 31–60 minutes | 0 of 1,830 | The promise holds, but fast dispatch is lost. |

Design check only. For each permitted dispatch minute d, count requests from d through 30 inclusive. The first row adds 31 + 30 + 29 + 28 + 27 + 26. These are arithmetic checks of the example, independent of model performance.

Regression test. Given dispatch at 30, a request at minute 30 must expose the tie. With dispatch at 31, the same request must be accepted. A request at 31 must be rejected.

## 5   Decision rules and quality requirements

Every result carries a verdict and a separate coverage record. The record names the revision, rule IDs checked, excluded clauses, assumed facts and bounds. A reviewer can see whether a conclusion applies to one scenario or to the full tested range.

| Displayed outcome | When the application may show it |
| --- | --- |
| Conflict under stated rules | For the same order and request time, every permitted schedule fails, or the schedule rules themselves are incompatible. Identify the clauses and the input. |
| Conditional conflict | Some allowed schedules force incompatible decisions, while others work. Present one failing and one passing schedule and identify the deciding condition. |
| Needs clarification | A material term, exception, time origin or scope is unclear. Quote the phrase and ask one focused question. |
| No conflict found in checked cases | The relevant rules are accounted for and each checked input permits at least one decision. Display the bounds and a passing example. |
| Incomplete review | A relevant source is missing, a cap cut off retrieval, validation failed or a check timed out. Name the gap and offer a retry. |

### Rules for difficult cases

A missing exception can invalidate an apparent conflict. Unresolved evidence takes priority over a verdict for that decision. Other fully checked decisions remain visible. If two hard schedule bounds alone cannot overlap, report the schedule conflict separately.

An unsupported question such as “What does the law require?” gets a scope explanation. The application must never invent a governing rule, exception or precedence order.

### Quality requirements

| ID | Release check |
| --- | --- |
| Q1 | Every decisive quote resolves to the exact saved text. Block any unsupported claim and display the verified evidence instead. |
| Q2 | After setup, import, review and export with external networking disabled. No document text appears in default diagnostic logs. |
| Q3 | Target a warm single-question p95 of 15 seconds or less on the reference Mac. Report indexing and full-scan time separately. |
| Q4 | A cancelled run leaves the last complete result intact. Replaying saved rules and inputs gives the same deterministic verdict and supporting IDs. |

## 6   High-level solution and GraphRAG retrieval

Start with the reviewer’s question. Retrieve candidate clauses by meaning and exact words, then traverse the requirements graph to find dependencies. Pass the evidence to the checker and ask the model for a cited explanation.

### Build one searchable revision

Use 30 English clauses across sales, shipping and returns Markdown files. Each clause has a stable ID and its own paragraph of at most 120 words. Reject duplicate IDs, oversized clauses and truncated embeddings. Retain original source text, file names and line ranges.

Normalize line endings for parsing. Preserve negation, comparators and units. Store each clause as one chunk without overlap. Embed the heading and clause with MiniLM. Reuse embeddings only when input hash and model digest match.

Neo4j Community Edition is the sole database. Put a vector index over the clause embeddings and a full-text index over the headings and text. Save embeddings as lists of floats. Check dimensions and index readiness before activating a revision.

### From question to evidence

| Step | Required behavior |
| --- | --- |
| 1   Retrieve | Resolve explicit clause IDs directly. Collect up to eight in-scope hits each from cosine vector search and full-text search. Never pass a foreign revision to the model. |
| 2   Combine | For each ranked hit, add 1 / (60 + rank) with ranks starting at one. Keep five distinct seeds, reserving a place for a requested ID. Break ties by ID. |
| 3   Expand | Follow up to two links between requirements in Neo4j. Keep the source of every link and its path. Prioritize scope restrictions and exceptions. Limit the final evidence to 12 clauses. |
| 4   Verify | Check the applicable topic, scope and exception records. Fetch missing dependencies once. If any required evidence remains absent, mark the review incomplete. |
| 5   Explain | Provide the question, cited clauses and checked result to the model. Render quotes and numbers from stored records. Require a source ID for each factual claim. |

Revision isolation. Scope candidates before final ranking. If an index returns mixed revisions, widen the search and filter until sufficient eligible hits are available or the index is exhausted. At this scale, compare against a full snapshot scan during testing. Flag any shortfall.

The design follows the graph-enhanced vector search pattern. Section 11 measures whether graph traversal earns its added cost.

## 7   Application architecture

Run three local services. The Python application owns the review, Neo4j holds all durable data, and Ollama serves the models. Z3 runs inside Python. The checker can be tested without starting any service.

Figure 1. Calls stay on one machine. The command-line evaluator invokes the same application services as the interface. The checker receives typed values and has no model dependency. The local browser calls Streamlit. The Python service uses LangGraph, a LangChain retriever, the local Neo4j driver, Ollama and an in-process Z3 checker.

### Responsibilities and boundaries

Retrieval. Implement a custom LangChain retriever that returns documents with IDs, ranks, source offsets and revision keys. Use parameterized Cypher through the Neo4j driver. Return the retrieval method and supporting path with each clause.

Interpretation. A local structured response proposes a typed rule. Pydantic checks its shape. A restricted parser independently checks modality, event, quantity, units, negation and scope against the quoted text. A disagreement requires human clarification.

Decision logic. Compile only recognized fields into predefined Boolean and integer expressions. Never execute code from a document or model response. An unknown condition cannot silently become an unconditional rule.

Storage. Write completed runs, findings, citations, reviewer decisions and evaluation results to Neo4j. A source edit creates a child revision. Keep historical evidence and decisions intact.

Workflow state. Use LangGraph in-memory checkpoints for an active review. After a restart, reopen completed results from Neo4j and rerun interrupted work. Discard unfinished results without overwriting the last successful run.

## 8   Knowledge graph and evidence paths

Each clause connects to the actions and conditions it governs. The graph below shows why a question about cancellation can depend on a shipping requirement that never mentions cancellation.

Figure 2. Starting at R101, reach R319 through cancellation, then R205 through scheduled dispatch. Each step here uses two edges. All three clauses concern standard orders in the same revision.

### What the database stores

| Records | Links and invariants |
| --- | --- |
| Revision and source | A snapshot contains documents. Each document contains clause versions with exact text, hash, line range and embedding. Uniqueness applies to snapshot ID plus clause ID. |
| Scope and rule | Link each clause to its order type, actions and constraints. Keep trigger, operator, time origin, value, unit, exclusions and validation status. Record the source span for every inferred link. |
| Dependencies | Allow explicit REFERENCES and EXCEPTION_TO links as well as the action paths above. Traverse only approved patterns within a single snapshot and compatible scope. Deduplicate visited IDs. |
| Review history | A run references its snapshot. Findings cite clause versions. Reviewer decisions, evaluation scores and proposed revisions link to their originating run. Exclude these records from evidence search. |

### Prevent circular evidence

Never import expected verdicts or earlier findings as facts about a clause. A path explains why a rule was retrieved. The checker must independently establish the conflict. Test traversal by supplying only R101 as the seed and requiring both R319 and R205 in the result.

## 9   Stateful analysis and verification

Use the LangGraph Graph API to route each review according to evidence quality. Keep the active revision, question, scenario, candidate IDs, retry count, rule interpretations, solver result and citation checks in the run state.

Figure 3. The graph retries a missing dependency once. Invalid generated prose falls back to a deterministic explanation using the checked facts. A failed second coverage check stops the run. Resolve scope, retrieve and traverse, check coverage, validate typed rules, solve, explain, check references and save. Missing evidence triggers one retry. Unclear scope asks for clarification. A timeout returns an incomplete review.

### What the checker proves

First test that the input facts are consistent and that applicable schedules exist. Check the request against every legal schedule in the selected range. For each fixed input, Z3 tests whether any decision satisfies the rules. An impossible input cannot establish a conflict.

When all schedules fail, test the full rule set with the request fixed and the schedule free. Remove one clause at a time and recheck the remaining constraints. Keep a removal only if the contradiction survives. This yields an irreducible set, which may differ from the shortest possible explanation.

For conditional conflicts, keep the failing schedule as an explicit assumption. Show the schedule rule that allowed it separately from the conflicting decision rules. A timeout or unknown result never counts as proof.

### Evidence contract

The generated explanation must preserve the verdict, use the supplied IDs and distinguish a possible fix from a source obligation. Code checks references and fields. Human scoring checks whether each cited passage actually supports the claim.

Run limits. Stop a solver check after two seconds and a single-question run after 45 seconds. In a scan, check each request minute from 0 to 60, merge adjacent identical outcomes and generate one explanation per distinct finding. Allow cancellation between decisions.

## 10   Deployment on a personal computer

Reference machine. Apple M4 with 24 GB unified memory and macOS. Verify the installed models and database version on first use. Resource use and latency must be measured with all three services running.

| Layer | Proposed local stack | Deployment decision |
| --- | --- | --- |
| Application | Python 3.12, Streamlit | Use one isolated environment and a locked dependency file. Bind the UI to 127.0.0.1 on port 8501. |
| Orchestration | LangChain, LangGraph, langchain-ollama | Call the local Ollama API on port 11434. Process one model request at a time. Persist run summaries in Neo4j. |
| Models | Llama 3.2 3B and all-minilm 22M | Generate structured interpretations and cited answers with Llama. Embed short clauses with MiniLM. Record both digests. |
| Data and search | Neo4j Community Edition and Python driver | Use one local database over Bolt at 127.0.0.1 on port 7687. Keep credentials outside Git. Bind all listeners to loopback. |
| Verification | Pydantic, z3-solver, pytest | Run typed validation, constraint checks and repeatable tests in the application environment. |

### Setup and operating procedure

Prepare once. Pin a tested Neo4j release and its supported runtime. Install locked Python packages and fetch llama3.2:3b and all-minilm:22m if absent. Run idempotent schema setup. Check connectivity, model digests, a test embedding, both indexes and the solver. Save the environment with each run.

Run locally. Start Ollama in local-only mode with OLLAMA_NO_CLOUD=1. Disable remote tracing and set Streamlit usage collection to false. Launch Streamlit on loopback. Repeat the sample import, analysis and export with external networking off.

Recover. If Neo4j is offline, stop writes and identify the failed connection. Existing exports stay readable. If only a model or index fails, allow saved reviews to open. Rebuild indexes from stored text and vectors. Never switch to a hosted API.

### Resource and privacy limits

Use a 4,096-token generation context initially and check the prompt budget before sending it. If the evidence cannot fit, use a verified template with citations and label the fallback. Exclude project data, exports and logs from Git. Use synthetic records for the classroom demo. Measure peak memory during indexing and inference.

## 11   Academic evaluation plan

Run four configurations on identical questions, snapshots and model settings. A versus B tests keyword search. B versus C tests graph expansion. C versus D tests formal verification with exactly the same retrieved evidence.

### Build the answer key before tuning

Create 12 development cases and 24 held-out cases. Give each a question, expected verdict, relevant IDs, permitted inputs and a pack of 8–12 clauses with distractors. Keep related variants in one split. Exclude the worked demo from the test set.

Use four held-out cases each for direct, three-rule and conditional conflicts, compatible rules, ambiguous wording and missing evidence. Include negation, scope exceptions and time boundaries. Review labels independently if possible and disclose who labeled them.

| Run | Evidence path | Decision path |
| --- | --- | --- |
| A | Neo4j vector search only, top five. | Local model gives a cited verdict. |
| B | Vector plus full-text search, top five after rank fusion. | Same model, task and output schema as A. No graph traversal. |
| C | B plus bounded graph expansion and coverage check. | Same model as B. Show the path for each additional clause. |
| D | Replay C’s exact ordered evidence. | Validate typed rules and run Z3. The model explains the result. |

### Score each stage

Retrieval. Measure how often all required IDs appear in the first five hits and in the final set. Also rerun B with C’s evidence count to control for extra context. Report added tokens and latency.

Detection. Treat conflict and conditional conflict as positive. Report precision, recall, F1 and the five-outcome confusion matrix. Count an abstention on a real conflict as a miss. Target at least 10 of 12 positives found and at most one false alarm on the 12 remaining cases.

Grounding and speed. Target 95% of factual claims supported by their cited text, 100% valid quote locations and at least 7 of 8 correct clarification or incomplete outcomes. Count empty answers separately. Time three warm runs per test question and report median and p95.

Failure analysis. Replay misses with the expected clause IDs, then with verified rule fields. Compare against all applicable clauses. Keep these diagnostic runs separate from reported test scores.

Freeze models, prompts and case hashes before testing. Report raw counts, cold start, full-scan time and peak memory. The small synthetic test set supports a classroom comparison only.

## 12   Build sequence and release decision

Build one complete cancellation review first. Add broader scanning only after the source links, decision logic and revision comparison work together. Keep the project runnable from a clean checkout on the reference computer.

| Stage | Deliverable | Exit check |
| --- | --- | --- |
| 1   Corpus | Neo4j schema, importer, fixtures and vector baseline. | A duplicate ID stops activation. A saved citation opens the correct original clause. |
| 2   Reasoning | Hybrid search, graph paths, typed rules and Z3. | The three-rule case fails as expected. Removing any one rule restores a valid decision. |
| 3   Review | Local interface, comparison, decision record and export. | A minute-30 tie is exposed. A minute-31 edit removes it. Reload both saved revisions. |
| 4   Evaluation | Frozen test cases, A–D comparison and offline smoke test. | Publish errors, excluded cases, memory and timing alongside the accuracy results. |

### Traceability and release tests

| Need | Product controls | Required verification |
| --- | --- | --- |
| H1 | F1, F2, Q1 | Import error, revision isolation and exact quote checks. |
| H2 | F3 | From R101 alone, recover R319 and R205 with a cited path. |
| H3 | F2, F4, F5 | Separate express orders, unknown terms and missing evidence. |
| H4 | F4, F5, Q1 | Replay the minute-ten example and each one-rule removal. |
| H5 | F6, F7, Q4 | Save an edit, cancel a rerun and restore both decisions. |
| H6 | Q2, Q3 | Complete offline review and measure warm question latency. |
| H7 | F7, Q4 | Replay saved inputs and compare all four configurations. |

Release decision. A false citation, cross-revision result or external data transfer blocks release. Report every missed quality target and its impact. Never remove failed cases from the results.

### Five-minute demonstration

Open with the ten-minute cancellation. Show why pairwise checks miss the conflict. Show the graph path to R205. Move dispatch to minute 30 and then 31 and replay the boundary. End with one ambiguous case and the measured comparison. Explain how AI coding tools contributed and which checks were performed independently.

Submission package. Prepare code, sample data, setup notes, tests and results for GitHub. Use the required Google Doc to describe the implementation, prompts, iterations and lessons. Record the live demo in five minutes or less.

## Technical references

- <https://neo4j.com/docs/cypher-manual/current/indexes/search-indexes/vector-indexes/>
- <https://neo4j.com/docs/cypher-manual/current/indexes/search-indexes/full-text-indexes/>
- <https://graphrag.com/reference/graphrag/graph-enhanced-vector-search/>
- <https://docs.langchain.com/oss/python/langchain/retrieval>
- <https://docs.ollama.com/capabilities/structured-outputs>
- <https://docs.langchain.com/oss/python/langgraph/persistence>
- <https://docs.langchain.com/oss/python/langgraph/graph-api>
- <https://theory.stanford.edu/~nikolaj/programmingz3.html>
- <https://ollama.com/library/llama3.2:3b>
- <https://ollama.com/library/all-minilm>
- <https://docs.ollama.com/faq>
- <https://docs.streamlit.io/develop/api-reference/configuration/config.toml>
