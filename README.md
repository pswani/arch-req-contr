# Requirements Detective

Check one order's cancellation promises against every legal dispatch minute. A local Streamlit interface and CLI share a LangGraph workflow. Neo4j holds the source, search indexes and saved reviews. Ollama proposes interpretations and citation selections. Z3 tests the decisions.

**Academic prototype.** On 24 synthetic held-out questions the verified mode found 8 of 12 positives and produced no false alarms. Treat clarification as unresolved. [Results](docs/measurements/held/results.md) · [Report and limitations](docs/report.md) · [Five-minute demo](docs/demo.md) · [Architecture](docs/architecture.md) · [Specification](docs/CODEX_HANDOFF.md)

## First run on macOS

Use the repository root, Python 3.12, uv, Docker with Compose and the Ollama CLI. The initial downloads require internet access. The supplied [Compose configuration](compose.yaml) starts Neo4j Community 5.26.12 with its bundled Temurin 17.0.16+8 runtime. The isolated volume persists across stops. Only the loopback Bolt port is published. Keep the generated .env file with this volume.

```sh
./scripts/configure.sh
uv sync --locked
docker compose up -d
./scripts/models.sh
```

Leave that terminal running. Use a second terminal in this folder. Port 11435 keeps this cloud-disabled server separate from any personal Ollama listener on 11434. If the project server is already running, skip starting it again.

```sh
export OLLAMA_HOST=127.0.0.1:11435
ollama pull llama3.2:3b
ollama pull all-minilm:22m
uv run --frozen python -m detective schema
uv run --frozen python -m detective preflight
uv run --frozen python -m detective import sample
uv run --frozen streamlit run app.py
```

Open [127.0.0.1:8501](http://127.0.0.1:8501). Ask “Can a standard customer cancel at minute ten?” Open **Replay scenario**. The initial rules force opposing decisions on all six schedules. To investigate a private edit, select **Compare revisions**. Replace `0 and 5` with `30 and 60`, then try `31 and 60`. A private copy leaves both the files and active pointer intact.

After setup, use .venv/bin/python and .venv/bin/streamlit directly for offline execution. Stop foreground processes with Ctrl-C and use `docker compose stop` to stop this project's database. Restart with `docker compose start`, the model script and Streamlit. No cleanup or reset of existing databases is needed.

## Sources and coverage

Use a flat directory of UTF-8 Markdown files with 1–100 unique clauses, each at most 120 words. Start a paragraph with R and digits, then whitespace or a colon and the original text. Separate paragraphs with a blank line. Headings apply to the following clauses. See [sales](sample/sales.md), [returns](sample/returns.md) and [shipping](sample/shipping.md). The grammar accepts these forms with integer endpoints 0–60.

- For standard orders, accept cancellation requests from minute 0 through minute 30 inclusive.
- For all orders except express orders, reject cancellation requests from minute 20 through minute 60 inclusive.
- For express orders, do not accept cancellation requests at or after the scheduled dispatch minute.
- Reject a cancellation requested at or after the scheduled dispatch minute for a standard order.
- Schedule every standard order for dispatch between minutes 0 and 5 inclusive, measured from placement.

Use standard or express. A trailing “See R123.” records a dependency. “Exception to R123.” links the clauses for inspection and requires clarification. Only explicit order-type exclusions change the scope. Review other wording in **Source coverage**. The question form supports IDs, the order type and “minute 10” or “minute ten”. Without a minute, review all 61 request times. Use the numeric field for other phrasing. A flag affects future reviews. Replays retain the checked interpretation.

## Commands

Use the full revision and run identifiers from `revisions` and `history`. Positions are zero-based. The CLI writes JSON to stdout. Keep any redirected output private.

```sh
source .venv/bin/activate
python -m detective coverage
python -m detective path R101
python -m detective ask "Can I cancel a standard order at minute 10?"
python -m detective ask R101 --minute 30
python -m detective scan
python -m detective revisions
python -m detective history
python -m detective show "$RUN"
python -m detective replay "$RUN" 30
python -m detective decide "$RUN" 0 accepted "Confirmed against the three clauses."
python -m detective export "$RUN"
python -m detective edit R205 "Schedule every standard order for dispatch between minutes 31 and 60 inclusive, measured from placement." --from-run "$RUN"
python -m detective scan --revision "$COPY" --historical
python -m detective compare "$BASE_SCAN" "$COPY_SCAN"
python -m detective flag R319
python -m detective flag R319 --clear
```

If hashes differ, reimport the folder or explicitly use `--historical`. A changed model digest requires reimport for new analysis. History and export still work with Ollama or the indexes offline. With Neo4j unavailable, open previously downloaded Markdown and JSON. Check `docker compose logs graph` and the loopback port. Use `python -m detective schema` to create missing indexes. The explicit `rebuild` command replaces only the two project search indexes using existing clause records. Avoid concurrent writes during maintenance.

## Verification

```sh
source .venv/bin/activate
pytest -q
ruff check .
pytest -q -m 'graph or live'
python -m evaluation.smoke
python -m evaluation.run --split dev --repeat 1 --out exports/dev
python -m evaluation.report exports/dev
python -m evaluation.run --split test --repeat 3 --out exports/held
python -m evaluation.report exports/held
python -m evaluation.diagnose exports/held
```

Default tests require no services. Live tests require both services, using separate project namespaces. The graph cycle fixture uses real MiniLM and Neo4j with deterministic proposals. The smoke command guards Python against non-loopback connections and writes measurements to exports/smoke.json. To measure model cold start first unload the two project model tags with `ollama stop` after setting OLLAMA_HOST as above. The benchmark keeps labels in [evaluation/key.json](evaluation/key.json), separate from the packs. It verifies hashes before scoring. The complete reference run and digests are in [docs/measurements](docs/measurements).

For human scoring, run `python -m evaluation.grounding exports/held` to prepare the claim worksheet. Follow the [audit instructions](docs/report.md#human-claim-audit).
