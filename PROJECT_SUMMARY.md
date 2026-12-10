# SIQVA Project Summary

> Factual technical summary of the **SIQVA** repository (*Smart Interface for Query and Visualization of Argo Data*, formerly *ArgoCard* / *FloatChat-R*). Every claim is grounded in source files, configurations, databases, caches, logs, and git metadata inspected directly in the repository (`AGENTS.md`, `README.md`).

---

## 1. Overview

### What SIQVA Does
SIQVA is a Python 3.11+ Streamlit application and backend pipeline that turns natural-language oceanographic questions about **Argo profiling floats** into deterministic, quality-control-explicit, reproducible outputs (`README.md`, `AGENTS.md` §1).

- **The Problem**: Asking a general-purpose LLM directly about ocean measurements risks fabricated numbers, silent omission of quality-control (QC) flags or data delivery modes (`R`/`A`/`D`), non-reproducible queries, and oversized remote data fetches (`AGENTS.md` §1–2, §8; `README.md` §1).
- **Design Principle**: An optional LLM (when configured) *only* translates unfilled natural-language query fields into a structured JSON specification (`QuerySpec`). The LLM never receives raw profile data, measurements, or statistics, and is never called for conceptual knowledge/glossary answers (`AGENTS.md` §2.1, §2.7; `src/siqva/parser.py`, `src/siqva/knowledge.py`).
- **Inputs**:
  1. Natural-language questions via a persistent Streamlit chat UI (`app/chat_ui.py`), sidebar quick templates/constraints (`app/ui.py`), programmatic `siqva.chat.dispatch()`, or `siqva.pipeline.run()` (`src/siqva/pipeline.py`).
  2. Interactive structured inputs on the **Plot Graph** and **Compare Runs** Streamlit pages (`app/ui.py`: `GRAPH_TYPES`, `open_graph_parameter_modal()`).
- **Outputs**:
  1. Validated `QuerySpec` plus a provenance-tagged `"Understood as: ..."` line (`src/siqva/spec.py`, `src/siqva/interpretation.py`).
  2. Live/cached Argo float observations fetched via `argopy` (`src/siqva/fetcher.py`, `src/siqva/chunking.py`) and local float metadata from a GDAC snapshot (`src/siqva/floatindex.py`).
  3. Deterministic statistical summaries (`src/siqva/analyzer.py`, `src/siqva/operations.py`, `src/siqva/comparison.py`), explicit QC audits (`src/siqva/qc.py`), and on-demand TEOS-10 thermodynamics/acoustics (`src/siqva/physics.py`).
  4. Interactive Dark-themed ("Deep Ocean") Plotly charts (`src/siqva/plots.py`) and SQLite-persisted `QueryCard` records containing canonical SHA-256 data hashes, package versions, and standalone Python reproduction scripts (`src/siqva/card.py`).
  5. Verbatim cited answers from human-verified YAML notes for concept/Argo/TEOS-10 questions (`src/siqva/knowledge.py`, `knowledge/notes/argo_notes.yaml`), literature-cited glossary definitions (`src/siqva/glossary.py`), or structured Category 1–9 scope refusals (`data/refusal_categories.json`).

### Intended Users
- Based on `README.md`, `AGENTS.md` §7–8, `MLOPS.md` (line 3), `knowledge/scope.md`, and `data/refusal_categories.json`:
  - **Oceanographers, researchers, students, and analysts** exploring historical and near-real-time in situ physical oceanography (and limited BGC dissolved oxygen) measurements from the international Argo array, especially users needing delayed-mode QC transparency (`research` mode), regional TEOS-10 metrics (`thermocline`, `tchp`, `acoustic`), and reproducible Python scripts.
  - **Academic / engineering evaluators and administrators** (gated MLOps governance/telemetry views behind `SIQVA_ADMIN=1` per `AGENTS.md` §6 and `MLOPS.md`).
  - **Explicitly excluded uses**: Operational maritime navigation, search-and-rescue, commercial fishing, real-time forecasting, climate attribution, and non-Argo platforms (`data/refusal_categories.json` Categories 1–9).

---

## 2. Repository Structure

The repository contains **330 non-excluded files** on disk alongside **4 excluded/generated directories** (`.git/`, `.venv/`, `.pytest_cache/`, `__pycache__/`). `project-docs/` (10 files) is currently untracked in `git status`; `.env`, `.venv/`, `cache/`, `logs/`, `*.sqlite`, `knowledge/sources/`, and `knowledge/text/` are listed in `.gitignore`.

```text
SIQVA/
├── .env / .env.example             # Local runtime env overrides (keys redacted; ignored in git) & documented defaults
├── .gitignore                      # Ignores secrets, .venv, caches, logs, SQLite DBs, knowledge binaries/texts
├── AGENTS.md                       # Authoritative agent rules, architecture spec, parser/physics/cache contracts
├── MLOPS.md                        # Lightweight MLOps guardrail & drift telemetry guide
├── README.md                       # Project overview, setup, architecture diagram, capabilities, limitations
├── context.md                      # Domain/engineering context notes (TEOS-10/UI overhaul reference)
├── pytest.ini                      # Pytest config (pythonpath = src ., testpaths = tests, marker: network)
├── requirements.txt                # Pinned/minimum Python package dependencies
├── test_benchmark_card.sqlite      # Standalone 1-row SQLite card artifact at repo root (20,480 B)
│
├── .agents/skills/                 # 3 frontend design skill specs (design-taste-frontend, emil-design-eng, impeccable)
├── .devcontainer/devcontainer.json # Python 3.11-bookworm DevContainer launching Streamlit on port 8501
├── .streamlit/config.toml          # Streamlit dark theme colors (#090C10, #38BDF8) and minimal toolbar
│
├── app/                            # Streamlit frontend package (ui.py, chat_ui.py, assets/)
│   ├── __init__.py                 # Package marker
│   ├── chat_ui.py                  # Persistent chat session, message thread rendering, starter empty state, dock
│   ├── ui.py                       # Multi-page shell (New chat, Plot Graph, Compare Runs, Sources, MLOps) & sidebar
│   └── assets/                     # Deep Ocean stylesheet (chat.css) + 128x128 PNG avatars (assistant, user)
│
├── benchmark/                      # Evaluation suites (dev splits only; heldout empty)
│   ├── __init__.py                 # Package marker
│   ├── questions.jsonl             # 20 developer smoke-test queries across routing/parsing/clarification
│   ├── run_eval.py                 # Router + hybrid parser evaluation harness & sample-size warning reporter
│   └── run_knowledge_eval.py       # Zero-LLM knowledge/refusal benchmark against knowledge/questions.jsonl
│
├── cache/                          # Local Parquet caches (.gitignore'd; 92 files total)
│   ├── <64-hex>.parquet / .json    # 23 spec-level cached datasets (476,274 total rows) + sidecar metadata JSONs
│   ├── prof_<wmo>_<cyc>_*.parquet  # 44 per-profile cached Parquets (17,777 total rows)
│   └── test_idx/                   # 50,000-row subset float index Parquet + JSON built for testing
│
├── data/                           # Datasets, lookup dictionaries, trained index, and SQLite stores
│   ├── cards.sqlite                # Persisted QueryCard (2,112 rows) & chat_messages (1,850 rows across 665 sessions)
│   ├── telemetry.sqlite            # Guardrail inference_logs (182 rows; 31 flagged for active-learning review)
│   ├── examples.json               # 6 pre-validated seed queries for starter UI and cache warming
│   ├── float_index.parquet / .json # Local GDAC float metadata snapshot (1,993,067 rows; 11,233 floats; tracked in git)
│   ├── glossary.json               # 3 literature-cited glossary definitions (MLD, TCHP, SOFAR — all verified: false)
│   ├── guardrail_dataset.jsonl     # 228 labeled text examples across 4 guardrail classes
│   ├── knowledge_synonyms.json     # 55 domain synonym mappings loaded by BM25 knowledge tokenizer
│   ├── refusal_categories.json     # Standard messages + 9 numbered out-of-scope / safety refusal categories
│   └── raw/ar_index_global_prof.txt.gz # Raw GDAC profile directory gzip (~35.5 MB; update 2026-11-10)
│
├── docs/                           # Development specs, audits, plans, and frozen UI reference copies
│   ├── *.md                        # 11 docs (AUDIT_REPORT, CHAT_DESIGN, CODE_FLOW, CURRENT_STATE, DECISIONS, etc.)
│   └── ui_reference/               # Exact byte-identical reference copies of chat.css, chat_ui.py, ui.py
│
├── knowledge/                      # Zero-LLM grounded knowledge corpus and verification audit trail (68 files)
│   ├── manifest.csv                # 19 external literature/doc source records with SHA-256 & retrieval status
│   ├── README.md / scope.md        # Knowledge base rules, allowed sources, and 9-category refusal policy
│   ├── questions.jsonl             # 73 dev evaluation questions (knowledge, refuse, not_in_notes, data, meta)
│   ├── notes/argo_notes.yaml       # 26 human-verified (verified: true) cited oceanographic/Argo notes
│   ├── notes/own_generated.yaml    # Stage K3 structured YAML dump of code constants (not loaded at runtime)
│   ├── notes/own_sentences.yaml    # 10 Stage K9 system behavior notes derived from source constants (verified: false)
│   ├── notes/evidence/*.md         # 26 sentence-by-sentence source-grounding audit files matching argo_notes.yaml
│   ├── sources/                    # 19 local raw PDF, HTML, and DOCX files (.gitignore'd; includes 1 duplicate PDF)
│   └── text/                       # 16 extracted plain-text files with page/section markers (.gitignore'd)
│
├── logs/siqva.log                  # Runtime & pytest error tracebacks from 2026-11-11 to 2026-11-17 (2,108 lines)
│
├── models/                         # Production scikit-learn guardrail model artifact & evaluation metadata
│   ├── guardrail_prod.joblib       # Trained Word+Char TF-IDF + Calibrated LinearSVC pipeline (604,193 B)
│   └── model_metadata.json         # Training metrics, dataset SHA-256 ("96fc67c845a7"), and classification report
│
├── project-docs/                   # Untracked suite of 9 Markdown architectural docs + architecture.drawio (10 files)
│
├── scripts/                        # CLI utilities for data prep, knowledge curation, training, and benchmarking
│   ├── *.py                        # 13 root scripts (build_float_index, verify_note, train_guardrail, etc.)
│   └── review/                     # 2 benchmark scripts + 6 saved output/test logs (pytest_out, bench_baseline_out, etc.)
│
├── src/siqva/                      # Core Python package (28 modules)
│
└── tests/                          # Pytest suite (54 test files + conftest.py + 4 fixtures = 59 files; 457 def test_* functions)
```

---

## 3. Architecture and Data Flow

### End-to-End Request Paths
SIQVA exposes two interactive entry paths (`app/chat_ui.py`, `app/ui.py`) over a modular backend (`src/siqva/`):

1. **Chat / Natural-Language Pipeline (`app/chat_ui.py:handle_user_turn()` -> `src/siqva/chat.py:dispatch()`)**:
   - **Length & Greeting Gate** (`chat.py:493–513`): Questions over `MAX_QUESTION_LENGTH` (`500` chars) return an `error` `ChatMessage`. Leading greetings/courtesy phrases return static responses from `knowledge/scope.md` / defaults.
   - **MLOps Guardrail Gate** (`chat.py:514–528`, `mlops_guardrail.py`): When `is_guardrail_enabled()` is True, `GuardrailRouter().predict_and_log()` classifies the query (`< 1 ms`) and logs latency/confidence/OOV to `data/telemetry.sqlite`. Unflagged `ADVERSARIAL_INJECTION` triggers immediate Category 9 refusal.
   - **Scope Refusal & Mixed-Request Check** (`chat.py:530–538`): Matches Categories 1–9 via regex (`_match_refusal()`). Pure out-of-scope requests refuse immediately; mixed requests (containing both a refusal trigger and `is_data_query()` signal) execute the valid data half and append the refusal notice (`chat.py:533, 561–563, 652–653`).
   - **Conversational Follow-up Check** (`chat.py:539–563`, `followup.py`): If `ConversationState.last_spec` exists, `try_resolve_followup()` deterministically applies variable, year, or region swaps and runs `pipeline.run_spec()` directly.
   - **Intent Routing & In-Domain Gate** (`chat.py:565–590`, `router.py`): `route()` classifies `META`, `GLOSSARY`, `COMPARISON`, `OPERATION`, or `DATA_FETCH`. For `META`, `chat.py` loads `last_card_id` from SQLite and formats metadata. Otherwise, `has_domain_signal()` (including Rapidfuzz `>= 85` matching on >=5-char words) rejects off-topic queries with Category 5 refusal.
   - **Knowledge / Glossary Path** (`chat.py:592–626`, `knowledge.py`): Conceptual queries without data-fetch signals invoke `knowledge.answer()`, returning verbatim text from verified YAML notes (`argo_notes.yaml`) with source citations (`knowledge/manifest.csv`), or `"not in notes"`. Zero LLM calls occur here.
   - **Data Pipeline Path** (`chat.py:628–654` -> `pipeline.run()`):
     1. **Hybrid Parsing** (`parser.py:parse_detailed()`): `rules_parser.parse_rules()` extracts dates (`dateparser`/regex), regions (`gazetteer.resolve_region()`), variables, depth, mode (default `research`), and intent. Only when `SIQVA_LLM_BACKEND=openai_compatible` and rules leave fields missing does `extract_missing_fields_llm()` make one JSON call (when `ollama`, field-by-field fallback helpers exist; default is `none`). Unresolved/ambiguous specs return `ClarificationNeeded` plus `"Understood as:"` (`interpretation.py`).
     2. **Planning & Validation** (`pipeline.py:_run_spec_impl()` -> `planner.py:plan_request()`, `validator.py`): Metadata intents (`Intent.MAP`) read `data/float_index.parquet` directly without ERDDAP calls (`pipeline.py:139–219`). Data intents compute a geometric cost / FloatIndex row estimate (`CAPABILITY_PROFILES`): yielding `PlanKind.FULL`, `CHUNKED`, `SAMPLE`, or `REFUSE` (`planner.py:226–491`).
     3. **Fetching & Caching** (`fetcher.py`, `chunking.py`): Executes `fetch()`, `fetch_chunked()` (calendar-month splits up to 24 chunks), or `fetch_sample()` (space-time stratified picks up to 50 profiles via `FloatIndex.select_sample()`). Hits local Parquet caches under `cache/` when unexpired (`90d` + matching `argopy_version` for `research`; `7d` otherwise), enforces `DEFAULT_WALL_CLOCK_BUDGET = 90.0s`, applies `argopy` mode/QC postprocessing, and runs `qc.audit_qc()`.
     4. **Analysis & On-Demand Physics** (`analyzer.py`, `physics.py`): Computes profile/observation counts, per-variable min/mean/max, `0-100`/`100-500`/`500-2000` dbar depth bins, and profile depth reach. Runs TEOS-10 `gsw` calculations **only** for `THERMOCLINE`, `TCHP`, and `ACOUSTIC` (skipped cleanly for `sampled` aggregates when suppressed).
     5. **Plotting & Reproducibility Card** (`plots.py`, `card.py`): Generates Deep Ocean Plotly figures (downsampled to `5,000` scatter points where applicable), builds `QueryCard` with canonical SHA-256 `data_hash` + runnable script (`generate_script()`), persists to `data/cards.sqlite`, and returns `PipelineResult`.

2. **Direct UI Entry Points (`app/ui.py`)**:
   - **Plot Graph page**: Allows picking any of 13 `GRAPH_TYPES`, configuring region/dates/depth/mode in `open_graph_parameter_modal()`, and calling `run_spec()` (with interactive sample-step buttons `12 / 24 / 48` when `PlanKind.SAMPLE`).
   - **Compare Runs page**: Loads two saved `QueryCard`s from `data/cards.sqlite` and calls `run_spec()` on both for side-by-side Plotly comparison and metric deltas (`app/ui.py:1810–1892`).

### Architecture Flowchart

```mermaid
flowchart TD
    U[User Question / UI Action] --> UI[app/chat_ui.py or app/ui.py]
    UI --> D[src/siqva/chat.py: dispatch]
    D -->|len > 500 or Greeting| R0[Error / Scope Greeting]
    D -->|SIQVA_MLOPS_GUARDRAIL=1| G[mlops_guardrail.py: GuardrailRouter + telemetry.sqlite]
    G -->|ADVERSARIAL_INJECTION| REF[Category 1-9 Refusal]
    G -->|OK / Bypassed| RCHECK{Refusal Match?}
    RCHECK -->|Pure Refusal| REF
    RCHECK -->|Pass / Mixed| FU{FollowUp in ConversationState?}
    FU -->|Yes: followup.py| RUNSPEC[pipeline.run_spec]
    FU -->|No| RT[router.py: route & has_domain_signal]
    RT -->|Off-topic| REF5[Category 5 Refusal]
    RT -->|META| META[Load last QueryCard summary]
    RT -->|GLOSSARY / Conceptual| KN[knowledge.py: BM25 over verified YAML notes -> Verbatim + Citations]
    RT -->|DATA_FETCH / OP / COMP| RUN[pipeline.run]
    RUN --> PARSE[parser.py: rules_parser + gazetteer + optional llm_parser]
    PARSE -->|Missing/Ambiguous| CLAR[ClarificationNeeded + Understood as]
    PARSE -->|Valid QuerySpec| RUNSPEC
    RUNSPEC --> PLAN[planner.py + validator.py + capabilities.py]
    PLAN -->|Intent.MAP| IDX[floatindex.py: float_index.parquet]
    PLAN -->|REFUSE| ERR[Plan Options / Error]
    PLAN -->|FULL| FET[fetcher.py: argopy + Parquet cache]
    PLAN -->|CHUNKED| CHK[chunking.py: <=24 Monthly Fetches]
    PLAN -->|SAMPLE| SMP[floatindex.select_sample -> fetcher.fetch_sample]
    IDX & FET & CHK & SMP --> QC[qc.py + analyzer.py + physics.py TEOS-10]
    QC --> PLT[plots.py Plotly Figures + card.py QueryCard -> cards.sqlite]
```

---

## 4. Module-by-Module Description

### Core Package (`src/siqva/`) — 28 Modules

| Module | Lines | Purpose & Main Symbols | Inputs / Outputs | Internal Dependencies |
| :--- | :--- | :--- | :--- | :--- |
| `__init__.py` | 123 | Public package API facade (`__all__`). | Re-exports core models & entry points. | `spec`, `validator`, `gazetteer`, `rules_parser`, `parser`, `fetcher`, `qc`, `analyzer`, `card`, `pipeline` |
| `spec.py` | 270 | Pydantic spec models & canonical hashing: `Variable`, `DataMode`, `Intent`, `BoundingBox`, `DateRange`, `DepthRange`, `QuerySpec`, `get_location_info()`. | Spec dict/args -> validated frozen `QuerySpec`, `spec_hash()`, `fetch_key()`. | Standard lib, `pydantic` only |
| `validator.py` | 236 | Physical bounds & cost-cap validator: `SpecValidationError`, `OversizedRequestError`, `is_size_guardrail_enabled()`, `format_oversized_suggestion()`, `validate_structure()`, `validate_spec()`. | `QuerySpec` -> raises validation errors or passes. | `spec`, lazy `chunking`, lazy `gazetteer`, lazy `floatindex` |
| `capabilities.py` | 172 | Capability registry per `Intent`: `DataNeed` (`METADATA`, `SAMPLE_OK`, `FULL_REQUIRED`), `CapabilityProfile`, `CAPABILITY_PROFILES`, `get_capability_profile()`, `resolve_effective_depth()`. | `Intent` / `QuerySpec` -> `CapabilityProfile`, `(DepthRange, is_default)`. | `spec` |
| `gazetteer.py` | 474 | Coordinate regex & region dictionary (`KNOWN_REGIONS`, `REGION_ALIASES`): `RegionStatus`, `RegionResolution`, `_parse_coordinates()`, `_is_candidate_compatible()`, `resolve_region()`. | Free text -> `RegionResolution` (`RESOLVED`, `AMBIGUOUS`, `UNSUPPORTED`, `NOT_FOUND`). | `spec`, `rapidfuzz` |
| `rules_parser.py` | 775 | Deterministic NL extractor: `RulesParseResult`, `_extract_region()`, `_extract_date_range()`, `_extract_variables()`, `_extract_mode()`, `_extract_intent()`, `_extract_depth_range()`, `parse_rules()`. | Question string + `today` -> `RulesParseResult`. | `gazetteer`, `spec`, `dateparser` |
| `llm_parser.py` | 1069 | Swappable LLM client & guardrails: `LLMConfig`, `OpenAICompatibleClient`, `OllamaClient`, `get_llm_config()`, `extract_missing_fields_llm()`, `extract_*_llm()`, circuit breaker & session/daily caps. | Question + missing field names -> partial JSON dict or `None`. | `spec`, `requests` |
| `parser.py` | 535 | Hybrid parser orchestrator: `ClarificationNeeded`, `UnderstoodQuery`, `ParseOutcome`, `parse_detailed()`, `parse()`. | Question (+ optional `llm_client`) -> `ParseOutcome` or `QuerySpec \| ClarificationNeeded`. | `gazetteer`, `llm_parser`, `rules_parser`, `spec`, `validator` |
| `interpretation.py` | 104 | Provenance formatter (`[rules]`, `[LLM]`, `[default]`): `_source_label()`, `format_understood_as()`, `build_understood_from_spec()`. | `UnderstoodQuery` + provenance map -> formatted string. | `parser`, `spec`, lazy `gazetteer` |
| `floatindex.py` | 636 | Offline GDAC float index & deterministic sampler: `SamplePick`, `SampleSelection`, `CoverageStatus`, `FloatIndex` (`query_profiles`, `count_profiles`, `last_positions`, `tracks`, `coverage_status`, `select_sample`), `compute_sample_seed()`, `load_float_index()`. | `data/float_index.parquet`, bbox/basin, `DateRange` -> counts, tracks, or `SampleSelection`. | `spec`, `pandas` |
| `fetcher.py` | 1228 | `argopy` wrapper, Parquet caching, canonical hashing: `FetchStatus`, `FetchMetadata`, `FetchResult`, `compute_canonical_data_hash()`, `is_cache_entry_valid()`, `fetch()`, `fetch_sample()`, `create_float_index_snapshot()`. | `QuerySpec` (or `SampleSelection`) -> `FetchResult` (`DataFrame` + `QCReport` + `FetchMetadata`). | `capabilities`, `qc`, `spec`, `validator`, lazy `floatindex` |
| `chunking.py` | 395 | Monthly splitting for large queries: `split_date_range_into_months()`, `compute_spec_cost()`, `is_chunked_spec()`, `validate_chunkable_spec()`, `fetch_chunked()`. | Multi-month `QuerySpec` -> concatenated, deduplicated `FetchResult`. | `qc`, `spec`, `validator`, lazy `fetcher` |
| `qc.py` | 238 | Explicit Argo QC documentation & dataframe flag auditing: `VariableQCStats`, `QCReport`, `get_qc_filter_description()`, `get_mode_description()`, `audit_qc()`. | `DataFrame`, variables, `DataMode` -> `QCReport` with flag counts `0–9`. | `spec`, `pandas` |
| `physics.py` | 507 | On-demand TEOS-10 ocean physics engine (`gsw`): `ProfilePhysicsSummary`, `SkippedProfileInfo`, `DatasetPhysicsSummary`, `compute_new_features()`, `build_feature_context()`. | `DataFrame` + `Intent` -> augmented `DataFrame` (`depth_m`, `sa`, `ct`, `sigma0`, `rho`, `sound_speed`) + summaries + disclaimers. | `spec`, `gsw`, `numpy`, `pandas` |
| `analyzer.py` | 613 | Deterministic summary statistics & depth-bin coverage: `DepthBinStats`, `VariableStats`, `ProfileDepthStats`, `AnalysisResult`, `summary_text()`, `analyze()`. | `DataFrame`, `QuerySpec`, `FetchResult` -> `AnalysisResult` + prose/markdown summaries. | `fetcher`, `physics`, `qc`, `spec` |
| `operations.py` | 235 | Scalar & grouped numerical templates (`mean`, `median`, `min`, `max`, `std`, `count`, `anomaly`): `OperationSpec`, `OperationResult`, `execute()`, `answer_text()`. | `OperationSpec` + `DataFrame` -> `OperationResult` with rounded values & unit strings. | `fetcher`, `spec`, `numpy`, `pandas` |
| `comparison.py` | 110 | Dual-dataset neutral comparison: `ComparisonSpec`, `ComparisonResult`, `compare()`. | Two `OperationSpec` + two `DataFrame`s -> `ComparisonResult` (`difference = A - B`). | `operations`, `spec` |
| `glossary.py` | 201 | JSON literature glossary lookup: `GlossarySource`, `GlossaryEntry`, `GlossarySearchResult`, `load_glossary()`, `lookup_glossary()`. | Query + `data/glossary.json` -> verified/unverified status or fuzzy suggestions (`WRatio >= 80`). | `rapidfuzz`, `pydantic` |
| `knowledge.py` | 855 | Grounded zero-LLM Okapi BM25 retrieval & refusal engine: `KnowledgeCitation`, `KnowledgeEntry`, `KnowledgeAnswer`, `BM25Index`, `load_knowledge_entries()`, `match_refusal()`, `is_data_query()`, `answer()`. | Question + YAML notes + `manifest.csv` + `refusal_categories.json` -> verbatim `KnowledgeAnswer` or refusal. | `yaml`, `pydantic` |
| `router.py` | 235 | Deterministic intent router & in-domain gate: `RouteTarget`, `RouteResult`, `has_domain_signal()`, `route()`. | Question (+ optional `ConversationState`) -> `RouteResult` + boolean domain gate. | `glossary`, `rapidfuzz`, lazy `gazetteer` |
| `followup.py` | 148 | Conversational parameter editing: `ConversationState`, `FollowUpResult`, `try_resolve_followup()`. | Follow-up text + prior `ConversationState` -> updated `QuerySpec` (variable/year/region swaps). | `spec`, lazy `gazetteer` |
| `mlops_guardrail.py` | 278 | TF-IDF + Calibrated LinearSVC guardrail & SQLite telemetry logger: `GuardrailRouter`, `is_guardrail_enabled()`, `get_model_metadata()`, `get_telemetry_summary()`. | Query string + `models/guardrail_prod.joblib` -> class label/confidence/OOV + row in `data/telemetry.sqlite`. | `joblib`, `numpy`, `sqlite3` |
| `plots.py` | 1923 | Deep Ocean Plotly templates (13 chart builders + `_stratified_sample_observations()`, `render_index_overview_map()`, `plot_thermocline_and_barrier()`, `plot_cyclone_tchp()`, `plot_acoustic_profile()`, `plot_hovmoller_section()`, `plot_stability_buoyancy()`, `plot_ts_with_isopycnals()`, `plot_regional_climatology_envelope()`, `plot_bgc_omz_profile()`, `plot_float_drift_velocity()`). | `DataFrame` / `FloatIndex` / summary -> `plotly.graph_objects.Figure`. | `spec`, `plotly`, lazy `gsw` |
| `card.py` | 719 | Reproducibility & SQLite history: `QueryCard`, `DiffSummary`, `build_card()`, `generate_script()`, `save_card()`, `load_card()`, `list_cards()`, `restore_card_result()`, `rerun()`. | `QuerySpec` + `FetchResult` + `AnalysisResult` -> `QueryCard`, runnable Python script, diff summary. | `analyzer`, `fetcher`, `qc`, `spec`, `gazetteer`, lazy `chunking`/`validator` |
| `pipeline.py` | 560 | End-to-end execution orchestrator & logger (`logs/siqva.log`): `PipelineStatus`, `PipelineResult`, `_run_spec_impl()`, `run_spec()`, `run()`. | Natural-language question or `QuerySpec` -> `PipelineResult` with stats, figures, `QueryCard`, script. | `analyzer`, `card`, `floatindex`, `gazetteer`, `fetcher`, `parser`, `plots`, `spec`, `validator`, `chunking` |
| `streaming.py` | 113 | Markdown-aware word-level pacing helper: `chunk_text()`, `stream_text()`, `is_streaming_enabled()`. | Markdown text -> chunk generator respecting code/links/tables. | Standard lib, optional `streamlit` |
| `chat.py` | 738 | Framework-agnostic chat dispatcher & SQLite persistence: `ChatOption`, `ChatMessage`, `save_chat_message()`, `load_chat_messages()`, `clear_chat_messages()`, `dispatch()`. | User question + `ConversationState` -> `(list[ChatMessage], ConversationState)`. | `card`, `followup`, `interpretation`, `pipeline`, `router`, `spec`, lazy `mlops_guardrail`/`knowledge` |

### Application Package (`app/`) — 6 Files

| File | Size / Lines | Purpose & Key Elements | Dependencies |
| :--- | :--- | :--- | :--- |
| `app/__init__.py` | 1 line | Marks `app` as a Python package. | None |
| `app/chat_ui.py` | 593 lines | Persistent chat thread UI: `load_chat_css()`, `short_label()`, `format_provenance_chips()`, `is_example_cached()` (unused), `init_chat_session()`, `handle_user_turn()`, `render_compact_summary()`, `render_chat_page()`. Renders empty-state banner, message stream, targeted `st.pills`, bottom dock + constraint popover (`+`), streaming indicator. | `streamlit`, `siqva.chat`, `siqva.card`, `siqva.followup`, `siqva.gazetteer`, `siqva.llm_parser`, `siqva.spec`, `siqva.streaming` |
| `app/ui.py` | 2065 lines | Streamlit multi-page entrypoint (`ui.py`): Dark CSS styling, sidebar (history from `list_cards()`, navigation buttons, delivery mode selector, MLOps toggle, quick templates), `GRAPH_TYPES` (13 Plot Graph tiles), `open_graph_parameter_modal()`, `open_terminal_settings_modal()`, `_render_pipeline_result()`, and 5 page views (`query`, `plots`, `compare`, `sources`, `mlops`). | `streamlit`, `pandas`, `plotly`, `siqva.*`, `app.chat_ui` |
| `app/assets/chat.css` | 411 lines | Deep Ocean chat CSS styling (900px centered container, avatar framing, wrapping rules, prompt dock positioning, and `[data-testid="stChatInput"] { display: none !important; }`). | Static CSS |
| `app/assets/*.png` | 2 files | `assistant_avatar.png` (`1350 B`, `128x128`) and `user_avatar.png` (`1287 B`, `128x128`). | Static assets |

### Benchmarks (`benchmark/`) & Scripts (`scripts/`)

- **`benchmark/__init__.py`** (1 line): Package marker.
- **`benchmark/run_eval.py`** (255 lines): Evaluates `router.route()` and `parser.parse_detailed()` against `benchmark/questions.jsonl`; computes per-split/per-category accuracy and parser-only latency, emitting `MIN_STATISTICAL_SPLIT_SIZE = 30` warning and `REGRESSION_DISCLAIMER`.
- **`benchmark/run_knowledge_eval.py`** (201 lines): Evaluates `siqva.knowledge.answer()` against `knowledge/questions.jsonl` with `SIQVA_KNOWLEDGE_INCLUDE_UNVERIFIED` toggled both `1` and `0`.
- **Root Utility Scripts (`scripts/`)**:
  - `scripts/build_float_index.py` (231 lines): Streams GDAC `ar_index_global_prof.txt.gz` into `data/float_index.parquet` and `data/float_index.json` (`1997-2026`).
  - `scripts/retrieve_sources.py` (238 lines): Downloads missing references listed in `knowledge/manifest.csv` into `knowledge/sources/` enforcing domain allowlist `ALLOWED_HOSTS`, `MAX_REQUESTS=40`, `MAX_FILE_BYTES=60 MiB`, and `REQUEST_DELAY_SECONDS=5.0`.
  - `scripts/extract_sources.py` (244 lines): Extracts `knowledge/sources/` (`.pdf` via `fitz`/PyMuPDF, `.html` via `bs4`, `.docx` via `zipfile`/`ElementTree`) to `knowledge/text/*.txt` with `=== PAGE N ===` / `=== SECTION: ... ===` markers.
  - `scripts/build_k7_evidence_and_notes.py` (961 lines): Stage K7 script generating the 26 notes in `knowledge/notes/argo_notes.yaml` and 26 audit files in `knowledge/notes/evidence/*.md`.
  - `scripts/build_own_notes.py` (216 lines) & `scripts/build_own_sentences.py` (484 lines): Derive `own_generated.yaml` (Stage K3) and `own_sentences.yaml` (Stage K9) directly from imported `siqva` constants to prevent documentation drift.
  - `scripts/check_knowledge.py` (666 lines): Structural, citation, SHA-256, sentence-count, and quotation audit over `manifest.csv`, `argo_notes.yaml`, `own_sentences.yaml`, `evidence/*.md`, and `knowledge/questions.jsonl`.
  - `scripts/review_note.py` (181 lines) & `scripts/verify_note.py` (737 lines): Human-attestation CLI tools to inspect source context snippets and stamp `verified: true`, `checked_on`, and `verified_by` in YAML/JSON files.
  - `scripts/train_guardrail.py` (147 lines): Trains the TF-IDF + `CalibratedClassifierCV(LinearSVC)` guardrail on `data/guardrail_dataset.jsonl`, logs runs/artifacts to `sqlite:///mlflow.db`, and enforces `macro_f1 >= 0.90` before writing `models/guardrail_prod.joblib` & `models/model_metadata.json`.
  - `scripts/warm_examples.py` (57 lines): Pre-runs all 6 queries from `data/examples.json` via `siqva.pipeline.run()` to warm Parquet caches.
  - `scripts/generate_avatars.py` (58 lines): Procedural Pillow script generating the 128x128 PNG avatars in `app/assets/`.
  - `scripts/ui_check.py` (106 lines): Launches headless Streamlit UI and captures overflow/layout screenshots under `scripts/ui_screens/` (`ui_screens/` does not exist on disk).
- **Review Scripts (`scripts/review/`)**:
  - `scripts/review/bench_baseline.py` (330 lines) & `scripts/review/bench_pipeline.py` (227 lines): Timing and memory (`tracemalloc`, `cProfile`) harnesses comparing the 188-row test fixture against the 59,163-row cache Parquet.

---

## 5. Data

> Security note: `.env` variable values were intentionally redacted and never read or exposed (`OLLAMA_HOST`, `OLLAMA_MODEL`, `RUN_NETWORK_TESTS`, `RUN_OLLAMA_TESTS` keys only; `.env`).

### Data Sources & Delivery Modes
- **Remote Argo Data (`src/siqva/fetcher.py`)**: Accessed via `argopy.DataFetcher(mode=..., src=...)`, defaulting to `src="erddap"` (IFREMER ERDDAP), with three explicit delivery modes (`src/siqva/spec.py`, `src/siqva/qc.py:14–70`):
  - `research` (default): Delayed-mode only (`DATA_MODE == 'D'`), merges adjusted parameters (`*_ADJUSTED`), enforces strict `QC == 1` across `POSITION_QC`, `TIME_QC`, `TEMP_QC`, `PSAL_QC`, `PRES_QC`, and drops `PRES_ERROR >= 20 dbar`.
  - `standard`: Real-time (`R`), adjusted real-time (`A`), and delayed-mode (`D`), merges adjusted fields when available, keeps `QC in [1, 2]`.
  - `expert`: Raw/unadjusted `argopy` output with identity postprocessor (`lambda x: x`), retaining all QC flags `0–9` and separate `*_ADJUSTED` columns.
- **Core Variables Allowed (`src/siqva/spec.py:14–20`)**: `TEMP` (°C), `PSAL` (PSU), `PRES` (dbar), `DOXY` (µmol/kg, used by BGC OMZ profile chart; BGC overall remains post-MVP per `AGENTS.md` §3).
- **Local GDAC Profile Index (`data/raw/ar_index_global_prof.txt.gz` -> `data/float_index.parquet`)**:
  - Raw source header: IFREMER/CORIOLIS GDAC directory, Format `2.0`, `Date of update : 20261110172414`.
  - **Raw file note**: Inspecting `data/raw/ar_index_global_prof.txt.gz` (`35,461,234 B`) hits `EOFError('Compressed file ended before the end-of-stream marker was reached')` after 2,000,118 lines (2,000,110 data rows), matching the build script's tolerant stream reading.
  - Built Parquet (`data/float_index.parquet`, `30,948,942 B`, file mtime `2026-11-15T20:36:13`) & JSON (`data/float_index.json`, `build_date: 2026-11-10T18:20:51.810028Z`): **1,993,067 rows × 9 columns** (`wmo`: int32, `cycle_number`: int32, `cycle`: int32, `latitude`: float32, `longitude`: float32, `date`: datetime64[ns], `ocean`: category, `is_delayed`: bool, `institution`: category), **11,233 unique floats**, date range **1997-07-28 to 2026-11-10**, **7,042 dropped rows**, ocean breakdown **P: 1,117,540 | A: 555,521 | I: 320,006**.

### Preprocessing, Caching, and Local Datasets on Disk
- **Data Hashing & Normalization (`src/siqva/fetcher.py:498–528`)**: Columns sorted alphabetically, floating-point values rounded to 4 decimals, rows sorted by `(PLATFORM_NUMBER, CYCLE_NUMBER, PRES)`, serialized to LF CSV (`float_format="%.4f"`), hashed with SHA-256.
- **Chunk Deduplication (`src/siqva/chunking.py:364–366`)**: Concatenated monthly DataFrames are deduplicated on `(PLATFORM_NUMBER, CYCLE_NUMBER, PRES, TIME)`.
- **Physics Preprocessing (`src/siqva/physics.py:194–273`)**: Normalizes column names to lowercase (`wmo_id`, `cycle`, `pres`, `temp`, `psal`, `lat`, `lon`), filters finite thermodynamic inputs, converts pressure to geometric depth via `-gsw.z_from_p`, sorts by `depth_m` dropping duplicate depths per `(wmo_id, cycle)`, skips profiles with `< 5` observations (`MIN_PROFILE_OBSERVATIONS`) or shallowest depth `> 15.0 m` (`MAX_SURFACE_OBSERVATION_DEPTH_M`).
- **Cached Parquets (`cache/`)**:
  - **23 spec-level `.parquet` + `.json` pairs** totaling **476,274 rows** (sizes `188` to `59,163` rows; largest `5a78b3256b9e...parquet` = `59,163 × 12`, 19 floats, `2022-05-01` to `2022-05-30`, `482,463 B`). Sidecars show fetches made under both `argopy 1.4.0` / `xarray 2025.9.0` (2026-11-07) and `argopy 1.5.0` / `xarray 2026.9.0` (2026-11-11 to 2026-11-15).
  - **44 per-profile caches** (`cache/prof_<wmo>_<cyc>_<mode>_<hash>.parquet`) totaling **17,777 rows**.
  - **`cache/test_idx/float_index.parquet`**: **50,000 rows** (`1,047,013 B`), 322 unique floats, dates `1997-07-28` to `2019-04-01`, built `2026-11-10T18:20:31.573580Z`.
- **SQLite Stores (`data/cards.sqlite`, `data/telemetry.sqlite`, `test_benchmark_card.sqlite`)**:
  - `data/cards.sqlite` (`6,606,848 B`): `query_cards` table has **2,112 rows** (`1,365 research`, `747 standard`; `2026-10-25T14:55:36Z` to `2026-11-17T16:52:50Z`). `chat_messages` table has **1,850 rows** across **665 distinct `session_id`s** (`2026-11-14T16:51:35Z` to `2026-11-17T16:51:22Z`; `919 user/text`, `656 assistant/result`, `109 knowledge`, `65 clarification`, `44 refusal`, `26 text`, `25 options`, `6 error`).
  - `data/telemetry.sqlite` (`53,248 B`): `inference_logs` table has **182 rows** (`2026-11-15T15:07:58Z` to `2026-11-17T16:52:51Z`), **31 flagged** (`DATA_QUERY`: 91, `KNOWLEDGE_QUERY`: 41, `REFUSAL_OUT_OF_SCOPE`: 40, `ADVERSARIAL_INJECTION`: 10).
  - `test_benchmark_card.sqlite` (`20,480 B`): **1 row** (`32c448c8_2acc6e60`, `standard` mode, Arabian Sea 65–70°E / 15–20°N, created `2026-10-31T07:40:14Z`).
- **Curated Corpora & Datasets**:
  - `data/guardrail_dataset.jsonl`: **228 records** (`DATA_QUERY`: 60, `REFUSAL_OUT_OF_SCOPE`: 60, `KNOWLEDGE_QUERY`: 58, `ADVERSARIAL_INJECTION`: 50).
  - `data/examples.json`: **6 seed queries** across Arabian Sea & Bay of Bengal in 2022.
  - `data/glossary.json`: **3 terms** (`MLD`, `TCHP`, `SOFAR`), all currently `verified: false`.
  - `data/knowledge_synonyms.json`: **55 synonym pairs**; `data/refusal_categories.json`: **9 refusal categories**.
  - `knowledge/manifest.csv`: **19 reference sources** (`16 present`, `3 not_retrieved`: `argo-gdac-doi`, `teos10-manual`, `mld-deboyer2004`). Note `knowledge/sources/` actually contains 19 files on disk (`TEOS-10_Manual.pdf`, `Journal of Geophysical Research...de Boyer Montégut...pdf`, plus both `fmars-07-00700.pdf` and duplicate `fmars-07-00700-1.pdf` with identical SHA-256 `5ce8cda8...`).
  - `knowledge/text/`: **16 extracted `.txt` files** (1,775 B to 303,164 B; 260 to 37,652 words).
  - `knowledge/notes/argo_notes.yaml`: **26 notes** (26 `verified: true`, `checked_on: 2026-11-15`), backed by 26 `evidence/*.md` files; `own_sentences.yaml`: **10 notes** (`verified: false`); `own_generated.yaml`: structured constants (not loaded by `knowledge.py`).
  - `knowledge/questions.jsonl`: **73 dev questions** (`20 knowledge`, `18 refuse`, `5 not_in_notes`, `5 data`, `25 meta`); `benchmark/questions.jsonl`: **20 dev questions** (0 `heldout` in either).
  - `tests/fixtures/`: `sample_argo_expert.parquet` (188×26), `sample_argo_standard.parquet` (188×18) — both WMOs `6901996` and `6904128`, `DATA_MODE='D'`, `2022-01-04` to `2022-01-06` — plus `sample_float_index.parquet` (2×5) and `.json`.

---

## 6. Methods and Algorithms

### Parsing, Region Resolution & Guardrail Classification
- **Gazetteer (`src/siqva/gazetteer.py`)**: Defines **9 canonical `KNOWN_REGIONS`** (`Arabian Sea`, `Bay of Bengal`, `Indian Ocean`, `Eastern equatorial Pacific`, `North Atlantic`, `Mediterranean Sea`, NOAA CPC `Nino 1+2`, `Nino 3`, `Nino 3.4` — `Nino 4` omitted to avoid 180° crossing) and **48 `REGION_ALIASES`**. Resolves coordinate strings (`_parse_coordinates()`), exact canonical/alias matches, or `rapidfuzz` fuzzy matches with default `threshold = 75.0` and `ambiguity_margin = 5.0` guarded by `_is_candidate_compatible()` (`resolve_region()`). `"Pacific Ocean"` alone triggers a dedicated clarification suggesting Pacific sub-regions (`gazetteer.py`).
- **Rule Parser (`src/siqva/rules_parser.py`)**: Extracts dates (explicit years/ranges, month-year, month ranges, ISO dates, numeric `past/last N ...`, `since <date>`), variables (`_VARIABLE_SYNONYMS`; `"sst"` is explicitly rejected with subsurface clarification in `parser.py:198–200`; `"depth"` never maps to `PRES`), modes (`research` default unless explicit phrases like `"real-time"` or `"raw data"` match), depth ranges (`0–2000` dbar), and `13` intents (`_extract_intent()`, preferring specific physics/diagram intents over generic `PROFILE`, and `TS_ISOPYCNAL` over `TS`). Future dates, ambiguous unquantified relative dates (`"recent"`, `"last year"`), and bare months without years produce `ambiguous` markers rather than guesses (`rules_parser.py`).
- **Hybrid LLM Fallback (`src/siqva/parser.py`, `src/siqva/llm_parser.py`)**: Rules-resolved fields are never overwritten (`parser.py:230–266`). `OpenAICompatibleClient` executes **at most 1 JSON completion call per query** for missing fields only (`build_missing_fields_schema()`); `OllamaClient` executes sequential single-field JSON calls when configured. Enforces `MAX_QUESTION_LENGTH = 500`, `LLM_TIMEOUT_SECONDS = 10.0`, circuit breaker (`CIRCUIT_BREAKER_FAILURES = 3` -> `60.0s` cooldown), `SESSION_CALL_LIMIT_PER_HOUR = 20`, and `DEFAULT_DAILY_CAP = 500` (`data/llm_usage.json`).
- **Auto-Enriched Physics Variables (`src/siqva/spec.py:155–189`)**: `QuerySpec.ensure_physics_variables()` automatically injects `PRES`, `PSAL`, and `TEMP` whenever `intent` is `thermocline`, `tchp`, `acoustic`, `buoyancy`, or `ts_isopycnal`.
- **In-Domain Gate (`src/siqva/router.py:23–108`)**: `has_domain_signal()` requires an explicit location, follow-up phrase, short token (`SHORT_DOMAIN_TOKENS_REGEX`), exact keyword (`DOMAIN_KEYWORDS_5PLUS`), or `rapidfuzz.fuzz.ratio >= 85` (`DOMAIN_FUZZY_THRESHOLD`) on >=5-character words; otherwise `chat.dispatch()` emits Category 5 refusal (`chat.py:585–590`).
- **MLOps Guardrail Classifier (`scripts/train_guardrail.py:75–116`, `src/siqva/mlops_guardrail.py:103–174`)**:
  - `Pipeline([('features', FeatureUnion([('word', TfidfVectorizer(ngram_range=(1,2), max_features=3000)), ('char', TfidfVectorizer(analyzer='char_wb', ngram_range=(3,5), max_features=3000))])), ('clf', CalibratedClassifierCV(LinearSVC(C=1.0, random_state=42), cv=3))])`.
  - Trained on an 80/20 stratified split (`random_state=42`); promotion requires `macro_f1 >= 0.90`.
  - At inference (`predict_and_log()`), OOV ratio = $1 - (\text{known word tokens} / \text{tokens > 2 chars})$. Queries with `confidence < 0.70` or `oov_ratio > 0.65` set `flagged_for_review = 1` and return `label = "FALLBACK_TO_RULES"` (`mlops_guardrail.py:143, 168`).

### Validation, Planning, Chunking, Caching & Sampling
- **Structure & Size Validator (`src/siqva/validator.py:12–236`)**:
  - Rejects `lon_min > lon_max` unless `allow_antimeridian=True` (used by `planner.py`). Enforces `0 <= min_depth <= max_depth <= MAX_DEPTH_DBAR (2000.0)` and `start <= end`.
  - Geometric cost formula (`validator.py:198–203`): $\text{area} = (\text{lon\_max} - \text{lon\_min})(\text{lat\_max} - \text{lat\_min})$, $\text{days} = \max(1, (\text{end}-\text{start}).\text{days})$, $\text{depth\_span} = \max(1.0, \text{max\_depth} - \text{min\_depth})$, $\text{cost} = \text{area} \times \text{days} \times (\text{depth\_span} / 500.0)$, capped at `DEFAULT_MAX_REQUEST_SIZE = 15,000.0` (can be disabled with `SIQVA_DISABLE_SIZE_GUARDRAIL=1`).
- **Capability-Driven Planner (`src/siqva/planner.py`, `src/siqva/capabilities.py`)**:
  - `map` -> `METADATA` (index-only, `default_depth=None`).
  - `hovmoller`, `climatology` (0–500 dbar), `drift` (0–20 dbar) -> `FULL_REQUIRED` (`REFUSE` if antimeridian, basin, or above limits).
  - Remaining 9 intents (`profile`, `ts`, `trend`, `thermocline`, `tchp`, `acoustic` [0–2000 dbar], `buoyancy`, `ts_isopycnal`, `omz`) -> `SAMPLE_OK`.
  - Estimates rows as `profile_count * depth_span * DEFAULT_LEVELS_PER_DBAR (2.0)`. If `<= DEFAULT_MAX_FULL_ROWS (60,000)` -> `PlanKind.FULL`; if chunkable (`<= DEFAULT_MAX_CHUNKS (24)` months, each chunk `<= 60,000` rows, total `<= DEFAULT_MAX_TOTAL_ROWS (3,000,000)`) -> `PlanKind.CHUNKED`; else `PlanKind.SAMPLE` (or `REFUSE` for `FULL_REQUIRED`) with up to 3 `PlanOption`s.
- **Deterministic Stratified Profile Sampling (`src/siqva/floatindex.py:30–32, 73–78, 289–515`)**:
  - Supports `SAMPLE_DEFAULT = 12`, `SAMPLE_STEPS = (12, 24, 48)`, `SAMPLE_MAX = 50`.
  - Seed is deterministically derived from `sha256(f"{fetch_key}:{build_date}")[:16]` (`compute_sample_seed()`).
  - Divides candidates (`delayed_only=True` for `research`) into $n_t \approx \sqrt{n}$, $n_{\text{lat}}$, $n_{\text{lon}}$ space-time bins (handling antimeridian longitude wrapping `(lon % 360)`), shuffles bin order with `random.Random(seed)`, and picks Round-Robin across bins prioritizing distinct `wmo` IDs (`min wmo_pick_counts`).
- **Cache Expiry (`src/siqva/fetcher.py:34–35, 534–573`)**: `research` caches remain valid for `90 days` provided `metadata.argopy_version == installed argopy.__version__`; `standard` and `expert` caches expire after `7 days`.

### Physical Oceanography & Numerical Methods
- **TEOS-10 Engine (`src/siqva/physics.py:23–40, 214–364`)**:
  - Converts inputs via `gsw`: $\text{depth\_m} = -\text{z\_from\_p}(p, \text{lat})$, Absolute Salinity $S_A = \text{SA\_from\_SP}(S_P, p, \text{lon}, \text{lat})$, Conservative Temperature $\Theta = \text{CT\_from\_t}(S_A, t, p)$, $\sigma_0 = \text{sigma0}(S_A, \Theta)$, density $\rho = \text{rho}(S_A, \Theta, p)$, sound speed $c = \text{sound\_speed}(S_A, \Theta, p)$, with $c_{p0} = 3991.86795711963\text{ J/(kg}\cdot\text{K)}$.
  - **Thermocline (`Intent.THERMOCLINE`)**: Reference depth `10.0 m` (or `z_m[0]` if deeper); MLD = first crossing where density increases past $\sigma_0 \ge \sigma_{0,\text{ref}} + 0.03\text{ kg/m}^3$ (`_first_upward_crossing`); ILD = first crossing where temperature decreases past $T \le T_{\text{ref}} - 0.2\ ^\circ\text{C}$ (`_first_downward_crossing`); BLT = $\max(0.0, \text{ILD} - \text{MLD})$ rounded to 0.1 m; $Z_{20}$ = first downward crossing of $20\ ^\circ\text{C}$ (if surface $T \ge 20\ ^\circ\text{C}$).
  - **Tropical Cyclone Heat Potential (`Intent.TCHP`)**: Requires surface $T > 26\ ^\circ\text{C}$; integrates $\text{TCHP} = \max(0, \int_0^{Z_{26}} \rho\, c_{p0}\, (T(z) - 26)\, dz / 10^7)$ via NumPy trapezoidal rule (`np.trapezoid`/`trapz`) in $\text{kJ/cm}^2$.
  - **Acoustics (`Intent.ACOUSTIC`)**: Sonic Layer Depth (SLD) = depth of maximum sound speed within $\le \max(\min(300, Z_{20}), 30)\text{ m}$ (`sld_is_surface=True` if index 0); SOFAR channel axis = depth of global minimum sound speed requiring `max_depth >= 1000.0 m`, $\ge 3$ samples (`MIN_SAMPLES_EACH_SIDE`) on both sides, and higher sound speeds both above and below.
- **Extended Plot Calculations (`src/siqva/plots.py`)**:
  - `_stratified_sample_observations()`: Downsamples scatter plots above `MAX_PLOT_OBSERVATIONS = 5000` proportionally across profiles (`plots.py:29–78`).
  - `plot_stability_buoyancy()`: Uses GSW Brunt-Väisälä frequency squared ($N^2$, $\times 10^{-4}\text{ s}^{-2}$).
  - `plot_bgc_omz_profile()`: Annotates hypoxic ($< 60\ \mu\text{mol/kg}$) and severe/suboxic OMZ ($< 20\ \mu\text{mol/kg}$) thresholds (`plots.py:1656–1657`).
  - `plot_regional_climatology_envelope()`: Bins depths by 10 dbar steps for mean $\pm 1\sigma$; suppresses mean/envelope curves when `is_sample=True` (`plots.py:1491–1530`).
  - `plot_float_drift_velocity()`: Computes consecutive surfacing distances via `gsw.distance` (fallback haversine $R=6,371,000\text{ m}$), drift speed in $\text{cm/s}$, and overlays a `25.0 cm/s` high-current/eddy entrainment line (`plots.py:1863–1915`).
- **Deterministic Operations, Comparisons & Analysis (`analyzer.py`, `operations.py`, `comparison.py`)**:
  - `analyze()` computes variable min/mean/max and `0–100`, `100–500`, `500–2000` dbar depth bins (suppressed when `is_sample=True`).
  - `execute()` supports depth filtering, `MONTH`/`YEAR`/`DAY` grouping, `mean`, `median`, `min`, `max`, `std` (`ddof=1`), `count`, and `anomaly` (mean minus baseline), rounding scalars to 4 decimals and formatting to 2 decimals in templated sentences (`operations.py:139–235`).

### Grounded Knowledge Retrieval & Streaming
- **Okapi BM25 Knowledge Engine (`src/siqva/knowledge.py:41–43, 436–536, 713–855`)**:
  - Parameters: $k_1 = 1.5$, $b = 0.75$. Field term weights: `id = 3.0`, `aliases = 3.0`, `question_examples = 2.5`, `answer = 1.0`. Normalization includes Unicode NFKD folding, stop-word filtering preserving key acronyms (`PRESERVE_WORDS`), suffix stemming (`light_stem`), and synonym expansion (`knowledge_synonyms.json`).
  - Direct phrase boosts: `+2.5` for exact/substring alias match, `+1.5` for exact/substring `question_examples` match.
  - Acceptance thresholds: `BM25_SCORE_THRESHOLD = 1.0`, `MATCHED_QUERY_RATIO_THRESHOLD = 0.4`. Disambiguates if runner-up relative margin `< CLOSE_MARGIN_THRESHOLD (0.15)`.
  - Production default serves **only** `verified: true` notes; `SIQVA_KNOWLEDGE_INCLUDE_UNVERIFIED=1` unlocks unverified notes prefixed `[Unverified note]`.
- **Streaming Pacing (`src/siqva/streaming.py:18–93`)**: Preserves code fences, inline code, links, and table rows intact; paces yield delays at `40.0` words/s bounded between `400.0 ms` min and `2.0 s` max.
- **Benchmark Evaluators (`benchmark/run_eval.py`, `benchmark/run_knowledge_eval.py`)**: Require `MIN_STATISTICAL_SPLIT_SIZE = 30` before suppressing small-sample warnings.

---

## 7. Results and Outputs

### Outputs Produced by SIQVA
1. **Interactive Web Interface & Plots (`app/ui.py`, `app/chat_ui.py`, `src/siqva/plots.py`)**: Persistent multi-turn chat cards, `"Understood as"` provenance chips, compact history toggles, Data Mode/QC notices, warning banners, downloadable/copyable Python reproduction scripts, and up to 13 Deep Ocean Plotly chart types.
2. **Persistence Artifacts (`src/siqva/card.py`, `src/siqva/chat.py`, `src/siqva/fetcher.py`, `src/siqva/mlops_guardrail.py`)**:
   - `data/cards.sqlite` (`query_cards` & `chat_messages`), `cache/*.parquet` & `.json`, `data/telemetry.sqlite`, and rotating runtime errors in `logs/siqva.log`.
   - Note: Each `QueryCard` wraps a frozen `QuerySpec` (`spec.py:116`), and the local `data/cards.sqlite` (`2,112` cards; `1,850` messages across `665` sessions) and `data/telemetry.sqlite` (`182` rows) stores show active execution up through `2026-11-17T22:22:51` local mtime.

### Exact Results Found in Saved Outputs & Metadata
All figures below are copied verbatim from saved repository artifacts without recomputation:

1. **Guardrail Model Evaluation (`models/model_metadata.json`, `trained_at: 2026-11-15T10:00:11Z`)**:
   - Dataset SHA-256 (`dataset_version`): `"96fc67c845a7"`, `samples: 228` (46 held-out test support).
   - **Accuracy**: `0.97826` (`97.83%`); **Macro F1**: `0.9791`; **Weighted F1**: `0.9782`; **Train Time**: `188.88 ms`; **Inference Latency**: `0.5132 ms/query`.
   - Per-class test metrics:
     - `ADVERSARIAL_INJECTION` (support `10`): precision `1.000`, recall `1.000`, F1 `1.000`.
     - `DATA_QUERY` (support `12`): precision `0.9231`, recall `1.000`, F1 `0.9600`.
     - `KNOWLEDGE_QUERY` (support `12`): precision `1.000`, recall `1.000`, F1 `1.000`.
     - `REFUSAL_OUT_OF_SCOPE` (support `12`): precision `1.000`, recall `0.9167`, F1 `0.9565`.

2. **Observed Runtime Telemetry (`data/telemetry.sqlite`, 182 rows from `2026-11-15` to `2026-11-17`)**:
   - `DATA_QUERY`: 91 queries, mean confidence `0.9292`, mean OOV `0.0171`, mean latency `1.9584 ms`, `6` flagged.
   - `KNOWLEDGE_QUERY`: 41 queries, mean confidence `0.9217`, mean OOV `0.0888`, mean latency `2.3554 ms`, `6` flagged.
   - `REFUSAL_OUT_OF_SCOPE`: 40 queries, mean confidence `0.8026`, mean OOV `0.3479`, mean latency `1.8740 ms`, `16` flagged.
   - `ADVERSARIAL_INJECTION`: 10 queries, mean confidence `0.8230`, mean OOV `0.1500`, mean latency `1.8469 ms`, `3` flagged.
   - Total flagged for active-learning review: `31 / 182` (`17.03%`).

3. **Pipeline & Rendering Performance Baseline (`scripts/review/bench_baseline_out.txt`, mtime `2026-11-11T18:31:14`, Python 3.11.0)**:
   - **Fixture (`sample_argo_standard.parquet`: 188 rows, 18 cols, 2 floats)**:
     - Rules parse (warm median): `2.25 ms`; Spec validation: `0.00 ms`; Parquet load: `2.77 ms`; QC Audit: `1.63 ms`; Analyze: `2.62 ms`; Physics (all intents): `3.91 ms`; Card build: `0.14 ms`; SQLite save: `17.91 ms`; History restore: `0.14 ms`; **Total `pipeline.run` (mocked fetch)**: cold `63.41 ms`, warm median `56.09 ms`; **Peak memory**: `1.16 MB` (`1.00 MB` current).
   - **Largest Cache Parquet (`5a78b325...parquet`: 59,163 rows, 12 cols, 19 floats)**:
     - Parquet load: `5.50 ms` warm; Analyze: `26.51 ms`; Physics (all intents): `164.91 ms` warm (`161.12 ms` cold); Plot Map: `39.21 ms`; Plot Profile (`4,933` pts after cap): `114.13 ms` (`69.60 KB` JSON); Plot T-S (`59,163` pts — **un-downsampled** in `plot_ts_diagram` vs capped profile): `14.54 ms` (`960.10 KB` JSON); Plot Thermocline/TCHP/Acoustic: `42.59 ms` / `35.56 ms` / `31.94 ms`; History restore: `99.29 ms` warm; **Total `pipeline.run` (mocked fetch)**: cold `231.58 ms`, warm median `203.05 ms`; **Peak memory**: `33.41 MB` (`11.80 MB` current).

4. **Saved Pytest & Verification Logs (`scripts/review/*`, `logs/siqva.log`)**:
   - `scripts/review/pytest_out.txt` (mtime `2026-11-15T20:36:13`): `473 passed, 4 skipped, 1 warning in 37.52s` (4 skipped = live ERDDAP/Ollama tests; warning = `gsw\stability.py:86 RuntimeWarning: divide by zero` in `tests/test_plots.py::test_stability_buoyancy`). *Stale relative to Nov 15 PR #25 and Nov 16–17 commits.*
   - `scripts/review/f4_test_out.txt` (Nov 11): `13 failed, 13 passed in 0.76s` (`TypeError: build_card() got an unexpected keyword argument 'chunks'`); fixed the same day in `scripts/review/f4_test2.txt`: `26 passed in 0.13s`.
   - `scripts/review/smoke_test_out.txt` (Nov 11): `test_ui_starts_without_exception PASSED`, while `test_ui_runs_rules_only_query_against_mock_fetcher` timed out at `15s` inside `argopy.stores.filesystems.new_fs` HTTP loop initialization.
   - `logs/siqva.log` (2,108 lines, `2026-11-11` to `2026-11-17`): Predominantly captures intentional fault-injection runs from pytest (`48x` `AnalysisResult` MagicMock validation failures, `36x` `Simulated parser explosion`, `32x` `Simulated SQLite write/lock error`, `7x+` `DummyFetcher() takes no arguments`), plus Nov 11 transient dev errors later resolved (`KNOWN_REGIONS` `NameError` in `rules_parser.py`, `PlanDecision` `'n_available'` `AttributeError` in `fetcher.py`).

*(No saved output file exists in the repository for `benchmark/run_eval.py` or `benchmark/run_knowledge_eval.py`, so no accuracy score is claimed here.)*

---

## 8. Technology Stack

### Languages, Libraries, and Environment Drift
- **Language & Runtime**: Python 3.11+ (`AGENTS.md` §4, `.venv/pyvenv.cfg`: CPython `3.11.0`, virtual environment created with `uv 0.12.17`).
- **Core Stack Comparison (`requirements.txt` vs `.venv`)**:

| Library / Tool | `requirements.txt` Spec | `.venv` Installed | Role in SIQVA |
| :--- | :--- | :--- | :--- |
| `streamlit` | `==1.57.0` | `1.64.0` | Multi-page Web UI, chat widgets, dialogs, `AppTest` |
| `argopy` | `==1.5.0` | `1.4.0` | Argo ERDDAP/GDAC data & index access + QC postprocessing |
| `xarray` | `==2026.9.0` | `2025.9.0` | Multidimensional NetCDF/Argo dataset structure for `argopy` |
| `pandas` | `==2.3.3` | `2.3.3` | Tabular manipulation, grouping, chunk assembly |
| `pyarrow` | `==23.0.1` | `25.0.1` | Parquet cache & float index serialization/reading |
| `plotly` | `==7.1.0` | `7.1.0` | Interactive Deep Ocean plots & Scattergeo maps |
| `gsw` | `==3.6.23` | `3.6.23` | TEOS-10 thermodynamic, density, sound-speed, and distance math |
| `pydantic` | `==2.12.5` | `2.13.5` | Strict schema validation (`QuerySpec`, cards, results) |
| `dateparser` | `==1.4.3` | `1.4.3` | Natural-language date parsing |
| `rapidfuzz` | `==3.14.6` | `3.14.6` | Fuzzy region, glossary, and in-domain gate matching |
| `ollama` | `==0.6.3` | `0.6.3` | Local LLM client wrapper (optional) |
| `pyyaml` | `>=6.0.0` | `6.0.3` | Loading YAML knowledge note files |
| `requests` | `>=2.31.0` | `2.34.2` | Hosted `openai_compatible` LLM HTTP calls & source retrieval |
| `joblib` | `>=1.3.0` | `1.6.0` | Loading `models/guardrail_prod.joblib` |
| `scikit-learn` | `>=1.3.0` | `1.9.1` | TF-IDF Vectorizer + `CalibratedClassifierCV(LinearSVC)` |
| `pytest` | `==9.1.1` | `9.1.1` | Unit, integration, AST, and UI `AppTest` runner |
| `pillow` | *(not listed)* | `12.3.0` | Used by `scripts/generate_avatars.py` |
| `mlflow` | *(not listed)* | `<NOT INSTALLED>` | Required at import time by `scripts/train_guardrail.py` |
| `PyMuPDF` (`fitz`) | *(not listed)* | `<NOT INSTALLED>` | Required at import time by `scripts/extract_sources.py` |
| `beautifulsoup4` | *(not listed)* | `<NOT INSTALLED>` | Required at import time by `scripts/extract_sources.py` |

- **Databases & Configs**: SQLite (`sqlite3` stdlib for `cards.sqlite` and `telemetry.sqlite`), `.streamlit/config.toml` (dark theme `#090C10` canvas, `#0F141C` secondary, `#38BDF8` accent), `.devcontainer/devcontainer.json` (Debian `1-3.11-bookworm` container forwarding port `8501`).

### Setup & Run Commands (`README.md` §3, `MLOPS.md` §1)

```powershell
# 1. Create and activate Python 3.11+ virtual environment (Windows PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Optional environment config (copy .env.example to .env; defaults to rules-only if unset)
# Set SIQVA_LLM_BACKEND=none | ollama | openai_compatible, SIQVA_ADMIN=1 (for MLOps admin)

# 3. Launch Streamlit application
streamlit run app/ui.py

# 4. Run offline automated test suite (requires pytest.ini pythonpath = src .)
pytest -q

# 5. Run regression parser & knowledge evaluation harnesses
python benchmark/run_eval.py
python benchmark/run_knowledge_eval.py

# 6. Pre-warm starter example Parquet caches (network) or retrain guardrail (requires mlflow)
python scripts/warm_examples.py
python scripts/train_guardrail.py
```

---

## 9. Testing and Quality

### Test Suite Inventory
- **Scope (`pytest.ini`, `tests/`)**: **54 `test_*.py` modules** plus `tests/conftest.py` and 4 fixtures (`59` files total) containing **457 `def test_*` functions** (note actual parametrized collection totaled `477` items — `473 passed, 4 skipped` — in `scripts/review/pytest_out.txt`).
- **Offline Safety Guard (`tests/conftest.py`)**: Autouse fixture blocks unmocked network calls (`RUN_NETWORK_TESTS=0` default) and Ollama calls (`RUN_OLLAMA_TESTS=0` default) unless explicitly opted in.
- **Coverage by Area**:
  - *Core Spec, Validation & Planning*: `test_spec.py` (10), `test_validator.py` (10), `test_capabilities.py` (4), `test_planner.py` (11), `test_gazetteer.py` (11).
  - *Parsing & Routing*: `test_rules_parser.py` (37), `test_parser.py` (17), `test_llm_parser.py` (7), `test_hosted_llm.py` (17), `test_interpretation.py` (3), `test_router.py` (14), `test_domain_gate.py` (11), `test_followup.py` (10), `test_seven_questions.py` (7).
  - *Fetching, Index, Chunking, QC & Sampling*: `test_fetcher.py` (24), `test_offline_fetcher_guard.py` (5), `test_float_index.py` (10), `test_sampling_selection.py` (14), `test_sampling_fetch.py` (7), `test_chunking.py` (12), `test_qc.py` (6), `test_metadata_overview.py` (6), `test_s0_wall_clock.py` (4).
  - *Physics, Analysis, Plots & Reproducibility*: `test_analyzer.py` (4), `test_operations.py` (6), `test_comparison.py` (6), `test_physics.py` (10), `test_physics_honesty.py` (5), `test_plots.py` (16), `test_plot_size.py` (5), `test_card.py` (14), `test_history_reload.py` (3), `test_script_reproducibility.py` (2), `test_pipeline.py` (4), `test_pipeline_safety_net.py` (2), `test_safety_checks.py` (3), `test_cold_start.py` (4), `test_imports.py` (1), `test_benchmark.py` (3).
  - *Knowledge, Glossary & Verification*: `test_glossary.py` (8), `test_knowledge.py` (14), `test_own_notes.py` (6), `test_verify_note.py` (12), `test_extract_sources.py` (2).
  - *Chat, UI, Key Safety & MLOps*: `test_chat.py` (11), `test_chat_app.py` (7), `test_chat_knowledge.py` (9), `test_c1_duplicate_id.py` (5), `test_key_completeness.py` (3 AST static key checks), `test_streaming.py` (8), `test_mlops_gate.py` (5), `test_ui.py` (2), `test_ui_chat.py` (9), `test_ui_smoke.py` (11).

### Coverage Gaps & Quality Observations
1. **Stale Saved Test Output & Broken Admin-Gate Regression**: `scripts/review/pytest_out.txt` (`2026-11-15T20:36:13`) predates PR #25's final merge and both `2026-11-16` / `2026-11-17` UI commits (`27220f93`, `6b263931`). Commit `6b263931` unconditionally exposed `nav_mlops_btn` and `sidebar_guardrail_toggle` in `app/ui.py:1525–1551`, directly contradicting the assertions in `tests/test_ui_chat.py:250–286` (verified via code cross-reference; live pytest was not executed in this documentation task).
2. **Developer-Only Benchmarks**: Both `benchmark/questions.jsonl` (20 questions) and `knowledge/questions.jsonl` (73 questions) contain **only `split: "dev"`** entries — below the statistical sample floor (`MIN_STATISTICAL_SPLIT_SIZE = 30`) for `benchmark/questions.jsonl`, with zero independent `"heldout"` questions.
3. **Unexercised Optional Paths Under Default CI**: Network (`ERDDAP`), `Ollama`, and live `openai_compatible` branches stay skipped unless env flags/credentials are provided; `train_guardrail.py` & `extract_sources.py` cannot be imported in `.venv` because `mlflow`, `PyMuPDF`, and `beautifulsoup4` are not installed.

---

## 10. Contributors and History

From `git log` (166 total commits, **2026-09-22 to 2026-11-17**, 57 annotated tags):

- **Sagar Gowda H (`sagargowdas018@gmail.com`) — 155 commits**: Authored core pipeline architecture (`spec`, `validator`, `gazetteer`, `rules_parser`, `parser`, `llm_parser`, `fetcher`, `floatindex`, `chunking`, `qc`, `analyzer`, `operations`, `comparison`, `glossary`, `router`, `followup`, `knowledge`, `chat`, `streaming`, `card`, `pipeline`), all 54 test files, evaluation benchmarks, knowledge-base pipeline (`K0–K10`, `V1a`, `R1a–R1b`), and documentation.
- **Sangeen (`sangeensingh2006@gmail.com`) — 11 commits**: Built the TEOS-10 ocean physics engine (`physics.py`), extended visualization templates in `plots.py`, multiple UI overhauls (`Oceanic Retro-Terminal`, Plot Graph mode cards, Deep Ocean layout/popovers), and the MLOps guardrail/telemetry stack (`mlops_guardrail.py`, `scripts/train_guardrail.py`, `data/guardrail_dataset.jsonl`, `MLOPS.md`).

### Major Chronological Milestones

| Date | Tags / Commits | Milestone |
| :--- | :--- | :--- |
| **2026-09-22 – 10-04** | `00f2ac7b` .. `ccb1971f` | Initial repo setup, early live Argo fetcher prototype, Bioluminescent UI & legacy Supabase exploration. |
| **2026-10-25 – 10-26** | `9bf3ddf9`, `pre-siqva-rename`, `79953dfc`, `a82d5927` | Rebuilt modular architecture (removed Supabase legacy); integrated TEOS-10 ocean physics (`MLD`, `BLT`, `Z20`, `TCHP`, `acoustics`); renamed prototype (`ArgoCard` -> `SIQVA`). |
| **2026-10-31** | `ce921b25`, `ad9c0416..7168f632`, `799670e2` | Formalized `siqva` package rename; on-demand physics fixes; crash safety (SQLite closing, HTML escaping, fast Ollama probe); retro-terminal UI overhaul. |
| **2026-11-02 – 11-07** | `done-Q1..Q14`, `done-FIX1..FIX4`, `3e5990f5` | Implemented Q1–Q14 backlog: month chunking, operations, router, follow-ups, glossary, comparisons, history reload, benchmarks, and 6 extended oceanographic plots; removed biased water-mass classifier. |
| **2026-11-08 – 11-09** | `v0.9` (`ba4d149a`) | Release `v0.9`: minimalist dark UI overhaul, multi-year query support, modal fixes. |
| **2026-11-10 – 11-11** | `done-F1..F3`, `done-S0..S10`, `done-LLM1` | F1–F3 audit fixes (interior SOFAR, scatter downsampling, network guards); S0–S10 local `float_index.parquet` metadata & deterministic stratified sampling; hosted OpenAI-compatible 1-call LLM backend & DevContainer. |
| **2026-11-14** | `done-K0..K10` | Retrieved & extracted 16 sources; authored & audited 26 grounded Argo/TEOS-10 notes + 26 evidence files, 10 `own_sentences` notes, `scope.md`, and 73 knowledge eval questions. |
| **2026-11-14 – 11-15** | `done-R1a/b`, `done-V1a/b`, `done-C1`, `done-U1..U3` | Built zero-LLM BM25 knowledge engine & Sources page; attested 26 notes (`verified: true`); built persistent SQLite chat (`chat.py`, `chat_ui.py`), word streaming, in-domain `rapidfuzz` gate, and `SIQVA_ADMIN` gating (`U3-6`). |
| **2026-11-15 – 11-17** | `e5cb9dd9`, `7d32aa88`, `27220f93`, `6b263931` | Added TF-IDF/LinearSVC MLOps guardrail & `telemetry.sqlite` (`e5cb9dd9`); updated `requirements.txt` (`7d32aa88`); refined Deep Ocean chat dock/popover layout & cleaned legacy UI (`27220f93`); added sidebar MLOps toggle & nav button (`6b263931`). |

---

## 11. Limitations, Known Issues, and Discrepancies

### Documented Scope & Domain Limitations (`AGENTS.md` §3, `README.md` §6)
1. **Antimeridian Rejections (`180°` Meridian)**: `validate_structure(..., allow_antimeridian=False)` in `src/siqva/validator.py:115–119` rejects bounding boxes with `lon_min > lon_max` (`Nino 4` is omitted from `KNOWN_REGIONS` in `gazetteer.py`; `planner.py` only permits antimeridian queries for `METADATA` or `SAMPLE_OK`).
2. **Core Argo Bounds & No Forecasting**: `MAX_DEPTH_DBAR = 2000.0` excludes Deep Argo (`>2000 dbar`), and full BGC Argo / forecasts / offline-only / multi-user auth are explicitly out of scope (`AGENTS.md` §3). Note `Intent.OMZ` plots `DOXY` if present in fetched data (`plots.py:1649–1772`), even though BGC is marked post-MVP.
3. **Unverified Entries Remaining (`knowledge/notes/own_sentences.yaml`, `data/glossary.json`)**: All **26 notes** in `argo_notes.yaml` are `verified: true`, whereas all **10 notes** in `own_sentences.yaml` and all **3 definitions** (`MLD`, `TCHP`, `SOFAR`) in `data/glossary.json` remain `verified: false` — so production knowledge/glossary queries reject them until verified (`knowledge.py:798`, `glossary.py:120–129`).
4. **English-Only Scope**: Non-English starters trigger a static English-only refusal (`knowledge.py:637–674, 778–785`).

### Verified Code Bugs, Regressions, and Dead Paths
1. **MLOps Admin Gating Regression (`app/ui.py:1474, 1525–1527, 1546–1551`)**: Commit `6b263931` assigns `is_admin = os.environ.get("SIQVA_ADMIN", "0").strip() == "1"` at line 1474 and never checks it, rendering `nav_mlops_btn` and `sidebar_guardrail_toggle` unconditionally. This violates `AGENTS.md` §6 and breaks the assertions in `tests/test_ui_chat.py:250–286`.
2. **Unused `depth_override` & Dead Helper in Chat UI (`app/chat_ui.py:119–132, 179–221, 531–535`)**: The `+` constraint popover in `chat_ui.py` computes `d_over = DepthRange(...)` and passes `depth_override=d_over` to `handle_user_turn()`, which never forwards or applies `depth_override` to `dispatch()`. Additionally, `is_example_cached()` (`chat_ui.py:119`) is unused in `app/chat_ui.py` after the starter pill gallery (`quick_starter_*`) was removed from the empty state, even though `tests/test_ui_chat.py:140` checks for `quick_starter_` buttons. `[data-testid="stChatInput"]` is hidden with `display: none !important;` in `app/assets/chat.css:408–411`.
3. **Overwritten Parameter & Broken Basin Script Generation in `src/siqva/card.py`**:
   - Line `138` of `build_card()` executes `chunks: Optional[list[str]] = None`, immediately overwriting the `chunks` parameter passed at line `107`.
   - When `spec.basin` is set or `spec.region is None`, `generate_script()` (`card.py:258–267`) emits `from siqva.sampler import fetch_sample` (a non-existent module; `fetch_sample` lives in `siqva.fetcher`) and calls `index.sample_profiles(...)` (a non-existent method; `FloatIndex` exposes `select_sample()`).
   - `restore_card_result()` (`card.py:502–590`) only reconstructs the 6 core plot types (`map`, `profile`, `ts`, `thermocline`, `tchp`, `acoustic`), silently omitting figures for `hovmoller`, `buoyancy`, `ts_isopycnal`, `climatology`, `omz`, and `drift` when restoring from history or old chat turns.
4. **Compare Runs Regression (`app/ui.py:1865–1891`)**: Compare Runs calls `run_spec(card_a.spec, ...)` directly without honoring `PlanKind.SAMPLE` constraints (a S9 rule overwritten in commit `27220f93`), and only checks `["profile", "thermocline", "tchp", "acoustic", "ts", "map"]` before falling back to `next(iter(res_a.figures))` (which selects `"map"` rather than an extended chart).
5. **Dual Knowledge Intent Routing Mismatch (`src/siqva/chat.py:596` vs `src/siqva/knowledge.py:644–661`)**: Conceptual questions like `"how does MLD work?"` hit `chat.py` -> `knowledge.answer()`, whereas `knowledge.py:is_data_query()` checks keywords like `"temperature"` / `"profile"` + region and may route or classify differently from `router.py` if mixed keywords appear.
6. **Manifest vs Local Files & Documentation Mismatches**:
   - `MLOPS.md:28` claims `models/guardrail_prod.joblib` is `150 KB`, whereas on disk it is `604,193 B` (~`590 KB`).
   - `knowledge/manifest.csv` marks `teos10-manual` and `mld-deboyer2004` as `not_retrieved`, yet `TEOS-10_Manual.pdf` and `Journal of Geophysical Research Oceans - 2004 - de Boyer Montégut...pdf` exist on disk in `knowledge/sources/`, alongside duplicate PDFs `fmars-07-00700.pdf` and `fmars-07-00700-1.pdf` (`13,216,623 B`, identical SHA-256).
   - No `TODO`, `FIXME`, `XXX`, or `HACK` comments were found anywhere across scanned non-generated Python, Markdown, CSS, or config files.

---

## 12. Open Questions / Uncertainties

1. **Current Test Suite Health (`tests/`)**: Because this task was strictly read-only analysis and created only `PROJECT_SUMMARY.md`, `pytest` was not executed against the `HEAD` state (`6b263931`). Given that `scripts/review/pytest_out.txt` dates from `2026-11-15` (before PR #25 and commits `27220f93` & `6b263931`) and `app/ui.py` / `app/chat_ui.py` show visible divergences from `tests/test_ui_chat.py` (MLOps visibility & removed `quick_starter_` buttons), it is **unverified** how many of the 457 test functions currently pass or fail on `HEAD`.
2. **Actual Benchmark & Knowledge Eval Scores**: Neither `benchmark/run_eval.py` nor `benchmark/run_knowledge_eval.py` has saved output files checked into the repository; exact routing accuracy, parser field extraction percentages, and BM25 retrieval accuracy are therefore unverified in saved artifacts.
3. **Live External Backends (ERDDAP, Ollama, OpenAI-Compatible APIs)**: No live network tests (`RUN_NETWORK_TESTS=0`) or live LLM calls (`RUN_OLLAMA_TESTS=0`, `SIQVA_LLM_BACKEND=none` default) were run or have non-mocked output logs; behavior against live remote endpoints was not verified.
4. **Raw Binary Sources & Truncated GDAC Gzip**: The 8 PDFs, 9 HTMLs, and 2 DOCXs in `knowledge/sources/` were not parsed directly (verified only via sizes, hashes, and extracted `knowledge/text/*.txt` files, where the two largest text files — `argo-qc-ctd.txt` and `argo-user-manual.txt` — were sampled only for their opening headers/TOCs). Whether `data/raw/ar_index_global_prof.txt.gz`'s `EOFError` at 2,000,118 lines reflects an interrupted GDAC download or a gzip stream quirk cannot be verified without re-downloading.
5. **Origin / Purpose of Untracked & Leftover Root Artifacts**:
   - `project-docs/` (10 files including `architecture.drawio`) is untracked in git and duplicates/summarizes repository docs; its authorship/workflow status is unconfirmed.
   - `test_benchmark_card.sqlite` sits at the repository root (single Oct 31 card) and is ignored by `*.sqlite` in `.gitignore`.
   - `mlflow.db`, `data/llm_usage.json`, and `scripts/ui_screens/` referenced by scripts/docs are absent on disk.
6. **UI Reference Synchronization**: `docs/ui_reference/` (`ui.py`, `chat_ui.py`, `chat.css`) is byte-for-byte identical (matching SHA-256 hashes) to `app/`, meaning the bugs introduced in `27220f93` and `6b263931` exist in both `app/` and `docs/ui_reference/`.

---

## Complete File Ledger (All 330 Non-Excluded Files + Excluded Directories)

### A. Files Read in Full Directly (or Verified Complete in Session) — 205 Files
- **Root Configs & Docs (8)**: `.env.example`, `.gitignore`, `AGENTS.md`, `MLOPS.md`, `README.md`, `context.md`, `pytest.ini`, `requirements.txt` (`.env` secret values redacted; listed in Section C).
- **Agent Skills, DevContainer & Streamlit Config (5)**: `.agents/skills/design-taste-frontend/SKILL.md`, `.agents/skills/emil-design-eng/SKILL.md`, `.agents/skills/impeccable/SKILL.md`, `.devcontainer/devcontainer.json`, `.streamlit/config.toml`.
- **Source Modules (`src/siqva/` — 28 files read/verified via source + full AST inspection)**:
  `__init__.py`, `analyzer.py`, `capabilities.py`, `card.py`, `chat.py`, `chunking.py`, `comparison.py`, `fetcher.py`, `floatindex.py`, `followup.py`, `gazetteer.py`, `glossary.py`, `interpretation.py`, `knowledge.py`, `llm_parser.py`, `mlops_guardrail.py`, `operations.py`, `parser.py`, `physics.py`, `pipeline.py`, `planner.py`, `plots.py`, `qc.py`, `router.py`, `rules_parser.py`, `spec.py`, `streaming.py`, `validator.py`.
- **Application (`app/` — 4 text files)**: `app/__init__.py`, `app/chat_ui.py`, `app/ui.py`, `app/assets/chat.css`.
- **Benchmarks (`benchmark/` — 4 files)**: `__init__.py`, `questions.jsonl`, `run_eval.py`, `run_knowledge_eval.py`.
- **Data JSON/JSONL Configs (6)**: `data/examples.json`, `data/float_index.json`, `data/glossary.json`, `data/guardrail_dataset.jsonl` (inspected schema + full label distribution), `data/knowledge_synonyms.json`, `data/refusal_categories.json`.
- **Models Metadata (1)**: `models/model_metadata.json`.
- **Docs (`docs/` — 14 files)**: `AUDIT_REPORT.md`, `CHAT_DESIGN.md`, `CODE_FLOW.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `FULL_REVIEW.md`, `GLOSSARY_GUIDE.md`, `KNOWLEDGE_STATUS.md`, `SAMPLING_PLAN.md`, `TASK_QUEUE.md`, `UI_NOTES.md`, plus `docs/ui_reference/{chat.css, chat_ui.py, ui.py}` verified SHA-256 identical to `app/`.
- **Project Docs (`project-docs/` — 10 untracked files inspected)**: `00_COVERAGE_CHECKLIST.md`, `01_OVERVIEW.md`, `02_ARCHITECTURE_AND_FLOW.md`, `03_FILE_BY_FILE.md`, `04_CACHING.md`, `05_DATA_AND_STATE.md`, `06_NOVELTIES_AND_DESIGN_CHOICES.md`, `07_RISKS_AND_CLEANUP.md`, `08_GLOSSARY_AND_OPEN_QUESTIONS.md`, `architecture.drawio`.
- **Knowledge Corpus & Evidence (47 text files)**: `knowledge/README.md`, `knowledge/manifest.csv`, `knowledge/questions.jsonl` (73 rows inspected), `knowledge/scope.md`, `knowledge/notes/{argo_notes.yaml, own_generated.yaml, own_sentences.yaml}`, all 26 `knowledge/notes/evidence/*.md` files, and 14 complete `knowledge/text/*.txt` files (`argo-data-gdacs.txt`, `argo-docs-index.txt`, `argo-faq.txt`, `argo-home.txt`, `argo-how-floats-work.txt`, `argo-qc-bgc.txt`, `argopy-user-modes.txt`, `argopy-what-is-argo.txt`, `gsw-python.txt`, `gsw-sound-speed.txt`, `noaa-cpc-nino.txt`, `roemmich2019.txt`, `teos10-site.txt`, `wong2020.txt`).
- **Logs (1)**: `logs/siqva.log` (2,108 lines read + pattern-counted).
- **Scripts & Review Outputs (21)**:
  All 13 `scripts/*.py` (`build_float_index.py`, `build_k7_evidence_and_notes.py`, `build_own_notes.py`, `build_own_sentences.py`, `check_knowledge.py`, `extract_sources.py`, `generate_avatars.py`, `retrieve_sources.py`, `review_note.py`, `train_guardrail.py`, `ui_check.py`, `verify_note.py`, `warm_examples.py`), `scripts/review/{bench_baseline.py, bench_pipeline.py, bench_baseline_out.txt, f4_test2.txt, f4_test_out.txt, pytest_err.txt, pytest_out.txt, smoke_test_out.txt}`.
- **Tests (56 Python/JSON text files)**: `tests/conftest.py`, `tests/fixtures/sample_float_index.json`, and all 54 `tests/test_*.py` files (`test_analyzer.py`, `test_benchmark.py`, `test_c1_duplicate_id.py`, `test_capabilities.py`, `test_card.py`, `test_chat.py`, `test_chat_app.py`, `test_chat_knowledge.py`, `test_chunking.py`, `test_cold_start.py`, `test_comparison.py`, `test_domain_gate.py`, `test_extract_sources.py`, `test_fetcher.py`, `test_float_index.py`, `test_followup.py`, `test_gazetteer.py`, `test_glossary.py`, `test_history_reload.py`, `test_hosted_llm.py`, `test_imports.py`, `test_interpretation.py`, `test_key_completeness.py`, `test_knowledge.py`, `test_llm_parser.py`, `test_metadata_overview.py`, `test_mlops_gate.py`, `test_offline_fetcher_guard.py`, `test_operations.py`, `test_own_notes.py`, `test_parser.py`, `test_physics.py`, `test_physics_honesty.py`, `test_pipeline.py`, `test_pipeline_safety_net.py`, `test_planner.py`, `test_plot_size.py`, `test_plots.py`, `test_qc.py`, `test_router.py`, `test_rules_parser.py`, `test_s0_wall_clock.py`, `test_safety_checks.py`, `test_sampling_fetch.py`, `test_sampling_selection.py`, `test_script_reproducibility.py`, `test_seven_questions.py`, `test_spec.py`, `test_streaming.py`, `test_ui.py`, `test_ui_chat.py`, `test_ui_smoke.py`, `test_validator.py`, `test_verify_note.py`). *(Totals 54 `test_*.py` + `conftest.py` + `sample_float_index.json` + 3 Parquet fixtures = 59 files under `tests/`.)*

### B. Files Read Partially or Inspected Structurally (Not Read Line-by-Line in Full) — 105 Files
- **Large Knowledge Text Extractions (2)**: `knowledge/text/argo-qc-ctd.txt` (5,865 lines; lines 1–400 read) and `knowledge/text/argo-user-manual.txt` (8,409 lines; lines 1–400 read) — excluded from full line-by-line reading due to 35k–37k word length; byte/line/word counts verified.
- **Cache Sidecars (24 JSON files under `cache/`)**: 5 spec sidecars read verbatim (`09552a...`, `28c70a...`, `334308...`, `387b85...`, `41e73b...`), plus `cache/test_idx/float_index.json`; remaining 18 `<64-hex>.json` sidecars counted and paired with their Parquet files (`report_data.txt`).
- **Parquet, SQLite, Gzip, Joblib, PNG Binary/Structured Files (79 non-excluded files)**:
  - **72 Parquet files** (`cache/*.parquet` [23 spec + 44 profile], `cache/test_idx/float_index.parquet`, `data/float_index.parquet`, `tests/fixtures/{sample_argo_expert, sample_argo_standard, sample_float_index}.parquet`): inspected programmatically via `pyarrow`/`pandas` for exact shapes, column dtypes, min/max timestamps, and unique float counts.
  - **3 SQLite databases** (`data/cards.sqlite`, `data/telemetry.sqlite`, `test_benchmark_card.sqlite`): inspected programmatically via `sqlite3` for `sqlite_master` schemas, row counts, class/kind breakdowns, and date bounds.
  - **1 Gzip archive** (`data/raw/ar_index_global_prof.txt.gz`): header & sample CSV rows inspected via Python `gzip`, hitting EOF at line 2,000,118.
  - **1 Joblib pickle** (`models/guardrail_prod.joblib`): loaded via `joblib.load()` to inspect sklearn `Pipeline` steps and `classes_`.
  - **2 PNG images** (`app/assets/assistant_avatar.png`, `app/assets/user_avatar.png`): verified dimensions (`128x128`) and sizes via Pillow.

### C. Files Not Read Directly & Excluded Directories — 20 Non-Excluded Files + 4 Excluded Directories
- **Raw External Reference Documents (`knowledge/sources/` — 19 binary/HTML files)**: 8 PDFs (`Argo QC Manual for Biogeochemical Data.pdf`, `Argo Quality Control Manual.pdf`, `Argo User’s Manual.pdf`, `Journal of Geophysical Research Oceans - 2004 - de Boyer Montégut...pdf`, `TEOS-10_Manual.pdf`, `fmars-06-00439.pdf`, `fmars-07-00700.pdf`, `fmars-07-00700-1.pdf`), 9 HTML pages (`argo-data-gdacs.html`, `argo-docs-index.html`, `argo-home.html`, `argopy-user-modes.html`, `argopy-what-is-argo.html`, `gsw-python.html`, `gsw-sound-speed.html`, `noaa-cpc-nino.html`, `teos10-site.html`), and 2 DOCX files (`Frequently Asked Questions.docx`, `How do floats work.docx`). *Reason: binary/HTML containers already extracted to `knowledge/text/*.txt` (and `PyMuPDF`/`beautifulsoup4` are not installed in `.venv`); sizes and SHA-256 duplicate verified.*
- **Secret Environment File (`.env` — 1 file)**: Secret values redacted (`AGENTS.md` §2.6); only variable names (`OLLAMA_HOST`, `OLLAMA_MODEL`, `RUN_NETWORK_TESTS`, `RUN_OLLAMA_TESTS`) inspected.
- **Excluded / Tooling Directories (4)**: `.git/` (queried via read-only `git status`, `git shortlog`, `git tag`, `git log --stat`), `.venv/` (`pyvenv.cfg` and `importlib.metadata` versions checked), `.pytest_cache/`, and `__pycache__/`.
