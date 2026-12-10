# 07 Risks, Bugs, and Cleanup: SIQVA

This document highlights the bugs, security concerns, dead code, duplicated logic, scaling bottlenecks, and half-finished AI-generated patterns identified during onboarding.

---

## 1. Concrete Bugs Discovered in Code

### Bug 1: Vibe-Coding UI Oversight: Admin Toggle Bypassed in Sidebar
- **File**: `app/ui.py` (lines 1474, 1525–1528).
- **The Issue**: Line 1474 defines:
  ```python
  is_admin = os.environ.get("SIQVA_ADMIN", "0").strip() == "1"
  ```
  However, on lines 1525–1528, the MLOps navigation button is rendered directly without checking `if is_admin:`:
  ```python
  if st.button(m_label, use_container_width=True, key="nav_mlops_btn"):
      st.session_state["active_page"] = "mlops"
      st.rerun()
  ```
- **Consequence**: The button `"○  MLOps & Telemetry"` is visible to every normal user by default, directly violating the specification in `AGENTS.md` (*"MLOps guardrail and telemetry monitors are isolated behind SIQVA_ADMIN=1 (hidden from sidebar and disabled by default)"*) and causing `tests/test_ui_chat.py::test_mlops_page_and_toggle_hidden_without_admin` to fail during automated testing.
- **Fix**: Indent lines 1525–1528 inside an `if is_admin:` block.

---

### Bug 2: Test Isolation Failure: Streamlit Session State Leaking Across Pytest Process
- **File**: `src/siqva/mlops_guardrail.py` (lines 40–46).
- **The Issue**:
  ```python
  try:
      import streamlit as st
      if hasattr(st, "session_state") and "enable_mlops_guardrail" in st.session_state:
          return bool(st.session_state["enable_mlops_guardrail"])
  except Exception:
      pass
  ```
  When running pytest across the full test suite, earlier tests (e.g. `test_chat_app.py` or `test_ui_smoke.py`) initialize Streamlit's global `session_state`. When subsequent tests in `test_mlops_gate.py` run in bare Python mode and monkeypatch `SIQVA_ADMIN` out of the environment, `is_guardrail_enabled()` still detects `st.session_state["enable_mlops_guardrail"] = True` on the imported `st` module.
- **Consequence**: `tests/test_mlops_gate.py::test_mlops_disabled_by_default_without_admin` and `test_guardrail_toggle_behavior` fail when run as part of the full test suite, but pass 100% when run in isolation.
- **Fix**: In `mlops_guardrail.py`, verify that a valid Streamlit runtime script context exists (`streamlit.runtime.scriptrunner.get_script_run_ctx() is not None`) before inspecting `st.session_state`.

---

### Bug 3: Scikit-Learn Model Version Mismatch
- **File**: `models/guardrail_prod.joblib`.
- **The Issue**: The serialized guardrail model was trained using scikit-learn version **1.9.1**, but the runtime environment and `requirements.txt` install version **1.8.0**.
- **Consequence**: Emits over 500 `InconsistentVersionWarning` warnings during test runs:
  ```text
  InconsistentVersionWarning: Trying to unpickle estimator Pipeline from version 1.9.1 when using version 1.8.0.
  ```
  Unpickling models across different scikit-learn minor versions is vulnerable to silent mathematical shifts or runtime crashes if internal transformer attributes change.
- **Fix**: Re-run `python scripts/train_guardrail.py` in the current environment to regenerate `models/guardrail_prod.joblib` using the installed scikit-learn version.

---

## 2. Security & Integrity Concerns

### 2.1 Concurrency & Multi-Process SQLite Locking
- **Files**: `src/siqva/card.py`, `src/siqva/chat.py`, `src/siqva/mlops_guardrail.py`.
- **The Issue**: All cards, chat messages, and telemetry logs write to local SQLite files (`data/cards.sqlite`, `data/telemetry.sqlite`). While SQLite supports concurrent readers, concurrent write transactions across multiple processes without busy retry timeouts raise:
  ```python
  sqlite3.OperationalError: database is locked
  ```
- **Recommendation**: Set `timeout=30.0` and enable WAL mode (`PRAGMA journal_mode=WAL;`) during SQLite initialization in `_init_db()`.

### 2.2 Lack of Atomic File Writes for Parquet Caching
- **File**: `src/siqva/fetcher.py` (line 919).
- **The Issue**: DataFrames are written directly to `cache/{fetch_key}.parquet` via `df.to_parquet(parquet_path)`. If the process is terminated (e.g. user abort, server restart) while writing, a corrupt, half-written Parquet file remains on disk. Subsequent queries reading that file will crash.
- **Recommendation**: Write to a temporary file first (`{fetch_key}.tmp.parquet`) and atomically rename it to `{fetch_key}.parquet` using `os.replace()`.

---

## 3. Dead Code & Repository Cleanup

### 3.1 Redundant UI Reference Snapshots
- **Directory**: `docs/ui_reference/` (contains `chat.css`, `chat_ui.py`, `ui.py`).
- **The Issue**: These files are stale snapshots of `app/ui.py` and `app/chat_ui.py` (~4,000 total lines of code). They are not imported anywhere in the application or test suite.
- **Recommendation**: Delete `docs/ui_reference/` or move to an explicit archive folder.

### 3.2 Ephemeral Review Benchmarks & Captured Text Dumps
- **Directory**: `scripts/review/`.
- **The Issue**: Contains developer scrap files:
  - `bench_baseline_out.txt`
  - `f4_test2.txt`
  - `f4_test_out.txt`
  - `pytest_err.txt`
  - `pytest_out.txt`
  - `smoke_test_out.txt`
- **Recommendation**: Remove text captures from Git tracking and add `scripts/review/*.txt` to `.gitignore`.

### 3.3 Orphan Test Database Artifacts in Project Root
- **File**: `test_benchmark_card.sqlite`.
- **The Issue**: A temporary SQLite database generated during benchmark test execution was left in the repository root.
- **Recommendation**: Remove from Git tracking and ensure test runners use `tmp_path` fixtures exclusively.

---

## 4. Half-Finished / "Vibe Coded" Patterns (Post-MVP Debt)

### 4.1 Biogeochemical (BGC) & Deep Argo Scope
- **The Issue**: `Variable.DOXY` (Dissolved Oxygen) and `Intent.OMZ` (Oxygen Minimum Zone) exist as enum values in `src/siqva/spec.py` and have plot templates in `src/siqva/plots.py`. However, `AGENTS.md` explicitly lists BGC Argo as post-MVP scope.
- **Reality**: Core Argo fetching in `fetcher.py` queries standard physical profiles (`TEMP`, `PSAL`, `PRES`). Fetching `DOXY` from Coriolis requires BGC profile files (synthetic profile datasets), which are not fully handled in the current `fetcher.py` logic. If a user asks for DOXY in research mode, ERDDAP may return missing values.

### 4.2 Full-Required Planning Alternatives
- **The Issue**: In `src/siqva/planner.py`, intents like `CLIMATOLOGY`, `OMZ`, and `DRIFT` are marked `DataNeed.FULL_REQUIRED`. When a query is oversized, `plan_request()` suggests alternatives (`PlanOption`), but selecting some alternatives in the UI does not smoothly re-trigger the planner without manual parameter re-entry.

---

## 5. Scaling Bottlenecks

### 5.1 Unbounded Disk Cache Growth
- **The Issue**: Every new region or monthly chunk writes a `.parquet` file to `cache/`. There is no background eviction worker or maximum size cap on the `cache/` directory.
- **Risk**: After thousands of queries, `cache/` can consume tens of gigabytes of disk space on a hosted server.
- **Recommendation**: Implement an LRU disk pruning script (`scripts/prune_cache.py`) that purges cached files not accessed in the last 60 days if the total directory size exceeds 10 GB.

### 5.2 Float Index Monolithic Memory Footprint
- **The Issue**: `data/float_index.parquet` currently contains ~150,000 active profile positions (~15 MB in RAM).
- **Risk**: As the float index is expanded to cover the entire historical 25-year Argo dataset (over 2.5 million profiles), loading the full index into pandas memory will consume hundreds of megabytes and degrade startup latency.
- **Recommendation**: Migrate `floatindex.py` from an in-memory pandas DataFrame to DuckDB or an indexed SQLite spatial table.
