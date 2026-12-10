# 02 Architecture and Flow: SIQVA

## 1. High-Level System Architecture

The following diagram illustrates how user requests move through the system, from the Streamlit UI interface to parser components, validation, data fetching, TEOS-10 physics calculations, and query card generation.

```mermaid
flowchart TD
    User([User Question / Query]) --> UI[Streamlit UI Shell<br/>app/ui.py & app/chat_ui.py]
    
    subgraph GatingAndRouting["1. Gating & Routing Layer"]
        UI --> MLOpsGate{"Guardrail Active?<br/>(src/siqva/mlops_guardrail.py)"}
        MLOpsGate -- Yes --> MLClassifier["GuardrailRouter.predict_and_log()<br/>TF-IDF + LinearSVC"]
        MLClassifier -- "ADVERSARIAL / OUT_OF_SCOPE" --> ImmediateRefusal[Deterministic Refusal Message]
        MLClassifier -- "DATA / KNOWLEDGE" --> DomainGate
        MLOpsGate -- No --> DomainGate{"has_domain_signal()?<br/>(src/siqva/router.py)"}
        DomainGate -- "No Domain Signal" --> DomainRefusal["Category 5 Refusal<br/>(src/siqva/chat.py)"]
        DomainGate -- "Domain Signal Present" --> IntentRouter["route()<br/>(src/siqva/router.py)"]
    end

    subgraph KnowledgeAndGlossary["2. Non-Data Subsystems (0 LLM)"]
        IntentRouter -- "GLOSSARY / KNOWLEDGE" --> KnowledgeEngine["query_knowledge()<br/>(src/siqva/knowledge.py)"]
        KnowledgeEngine --> BM25Search["BM25 Token Inverted Search<br/>+ Manifest Validation"]
        BM25Search --> VerbatimAnswer[Verbatim Verified Note + Citation]
        IntentRouter -- "META" --> MetaHandler["Conversation State / Last Card<br/>(src/siqva/chat.py)"]
    end

    subgraph ParsingAndPlanning["3. Hybrid Parsing & Planning"]
        IntentRouter -- "DATA_FETCH / OP" --> FollowUpCheck{"try_resolve_followup()?<br/>(src/siqva/followup.py)"}
        FollowUpCheck -- "Follow-up Resolved" --> ValidatedSpec[QuerySpec Model]
        FollowUpCheck -- "Fresh Query" --> RulesParser["parse_rules()<br/>(src/siqva/rules_parser.py)"]
        RulesParser --> FallbackCheck{"Missing Fields?"}
        FallbackCheck -- Yes & LLM Configured --> LLMFallback["extract_missing_fields_llm()<br/>(src/siqva/llm_parser.py)"]
        FallbackCheck -- No Missing Fields --> SpecBuild[Construct QuerySpec]
        LLMFallback --> SpecBuild
        SpecBuild --> Validator{"validate_spec()<br/>(src/siqva/validator.py)"}
        Validator -- "Invalid Bounds / Crossing 180°" --> Clarification[ClarificationNeeded Return]
        Validator -- "Valid Structure" --> Planner["plan_request()<br/>(src/siqva/planner.py)"]
    end

    subgraph DataAndPhysics["4. Data Fetching & Physics Execution"]
        Planner -- "SAMPLE / FULL / CHUNKED" --> FetcherSelector{"spec.intent == MAP?"}
        FetcherSelector -- Yes --> FloatIndexMap["FloatIndex.last_positions()<br/>(src/siqva/floatindex.py)"]
        FetcherSelector -- No --> ChunkCheck{"is_chunked_spec()?"}
        ChunkCheck -- Yes --> ChunkFetch["fetch_chunked()<br/>(src/siqva/chunking.py)"]
        ChunkCheck -- No --> SingleFetch["fetch()<br/>(src/siqva/fetcher.py)"]
        
        ChunkFetch & SingleFetch --> ParquetCache[("Local Disk Parquet Cache<br/>cache/{fetch_key}.parquet")]
        ParquetCache --> QCAudit["audit_qc()<br/>(src/siqva/qc.py)"]
        QCAudit --> Analyzer["analyze()<br/>(src/siqva/analyzer.py)"]
        
        Analyzer --> PhysicsCondition{"Physics Intent?<br/>(thermocline, tchp, acoustic)"}
        PhysicsCondition -- Yes --> GSWPhysics["compute_new_features()<br/>(src/siqva/physics.py via gsw)"]
        PhysicsCondition -- No --> SummaryBuilder[Deterministic Summary Text]
        GSWPhysics --> SummaryBuilder
    end

    subgraph VisualsAndPersistence["5. Rendering & Persistence"]
        SummaryBuilder --> PlotTemplates["Plotly Visualizer<br/>(src/siqva/plots.py)"]
        PlotTemplates --> CardBuilder["build_card() & generate_script()<br/>(src/siqva/card.py)"]
        CardBuilder --> SQLiteDB[("SQLite Storage<br/>data/cards.sqlite")]
        CardBuilder --> UIOutput[Render Interactive Results in Streamlit]
    end
```

---

## 2. End-to-End Execution Flows

### Use Case A: Natural Language Data Query (e.g. *"thermocline in Bay of Bengal April 2022"*)
1. **User Trigger**: The user enters the query in the chat input in `app/chat_ui.py`.
2. **Session Dispatch**: 
   - `app/chat_ui.py` invokes `siqva.chat.dispatch(question, conversation_state, session_id, db_path)`.
   - Length check: `len(question) <= 500` characters is asserted (`MAX_QUESTION_LENGTH`).
3. **In-Domain Gating & Guardrails**:
   - If enabled, `GuardrailRouter.predict_and_log()` (`src/siqva/mlops_guardrail.py`) verifies the query is not an adversarial injection or out-of-scope question, logging metrics to `data/telemetry.sqlite`.
   - `has_domain_signal(question)` (`src/siqva/router.py`) confirms at least one marine/Argo signal or fuzzy keyword (`fuzz.ratio >= 85`).
4. **Intent Routing**:
   - `route(question)` (`src/siqva/router.py`) inspects regex tokens. Keyword *"thermocline"* matches `Intent.THERMOCLINE` under `RouteTarget.DATA_FETCH`.
5. **Hybrid Parsing**:
   - `parse_detailed(question)` (`src/siqva/parser.py`) runs `parse_rules(question)` (`src/siqva/rules_parser.py`):
     - Region: Resolves *"Bay of Bengal"* via `src/siqva/gazetteer.py` to `BoundingBox(lon_min=80.0, lon_max=100.0, lat_min=5.0, lat_max=22.5)`.
     - Dates: Resolves *"April 2022"* to `DateRange(start=2022-04-01, end=2022-04-30)`.
     - Intent: Resolves to `Intent.THERMOCLINE`.
     - Auto-injected variables: `spec.py` validator `ensure_physics_variables` automatically guarantees `PRES`, `PSAL`, and `TEMP` are included.
     - Mode: Defaults to `DataMode.RESEARCH`.
     - Provenance map records: `{"region": "rules", "date_range": "rules", "intent": "rules", "variables": "rules"}`.
6. **Query Planning**:
   - `plan_request(spec)` (`src/siqva/planner.py`) checks local float index profile counts and capability profile (`src/siqva/capabilities.py`). 
   - For `Intent.THERMOCLINE`, `data_need = DataNeed.SAMPLE_OK`. If the full dataset is within limits, it proceeds to fetch.
7. **Data Ingestion & Caching**:
   - `src/siqva/pipeline.py` executes `fetch(spec)` (`src/siqva/fetcher.py`).
   - `spec.fetch_key()` computes the SHA-256 hash over normalized parameters (excluding intent).
   - If `cache/{fetch_key}.parquet` exists and is within expiry (90 days for research mode, same `argopy` version), data is read from disk.
   - If cache miss: `argopy.DataFetcher(mode="research", src="erddap")` queries the remote ERDDAP server. Rows are saved to Parquet and metadata sidecar JSON.
8. **Quality Control Audit**:
   - `audit_qc(df, variables, mode)` (`src/siqva/qc.py`) audits QC flags without dropping rows, reporting distributions of QC = 1 vs other flags.
9. **On-Demand Physics Execution**:
   - `analyze()` (`src/siqva/analyzer.py`) detects `Intent.THERMOCLINE` and invokes `compute_new_features(df)` (`src/siqva/physics.py`).
   - Using `gsw`, it calculates density Mixed Layer Depth (MLD), Isothermal Layer Depth (ILD), Barrier Layer Thickness (BLT), and $Z_{20}$ depth for each profile.
10. **Visualization & Packaging**:
    - `plot_thermocline_and_barrier()` (`src/siqva/plots.py`) generates a multi-trace Plotly figure with shaded barrier layers.
    - `build_card()` (`src/siqva/card.py`) creates an immutable `QueryCard` with SHA-256 canonical data hash.
    - `save_card()` stores the card in SQLite (`data/cards.sqlite`).
    - `generate_script()` emits a self-contained reproduction script.
11. **Chat UI Stream & Display**:
    - `app/chat_ui.py` saves the message in SQLite (`chat_messages` table), formats provenance chips via `format_provenance_chips()`, and renders the interactive plots, metrics, and script tabs.

---

### Use Case B: Grounded Knowledge Retrieval (e.g. *"what is the difference between realtime and delayed mode?"*)
1. **User Trigger**: The user asks a conceptual question in `app/chat_ui.py`.
2. **Intent Routing**:
   - `route(question)` (`src/siqva/router.py`) identifies question keywords matching `GLOSSARY_PATTERNS`.
3. **Knowledge Engine Execution**:
   - `query_knowledge(question)` (`src/siqva/knowledge.py`) is invoked.
   - Text is normalized: lowercase, accents stripped (`unicodedata`), punctuation cleaned.
   - Stopwords are removed, preserving key oceanographic acronyms (`qc`, `ctd`, `mld`, `argo`).
   - Query expansion adds synonyms from `data/knowledge_synonyms.json`.
4. **BM25 Inverted Index Search**:
   - `_search_index(tokens)` scores pre-loaded knowledge entries (`knowledge/notes/argo_notes.yaml`, `knowledge/notes/own_sentences.yaml`, `data/glossary.json`).
   - Score must exceed `BM25_SCORE_THRESHOLD = 1.0` and matched query token ratio must be $\ge 40\%$.
5. **Verification & Provenance Check**:
   - `knowledge/manifest.csv` is checked to confirm the source document is marked `present` and verified.
   - If verified, the note text is extracted **verbatim** without any modification or LLM summarization.
6. **Refusal Handling (if uncovered)**:
   - If score is insufficient, or if the question matches one of the 9 refusal categories (`data/refusal_categories.json`), a deterministic refusal sentence is returned (e.g. Category 1 for forecasting: *"Forecasting or predicting future oceanographic conditions is outside the scope of SIQVA..."*).
7. **Display**:
   - Streamed to UI with markdown source citation link: e.g. `[Argo Quality Control Manual for CTD and Trajectory Data](https://www.doi.org/10.13155/33951) (Section 3.1, checked 2026-11-14)`.

---

### Use Case C: Conversational Follow-Up Query (e.g. *"what about salinity?"*)
1. **User Trigger**: The user submits *"what about salinity?"* immediately following a temperature query.
2. **Follow-Up Interception**:
   - In `siqva.chat.dispatch()`, before calling full parsing, `try_resolve_followup(question, conversation_state)` (`src/siqva/followup.py`) is invoked.
3. **Deterministic Parameter Mutation**:
   - `_VARIABLE_SWAP_PATTERNS` matches `"what about salinity"` and selects `Variable.PSAL`.
   - A copy of `conversation_state.last_spec` is produced with `variables=[Variable.PSAL]`.
   - `FollowUpResult(resolved=True, spec=new_spec, edit_summary="variable → PSAL")` is returned.
4. **Fast-Path Pipeline Execution**:
   - The dispatcher skips the LLM and rules parser entirely and passes `new_spec` directly to `run_spec()`.
5. **Cache Hit Check & Render**:
   - If the previous fetch already downloaded `PSAL` along with `TEMP`, `fetch(new_spec)` resolves as an instant disk cache hit.
   - New depth profile plots are rendered and appended to the chat thread.

---

## 3. Sequence Diagrams

### Sequence Diagram 1: End-to-End Ocean Data Query & Caching

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Streamlit UI (app/chat_ui.py)
    participant Dispatch as Dispatcher (src/siqva/chat.py)
    participant Parser as Hybrid Parser (src/siqva/parser.py)
    participant Rules as Rules Parser (src/siqva/rules_parser.py)
    participant Fetcher as Fetcher (src/siqva/fetcher.py)
    participant Cache as Parquet Disk (cache/)
    participant Physics as Physics Engine (src/siqva/physics.py)
    participant Card as Card Builder (src/siqva/card.py)
    participant DB as SQLite (data/cards.sqlite)

    User->>UI: "temperature profile in Arabian Sea in 2022"
    UI->>Dispatch: dispatch(question, state)
    Dispatch->>Parser: parse_detailed(question)
    Parser->>Rules: parse_rules(question)
    Rules-->>Parser: RulesParseResult (region, dates, intent resolved)
    Parser-->>Dispatch: ParseOutcome (QuerySpec)
    
    Dispatch->>Fetcher: fetch(spec)
    Fetcher->>Fetcher: compute fetch_key (SHA-256)
    Fetcher->>Cache: Check cache/{fetch_key}.parquet
    alt Cache Hit
        Cache-->>Fetcher: Return cached DataFrame & sidecar JSON
    else Cache Miss
        Fetcher->>Fetcher: Remote call argopy.DataFetcher(mode='research')
        Fetcher->>Cache: Write {fetch_key}.parquet & {fetch_key}.json
    end
    Fetcher-->>Dispatch: FetchResult (DataFrame, metadata, QCReport)

    Dispatch->>Physics: compute_new_features(df) [if physics intent]
    Physics-->>Dispatch: AnalysisResult + Summaries

    Dispatch->>Card: build_card(spec, fetch_result, analysis)
    Card->>Card: compute_canonical_data_hash(df)
    Card->>Card: generate_script(spec, metadata)
    Card->>DB: save_card() into query_cards table
    Card-->>Dispatch: QueryCard

    Dispatch->>DB: save_message() into chat_messages table
    Dispatch-->>UI: ChatMessage (text, card_id, options)
    UI-->>User: Word-level streamed answer + interactive Plotly charts
```

---

### Sequence Diagram 2: Grounded Knowledge Retrieval (Zero Hallucination)

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Streamlit UI (app/chat_ui.py)
    participant Dispatch as Dispatcher (src/siqva/chat.py)
    participant Router as Intent Router (src/siqva/router.py)
    participant Engine as Knowledge Engine (src/siqva/knowledge.py)
    participant Manifest as Manifest & YAML Notes (knowledge/)

    User->>UI: "What is delayed-mode quality control?"
    UI->>Dispatch: dispatch(question, state)
    Dispatch->>Router: route(question)
    Router-->>Dispatch: RouteResult(target=GLOSSARY)

    Dispatch->>Engine: answer(question)
    Engine->>Engine: tokenize_and_stem(question)
    Engine->>Engine: expand_synonyms(tokens)
    Engine->>Manifest: BM25 search over argo_notes.yaml & own_sentences.yaml
    Manifest-->>Engine: Top matched KnowledgeEntry (score >= 1.0)
    Engine->>Manifest: Cross-check manifest.csv (verified == True)
    Engine-->>Dispatch: KnowledgeAnswer (verbatim text, citations)

    Dispatch->>UI: ChatMessage(kind="knowledge", text, citations)
    UI-->>User: Verbatim text with verified Markdown literature links
```

---

## 4. Startup & Initialization Flow

When the Streamlit application starts (`streamlit run app/ui.py`), it follows a deterministic initialization sequence:

1. **Path & Environment Setup (`app/ui.py` lines 20–27)**:
   - Injects the repository root and `src/` directory into `sys.path`.
   - Configures Streamlit page metadata: `title="SIQVA // OCEAN TERMINAL"`, `layout="wide"`.
2. **Session State Initialization (`app/chat_ui.py` `init_chat_session()`)**:
   - Reads `session_id` from URL query parameter (`st.query_params["session_id"]`) if present; otherwise generates a new 12-character hex UUID.
   - Synchronizes `st.session_state["session_id"]`.
   - Initializes session collections: `chat_messages = []`, `conversation_state = ConversationState()`, `active_page = "query"`.
3. **Database Schema Verification (`src/siqva/card.py`, `src/siqva/chat.py`)**:
   - Connects to `data/cards.sqlite` using `contextlib.closing(sqlite3.connect(...))`.
   - Executes `CREATE TABLE IF NOT EXISTS query_cards` and `CREATE TABLE IF NOT EXISTS chat_messages`.
   - Ensures performance indexes exist (`idx_spec_hash`, `idx_created_at`, `idx_chat_session`).
   - If `chat_messages` is empty in `st.session_state`, loads historical messages for the active `session_id` from SQLite.
4. **Local Float Index Pre-Loading (`src/siqva/floatindex.py`)**:
   - `load_float_index()` accesses `data/float_index.parquet`.
   - `_load_df_cached()` reads the parquet index into an in-memory DataFrame under an LRU cache (`@lru_cache(maxsize=1)`).
5. **Non-Blocking LLM Warm-up (`app/ui.py`)**:
   - If Ollama backend is active, launches a non-blocking background daemon thread (`threading.Thread(target=warmup_ollama_async)`) that pings the endpoint to avoid cold-start stalls on first user query.
6. **CSS Injection (`app/chat_ui.py` `load_chat_css()`)**:
   - Reads `app/assets/chat.css` and injects raw CSS rules for custom 900px centering, custom avatars, and Deep Ocean color variables.
