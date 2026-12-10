# 03 File-by-File Technical Guide: SIQVA

This document provides a comprehensive technical breakdown of every source file, configuration file, script, and data artifact in the **SIQVA** repository.

---

## 1. Core Source Modules (`src/siqva/`)

### `src/siqva/__init__.py`
- **Purpose**: Top-level package namespace exposing core data structures, models, and public execution functions.
- **Key Functions/Classes**: Exports `QuerySpec`, `BoundingBox`, `DateRange`, `Variable`, `DataMode`, `Intent`, `parse()`, `fetch()`, `run()`, `build_card()`.
- **Inputs / Outputs**: Re-exports symbols from internal submodules.
- **Depends On**: Submodules within `src/siqva/`.
- **Depended On By**: External scripts, test suites, and `app/`.
- **Surprising Aspects**: Directly exposes both high-level pipeline runners (`run`, `run_spec`) and low-level internal building blocks (`RulesParseResult`, `QCReport`).

### `src/siqva/spec.py`
- **Purpose**: Defines immutable Pydantic models for queries, geographic coordinates, date ranges, depth bounds, and cryptographic hashing.
- **Key Functions/Classes**:
  - `QuerySpec`: Main immutable Pydantic query specification model.
  - `BoundingBox`: Geographic bounds `[-180, 180]` longitude, `[-90, 90]` latitude.
  - `DateRange`: Start and end date interval.
  - `DepthRange`: Minimum and maximum depth in decibars (default: `0.0–2000.0`).
  - `Variable`, `DataMode`, `Intent`: Core enums.
  - `spec_hash()`: SHA-256 hash of `normalized_json()` (includes visualization intent).
  - `fetch_key()`: SHA-256 hash of `fetch_json()` (excludes visualization intent for shared data caching).
  - `ensure_physics_variables()`: Validator that automatically injects `PRES`, `PSAL`, and `TEMP` if a physics intent (`thermocline`, `tchp`, `acoustic`) is selected.
- **Inputs / Outputs**: Takes raw dictionaries/parameters; outputs validated, frozen Pydantic instances.
- **Depends On**: `pydantic`, `hashlib`, `json`.
- **Depended On By**: Almost every module in `src/siqva/`.
- **Surprising Aspects**: `fetch_key()` explicitly strips `intent` before hashing so that a `profile` query and a `ts` query on the exact same region/date/depth/variables share the exact same Parquet cache file on disk!

### `src/siqva/validator.py`
- **Purpose**: Enforces physical boundaries, temporal order, variable allowlists, antimeridian rules, and volume cost limits.
- **Key Functions/Classes**:
  - `validate_spec(spec, max_request_size, allow_chunking)`: Validates physical sanity and checks cost caps.
  - `validate_structure(spec, allow_antimeridian)`: Checks coordinate ranges and forbids antimeridian crossing (where `lon_min > lon_max`).
  - `format_oversized_suggestion(...)`: Generates actionable numerical narrowing advice.
  - `DEFAULT_MAX_REQUEST_SIZE = 15_000.0`: The volume cost unit cap ($\text{Area} \times \text{Days} \times [\text{Depth} / 500\text{ dbar}]$).
- **Inputs / Outputs**: Takes `QuerySpec`; returns `None` or raises `SpecValidationError` / `OversizedRequestError`.
- **Depends On**: `src/siqva/spec.py`, `src/siqva/chunking.py`.
- **Depended On By**: `src/siqva/parser.py`, `src/siqva/fetcher.py`, `src/siqva/planner.py`.
- **Surprising Aspects**: Can be completely bypassed by setting environment variable `SIQVA_DISABLE_SIZE_GUARDRAIL=1`.

### `src/siqva/gazetteer.py`
- **Purpose**: Spatial name resolver mapping regional ocean names and coordinate regex strings to bounding boxes.
- **Key Functions/Classes**:
  - `resolve_region(text, threshold, ambiguity_margin)`: Resolves text to `RegionResolution`.
  - `_parse_coordinates(text)`: Parses strings like `"10N-20N, 60E-70E"`.
  - `_is_candidate_compatible(query, canonical_name)`: Enforces compass direction and ocean word guards (e.g. prevents matching "North Sea" or "South Pacific" to invalid regions).
  - `KNOWN_REGIONS`: Bounding boxes for 9 standard ocean areas (Arabian Sea, Bay of Bengal, Indian Ocean, Eastern equatorial Pacific, North Atlantic, Mediterranean Sea, Nino 1+2, Nino 3, Nino 3.4).
- **Inputs / Outputs**: Natural-language string $\to$ `RegionResolution` (status: `resolved`, `ambiguous`, or `unknown`).
- **Depends On**: `rapidfuzz.fuzz`, `src/siqva/spec.py`.
- **Depended On By**: `src/siqva/rules_parser.py`, `src/siqva/parser.py`.
- **Surprising Aspects**: Nino 4 is explicitly excluded because it crosses the 180° antimeridian, which is unsupported.

### `src/siqva/rules_parser.py`
- **Purpose**: Pure deterministic parser extracting all query components without calling an LLM.
- **Key Functions/Classes**:
  - `parse_rules(question, today)`: Main entry point returning `RulesParseResult`.
  - `_extract_region()`, `_extract_date_range()`, `_extract_variables()`, `_extract_depth_range()`, `_extract_mode()`, `_extract_intent()`.
- **Inputs / Outputs**: Question string $\to$ `RulesParseResult` containing resolved fields and `missing` / `ambiguous` lists.
- **Depends On**: `dateparser`, `src/siqva/gazetteer.py`, `src/siqva/spec.py`.
- **Depended On By**: `src/siqva/parser.py`.
- **Surprising Aspects**: Future-ending dates and bare unquantified relative terms (e.g. *"last month"*, *"this year"*) are rejected with clarification requests to prevent ambiguous temporal ranges.

### `src/siqva/llm_parser.py`
- **Purpose**: Swappable provider-neutral fallback client for parameters left unfilled by rules.
- **Key Functions/Classes**:
  - `extract_missing_fields_llm(...)`: Sends question and JSON schema for missing fields only.
  - `LLMConfig`: Configuration dataclass (`backend = "openai_compatible" | "ollama" | "none"`).
  - `check_llm_availability()`: Pings endpoint with 2.0s timeout.
  - Rate limiting & safety: Circuit breaker (trips after 3 failures for 60s cooldown), session cap (20/hr), and daily quota cap (default 500/day tracked in `data/llm_usage.json`).
- **Inputs / Outputs**: Natural language question + missing field list $\to$ JSON dict with extracted parameters.
- **Depends On**: `requests`, `ollama`, `pydantic`.
- **Depended On By**: `src/siqva/parser.py`.
- **Surprising Aspects**: Strict privacy guarantee: The LLM payload contains *only* the user question text and fixed instructions; it never sees profile data, statistics, or fetch results.

### `src/siqva/parser.py`
- **Purpose**: Hybrid parsing orchestrator running deterministic rules first and LLM fallback only when necessary.
- **Key Functions/Classes**:
  - `parse(question)`: Public interface returning `QuerySpec | ClarificationNeeded`.
  - `parse_detailed(question)`: Returns `ParseOutcome` tracking per-field provenance (`rules`, `llm`, `default`).
- **Inputs / Outputs**: Natural-language string $\to$ `ParseOutcome` or `ClarificationNeeded`.
- **Depends On**: `src/siqva/rules_parser.py`, `src/siqva/llm_parser.py`, `src/siqva/validator.py`.
- **Depended On By**: `src/siqva/pipeline.py`, `src/siqva/chat.py`, `benchmark/run_eval.py`.
- **Surprising Aspects**: Retries validation once if an initial parse fails; if still invalid, returns `ClarificationNeeded` rather than guessing.

### `src/siqva/interpretation.py`
- **Purpose**: Deterministic formatter for the user-facing "Understood as" query summary line.
- **Key Functions/Classes**:
  - `format_understood_as(understood, provenance)`: Formats fields with provenance tags (`[rules]`, `[llm]`).
  - `build_understood_from_spec(spec)`: Reconstructs an `UnderstoodQuery` from a `QuerySpec`.
- **Inputs / Outputs**: `UnderstoodQuery` and provenance map $\to$ formatted Markdown string.
- **Depends On**: `src/siqva/parser.py`, `src/siqva/spec.py`.
- **Depended On By**: `src/siqva/chat.py`, `app/chat_ui.py`.
- **Surprising Aspects**: Provenance tags for `[default]` fields are suppressed from the main clause and summarized cleanly at the end (e.g. `(defaults: depth, mode)`).

### `src/siqva/fetcher.py`
- **Purpose**: Argo data acquisition layer wrapping `argopy` with explicit mode control, Parquet caching, and sidecar metadata.
- **Key Functions/Classes**:
  - `fetch(spec, cache_dir, force_refresh, ...)`: Core fetching entry point.
  - `compute_canonical_data_hash(df)`: Cryptographic SHA-256 hash invariant to row order, column order, and float representation (rounded to 4 decimals).
  - `is_cache_entry_valid(...)`: Enforces cache expiry: 7 days for standard/expert mode; 90 days or `argopy` library version change for research mode.
  - `count_profiles_in_snapshot(...)`: Fast local pre-fetch guard against `data/float_index.parquet`.
  - `fetch_sample(...)` & `compute_profile_cache_key(...)`: Sequential fetching and per-profile caching (`prof_{wmo}_{cycle}_{mode}_{hash}.parquet`).
- **Inputs / Outputs**: `QuerySpec` $\to$ `FetchResult` (DataFrame, status, QCReport, FetchMetadata).
- **Depends On**: `argopy`, `pandas`, `xarray`, `pyarrow`, `src/siqva/qc.py`.
- **Depended On By**: `src/siqva/pipeline.py`, `src/siqva/card.py`.
- **Surprising Aspects**: Dual-level caching: caches both entire regional queries (`{fetch_key}.parquet`) and individual single profiles (`prof_{wmo}_{cycle}_{mode}_{hash}.parquet`).

### `src/siqva/chunking.py`
- **Purpose**: Large multi-month query decomposition, independent monthly caching, and deduplication.
- **Key Functions/Classes**:
  - `split_date_range_into_months(date_range)`: Partitions date ranges into calendar months (`YYYY-MM`).
  - `is_chunked_spec(spec)`: Determines if a query exceeds 15,000 cost units and has multiple months.
  - `fetch_chunked(...)`: Fetches and caches each month independently, concatenating records.
  - Row deduplication: Drops duplicate observations based on `(PLATFORM_NUMBER, CYCLE_NUMBER, PRES, TIME)`.
  - Safety caps: `DEFAULT_MAX_CHUNKS = 24`, `DEFAULT_MAX_TOTAL_ROWS = 3_000_000`.
- **Inputs / Outputs**: Large `QuerySpec` $\to$ unified `FetchResult`.
- **Depends On**: `src/siqva/fetcher.py`, `src/siqva/spec.py`.
- **Depended On By**: `src/siqva/validator.py`, `src/siqva/pipeline.py`.
- **Surprising Aspects**: Monthly chunks are cached under their own individual fetch keys, allowing future queries with overlapping months to get instant cache hits for those months.

### `src/siqva/qc.py`
- **Purpose**: Argo Quality Control flag auditing, reporting, and mode documentation.
- **Key Functions/Classes**:
  - `audit_qc(df, variables, mode)`: Scans QC columns (`TEMP_QC`, `PSAL_QC`, `PRES_QC`) and computes flag distributions.
  - `get_qc_filter_description(mode)`: Explicit text of QC filter in effect.
  - `get_mode_description(mode)`: Explicit text of Argo data mode.
- **Inputs / Outputs**: `pd.DataFrame` $\to$ `QCReport` (total rows, flag frequencies, impacted profiles).
- **Depends On**: `src/siqva/spec.py`, `pandas`.
- **Depended On By**: `src/siqva/fetcher.py`, `src/siqva/analyzer.py`.
- **Surprising Aspects**: `audit_qc` audits and logs bad QC flags without dropping rows, preserving transparency for user inspection.

### `src/siqva/analyzer.py`
- **Purpose**: Deterministic statistical calculations and Markdown summary generation.
- **Key Functions/Classes**:
  - `analyze(fetch_result, spec)`: Aggregates observations across standard depth layers (`0–100`, `100–500`, `500–2000` dbar).
  - `summary_text(analysis)`: Template-based summary generator (zero LLM text).
  - `AnalysisResult`: Pydantic summary model including depth bin statistics and physics summaries.
- **Inputs / Outputs**: `FetchResult` + `QuerySpec` $\to$ `AnalysisResult`.
- **Depends On**: `src/siqva/physics.py`, `src/siqva/qc.py`, `pandas`, `numpy`.
- **Depended On By**: `src/siqva/pipeline.py`, `src/siqva/card.py`.
- **Surprising Aspects**: Explicitly tags observation averages as `"observation mean (not depth-weighted)"` to prevent scientific misinterpretation.

### `src/siqva/physics.py`
- **Purpose**: Deterministic TEOS-10 physical oceanography calculations using the Gibbs SeaWater (`gsw`) toolbox.
- **Key Functions/Classes**:
  - `compute_new_features(df)`: Calculates per-profile physical and acoustic features.
  - Mixed Layer Depth (MLD): $\Delta\sigma_0 = +0.03\text{ kg/m}^3$ relative to 10 m (*de Boyer Montégut et al., 2004*).
  - Isothermal Layer Depth (ILD): $\Delta T = -0.2^\circ\text{C}$ relative to 10 m.
  - Barrier Layer Thickness (BLT): $\max(0, \text{ILD} - \text{MLD})$.
  - Tropical Cyclone Heat Potential (TCHP): Integrated down to $Z_{26}$ isotherm (*Leipper & Volgenau, 1972*).
  - Sound speed: Derived via `gsw.sound_speed(SA, CT, p)`.
  - Sonic Layer Depth (SLD): Near-surface sound speed maximum.
  - SOFAR Channel Axis: Deep sound speed minimum waveguide; strictly requires profile depth $\ge 1000\text{ m}$ with at least 3 levels on each side.
- **Inputs / Outputs**: Argo `DataFrame` $\to$ `list[ProfilePhysicsSummary]` and `DatasetPhysicsSummary`.
- **Depends On**: `gsw`, `numpy`, `pandas`.
- **Depended On By**: `src/siqva/analyzer.py`, `src/siqva/plots.py`.
- **Surprising Aspects**: Indian-Ocean-specific water mass classifications were permanently removed to prevent misleading labels in other ocean basins.

### `src/siqva/plots.py`
- **Purpose**: Interactive Plotly figure generator styled under the Deep Ocean dark theme.
- **Key Functions/Classes**:
  - Visualization functions for all 13 intents: `plot_depth_profile`, `plot_trajectory_map`, `plot_ts_diagram`, `plot_temporal_trend`, `plot_thermocline_and_barrier`, `plot_cyclone_tchp`, `plot_acoustic_profile`, `plot_hovmoller_section`, `plot_stability_buoyancy`, `plot_ts_with_isopycnals`, `plot_regional_climatology_envelope`, `plot_bgc_omz_profile`, `plot_float_drift_velocity`.
  - `_stratified_sample_observations(df, max_points=5000)`: Downsamples observations stratified by profile to keep JSON payloads fast and responsive.
  - `apply_theme(fig)`: Standardizes styling with transparent backgrounds, `#1E4558` gridlines, and `#E6F1F5` labels.
- **Inputs / Outputs**: DataFrames / Physics summaries $\to$ `plotly.graph_objects.Figure`.
- **Depends On**: `plotly`, `numpy`, `pandas`, `gsw`.
- **Depended On By**: `src/siqva/pipeline.py`.
- **Surprising Aspects**: Downsamples large datasets deterministically by spacing samples across depth levels within each profile, preserving both shallow and deep structure.

### `src/siqva/card.py`
- **Purpose**: QueryCard model, standalone script generation, SQLite persistence, and diff re-running.
- **Key Functions/Classes**:
  - `QueryCard`: Immutable audit record of a query.
  - `build_card(...)`: Creates card with cryptographic data hash.
  - `save_card(card, db_path)` & `load_card(card_id, db_path)`: Persists in `data/cards.sqlite` (`query_cards` table).
  - `generate_script(spec, metadata)`: Emits standalone executable Python script reproducing fetch and QC.
  - `rerun(card, cache_dir)`: Re-fetches with `force_refresh=True` and returns `DiffSummary` detailing changes in data hash or row counts.
- **Inputs / Outputs**: Spec + FetchResult $\to$ `QueryCard`.
- **Depends On**: `sqlite3`, `src/siqva/spec.py`, `src/siqva/fetcher.py`.
- **Depended On By**: `src/siqva/pipeline.py`, `app/ui.py`, `app/chat_ui.py`.
- **Surprising Aspects**: `list_cards()` deduplicates cards by `(spec_hash, mode)` returning only the most recent run for any query configuration.

### `src/siqva/knowledge.py`
- **Purpose**: Grounded Knowledge Retrieval Engine (R1) with zero LLM calls, zero network calls, and zero hallucination.
- **Key Functions/Classes**:
  - `query_knowledge(question)`: High-level entry point returning `KnowledgeAnswer`.
  - `_build_bm25_index(...)`: Tokenizes, stems, and indexes notes from `knowledge/notes/argo_notes.yaml` and `knowledge/notes/own_sentences.yaml`.
  - `_check_refusal_patterns(text)`: Checks 9 deterministic refusal categories.
  - Cross-references `knowledge/manifest.csv` to ensure all cited documents are verified.
- **Inputs / Outputs**: Question string $\to$ `KnowledgeAnswer` (verbatim text, citations).
- **Depends On**: `pyyaml`, `pydantic`.
- **Depended On By**: `src/siqva/chat.py`, `benchmark/run_knowledge_eval.py`.
- **Surprising Aspects**: Completely unverified notes are suppressed in production unless `SIQVA_KNOWLEDGE_INCLUDE_UNVERIFIED=1` is explicitly set.

### `src/siqva/glossary.py`
- **Purpose**: Scientific glossary lookup with primary literature attribution.
- **Key Functions/Classes**:
  - `load_glossary(path)`: Reads `data/glossary.json`.
  - `search_glossary(query)`: Exact, alias, and fuzzy lookup of ocean terms.
  - `GlossaryEntry`: Definition model with primary author, year, title, and DOI.
- **Inputs / Outputs**: Term query $\to$ `GlossarySearchResult`.
- **Depends On**: `rapidfuzz`, `pydantic`.
- **Depended On By**: `src/siqva/router.py`, `src/siqva/chat.py`.
- **Surprising Aspects**: Includes classic seminal references (e.g. *Ewing & Worzel 1948* for SOFAR channel; *de Boyer Montégut 2004* for MLD).

### `src/siqva/operations.py`
- **Purpose**: Deterministic numerical operations and statistical templates.
- **Key Functions/Classes**:
  - `execute(spec, df)`: Computes `mean`, `median`, `min`, `max`, `std`, `count`, or `anomaly` on depth-sliced observations.
  - `OperationSpec`: Operation configuration model.
  - `OperationResult`: Deterministic output model with physical units (°C, PSU, dbar).
- **Inputs / Outputs**: `OperationSpec` + `pd.DataFrame` $\to$ `OperationResult`.
- **Depends On**: `numpy`, `pandas`, `src/siqva/spec.py`.
- **Depended On By**: `src/siqva/comparison.py`, `src/siqva/chat.py`.
- **Surprising Aspects**: Formats all summary text using deterministic f-strings, guaranteeing zero numerical hallucinations.

### `src/siqva/comparison.py`
- **Purpose**: Deterministic dual-dataset comparisons across regions or time periods without subjective claims.
- **Key Functions/Classes**:
  - `compare(spec_a, spec_b, df_a, df_b, ...)`: Executes dual operations and computes $\Delta = A - B$.
  - `ComparisonResult`: Output model reporting exact numerical differences.
- **Inputs / Outputs**: Two specs and DataFrames $\to$ `ComparisonResult`.
- **Depends On**: `src/siqva/operations.py`.
- **Depended On By**: `src/siqva/chat.py`.
- **Surprising Aspects**: Strictly forbids subjective adjectives like *"anomalous"*, *"abnormal"*, or *"unusual"*, reporting purely objective numerical differences.

### `src/siqva/router.py`
- **Purpose**: Deterministic intent router classifying questions into specialized handlers.
- **Key Functions/Classes**:
  - `route(question)`: Returns `RouteResult` (`DATA_FETCH`, `OPERATION`, `COMPARISON`, `GLOSSARY`, `META`, `CLARIFICATION`).
  - `has_domain_signal(question)`: Checks for oceanographic acronyms, coordinates regex, and rapidfuzz fuzzy matching ($\ge 85$ threshold on 5+ character words) to tolerate typos like *"temparature"*.
- **Inputs / Outputs**: Natural language string $\to$ `RouteResult`.
- **Depends On**: `rapidfuzz`, `src/siqva/gazetteer.py`.
- **Depended On By**: `src/siqva/chat.py`, `benchmark/run_eval.py`.
- **Surprising Aspects**: Non-marine questions with no domain signal receive immediate Category 5 refusal without prompting for clarification.

### `src/siqva/followup.py`
- **Purpose**: Conversational state tracking and deterministic parameter edits.
- **Key Functions/Classes**:
  - `ConversationState`: Tracks `last_spec`, `last_question`, `last_card_id`, `turn_count`.
  - `try_resolve_followup(question, state)`: Handles variable swaps (*"same for salinity"*), year swaps (*"now 2023"*), and region swaps (*"do it for Bay of Bengal"*).
- **Inputs / Outputs**: Question + `ConversationState` $\to$ `FollowUpResult`.
- **Depends On**: `src/siqva/spec.py`.
- **Depended On By**: `src/siqva/chat.py`.
- **Surprising Aspects**: Completely deterministic regex substitution; zero LLM calls are used for follow-up resolution.

### `src/siqva/chat.py`
- **Purpose**: Message models, SQLite conversation persistence, and pure chat dispatcher.
- **Key Functions/Classes**:
  - `ChatMessage` & `ChatOption`: Immutable turn and interactive pill models.
  - `dispatch(question, state, session_id, db_path)`: Pure routing function coordinating parsing, knowledge retrieval, and execution.
  - `save_chat_message()`, `load_chat_messages()`, `clear_chat_messages()`: Persists in `chat_messages` table in `data/cards.sqlite`.
- **Inputs / Outputs**: Question string + state $\to$ `ChatMessage`.
- **Depends On**: `sqlite3`, `src/siqva/router.py`, `src/siqva/knowledge.py`, `src/siqva/pipeline.py`.
- **Depended On By**: `app/chat_ui.py`.
- **Surprising Aspects**: Contains zero Streamlit imports, making the entire conversation dispatcher offline testable with mocked fetchers.

### `src/siqva/streaming.py`
- **Purpose**: Word-level text streaming and pacing for assistant responses.
- **Key Functions/Classes**:
  - `chunk_text(text)`: Markdown-aware tokenizer that splits text into word-level chunks while preserving code blocks (```` ```...``` ````), table rows (`|...|`), links (`[...]`), and inline code (`` `...` ``) intact.
  - `stream_text(...)`: Yields chunks with controlled pacing bounded by $[400\text{ ms}, 2.0\text{ s}]$ at ~40 words/sec.
- **Inputs / Outputs**: Full markdown text $\to$ Generator yielding string tokens.
- **Depends On**: `time`, `os`, `re`.
- **Depended On By**: `app/chat_ui.py`.
- **Surprising Aspects**: Mathematical guarantee: `''.join(chunk_text(text)) == text` is strictly preserved for all inputs.

### `src/siqva/floatindex.py`
- **Purpose**: In-memory management and spatial-temporal querying of the local float index snapshot.
- **Key Functions/Classes**:
  - `FloatIndex`: Class for fast querying of float tracks, positions, and counts.
  - `_load_df_cached()`: In-memory cache using `@lru_cache(maxsize=1)`.
  - `select_sample(...)`: Deterministically selects $N$ profiles (default 12, max 50) evenly distributed across space and time using a SHA-256 seed derived from the fetch key and index build date.
- **Inputs / Outputs**: Spatial bounds and date ranges $\to$ Profile counts, tracks, or sample picks.
- **Depends On**: `pandas`, `hashlib`.
- **Depended On By**: `src/siqva/fetcher.py`, `src/siqva/planner.py`, `src/siqva/pipeline.py`.
- **Surprising Aspects**: Enables sub-millisecond profile count validation without touching the remote ERDDAP network.

### `src/siqva/capabilities.py`
- **Purpose**: Single source of truth declaring data needs (`METADATA`, `SAMPLE_OK`, `FULL_REQUIRED`) and default depth ranges per intent.
- **Key Functions/Classes**:
  - `CAPABILITY_PROFILES`: Dictionary mapping all 13 `Intent`s to `CapabilityProfile`.
  - `resolve_effective_depth(spec)`: Determines whether a query needs 0–500 dbar (standard profiles) or 0–2000 dbar (acoustic sound speed).
- **Inputs / Outputs**: `Intent` or `QuerySpec` $\to$ `CapabilityProfile` or `DepthRange`.
- **Depends On**: `src/siqva/spec.py`.
- **Depended On By**: `src/siqva/planner.py`, `src/siqva/fetcher.py`, `app/ui.py`.
- **Surprising Aspects**: Unifies depth and sampling policies across UI forms, validation, and planner.

### `src/siqva/planner.py`
- **Purpose**: Layered query planning determining execution strategy (`FULL`, `CHUNKED`, `SAMPLE`, `REFUSE`).
- **Key Functions/Classes**:
  - `plan_request(spec)`: Decides execution mode based on capability profile and float index profile counts.
  - `generate_plan_options(spec, profile)`: Suggests concrete narrower alternatives if a query is refused.
- **Inputs / Outputs**: `QuerySpec` $\to$ `PlanDecision` (`PlanKind`, options, estimated rows).
- **Depends On**: `src/siqva/capabilities.py`, `src/siqva/floatindex.py`.
- **Depended On By**: `src/siqva/pipeline.py`, `app/ui.py`.
- **Surprising Aspects**: If a query is oversized for a full fetch but the intent is `SAMPLE_OK` (e.g. T-S or thermocline), the planner automatically plans a representative sample instead of rejecting the query.

### `src/siqva/pipeline.py`
- **Purpose**: End-to-end execution pipeline connecting parsing, planning, fetching, QC, physics, plots, and cards.
- **Key Functions/Classes**:
  - `run(question, ...)`: High-level entrypoint parsing natural language and running the spec.
  - `run_spec(spec, ...)`: Direct execution of a formed `QuerySpec`.
  - `PipelineResult`: Consolidated result object holding status, data, plots, card, and script.
- **Inputs / Outputs**: Question string or `QuerySpec` $\to$ `PipelineResult`.
- **Depends On**: `src/siqva/parser.py`, `src/siqva/fetcher.py`, `src/siqva/analyzer.py`, `src/siqva/plots.py`, `src/siqva/card.py`.
- **Depended On By**: `src/siqva/chat.py`, `app/ui.py`.
- **Surprising Aspects**: Metadata requests (`Intent.MAP`) bypass remote ERDDAP fetching entirely and render directly from the local float index snapshot.

### `src/siqva/mlops_guardrail.py`
- **Purpose**: High-speed out-of-domain query classification, confidence monitoring, OOV drift tracking, and SQLite telemetry logging.
- **Key Functions/Classes**:
  - `GuardrailRouter`: Evaluates queries in $< 0.6\text{ ms}$ using a pre-trained TF-IDF + LinearSVC model (`models/guardrail_prod.joblib`).
  - `predict_and_log(query)`: Classifies input, detects out-of-vocabulary drift, flags low-confidence queries for active learning, and logs to `data/telemetry.sqlite`.
  - `is_guardrail_enabled()`: Controls activation via `st.session_state` or `SIQVA_ADMIN=1`.
- **Inputs / Outputs**: Query string $\to$ Classification dictionary (`label`, `confidence`, `oov_ratio`, `latency_ms`).
- **Depends On**: `joblib`, `scikit-learn`, `sqlite3`.
- **Depended On By**: `src/siqva/chat.py`, `app/ui.py`.
- **Surprising Aspects**: Contains a test-isolation bug where Streamlit's global `session_state` leaks into bare test runs (see `07_RISKS_AND_CLEANUP.md`).

---

## 2. Application Layer (`app/`)

### `app/__init__.py`
- **Purpose**: Package marker.

### `app/ui.py`
- **Purpose**: Main Streamlit web application shell and sidebar controller.
- **Key Functions/Classes**: Sets page configuration, injects global dark theme CSS, provides navigation buttons between pages (*"New chat"*, *"Plot Graph"*, *"Compare Runs"*, *"Sources"*, *"MLOps & Telemetry"*), and manages history card restoration.
- **Depends On**: `streamlit`, `src/siqva/*`.
- **Surprising Aspects**: Contains an AI vibe-coding bug at line 1525 where `nav_mlops_btn` is rendered even when `is_admin` is False.

### `app/chat_ui.py`
- **Purpose**: Scrollable chat interface, avatar rendering, word-level streaming, and dual-mode result rendering.
- **Key Functions/Classes**:
  - `render_chat_page()`: Manages chat thread rendering.
  - Dual-mode result rendering: The newest query result auto-renders full interactive Plotly charts, tabs, and scripts; older results render compact summaries with an on-demand "Show plots" toggle that restores figures from local Parquet cache without remote calls.
  - `short_label(text, max_chars=28)`: Caps button labels to 28 characters to prevent layout breakage.
- **Depends On**: `streamlit`, `src/siqva/chat.py`, `src/siqva/streaming.py`.
- **Surprising Aspects**: Integrates custom local PNG avatars (`assistant_avatar.png` and `user_avatar.png`) replacing default Streamlit icons.

### `app/assets/chat.css`
- **Purpose**: Custom stylesheet defining the Deep Ocean palette (`#090C10` canvas, `#2EC4B6` teal accent, `#1E2733` border) and enforcing 900px centered column layout with overflow wrapping.

### `app/assets/assistant_avatar.png` & `user_avatar.png`
- **Purpose**: Custom high-DPI avatar graphics for assistant (oceanic wave) and user (neutral silhouette).

---

## 3. Evaluation & Benchmarks (`benchmark/`)

### `benchmark/__init__.py`
- **Purpose**: Package marker.

### `benchmark/questions.jsonl`
- **Purpose**: 20 reference development questions with ground-truth expected intents, targets, regions, and dates.

### `benchmark/run_eval.py`
- **Purpose**: Evaluates router classification accuracy, spec field extraction accuracy, and parser-only latency. Explicitly warns if sample size $< 30$.

### `benchmark/run_knowledge_eval.py`
- **Purpose**: Automated evaluation harness testing knowledge retrieval and refusal accuracy with `SIQVA_KNOWLEDGE_INCLUDE_UNVERIFIED` toggled ON and OFF.

---

## 4. Maintenance Scripts (`scripts/`)

- `scripts/build_float_index.py`: Parses raw Coriolis GDAC `ar_index_global_prof.txt.gz` and writes `data/float_index.parquet` and sidecar JSON.
- `scripts/build_k7_evidence_and_notes.py`: Builds and audits evidence notes against primary source literature.
- `scripts/build_own_notes.py`: Introspects SIQVA Python source modules to generate structured YAML system capability notes.
- `scripts/build_own_sentences.py`: Generates narrative sentence-based system notes from source modules.
- `scripts/check_knowledge.py`: Validates knowledge base integrity, manifest references, and unverified tags.
- `scripts/extract_sources.py`: Extracts clean text from PDFs and HTML files with citation markers.
- `scripts/generate_avatars.py`: Programmatically renders the PNG avatar assets.
- `scripts/retrieve_sources.py`: Downloads external open-access literature and manuals listed in manifest.
- `scripts/review_note.py`: Interactive CLI tool for human review and verification of candidate notes.
- `scripts/train_guardrail.py`: Trains the TF-IDF + LinearSVC guardrail classifier and records metadata in `models/model_metadata.json`.
- `scripts/ui_check.py`: Automated UI check inspecting widget boundaries and overflow CSS.
- `scripts/verify_note.py`: Validates individual note claims against exact quotes in extracted source text.
- `scripts/warm_examples.py`: Pre-fetches and warms the local Parquet cache for seed gallery questions in `data/examples.json`.
- `scripts/review/*.py` & `*.txt`: Historical test benchmarks and captured terminal outputs from previous audit sprints.

---

## 5. Data Directory (`data/`)

- `data/cards.sqlite`: SQLite database holding `query_cards` (saved specs, hashes, scripts) and `chat_messages` (multi-turn conversation thread).
- `data/examples.json`: 6 pre-validated starter queries for the cold-start UI gallery.
- `data/float_index.parquet` & `data/float_index.json`: Local snapshot of active float metadata used for instant profile counting and position mapping.
- `data/glossary.json`: Curated oceanographic glossary terms, definitions, and literature citations.
- `data/guardrail_dataset.jsonl`: 228 verified training queries across 4 classification categories.
- `data/knowledge_synonyms.json`: Domain synonym expansions used during BM25 knowledge search.
- `data/refusal_categories.json`: Standard refusal messages and deterministic trigger phrases for Categories 1–9.
- `data/telemetry.sqlite`: SQLite database logging real-time guardrail inference latency, confidence, and drift signals.
- `data/raw/ar_index_global_prof.txt.gz`: Compressed raw Coriolis GDAC global profile index.

---

## 6. Grounded Knowledge Engine (`knowledge/`)

- `knowledge/README.md`: Architectural specification of the zero-hallucination knowledge engine.
- `knowledge/manifest.csv`: Provenance registry cross-referencing source documents, versions, DOIs, local paths, and verification status.
- `knowledge/questions.jsonl`: Benchmark test questions with expected note IDs and expected types.
- `knowledge/scope.md`: Scope definition defining allowed domain concepts, fixed greetings, and refusal rules.
- `knowledge/notes/argo_notes.yaml`: Verified human-curated knowledge notes derived from official Argo documentation.
- `knowledge/notes/own_generated.yaml`: Code-derived reference notes extracted from SIQVA source modules.
- `knowledge/notes/own_sentences.yaml`: Code-derived narrative reference notes structured in full sentences.
- `knowledge/notes/evidence/*.md` (26 files): Primary evidence notes recording exact quotes, section references, and rationale for verified claims.
- `knowledge/sources/*` (19 files): Primary source literature (official Argo manuals, peer-reviewed open-access papers, TEOS-10 documentation).
- `knowledge/text/*` (16 files): Extracted plaintext versions of official manuals and papers for BM25 indexing.

---

## 7. Machine Learning Models (`models/`)

- `models/guardrail_prod.joblib`: Serialized scikit-learn `Pipeline` (Word + Char-WB TF-IDF + `CalibratedClassifierCV(LinearSVC)`).
- `models/model_metadata.json`: Model evaluation metrics (Macro F1: 0.979, Latency: 0.51 ms, training timestamp).

---

## 8. Root Configuration & Documentation Files

- `.env` & `.env.example`: Local environment variable configurations (Ollama endpoint, LLM credentials, daily caps).
- `.gitignore`: Specifies untracked files (`.venv`, `cache/`, `*.sqlite`, secrets).
- `AGENTS.md`: The project constitution detailing strict architectural rules and scope limits.
- `context.md`: Technical architectural source of truth for the TEOS-10 physical oceanography features.
- `MLOPS.md`: Documentation of the 5-pillar lightweight MLOps architecture.
- `pytest.ini`: Pytest configuration setting source paths and markers.
- `README.md`: Public repository documentation.
- `requirements.txt`: Python dependency manifest with pinned package versions.
- `test_benchmark_card.sqlite`: Test database artifact generated during benchmark execution.
- `.agents/skills/*`: Agent skill definitions enforcing high-craft frontend design and engineering standards.
- `.devcontainer/devcontainer.json`: Docker container definition for reproducible cloud/Codespace development.
- `.streamlit/config.toml`: Streamlit server configuration setting dark theme colors and toolbar mode.
