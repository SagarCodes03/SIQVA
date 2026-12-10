# 01 Overview: SIQVA

## 1. Executive Summary & Purpose

**SIQVA** (Smart Interface for Query and Visualization of Argo Data, formerly *ArgoCard* / *FloatChat-R*) is a specialized scientific web application and deterministic query pipeline. It allows oceanographers, researchers, and students to query global ocean profiling observations from the international **Argo Float Program** using plain, natural-language English (e.g., *"salinity profile in the Arabian Sea during May 2022"* or *"what is the thermocline depth?"*).

In conventional research, fetching Argo data requires writing multi-step Python or MATLAB scripts using specialized netCDF/ERDDAP libraries, parsing quality control flags (QC 1 to 9), handling pressure-to-depth conversions, and tracking dataset versions. 

SIQVA solves this by providing:
1. **Natural Language Translation to Constrained Specs**: Translating casual human queries into strict, validated JSON specifications (`QuerySpec`).
2. **Deterministic Data Access & Physics**: Fetching real ocean measurements via `argopy`, running internationally standardized **TEOS-10** thermodynamics and sound speed calculations (`gsw`), and rendering interactive Plotly visualizations under an oceanic dark theme.
3. **Guaranteed Zero Numerical Hallucination**: Adhering to the non-negotiable principle: **The LLM never sees raw data values, and all numbers come from code**. The language model acts solely as a parser for missing query parameters.
4. **Reproducible Query Cards**: Every successful query packages an immutable `QueryCard` containing execution metadata, environment versions (`argopy`, `xarray`), a cryptographic SHA-256 data hash, and a self-contained, runnable Python script that independently reproduces the fetch and calculations.
5. **Zero-Hallucination Grounded Knowledge Retrieval**: Oceanographic terminology, platform physics, and Argo rules are answered verbatim from human-verified literature notes cross-referenced against a strict manifest (`knowledge/manifest.csv`) with zero LLM generation.

---

## 2. Target Audience & Primary Use Cases

### Target Audience
- **Physical Oceanographers & Marine Scientists**: Quick exploratory analysis of temperature, salinity, and density across basins without writing custom data extraction scripts.
- **Climate & Cyclone Researchers**: Rapid computation of Tropical Cyclone Heat Potential (TCHP) down to the 26°C isotherm ($Z_{26}$) and barrier layer stratification.
- **Underwater Acoustics Engineers**: Instant generation of sound speed profiles, Sonic Layer Depth (SLD), and deep SOFAR acoustic channel axis depths.
- **Educators & Students**: Learning oceanographic concepts (e.g. Mixed Layer Depth, TEOS-10 vs EOS-80, delayed-mode quality control) with citation-grounded definitions.

### Main Features
- **Conversational Chat Terminal (`app/chat_ui.py`, `src/siqva/chat.py`)**: Persistent, scrollable multi-turn chat interface with avatar support, markdown text streaming, and session isolation.
- **Hybrid Parser (`src/siqva/rules_parser.py`, `src/siqva/parser.py`)**: High-speed deterministic regex and gazetteer resolution first, falling back to a constrained local or hosted LLM (OpenAI-compatible / Ollama) only for ambiguous or missing parameters.
- **Strict Spatial & Size Guardrails (`src/siqva/validator.py`)**: Rejects queries exceeding 15,000 cost units ($\text{Area} \times \text{Days} \times [\text{Depth} / 500\text{ dbar}]$) or crossing the 180° antimeridian, returning actionable suggestions on how to narrow the request.
- **Multi-Month Calendar Chunking (`src/siqva/chunking.py`)**: Automatically splits large queries spanning several months into independent monthly chunks, fetching and caching them individually in Parquet format.
- **On-Demand TEOS-10 Physics Engine (`src/siqva/physics.py`)**: Calculates density Mixed Layer Depth (MLD, 0.03 kg/m³ threshold), Isothermal Layer Depth (ILD, 0.2°C threshold), Barrier Layer Thickness (BLT), $Z_{20}$ thermocline proxy, TCHP ($Z_{26}$), and sound speed profiles.
- **Deterministic Statistical Operations (`src/siqva/operations.py`, `src/siqva/comparison.py`)**: Evaluates `mean`, `median`, `min`, `max`, `std`, and dual-dataset differences ($\Delta = A - B$) using template-based generation without subjective wording.
- **Reproducible Card System (`src/siqva/card.py`)**: Generates standalone Python scripts and allows re-running past queries to detect newly published delayed-mode adjustments (DMQC).

---

## 3. Technology Stack & Architectural Rationale

The project strictly curates its dependencies to avoid bloated frameworks, cloud database dependencies, or heavy deep-learning runtimes:

| Technology | Version / Spec | Primary Role | Architectural Rationale |
| :--- | :--- | :--- | :--- |
| **Python** | `3.11+` | Core Runtime | Modern typing support (`type \| None`), high-performance asyncio, and broad scientific library support. |
| **Streamlit** | `1.57.0` | UI Framework | Rapid prototyping of reactive data apps with native session state, chat widgets, and Plotly chart rendering. |
| **Pydantic** | `2.12.5` | Data Modeling & Validation | Enforces strict type schemas for `QuerySpec`, `BoundingBox`, and `QueryCard`; handles immutable configs and serialization. |
| **argopy** | `1.5.0` | Argo Data Ingestion | The official Python library for Argo data management; abstracts ERDDAP API endpoints and user data modes (`research`, `standard`, `expert`). |
| **xarray** | `2026.9.0` | Multi-dimensional Data | Native handling of netCDF-like oceanographic profile datasets from Argo. |
| **pandas** & **pyarrow** | `2.3.3` / `23.0.1` | Tabular Data & Parquet | High-speed on-disk caching using Apache Parquet format, offering 10x faster reads and 5x compression compared to CSV/JSON. |
| **plotly** | `7.1.0` | Interactive Visualizations | High-performance interactive charting (zoom, pan, hover tooltips) in browser canvas with unified custom dark theme styling. |
| **gsw** | `3.6.23` | TEOS-10 Ocean Physics | The Gibbs SeaWater oceanographic toolbox; standard implementation of the International Thermodynamic Equation of Seawater 2010. |
| **rapidfuzz** | `3.14.6` | Fuzzy String Matching | Fast C++ based Levenshtein distance matching for gazetteer region names, domain gate typo handling, and glossary lookups. |
| **dateparser** | `1.4.3` | Date Extraction | Normalizes complex natural-language relative and absolute dates (e.g. *"past 3 weeks"*, *"March 2022"*). |
| **SQLite3** | Standard Library | Embedded Storage | Zero-dependency local persistence for cards (`data/cards.sqlite`) and MLOps logs (`data/telemetry.sqlite`). |
| **scikit-learn** & **joblib** | `1.8.0+` / `1.3.0+` | MLOps Guardrail | Lightweight TF-IDF + LinearSVC pipeline executing out-of-domain classification in `< 0.6 ms` without GPU or PyTorch overhead. |
| **requests** / **ollama** | `2.31+` / `0.6.3` | Swappable LLM Backends | Connects to hosted OpenAI-compatible APIs (Groq, Together, OpenRouter) or local Ollama instances (`llama3.2`). |
| **pytest** | `9.1.1` | Automated Testing | Comprehensive test framework supporting parameterized tests, app mocks, and marker-based network exclusions. |

---

## 4. How to Run SIQVA (From Real Configs)

### 4.1 Prerequisites
- Python 3.11 or higher installed on your system.
- Git.

### 4.2 Virtual Environment & Dependency Installation
From the root directory of the project:

```powershell
# Windows (PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

```bash
# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4.3 Language Model Configuration (Optional)
By default, SIQVA runs in **Rules-Only mode** (`SIQVA_LLM_BACKEND=none`), requiring zero API keys and zero local LLMs. If you want to enable the fallback parser for questions that rules leave ambiguous, configure an LLM backend via environment variables or in `.streamlit/secrets.toml`:

#### Option A: Hosted OpenAI-Compatible Endpoint (Recommended for Cloud/Hosted Environments)
```powershell
$env:SIQVA_LLM_BACKEND="openai_compatible"
$env:SIQVA_LLM_BASE_URL="https://api.groq.com/openai/v1"
$env:SIQVA_LLM_MODEL="llama-3.2-3b-preview"
$env:SIQVA_LLM_API_KEY="your-actual-api-key"
$env:SIQVA_LLM_JSON_MODE="json_object"
```

#### Option B: Local Ollama (Offline / Private)
Ensure Ollama is installed and running with the `llama3.2` model (`ollama run llama3.2`):
```powershell
$env:SIQVA_LLM_BACKEND="ollama"
$env:OLLAMA_HOST="http://localhost:11434"
$env:OLLAMA_MODEL="llama3.2"
```

### 4.4 Launching the Web Application
Run the Streamlit entrypoint located at `app/ui.py`:

```powershell
# Launch Streamlit with PYTHONPATH pointing to src/
$env:PYTHONPATH="src;."
streamlit run app/ui.py --server.port 8501
```

Once started, open your web browser at:
```
http://localhost:8501
```

### 4.5 Running the Automated Test Suite & Benchmarks

```powershell
# 1. Run all unit, offline, and physics tests (excludes remote network hits)
pytest -q -m "not network"

# 2. Run the internal parser regression benchmark (evaluates 20 development questions)
python benchmark/run_eval.py

# 3. Run the zero-hallucination knowledge evaluation benchmark
python benchmark/run_knowledge_eval.py

# 4. (Optional) Run the MLOps quality gate test
pytest tests/test_mlops_gate.py
```
