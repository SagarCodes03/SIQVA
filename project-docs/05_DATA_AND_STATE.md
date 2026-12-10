# 05 Data and State Management: SIQVA

This document details how data and state are managed, separated, persisted, and transferred across SIQVA.

---

## 1. Persisted State vs In-Memory State

| State Category | Storage Location | Durability | Concurrency & Isolation |
| :--- | :--- | :--- | :--- |
| **Query Cards** | `data/cards.sqlite` (`query_cards` table) | Permanent | Shared across sessions; indexed by `spec_hash` and `created_at`. |
| **Chat Conversation History** | `data/cards.sqlite` (`chat_messages` table) | Permanent | Isolated by `session_id`. Restored on page refresh via `?session_id=...`. |
| **Guardrail Telemetry & Drift** | `data/telemetry.sqlite` (`inference_logs` table) | Permanent | Global log table indexed by `timestamp` and `flagged_for_review`. |
| **Fetched Argo Observation Data** | `cache/{fetch_key}.parquet` | 7–90 days | Shared immutable cache across all sessions. |
| **Fetch Metadata Sidecars** | `cache/{fetch_key}.json` | 7–90 days | Paired with Parquet cache files. |
| **Daily LLM Call Quota** | `data/llm_usage.json` | 1 day | Process-level thread lock (`_usage_lock`). |
| **Argo Float Index Snapshot** | `data/float_index.parquet` & `.json` | Static snapshot | Loaded read-only into memory. |
| **Curated Knowledge & Glossary** | `knowledge/` and `data/glossary.json` | Source code | Read-only static YAML/JSON/Markdown. |
| **Active Chat View State** | Streamlit `st.session_state["chat_messages"]` | Tab lifetime | In-memory Python objects tied to WebSocket session. |
| **Active Conversational Follow-Up** | Streamlit `st.session_state["conversation_state"]` | Tab lifetime | In-memory `ConversationState` model. |
| **Last Active Result & Figures** | Streamlit `st.session_state["last_result"]` | Tab lifetime | In-memory `PipelineResult` with Plotly Figures and DataFrames. |
| **Circuit Breaker Counter** | Module-level globals in `src/siqva/llm_parser.py` | Process lifetime | In-memory failure timestamps and session call deques. |

---

## 2. Databases & Schemas

The application uses local embedded SQLite databases. All connections follow the standard Python pattern `with closing(sqlite3.connect(...)) as conn:` to avoid leaked file handles.

### 2.1 Cards Database: `data/cards.sqlite`

#### Table: `query_cards`
Stores reproducible records of executed Argo data queries.
```sql
CREATE TABLE query_cards (
    card_id TEXT PRIMARY KEY,
    spec_hash TEXT NOT NULL,
    fetch_key TEXT NOT NULL,
    mode TEXT NOT NULL,
    created_at TEXT NOT NULL,
    card_json TEXT NOT NULL
);

CREATE INDEX idx_spec_hash ON query_cards (spec_hash);
CREATE INDEX idx_created_at ON query_cards (created_at DESC);
```
- `card_id`: Unique identifier formatted as `{spec_hash[:8]}_{random_hex[:8]}`.
- `spec_hash`: SHA-256 hash of normalized spec (including intent).
- `fetch_key`: SHA-256 hash of normalized fetch parameters (excluding intent).
- `mode`: Argo data mode (`research`, `standard`, `expert`).
- `created_at`: ISO-8601 UTC timestamp string.
- `card_json`: Complete serialized JSON string of the `QueryCard` Pydantic model.

#### Table: `chat_messages`
Stores multi-turn conversational chat threads.
```sql
CREATE TABLE chat_messages (
    session_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    message_id TEXT PRIMARY KEY,
    role TEXT NOT NULL,
    kind TEXT NOT NULL,
    text TEXT NOT NULL,
    card_id TEXT,
    understood_as TEXT,
    options_json TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX idx_chat_session ON chat_messages (session_id, position);
```
- `session_id`: Multi-session isolation identifier (12-char hex UUID).
- `position`: Sequential ordering index within the session thread.
- `role`: `"user"` or `"assistant"`.
- `kind`: Message type (`"text"`, `"result"`, `"clarification"`, `"refusal"`, `"error"`, `"knowledge"`).
- `card_id`: Foreign reference linking to a card in `query_cards`.
- `understood_as`: Provenance summary string displayed in the UI caption.
- `options_json`: JSON-serialized list of interactive button pills (`ChatOption`).

---

### 2.2 Telemetry Database: `data/telemetry.sqlite`

#### Table: `inference_logs`
Logs MLOps guardrail inferences, prediction probabilities, and vocabulary drift.
```sql
CREATE TABLE inference_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    query_text TEXT NOT NULL,
    predicted_class TEXT NOT NULL,
    confidence REAL NOT NULL,
    oov_ratio REAL NOT NULL,
    latency_ms REAL NOT NULL,
    flagged_for_review INTEGER NOT NULL
);

CREATE INDEX idx_telemetry_time ON inference_logs (timestamp);
CREATE INDEX idx_telemetry_flagged ON inference_logs (flagged_for_review);
```
- `predicted_class`: One of `DATA_QUERY`, `KNOWLEDGE_QUERY`, `REFUSAL_OUT_OF_SCOPE`, `ADVERSARIAL_INJECTION`.
- `confidence`: Calibrated prediction probability from `LinearSVC` via `CalibratedClassifierCV`.
- `oov_ratio`: Out-of-Vocabulary token ratio: $1.0 - (\text{known tokens} / \text{total tokens})$.
- `flagged_for_review`: Set to `1` when `confidence < 0.70` or `oov_ratio > 0.65` for active learning curation.

---

## 3. Core Data Models (Pydantic Schemas)

### `QuerySpec` (`src/siqva/spec.py`)
```python
class QuerySpec(BaseModel):
    region: Optional[BoundingBox] = None
    basin: Optional[str] = None
    date_range: DateRange
    variables: list[Variable]       # [TEMP, PSAL, PRES, DOXY]
    depth_range: Optional[DepthRange] = None  # min_depth, max_depth
    mode: DataMode = DataMode.RESEARCH        # research, standard, expert
    intent: Intent                  # profile, map, ts, trend, thermocline, tchp, acoustic...
```

### `QueryCard` (`src/siqva/card.py`)
```python
class QueryCard(BaseModel):
    card_id: str
    spec: QuerySpec
    spec_json: str
    spec_hash: str
    fetch_key: str
    mode: DataMode
    qc_filter_description: str
    effective_depth_range: DepthRange
    source: str = "erddap"
    argopy_version: str
    xarray_version: str
    fetch_timestamp: str
    is_cached: bool
    row_count: int
    profile_count: int
    profile_count_verified: bool
    data_hash: str
    created_at: str
    question: Optional[str] = None
    chunks: Optional[list[str]] = None
    session_id: Optional[str] = None
```

---

## 4. Internal API & Dispatch Contracts

Because SIQVA is an interactive Streamlit application rather than a decoupled FastAPI backend, its internal APIs are structured as pure Python dispatch routines with deterministic inputs and outputs.

### 4.1 Chat Dispatcher Contract
- **Function**: `siqva.chat.dispatch(question, conversation_state, session_id, db_path, ...)`
- **Request Parameters**:
  ```python
  question: str                 # Max 500 chars
  conversation_state: ConversationState  # last_spec, last_question, last_card_id
  session_id: str               # 12-char hex UUID
  db_path: Path | str           # Default: "data/cards.sqlite"
  allow_llm: bool               # Default: True
  ```
- **Response Shape (`ChatMessage`)**:
  ```python
  ChatMessage(
      id="a1b2c3d4e5f67890",
      role="assistant",
      kind="result",            # or "clarification", "refusal", "knowledge"
      text="Found 36 delayed-mode profiles...",
      card_id="f6b0fd36_1a2b3c4d",
      understood_as="Understood as: Region: Bay of Bengal `rules`; Dates: 2022-04-01 to 2022-04-30 `rules`",
      options=[
          ChatOption(label="Now for salinity", action_type="query", query_text="same for salinity"),
          ChatOption(label="2023", action_type="query", query_text="now in 2023")
      ],
      created_at="2026-11-17T16:50:00Z"
  )
  ```

### 4.2 Data Pipeline Runner Contract
- **Function**: `siqva.pipeline.run_spec(spec, cache_dir, force_refresh, ...)`
- **Request Parameters**:
  ```python
  spec: QuerySpec
  cache_dir: Optional[Path]
  force_refresh: bool = False
  db_path: Optional[Path]
  wall_clock_budget: Optional[float] = 90.0
  ```
- **Response Shape (`PipelineResult`)**:
  ```python
  PipelineResult(
      status=PipelineStatus.SUCCESS,
      spec=spec,
      fetch_result=FetchResult(data=pd.DataFrame, is_cached=True, ...),
      analysis=AnalysisResult(profile_count=36, observation_count=3091, ...),
      figures={"depth_profile": go.Figure, "ts_diagram": go.Figure, "trajectory_map": go.Figure},
      card=QueryCard(...),
      script="import argopy\n...",
      error_message=None
  )
  ```

### 4.3 Grounded Knowledge Retrieval Contract
- **Function**: `siqva.knowledge.answer(question)`
- **Request Parameters**:
  ```python
  question: str
  ```
- **Response Shape (`KnowledgeAnswer`)**:
  ```python
  KnowledgeAnswer(
      kind="answer",            # or "refuse", "not_in_notes"
      text="In Argo, Real-Time (R) mode applies automated QC within 24 hours...",
      citations=[
          KnowledgeCitation(
              title="Argo Quality Control Manual for CTD and Trajectory Data",
              url_or_doi="https://www.doi.org/10.13155/33951",
              section_or_page="Section 3.1",
              checked_on="2026-11-14"
          )
      ],
      note_ids=["argo-qc-realtime-vs-delayed"],
      score=3.84,
      status="verified"
  )
  ```

---

## 5. Configuration & Environment State

All operational behaviors can be controlled via environment variables:

| Variable | Type | Default | Description |
| :--- | :---: | :---: | :--- |
| `SIQVA_LLM_BACKEND` | string | `none` | Language model backend: `openai_compatible`, `ollama`, or `none`. |
| `SIQVA_LLM_BASE_URL` | string | `""` | Base URL for OpenAI-compatible endpoint (e.g. Groq, Together, OpenRouter). |
| `SIQVA_LLM_MODEL` | string | `""` | Target model name (e.g. `llama-3.2-3b-preview`). |
| `SIQVA_LLM_API_KEY` | string | `""` | Secret bearer token for hosted LLM API (never logged). |
| `SIQVA_LLM_DAILY_CAP` | int | `500` | Global daily LLM call limit tracked in `data/llm_usage.json`. |
| `SIQVA_ADMIN` | int/bool | `0` | Controls access to MLOps administration UI and quality gate. |
| `SIQVA_MLOPS_GUARDRAIL` | int/bool | `1` | Enables/disables guardrail classifier and telemetry logging. |
| `SIQVA_DISABLE_SIZE_GUARDRAIL` | int/bool | `0` | Bypasses the 15,000 cost unit query limit when set to `1`. |
| `SIQVA_STREAM` | int/bool | `1` | Toggles word-level text streaming effect in the chat interface. |
| `SIQVA_SHARED_HISTORY` | int/bool | `1` | If `0`, isolates past query history strictly to the current session ID. |
| `SIQVA_MAX_CHUNKS` | int | `24` | Maximum allowable calendar months for a single chunked query. |
| `SIQVA_WALL_CLOCK_BUDGET` | float | `90.0` | Maximum seconds allowed for foreground remote ERDDAP requests. |
| `SIQVA_KNOWLEDGE_INCLUDE_UNVERIFIED` | int/bool | `0` | Dev flag allowing retrieval of notes tagged `[Unverified note]`. |
