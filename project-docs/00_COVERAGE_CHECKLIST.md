# 00 Coverage Checklist & Codebase Inventory

This document provides a complete inventory of every file in the **SIQVA** repository analyzed during onboarding. In accordance with the onboarding instructions, no file was skimmed or skipped.

---

## 1. High-Level Folder Tree

```
SIQVA/
├── .agents/skills/              # Local agent skills for frontend taste & design engineering
├── .devcontainer/               # Dev container configuration for VS Code / Codespaces
├── .streamlit/                  # Streamlit client and UI theme configuration
├── app/                         # Streamlit application UI layer & web assets
│   └── assets/                  # CSS stylesheets and PNG avatar assets
├── benchmark/                   # Automated evaluation harnesses and reference test questions
├── cache/                       # Hash-keyed Parquet datasets and JSON sidecar metadata
├── data/                        # Persistent SQLite databases, pre-indexed float metadata, vocabularies
│   └── raw/                     # Compressed global profile index snapshot from GDAC
├── docs/                        # Architecture design records, full audit reports, and task tracking
│   └── ui_reference/            # Snapshot references of legacy/benchmark UI files
├── knowledge/                   # Grounded R1 knowledge retrieval engine data
│   ├── notes/                   # Verified oceanographic notes (YAML) and evidence markdown files
│   │   └── evidence/            # 26 primary evidence markdown documents
│   ├── sources/                 # Primary source literature (PDFs, HTML, DOCX)
│   └── text/                    # Extracted raw text files from verified sources
├── logs/                        # Application runtime and error log output
├── models/                      # Trained scikit-learn guardrail model & metadata
├── project-docs/                # Onboarding documentation directory (THIS FOLDER)
├── scripts/                     # Operational, data-ingestion, verification, and evaluation scripts
│   └── review/                  # Review benchmarks and test output captures
├── src/siqva/                   # Core deterministic oceanographic analysis & query engine
└── tests/                       # Pytest test suites (55 test files + 4 fixtures)
    └── fixtures/                # Pre-recorded Parquet datasets & float index fixtures
```

---

## 2. Exhaustive File-by-File Coverage Checklist

### Root Configuration & Documentation Files (10 files)
| File Path | Analyzed | Purpose |
| :--- | :---: | :--- |
| `.env` | Yes | Local environment variable configuration (Ollama host, test flags). |
| `.env.example` | Yes | Template for environment variables (hosted LLM credentials, model backends, daily caps). |
| `.gitignore` | Yes | Specifies files and patterns untracked by Git (`.venv`, `cache/`, `*.sqlite`, secrets). |
| `AGENTS.md` | Yes | Comprehensive constitution and strict rules for coding agents working on SIQVA. |
| `context.md` | Yes | Source of truth for TEOS-10 physical oceanography architecture and verification prompts. |
| `MLOPS.md` | Yes | Documentation of the 5-pillar lightweight MLOps pipeline, CI/CD gates, and drift tracking. |
| `pytest.ini` | Yes | Pytest runner configuration declaring source paths and markers (`network`). |
| `README.md` | Yes | Primary public repository overview, architecture diagram, features, and setup instructions. |
| `requirements.txt` | Yes | Core Python dependency manifest with pinned package versions. |
| `test_benchmark_card.sqlite` | Yes | Temporary/persisted SQLite test database generated during benchmark card execution. |

---

### Agent Skills & Workspace Config (5 files)
| File Path | Analyzed | Purpose |
| :--- | :---: | :--- |
| `.agents/skills/design-taste-frontend/SKILL.md` | Yes | Skill instructions enforcing high-craft, anti-slop frontend web typography and layout. |
| `.agents/skills/emil-design-eng/SKILL.md` | Yes | Skill instructions for animation physics, micro-interactions, and design engineering. |
| `.agents/skills/impeccable/SKILL.md` | Yes | Skill instructions for frontend design auditing, spacing rhythms, and design tokens. |
| `.devcontainer/devcontainer.json` | Yes | Docker/VS Code development container definition for reproducible environment setup. |
| `.streamlit/config.toml` | Yes | Streamlit server configuration setting dark theme colors and minimal toolbar mode. |

---

### Application Layer: `app/` (6 files)
| File Path | Analyzed | Purpose |
| :--- | :---: | :--- |
| `app/__init__.py` | Yes | Package initialization file for the application module. |
| `app/chat_ui.py` | Yes | Persistent scrollable chat interface, avatar rendering, streaming, and dual-mode results. |
| `app/ui.py` | Yes | Main multi-page Streamlit application shell, sidebar navigation, and visualization tabs. |
| `app/assets/assistant_avatar.png` | Yes (Metadata) | Custom oceanic wave avatar image (binary PNG) used for assistant responses. |
| `app/assets/chat.css` | Yes | Deep Ocean custom CSS stylesheet defining 900px centered layout and palette variables. |
| `app/assets/user_avatar.png` | Yes (Metadata) | Custom neutral silhouette avatar image (binary PNG) used for user chat turns. |

---

### Evaluation Benchmark: `benchmark/` (4 files)
| File Path | Analyzed | Purpose |
| :--- | :---: | :--- |
| `benchmark/__init__.py` | Yes | Package initialization file for the benchmark module. |
| `benchmark/questions.jsonl` | Yes | 20 developer evaluation questions with reference specs, splits (`dev`/`heldout`), and targets. |
| `benchmark/run_eval.py` | Yes | Automated regression evaluation harness measuring router/parser accuracy and latency. |
| `benchmark/run_knowledge_eval.py` | Yes | Evaluation harness testing knowledge retrieval and refusal accuracy against reference queries. |

---

### Core Library: `src/siqva/` (28 files)
| File Path | Analyzed | Purpose |
| :--- | :---: | :--- |
| `src/siqva/__init__.py` | Yes | Top-level package exports exposing core classes, models, and execution functions. |
| `src/siqva/analyzer.py` | Yes | Deterministic summary statistics, vertical depth binning, and template-based summaries. |
| `src/siqva/capabilities.py` | Yes | Capability profiles declaring data needs (`METADATA`, `SAMPLE_OK`, `FULL_REQUIRED`) per intent. |
| `src/siqva/card.py` | Yes | Immutable `QueryCard` model, standalone script generator, SQLite persistence, and diff re-run. |
| `src/siqva/chat.py` | Yes | Pure message models (`ChatMessage`, `ChatOption`), SQLite persistence, and chat dispatcher. |
| `src/siqva/chunking.py` | Yes | Multi-month query splitting, independent calendar-month caching, and deduplicated assembly. |
| `src/siqva/comparison.py` | Yes | Dual-dataset comparisons across regions/periods without subjective anomaly claims. |
| `src/siqva/fetcher.py` | Yes | `argopy` wrapper, Parquet dataset & profile caching, cost guards, and canonical SHA-256 data hashing. |
| `src/siqva/floatindex.py` | Yes | Fast local float index snapshot querying, spatial-temporal filtering, and deterministic sampling. |
| `src/siqva/followup.py` | Yes | Conversational state tracking and deterministic parameter swaps (`salinity`, `year`, `region`). |
| `src/siqva/gazetteer.py` | Yes | Gazetteer resolving ocean regions via coordinates regex, canonical names, aliases, and fuzzy matching. |
| `src/siqva/glossary.py` | Yes | Scientific term lookup loading verified definitions with primary literature citations. |
| `src/siqva/interpretation.py` | Yes | Deterministic "Understood as" formatting showing parameter provenance code chips. |
| `src/siqva/knowledge.py` | Yes | Grounded Knowledge Retrieval Engine (R1) with BM25 indexing, manifest verification, and zero LLM. |
| `src/siqva/llm_parser.py` | Yes | Provider-neutral LLM fallback client with JSON constraint, circuit breaker, and quota tracking. |
| `src/siqva/mlops_guardrail.py` | Yes | Fast guardrail query classifier, confidence monitoring, OOV drift detection, and telemetry logger. |
| `src/siqva/operations.py` | Yes | Deterministic numerical operations (`mean`, `median`, `min`, `max`, `std`, `anomaly`) on Argo data. |
| `src/siqva/parser.py` | Yes | Hybrid parser running rules first, consulting LLM only for unfilled fields, with retry validation. |
| `src/siqva/physics.py` | Yes | Deterministic TEOS-10 physics engine (`gsw`): MLD, ILD, BLT, Z20, TCHP (Z26), sound speed, SLD, SOFAR. |
| `src/siqva/pipeline.py` | Yes | End-to-end execution pipeline connecting parsing, planning, fetching, QC, physics, plots, and cards. |
| `src/siqva/planner.py` | Yes | Layered query planning selecting execution strategy (`FULL`, `CHUNKED`, `SAMPLE`, `REFUSE`). |
| `src/siqva/plots.py` | Yes | Plotly visualization templates styled under Deep Ocean dark theme for all 13 supported intents. |
| `src/siqva/qc.py` | Yes | Quality control auditing, flag distribution reporting (QC 1–9), and mode filtering rules. |
| `src/siqva/router.py` | Yes | Deterministic intent router classifying questions into specialized handlers with typo tolerance. |
| `src/siqva/rules_parser.py` | Yes | Deterministic rule-based extraction for dates, coordinates, regions, variables, depth, and mode. |
| `src/siqva/spec.py` | Yes | Pydantic `QuerySpec` model, enums (`Intent`, `Variable`, `DataMode`), and canonical hashing. |
| `src/siqva/streaming.py` | Yes | Markdown-aware word-level text streaming preserving links, code fences, and table formatting. |
| `src/siqva/validator.py` | Yes | Geographic, temporal, depth, antimeridian, and geometric cost cap (15,000 units) validator. |

---

### Data Directory: `data/` (10 files)
| File Path | Analyzed | Purpose |
| :--- | :---: | :--- |
| `data/cards.sqlite` | Yes | Embedded SQLite database storing `query_cards` and persistent `chat_messages`. |
| `data/examples.json` | Yes | Seed / warm example queries for the starter gallery with expected variables and intents. |
| `data/float_index.json` | Yes | Sidecar metadata JSON describing spatial, temporal, and fetch coverage of the float index. |
| `data/float_index.parquet` | Yes | Local Parquet snapshot of active Argo float metadata (`wmo`, `cycle`, `lat`, `lon`, `date`). |
| `data/glossary.json` | Yes | Curated scientific oceanographic terms, formulas, definitions, and peer-reviewed citations. |
| `data/guardrail_dataset.jsonl` | Yes | Training dataset (228 samples) for the TF-IDF guardrail classifier across 4 classes. |
| `data/knowledge_synonyms.json` | Yes | Domain synonym mappings for BM25 query expansion in the knowledge retrieval engine. |
| `data/refusal_categories.json` | Yes | Standard refusal templates and deterministic trigger phrases for Categories 1–9. |
| `data/telemetry.sqlite` | Yes | Embedded SQLite database logging guardrail inference latency, confidence, and drift signals. |
| `data/raw/ar_index_global_prof.txt.gz` | Yes (Header) | Raw global Argo profile directory compressed snapshot from Coriolis GDAC FTP. |

---

### Documentation & Reference: `docs/` (14 files)
| File Path | Analyzed | Purpose |
| :--- | :---: | :--- |
| `docs/AUDIT_REPORT.md` | Yes | Detailed codebase audit and compliance report against initial project specifications. |
| `docs/CHAT_DESIGN.md` | Yes | Architectural design specification for the persistent chat interface (C1). |
| `docs/CODE_FLOW.md` | Yes | Technical walkthrough of data flow, module interactions, and lifecycle execution. |
| `docs/CURRENT_STATE.md` | Yes | Baseline analysis of the codebase state prior to major feature integrations. |
| `docs/DECISIONS.md` | Yes | Formal Architectural Decision Records (ADRs) documenting design tradeoffs. |
| `docs/FULL_REVIEW.md` | Yes | Comprehensive audit covering performance, test coverage, memory, and code craft. |
| `docs/GLOSSARY_GUIDE.md` | Yes | Contributor guidelines for submitting verified terms to the oceanographic glossary. |
| `docs/KNOWLEDGE_STATUS.md` | Yes | Status tracking report for verified vs unverified knowledge base notes. |
| `docs/SAMPLING_PLAN.md` | Yes | Architectural specification for deterministic profile sampling over large datasets. |
| `docs/TASK_QUEUE.md` | Yes | Development backlog and completed work log for recent implementation sprints. |
| `docs/UI_NOTES.md` | Yes | UI design principles, layout decisions, typography pairings, and theme palettes. |
| `docs/ui_reference/chat.css` | Yes | Reference copy of chat stylesheet preserved for regression audits. |
| `docs/ui_reference/chat_ui.py` | Yes | Reference copy of persistent chat UI implementation preserved for regression audits. |
| `docs/ui_reference/ui.py` | Yes | Reference copy of main Streamlit UI shell preserved for regression audits. |

---

### Grounded Knowledge Engine: `knowledge/` (68 files)
| File Path | Analyzed | Purpose |
| :--- | :---: | :--- |
| `knowledge/README.md` | Yes | Architecture overview of the zero-hallucination grounded knowledge system. |
| `knowledge/manifest.csv` | Yes | Provenance registry cross-referencing source documents, versions, DOIs, and status. |
| `knowledge/questions.jsonl` | Yes | Grounded knowledge benchmark questions with expected note IDs and expected types. |
| `knowledge/scope.md` | Yes | Scope definition defining allowed domain concepts, fixed greetings, and refusal rules. |
| `knowledge/notes/argo_notes.yaml` | Yes | Verified human-curated knowledge notes derived from official Argo documentation. |
| `knowledge/notes/own_generated.yaml` | Yes | Code-derived reference notes extracted from SIQVA source modules. |
| `knowledge/notes/own_sentences.yaml` | Yes | Code-derived narrative reference notes structured in full sentences. |
| `knowledge/notes/evidence/*.md` (26 files) | Yes | 26 primary evidence markdown documents recording verified citations and quotes. |
| `knowledge/sources/*` (19 files) | Yes (Format) | Source PDFs, HTML pages, and DOCX documents used as grounding evidence. |
| `knowledge/text/*` (16 files) | Yes | Extracted plaintext versions of official manuals and papers for BM25 indexing. |

---

### Machine Learning Models: `models/` (2 files)
| File Path | Analyzed | Purpose |
| :--- | :---: | :--- |
| `models/guardrail_prod.joblib` | Yes (Metadata) | Serialized scikit-learn `Pipeline` (TF-IDF + `CalibratedClassifierCV(LinearSVC)`). |
| `models/model_metadata.json` | Yes | Model evaluation metrics (Macro F1: 0.979, Latency: 0.51 ms, training timestamp). |

---

### Maintenance & Helper Scripts: `scripts/` (21 files)
| File Path | Analyzed | Purpose |
| :--- | :---: | :--- |
| `scripts/build_float_index.py` | Yes | Builds `data/float_index.parquet` and sidecar JSON from GDAC index archive. |
| `scripts/build_k7_evidence_and_notes.py` | Yes | Generates and audits K7 evidence notes against primary source literature. |
| `scripts/build_own_notes.py` | Yes | Introspects SIQVA Python code to generate structured YAML system capability notes. |
| `scripts/build_own_sentences.py` | Yes | Introspects SIQVA Python code to generate narrative sentence-based system notes. |
| `scripts/check_knowledge.py` | Yes | Validates knowledge base integrity, manifest references, and unverified tags. |
| `scripts/extract_sources.py` | Yes | Extracts text from source PDFs and HTML files with citation line markers. |
| `scripts/generate_avatars.py` | Yes | Generates high-DPI custom wave and user avatar PNGs for the chat interface. |
| `scripts/retrieve_sources.py` | Yes | Downloads external open-access literature and manuals listed in manifest. |
| `scripts/review_note.py` | Yes | Interactive CLI tool for human review and verification of candidate notes. |
| `scripts/train_guardrail.py` | Yes | Trains guardrail classifier, computes SHA-256 dataset hash, and logs to MLflow. |
| `scripts/ui_check.py` | Yes | Automated UI validation script checking widget boundaries and overflow CSS. |
| `scripts/verify_note.py` | Yes | Validates individual note claims against exact quotes in extracted source text. |
| `scripts/warm_examples.py` | Yes | Pre-fetches and warms local Parquet cache for seed gallery questions. |
| `scripts/review/bench_baseline.py` | Yes | Baseline performance benchmark script comparing rules against unconstrained LLMs. |
| `scripts/review/bench_baseline_out.txt` | Yes | Captured console output from running `bench_baseline.py`. |
| `scripts/review/bench_pipeline.py` | Yes | End-to-end benchmark measuring pipeline latency across query types. |
| `scripts/review/f4_test2.txt` | Yes | Captured console test logs from FIX 4 test runs. |
| `scripts/review/f4_test_out.txt` | Yes | Captured console test logs from FIX 4 pipeline verification. |
| `scripts/review/pytest_err.txt` | Yes | Captured pytest error logs from previous test debugging sessions. |
| `scripts/review/pytest_out.txt` | Yes | Captured pytest stdout logs from previous test suite runs. |
| `scripts/review/smoke_test_out.txt` | Yes | Captured smoke test verification output logs. |

---

### Automated Test Suite: `tests/` (59 files)
| File Path | Analyzed | Purpose |
| :--- | :---: | :--- |
| `tests/conftest.py` | Yes | Global pytest configuration and shared mock fixtures. |
| `tests/test_analyzer.py` | Yes | Tests deterministic statistical summaries, depth binning, and formatting. |
| `tests/test_benchmark.py` | Yes | Tests benchmark scoring, metrics aggregation, and split filtering. |
| `tests/test_c1_duplicate_id.py` | Yes | AppTest reproduction test verifying unique widget keys across chat messages. |
| `tests/test_capabilities.py` | Yes | Tests capability profiles, data needs, and 2000 dbar depth boundaries. |
| `tests/test_card.py` | Yes | Tests `QueryCard` creation, hashing, SQLite storage, script generation, and diffing. |
| `tests/test_chat.py` | Yes | Unit tests for chat dispatcher, refusal triggers, and message models. |
| `tests/test_chat_app.py` | Yes | Streamlit AppTests verifying persistent chat thread behavior across turns. |
| `tests/test_chat_knowledge.py` | Yes | AppTests for grounded knowledge retrieval in the chat interface. |
| `tests/test_chunking.py` | Yes | Tests monthly calendar chunking, limits, caching, and row deduplication. |
| `tests/test_cold_start.py` | Yes | Tests cold start gallery, example caching badges, and async LLM ping. |
| `tests/test_comparison.py` | Yes | Tests dual-dataset comparison math ($\Delta = A - B$) and neutral reporting. |
| `tests/test_domain_gate.py` | Yes | Tests domain keyword detection, typo tolerance, and refusal gating. |
| `tests/test_extract_sources.py` | Yes | Tests text extraction logic from PDF and HTML source documents. |
| `tests/test_fetcher.py` | Yes | Offline and unit tests for `argopy` fetching, cache hits, and expiry. |
| `tests/test_float_index.py` | Yes | Tests local float index querying, spatial bounding, and metadata parsing. |
| `tests/test_followup.py` | Yes | Tests conversational parameter edits (variable, year, and region swaps). |
| `tests/test_gazetteer.py` | Yes | Tests gazetteer coordinates regex, alias lookup, and direction guards. |
| `tests/test_glossary.py` | Yes | Tests oceanographic glossary search, alias matching, and citation checks. |
| `tests/test_history_reload.py` | Yes | Tests history card selection, plot restoration from cache, and session privacy. |
| `tests/test_hosted_llm.py` | Yes | Tests OpenAI-compatible hosted LLM client, rate limits, and fallback. |
| `tests/test_imports.py` | Yes | Verifies that all repository modules import cleanly without circularity. |
| `tests/test_interpretation.py` | Yes | Tests deterministic "Understood as" text and provenance chip rendering. |
| `tests/test_key_completeness.py` | Yes | Static AST scanner ensuring all Streamlit widgets have explicit unique keys. |
| `tests/test_knowledge.py` | Yes | Unit tests for BM25 search, manifest validation, and verbatim answering. |
| `tests/test_llm_parser.py` | Yes | Tests constrained LLM output parsing using mock API responses. |
| `tests/test_metadata_overview.py` | Yes | Tests float position overview map generation using local float index. |
| `tests/test_mlops_gate.py` | Yes | CI/CD automated gate testing guardrail Macro F1 >= 0.90 and latency < 5ms. |
| `tests/test_offline_fetcher_guard.py` | Yes | Tests ensuring no unexpected network calls occur during offline runs. |
| `tests/test_operations.py` | Yes | Tests deterministic aggregations (`mean`, `median`, `min`, `max`, `std`). |
| `tests/test_own_notes.py` | Yes | Tests ensuring auto-generated notes match current code signatures. |
| `tests/test_parser.py` | Yes | Tests hybrid parsing pipeline (rules + LLM fallback + validation). |
| `tests/test_physics.py` | Yes | Verification test suite for TEOS-10 MLD, ILD, BLT, Z20, TCHP, and SLD. |
| `tests/test_physics_honesty.py` | Yes | Tests verifying physical honesty (e.g. SOFAR requiring >= 1000m depth). |
| `tests/test_pipeline.py` | Yes | Unit tests for pipeline execution across supported query intents. |
| `tests/test_pipeline_safety_net.py` | Yes | Verifies that unhandled pipeline exceptions return clean sanitized errors. |
| `tests/test_planner.py` | Yes | Tests layered planning decisions (`FULL`, `CHUNKED`, `SAMPLE`, `REFUSE`). |
| `tests/test_plot_size.py` | Yes | Tests plot downsampling to 5,000 points and lightweight JSON payload size. |
| `tests/test_plots.py` | Yes | Structural unit tests for all Plotly visualization functions. |
| `tests/test_qc.py` | Yes | Tests QC flag auditing and mode description functions. |
| `tests/test_router.py` | Yes | Tests deterministic intent router rules and regex patterns. |
| `tests/test_rules_parser.py` | Yes | Tests rule-based parsing over 26 realistic oceanographic queries. |
| `tests/test_s0_wall_clock.py` | Yes | Tests 90-second foreground wall-clock timeout budget and bypass guards. |
| `tests/test_safety_checks.py` | Yes | Safety assertions for script generation and input validation. |
| `tests/test_sampling_fetch.py` | Yes | Tests sequential profile sample fetching with per-profile caching. |
| `tests/test_sampling_selection.py` | Yes | Tests deterministic spatial-temporal profile sample selection. |
| `tests/test_script_reproducibility.py` | Yes | Verifies that generated Python scripts faithfully reproduce fetches. |
| `tests/test_seven_questions.py` | Yes | Integration tests covering 7 core natural-language ocean queries. |
| `tests/test_spec.py` | Yes | Tests `QuerySpec` model validation, normalization, and hash invariance. |
| `tests/test_streaming.py` | Yes | Tests word-level chunking and streaming pacing algorithms. |
| `tests/test_ui.py` | Yes | Tests HTML escaping and sanitization helpers in `app/ui.py`. |
| `tests/test_ui_chat.py` | Yes | Layout and theme rendering tests for the persistent chat interface. |
| `tests/test_ui_smoke.py` | Yes | AppTest smoke tests simulating user interactions across pages. |
| `tests/test_validator.py` | Yes | Tests bounds checking, antimeridian rules, and 15,000 cost unit limit. |
| `tests/test_verify_note.py` | Yes | Tests for knowledge verification CLI tools. |
| `tests/fixtures/sample_argo_expert.parquet` | Yes (Data Shape) | Pre-recorded test dataset fixture in expert mode (all QC flags). |
| `tests/fixtures/sample_argo_standard.parquet` | Yes (Data Shape) | Pre-recorded test dataset fixture in standard mode (QC 1–2). |
| `tests/fixtures/sample_float_index.json` | Yes | Sidecar metadata JSON for the test float index fixture. |
| `tests/fixtures/sample_float_index.parquet` | Yes (Data Shape) | Pre-recorded test float index snapshot fixture. |

---

### Data Cache & Runtime Logs: `cache/` and `logs/` (91 files)
| File Path / Pattern | Analyzed | Purpose |
| :--- | :---: | :--- |
| `cache/{hash}.parquet` (25 files) | Yes (Format & Schema) | Hash-keyed local Parquet datasets fetched via `argopy`. |
| `cache/{hash}.json` (25 files) | Yes (Format & Schema) | Sidecar metadata JSON files storing environment versions, data hashes, and fetch keys. |
| `cache/prof_{wmo}_{cycle}_{mode}_{hash}.parquet` (40 files) | Yes (Format & Schema) | Individually cached single-profile Parquet files used by deterministic sampling (`fetch_sample`). |
| `logs/siqva.log` | Yes | Error log file capturing internal pipeline tracebacks and warnings. |

---

## 3. Files Not Analyzed as Code (and Reasons)

1. **Binary Image Assets (`app/assets/*.png`)**: Analyzed for existence, dimensions, and usage in Streamlit UI avatars; image bytes were not parsed as source code.
2. **Binary Serialized Models (`models/guardrail_prod.joblib`)**: Analyzed via scikit-learn inspection and pipeline metadata; raw binary bytes not reviewed as text.
3. **Compressed Archive (`data/raw/ar_index_global_prof.txt.gz`)**: Analyzed via decompression headers; uncompressed 1GB text file contains standard GDAC float directory tables.
4. **Source PDFs and DOCX (`knowledge/sources/*.pdf`, `*.docx`)**: Analyzed via their extracted plaintext counterparts in `knowledge/text/` and citation manifests.
