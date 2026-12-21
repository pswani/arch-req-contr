# AI Requirements Contradiction Detective

Academic report draft · 16 December 2026 · local classroom prototype

## Abstract

The store promises a right to cancel for thirty minutes, schedules dispatch within five minutes and rejects cancellation at or after the scheduled time. At minute ten, each pair of clauses admits a decision. Together the three impose incompatible decisions on every permitted schedule. This project studies whether graph traversal recovers the relevant clauses and whether formal verification improves a local language model's judgement.

On 24 synthetic held-out cases, the final approach recovered every required evidence set, detected eight of twelve positives and raised no false alarms. Four positives remained unresolved. A hybrid search given the same evidence budget also recovered every set. These results justify showing the dependency graph to a reviewer. They do not establish a unique retrieval advantage for traversal.

## Design and method

A reviewer imports short English clauses and inspects exact saved spans. The system embeds the heading and clause with MiniLM. It searches Neo4j cosine and full-text indexes and combines ranks with reciprocal rank fusion, using 60 as the offset. An explicit ID reserves a position. Two requirement hops can cross four physical relationships. The search checks the scoped dependency inventory once more and retries missing evidence once. Unsupported or contested interpretation blocks a firm conclusion. The browser, evaluation harness and CLI share the workflow. See the [design decisions](architecture.md) and [original handoff](CODEX_HANDOFF.md).

Let t denote the request minute and d the scheduled minute, both integers in [0,60]. A means accept. The worked rules require A for t ≤ 30, constrain d to [0,5] and require ¬A when t ≥ d. The checker first finds feasible dispatch times, then asks Z3 whether a decision exists at each legal pair. When all fail it frees d, fixes t and removes constraints one by one. When only some fail, it keeps a failing d as an explicit assumption. Incompatible dispatch windows form a separate schedule finding.

| Window | Pairs forcing both actions | Meaning |
|---|---|---|
| 0–5 | 171 / 366 | All schedules fail at ten |
| 30–60 | 1 / 1,891 | Only the tie at thirty fails |
| 31–60 | 0 / 1,830 | Fast dispatch is lost |

The tests compare solver enumeration against the handoff's arithmetic. At t = 10, removing R205 restores the entire 0–60 domain. Dispatch at 11 works. Dropping either decision clause also restores feasibility. These checks validate the compiler on the example independently of retrieval and generation.

## Prompts, assistance and iteration

Codex wrote the code, synthetic cases, proposed labels, tests and this draft from the supplied handoff. The same assistant executed and inspected the experiments. No independent human labeling or claim review took place. The owner should confirm the synthetic policies and trade-offs before using them academically.

The [exact prompts and Pydantic schemas](../detective/adapters/models.py) are included. Extraction requests a kind, order and inclusive bounds. A restricted grammar checks scope, language, negation, triggers and numbers. The first sample extraction called the dispatch-triggered ban a general rejection. An explicit reject_at_dispatch label and one example corrected that reading on all six supported sample clauses. The benchmark prompts and model digests were frozen before scoring. The model-only judge requests a five-way verdict and cited IDs. D asks the model to select the checked verdict and cited statements. The renderer supplies the wording and numbers from checked records. Six of the 24 D cases needed the verified fallback for a generated explanation. A clarification or gap can stop before generation.

Other iterations addressed an uppercase Neo4j index setting, removed storage keys from source projections after a staging failure and reused explanations across repeated scan seeds. Changes after the timed benchmark strengthened project checks, handling of unsupported questions, deadline enforcement and scan deduplication. The original measurements are preserved. The final smoke test exercises the revised scan.

## Experiment

The [key](../evaluation/key.json) and per-pack checksums were fixed before tuning. It contains twelve development and 24 held-out scenarios, with four held-out questions each for direct, three-rule, conditional, compatible, ambiguous and missing cases. Each pack contains 9 or 10 paragraphs including distractors and a rule for a different order type. The worked demo is excluded. IDs and source hashes are disjoint. Both splits reuse controlled language templates and distractors, so they are weak evidence of generalization to independently authored requirements. Development results were collected separately after the timed held-out run. No test misses were removed or used to retune the reported prompts.

A retrieves five vectors. B fuses two top-eight lists and retains five. C adds graph expansion and dependency checks. D reuses C's ordered evidence exactly and applies independent rule validation and Z3. B+ reruns B with C's final evidence count. For A, B, B+ and C the model uses the same judgement schema. A missed or empty answer on a positive counts as a false negative. The first pass scores detection and retrieval. Latency includes all three warm repetitions per held-out question, with nearest-rank p95. D adds C's measured initial retrieval time to the replay duration. It omits any extra dependency fetch time and excludes import and final storage. The separate smoke numbers cover the local application.

| Mode | Complete evidence at five → final | Exact / 24 | TP / FP / FN | F1 | Warm p95 |
|---|---|---|---|---|---|
| A | 20 → 20 | 4 | 0 / 0 / 12 | 0.00 | 1.60 s |
| B | 23 → 23 | 4 | 0 / 0 / 12 | 0.00 | 1.55 s |
| B+ | 23 → 24 | 4 | 0 / 0 / 12 | 0.00 | 1.46 s |
| C | 23 → 24 | 4 | 0 / 0 / 12 | 0.00 | 1.45 s |
| D | 23 → 24 | 19 | 8 / 0 / 4 | 0.80 | 1.18 s |

See [raw runs](measurements/held/raw.jsonl), [five-outcome matrices and token counts](measurements/held/results.md), [settings and model digests](measurements/held/freeze.json), [development results](measurements/dev/results.md) and [diagnostic interventions](measurements/held/diagnostics.json). D achieved precision 1.00 and recall 0.67. Model-only precision is undefined with zero positive predictions. A, B, B+, C and D had 1, 2, 2, 1 and 0 empty or invalid cited answers respectively. An empty result is scored as incomplete in these tables.

## Where the methods failed

All model-only predictions resolved to incomplete. Better retrieval alone did not improve detection. The graph recovered R1252 from R1251 via Dispatch in test-25. B+ found the same clause by increasing the evidence count. Mean submitted prompt counts per case were 210.1 for B, 211.1 for B+ and 176.8 for C. C avoids a generation on unresolved gaps. These averages include zeros and measure the whole workflow. Small timing differences cannot isolate the cost of traversal.

D requested clarification incorrectly in test-14, test-16, test-20, test-24 and test-28. The first two used negated acceptance with numeric bounds. The others used negation at dispatch. Replaying the expected IDs and then all applicable clauses produced the same five clarification outcomes. Substituting the verified fields restored the correct result for all five. Four were true positives and one was compatible. The diagnostic substitutions never entered the scored runs. D combines validation and verification, so the gain over C cannot be attributed to Z3 alone. No mode produced a false alarm, leaving no measured reduction in false alarms to attribute.

## Environment and release decision

Apple M4, 24 GB, macOS 27.2.1, Python 3.12.12, Neo4j Community 5.26.12 in Docker with Temurin 17.0.16+8, Ollama 0.32.7 on loopback port 11435. Generation used Llama 3.2 3B, temperature zero, seed 42, 4,096 context and 160 predicted tokens. MiniLM 22M returned 384 floats. The [lockfile](../uv.lock) and [preflight instructions](../README.md) specify the environment. Docker published Bolt on host loopback only. The Ollama port avoids the existing personal listener.

The [final smoke run](measurements/smoke.json) began with both project models unloaded and the database running. Python and schema startup took 0.62 s. Cold import took 6.46 s. First review took 1.09 s, followed by 0.68, 0.67 and 0.69 s. The full scan took 3.92 s. Python peak RSS reached 197 MiB during indexing and 225 MiB overall. System memory in use peaked at 10.84 GiB during smoke and 11.45 GiB in the [timed benchmark](measurements/held/memory.json). Sampling every half-second can miss short peaks. Process RSS excludes some GPU allocations and Docker guest memory. Host totals include unrelated processes. These are observations on one laptop.

| Release check | Evidence and impact |
|---|---|
| At least 10/12 positives | **Missed** with 8/12. A reviewer must resolve negation before relying on these findings. |
| At most one false alarm | Passed with zero on twelve negatives. |
| Clarification or incomplete at least 7/8 | Passed with 8/8 in D. |
| All quote locations valid | 64/64 checked D citations resolved. No cross-project or cross-revision leak was observed. Location checks do not establish entailment. |
| 95% supported claims | **Unverified** pending independent human scoring. Run the grounding worksheet command below. |
| Warm p95 at most 15 s | Passed in this experiment. Early exits make median latency look especially low. |
| Offline workflow | Python rejected external destinations by design and recorded zero attempts. The test did not disconnect the Mac or independently capture Docker and Ollama traffic. |
| Recovery | Historical decisions and source hashes survived both edits. Cancellation preserved history. Saved inputs reproduced the core. |

Use the build for supervised demonstrations. Broader release needs a human claim audit, independently written cases and better negation handling tested on a fresh split. Repository publication, academic submission, video recording and account changes are outside this local build.

## Human claim audit

Run `python -m evaluation.grounding exports/held` after scoring. For each first-pass claim read the exact cited IDs in the indicated pack. Check the question and scenario in the answer key. Mark yes only if every asserted fact follows from those passages and stated input. Count a claim with an unsupported inference as no. Enter a reviewer name and rerun the same command to compute the proportion per mode. Empty outputs are counted separately in the main results.
