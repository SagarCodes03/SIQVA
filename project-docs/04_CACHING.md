# 04 In-Depth Caching Architecture: SIQVA

Caching is the foundational backbone of SIQVA. Remote oceanographic data servers (such as Coriolis and NOAA ERDDAP) typically exhibit latencies ranging from **15 to 90 seconds** per spatial-temporal query. Without rigorous, multi-tiered caching, conversational interaction and real-time visualization would be unusable.

This document details every caching mechanism across the repository.

---

## 1. Regional Dataset Parquet Disk Cache

### Implementation Location
- **Files**: `src/siqva/fetcher.py` (lines 760–806, 915–960), `src/siqva/spec.py` (lines 243–256).
- **Functions**: `fetch()`, `is_cache_entry_valid()`, `spec.fetch_key()`, `spec.fetch_dict()`.

### Stored Data Shape
- **Data File**: `cache/{fetch_key}.parquet`
  - Binary columnar Apache Parquet format containing standard Argo physical variables: `PLATFORM_NUMBER` (int/str), `CYCLE_NUMBER` (int), `TIME` (datetime64), `LATITUDE` (float), `LONGITUDE` (float), `PRES` (float), `TEMP` (float), `PSAL` (float), and associated QC flags (`PRES_QC`, `TEMP_QC`, `PSAL_QC`).
- **Sidecar Metadata File**: `cache/{fetch_key}.json`
  ```json
  {
    "src": "erddap",
    "source": "erddap",
    "argopy_version": "1.5.0",
    "xarray_version": "2026.9.0",
    "fetch_timestamp": "2026-11-14T17:53:50.974508Z",
    "row_count": 3091,
    "profile_count": 36,
    "data_hash": "f6b0fd36730ce2c1f72be37a03deab10e5fc4cdc9632614555f1418f66de5dd6",
    "fetch_key": "09552a000285dcfd57b78027e3422573bd42dd92398ec7b4f0d2616b69940740"
  }
  ```

### Cache Key Construction
The cache key is computed deterministically in `spec.fetch_key()`:
1. Produces a normalized Python dictionary via `spec.fetch_dict()`.
2. Coordinates are rounded to 4 decimals; depth is rounded to 2 decimals; dates are ISO-8601 strings; variables are alphabetically sorted strings; mode is normalized.
3. **Critical Design Choice**: `intent` is explicitly stripped (`d.pop("intent", None)`).
4. Deterministic JSON is emitted: `json.dumps(d, sort_keys=True, separators=(",", ":"))`.
5. The 64-character SHA-256 hexadecimal digest is computed:
   $$\text{fetch\_key} = \text{SHA256}(\text{fetch\_json})$$

### Value Format & Size Considerations
- Compressed via Snappy within Apache Parquet.
- Typical file size: 50 KB to 2.5 MB per regional query (compared to 15–50 MB for raw netCDF or uncompressed CSV).

### TTL, Expiration & Invalidation Policies
Implemented in `is_cache_entry_valid()`:
1. **`DataMode.RESEARCH`**:
   - TTL is **90 days** (`DEFAULT_RESEARCH_CACHE_EXPIRY_DAYS`). Delayed-mode Argo data is scientifically validated and changes infrequently.
   - **Library Version Invalidation**: If the installed version of `argopy` differs from `metadata.argopy_version`, the cache entry is immediately invalidated to prevent stale accessor behavior.
2. **`DataMode.STANDARD` & `DataMode.EXPERT`**:
   - TTL is **7 days** (`DEFAULT_CACHE_EXPIRY_DAYS`). Real-time data undergoes continuous calibration and updates as floats transmit new profiles.
3. **Manual Invalidation**: `force_refresh=True` bypasses disk reads and re-fetches from ERDDAP.

### Read/Write Actors & Hit/Miss Flow
- **Writers**: `fetch()` (`src/siqva/fetcher.py`).
- **Readers**: `fetch()`, `pipeline.run_spec()`, `app/chat_ui.py` (`restore_card_result()`).
- **Flow**:
  - **Hit**: File exists $\to$ parse sidecar JSON $\to$ check `is_cache_entry_valid()` $\to$ `pd.read_parquet()` $\to$ `audit_qc()` $\to$ return `FetchResult(is_cached=True)` in **$< 15\text{ ms}$**.
  - **Miss**: Check size limits $\to$ query remote ERDDAP $\to$ compute `canonical_data_hash` $\to$ serialize Parquet and JSON $\to$ return `FetchResult(is_cached=False)`.

### Problem Solved & Risks
- **Problem**: Eliminates duplicate 40-second network requests when users switch tabs or request different visualization intents over the same data.
- **Risks**: Concurrent processes writing to the same `{fetch_key}.parquet` could cause file corruption during incomplete writes (no file locking or atomic temporary file renaming is currently used).

---

## 2. Individual Profile Disk Cache (`fetch_sample`)

### Implementation Location
- **Files**: `src/siqva/fetcher.py` (lines 969–1035).
- **Functions**: `compute_profile_cache_key()`, `fetch_sample()`.

### Stored Data Shape
- **File Pattern**: `cache/prof_{wmo}_{cycle}_{mode}_{hash}.parquet`
  - E.g. `cache/prof_1901898_132_research_e8a243d3bf2c6f05.parquet`.
  - Single-profile CTD levels for platform `wmo` and cycle number `cycle`.

### Cache Key Construction
```python
var_strs = sorted([getattr(v, "value", str(v)).upper() for v in variables])
var_key = "_".join(var_strs) if var_strs else "ALL"
raw = f"profile_{mode_str}_{var_key}_{wmo}_{cycle}"
h = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
return f"prof_{wmo}_{cycle}_{mode_str}_{h}"
```

### TTL, Eviction & Invalidation
- **TTL**: Indefinite (no time-based expiry). Delayed-mode single profiles are permanently archived scientific measurements.
- **Eviction**: None implemented; persists until directory cleanup.

### Problem Solved & Risks
- **Problem**: When rendering sample visualizations (e.g. 12 profiles), fetching 12 individual profiles from ERDDAP sequentially would take $12 \times 4\text{ s} \approx 48\text{ s}$. Per-profile caching ensures individual profiles fetched across different sample queries are reused instantly.
- **Risks**: Accumulation of thousands of small `.parquet` files in `cache/` over long periods.

---

## 3. Multi-Month Calendar Chunk Cache

### Implementation Location
- **Files**: `src/siqva/chunking.py` (lines 200–395).
- **Functions**: `fetch_chunked()`, `split_date_range_into_months()`.

### Stored Data Shape
- Reuses the standard regional Parquet cache, saving each calendar month slice under its own monthly `fetch_key`.

### Cache Key Construction
- Derived from `spec.model_copy(update={"date_range": month_range}).fetch_key()`.

### Hit/Miss Flow & Invalidation
- When a user requests e.g. a 6-month period (Jan–Jun 2022), `fetch_chunked()` iterates through the 6 monthly slices.
- If March and April are already cached from a previous query, they are loaded in $< 10\text{ ms}$; only January, February, May, and June are fetched over the network.
- Assembled DataFrame is deduplicated by `(PLATFORM_NUMBER, CYCLE_NUMBER, PRES, TIME)`.

### Problem Solved & Risks
- **Problem**: Overcomes ERDDAP single-request timeout limits while maximizing shared cache hits across overlapping date queries.

---

## 4. In-Memory Float Index LRU Cache

### Implementation Location
- **Files**: `src/siqva/floatindex.py` (lines 140–160).
- **Functions**: `_load_df_cached()`.

### Stored Data Shape
- In-memory `pd.DataFrame` containing active global float positions: `wmo` (int), `cycle_number` (int), `latitude` (float), `longitude` (float), `date` (datetime64), `institution` (str), `is_delayed` (bool).
- Size: ~15 MB resident in RAM for ~150,000 global profile records.

### Cache Key & Eviction
- Python `functools.lru_cache(maxsize=1)`.
- Keyed on `(str(path.resolve()), path.stat().st_mtime)`.
- Automatically evicts and reloads if the underlying `data/float_index.parquet` file is rebuilt or updated on disk.

### Problem Solved & Risks
- **Problem**: Query planning and map generation need profile counts in $< 2\text{ ms}$. Reading 15 MB Parquet from disk on every chat message would cause UI lag.

---

## 5. In-Memory Grounded Knowledge Base & BM25 Index Cache

### Implementation Location
- **Files**: `src/siqva/knowledge.py` (lines 400–460).
- **Variables**: `_ENTRIES_CACHE: Optional[list[KnowledgeEntry]]`, `_INDEX_CACHE: Optional[tuple[list[KnowledgeEntry], dict]]`.
- **Functions**: `_load_entries_cached()`, `_get_index_cached()`, `reset_knowledge_index()`.

### Stored Data Shape
- List of ~100 parsed `KnowledgeEntry` objects.
- Pre-built BM25 inverted index dictionary containing document frequencies, document lengths, and token posting lists.

### Eviction & Invalidation
- Process-lifetime module singleton.
- Explicitly invalidated via `reset_knowledge_index()` whenever notes are modified or during test suite runs with `SIQVA_KNOWLEDGE_INCLUDE_UNVERIFIED` toggling.

---

## 6. Daily LLM Usage Counter Disk Cache

### Implementation Location
- **Files**: `src/siqva/llm_parser.py` (lines 150–215).
- **Functions**: `get_daily_calls()`, `increment_daily_calls()`.
- **File**: `data/llm_usage.json`.

### Stored Data Shape
```json
{
  "date": "2026-11-17",
  "count": 14
}
```

### Cache Invalidation & Concurrency
- Automatically resets `count` to `0` whenever `date != datetime.now(timezone.utc).strftime("%Y-%m-%d")`.
- Guarded by a process-level `threading.Lock()` (`_usage_lock`).
- **Limitation**: Concurrency protection is thread-safe within a single process, but does not provide multi-process inter-process file locking.

---

## 7. Database Query Card Cache (`data/cards.sqlite`)

### Implementation Location
- **Files**: `src/siqva/card.py` (lines 200–350).
- **Functions**: `save_card()`, `load_card()`, `list_cards()`.
- **Table**: `query_cards` in `data/cards.sqlite`.

### Stored Data Shape
- Table schema: `card_id` (PK), `spec_hash` (indexed), `fetch_key`, `mode`, `created_at` (indexed DESC), `card_json` (serialized JSON of `QueryCard`).

### Cache Hit Flow (History Click)
- When a user clicks a past query in the sidebar, `app/ui.py` invokes `load_card(card_id)`.
- If the corresponding Parquet dataset exists in `cache/{card.fetch_key}.parquet`, `restore_card_result()` rebuilds the entire visualization and analysis state instantly without contacting ERDDAP.

---

## 8. Streamlit In-Memory Session State Cache

### Implementation Location
- **Files**: `app/ui.py`, `app/chat_ui.py`.
- **Dictionary**: `st.session_state`.
- **Stored Keys**: `chat_messages` (list of `ChatMessage`), `active_page`, `conversation_state`, `session_id`, `enable_mlops_guardrail`.
- **Scope & Expiry**: Tied to the active browser WebSocket connection. Cleared on browser tab closure or session reset.

---

## 9. Areas Where Caching is Missing (Gaps & Architectural Debt)

1. **HTTP Conditional Requests to ERDDAP**:
   - `argopy.DataFetcher` does not issue conditional HTTP `ETag` or `If-Modified-Since` requests. When a 7-day cache expires for standard mode, it downloads the entire netCDF payload even if zero observations have changed.
2. **In-Memory Query Result Cache**:
   - There is no LRU cache for recently parsed `QuerySpec` or loaded DataFrames in Python RAM. Every Streamlit rerun reads the `.parquet` file from disk.
3. **Plotly Figure Caching**:
   - Complex Plotly figures (e.g. 5,000 downsampled points across T-S diagrams) are serialized and re-rendered from scratch on every rerun instead of caching figure JSON representations.
