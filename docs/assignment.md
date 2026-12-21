# AI Requirements Contradiction Detective

## 1. Introduction and problem overview

A customer asks to cancel a standard order ten minutes after placing it. Sales promises thirty minutes to cancel. Shipping schedules dispatch within five minutes. Returns requires the store to reject a cancellation at or after the scheduled dispatch time. What should the checkout system tell the customer?

Each pair of requirements can work together. Without the shipping deadline, for example, the store could schedule dispatch at minute eleven and accept the request at minute ten. When all three rules apply, every permitted schedule forces the store to both accept and reject the same request.

Requirements Detective is a local web application that helps product owners and engineers find conflicts like this before implementation. A reviewer can follow a finding back to the original clauses, replay the customer's situation and test how a proposed change affects other orders.

## 2. High-level requirements

The application should help a reviewer perform six tasks.

- **Check the source material.** Import 1–100 uniquely identified Markdown clauses. Preserve file names, line numbers and earlier revisions. Detect changed files before starting a review.
- **Find related requirements.** Start with a question, a clause ID or a full scan. Follow connections across documents even when the clauses use different terms.
- **Distinguish conflict from uncertainty.** Keep standard and express orders separate. Explain whether every permitted schedule fails, only some fail, or the evidence is insufficient to decide.
- **Verify a finding.** Show the original wording, interpreted conditions and a scenario the reviewer can change. Allow the reviewer to flag an incorrect interpretation.
- **Compare alternatives.** Edit one clause in a private copy, check both revisions and show which findings changed. Preserve the original requirements.
- **Record the review locally.** Save a decision and its rationale, reopen the review and export the evidence in Markdown and the detailed checks in JSON.

The prototype covers cancellation decisions and scheduled dispatch for standard and express orders. It tests whole minutes from 0 through 60 after placement. A clear result applies only to the rules and inputs checked.

## 3. Overall solution

The [Streamlit interface](../app.py) and command line use the same Python review workflow. Neo4j stores revisions, clause text, relationships, embeddings and review history. A LangChain retriever combines keyword and vector search, then follows shared actions and events in the graph. LangGraph coordinates the review and retries a missing dependency once.

Ollama runs MiniLM locally to represent the meaning of each clause and Llama 3.2 to propose a structured rule. A parser checks the proposed action, order type and timing against the original wording. If they disagree, the reviewer sees a clarification request. For verified rules, the Z3 solver tests whether acceptance or rejection can satisfy all applicable requirements for each permitted schedule.

**Evaluation.** On 24 held-out synthetic questions, hybrid search found every required clause in 23 cases. Graph traversal recovered the last case. A longer hybrid result list did too. With rule validation and Z3, the application classified 19 of 24 questions correctly and detected 8 of 12 conflicts with no false alarms. The target was 10. The model and parser disagreed on four conflicts involving negation, so the application asked for clarification in those cases. All 64 checked citations resolved to their saved passages. Independent human review of claim support remains pending.

**AI assistance.** Codex helped implement the application, write tests and prepare synthetic cases and labels. During development, the model initially read the dispatch restriction as an unconditional ban. Adding a distinct label for rejection at dispatch and an example corrected the sample interpretation. The [project report](report.md) documents the prompts, iterations and limitations. The [benchmark results](measurements/held/results.md) include the comparison across all four modes and the longer-list control.

## 4. Core use cases

### 4.1 Investigate a customer's cancellation request

Open **Investigate** and enter “Can a standard customer cancel at minute ten?” Leave **Order type** set to **From question** and **Request minute** empty. Select **Check rules**. The result shows **Conflict under stated rules**. All six dispatch times from minute 0 through minute 5 have already passed when the customer asks to cancel, but the thirty-minute promise still applies.

![The minute-ten investigation shows a dispatch window of 0–5 and a conflict on all six schedules.](screenshots/01-investigate.png)

### 4.2 Trace a finding across three documents

Open **Evidence & paths** and select **Open saved passage** to inspect a quote in its original revision. Under **Trace relationships from**, choose R101. The first connection leads to R319 through cancellation. The second follows scheduled dispatch to R205, a shipping clause that never mentions cancellation.

| Requirement | Saved source | What it requires |
|---|---|---|
| R101 | [sales.md, line 3](../sample/sales.md#L3) | Accept cancellation through minute 30, inclusive. |
| R319 | [returns.md, line 4](../sample/returns.md#L4) | Reject cancellation at or after scheduled dispatch. |
| R205 | [shipping.md, line 8](../sample/shipping.md#L8) | Schedule dispatch between minutes 0 and 5, inclusive. |

![The graph connects R101 to R319 through Cancellation and then to R205 through Dispatch.](screenshots/02-evidence-path.png)

### 4.3 Replay a different request time

Select **Replay scenario** and move **Request minute from placement** to **3**. The verdict changes to **Conditional conflict**. Dispatch at minute 0 forces opposing decisions, while dispatch at minute 4 allows acceptance. Four schedules fail and two work. Moving the request to minute 31 ends the conflict because the acceptance promise has expired.

![At request minute 3, the replay shows four failing schedules in red and two passing schedules in teal.](screenshots/03-replay.png)

### 4.4 Compare a proposed change and record the decision

In **Compare revisions**, choose R205. In **Proposed wording**, replace `0 and 5` with `30 and 60` and select **Create copy and compare**. The express-order result stays the same. The standard-order result still has one conflict. If the customer requests cancellation at minute 30 and dispatch is scheduled for that same minute, both rules include the boundary.

![The comparison shows how changing the dispatch window leaves a conditional conflict at minute 30 for standard orders.](screenshots/04-compare.png)

Repeat from the original revision with `31 and 60`. All tested pairs now allow a decision, at the cost of giving up dispatch in the first thirty minutes.

| Permitted dispatch window | Conflicting request and dispatch pairs |
|---|---:|
| 0–5 minutes | 171 of 366 |
| 30–60 minutes | 1 of 1,891 |
| 31–60 minutes | 0 of 1,830 |

Open **Review history**, select a saved run and choose **Decision & export**. Mark the finding **open**, **accepted** or **disputed**, enter a rationale and select **Save decision**. Accepting the finding confirms the conflict. The product owner still decides which promise to change. Use **Download Markdown** or **Download JSON** to share the review.

## 5. Build and run

The tested setup uses Python 3.12, uv, Docker with Compose, Ollama and a web browser. From the project root, start Docker Desktop and run the following commands in a terminal.

```sh
./scripts/configure.sh
uv sync --locked
docker compose up -d
./scripts/models.sh
```

Leave the model server running. In a second terminal at the project root, download the models on first use, initialize the search indexes and load the [sample requirements](../sample/).

```sh
export OLLAMA_HOST=127.0.0.1:11435
ollama pull llama3.2:3b
ollama pull all-minilm:22m
.venv/bin/python -m detective schema
.venv/bin/python -m detective preflight
.venv/bin/python -m detective import sample
.venv/bin/streamlit run app.py
```

Open [Requirements Detective](http://127.0.0.1:8501). The project uses a dedicated local Ollama listener on port 11435 and Neo4j on port 7687. Skip starting any service already running. After setup, the application can use the installed models and local database offline.

Run `.venv/bin/pytest -q` for tests that require no services. With Neo4j and Ollama running, use `.venv/bin/pytest -q -m 'graph or live'` for integration tests. See the [README](../README.md) for recovery and benchmark commands or follow the [five-minute demonstration outline](CODEX_HANDOFF.md#five-minute-demonstration).
