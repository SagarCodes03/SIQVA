# 06 Novelties and Design Choices: SIQVA

A critical review of the architectural decisions, custom mechanisms, and non-standard engineering patterns in SIQVA. This document separates **genuinely non-standard ideas** from **standard patterns that are simply well executed**.

---

## 1. Genuinely Non-Standard Architectural Choices

### 1.1 Complete Air-Gapping: The "LLM Never Sees Data" Principle
- **What It Is**: A strict architectural firewall where the language model operates exclusively as a translator from natural language into a JSON query spec. The LLM never receives profile observations, depth levels, time-series arrays, or statistical summaries.
- **Where It Lives**: `src/siqva/spec.py`, `src/siqva/rules_parser.py`, `src/siqva/llm_parser.py`, `src/siqva/analyzer.py`.
- **How It Works**:
  1. The user asks: *"What was the average temperature in the Arabian Sea at 200m in 2022?"*
  2. The parser extracts: `spec = QuerySpec(region="Arabian Sea", date_range="2022", depth_range=[190, 210], variables=["TEMP"])`.
  3. The data is fetched and analyzed by deterministic Python code in `src/siqva/analyzer.py` and `src/siqva/operations.py`.
  4. The answer text is rendered via an exact Python template string: `f"The observation mean temperature between 190 and 210 dbar is {val:.2f} °C across {n_profs} profiles."`.
- **What Problem It Solves**: In typical "chat with your data" AI architectures, developers dump fetched rows or CSV summaries into an LLM prompt and ask the model to summarize it. This causes:
  - **Hallucinations**: Models fabricate plausible-sounding numbers or misquote averages.
  - **Token Window Limits**: Millions of ocean CTD observation rows cannot fit into an LLM prompt.
  - **Non-Determinism**: Asking the same scientific question twice produces different prose summaries.
- **How It Differs From Common Approaches**: SIQVA treats the LLM as an untrusted parameter compiler, completely eliminating it from the numerical and statistical calculation pipeline.

---

### 1.2 Cryptographic Data Hashing & Independent Reproduction Scripts
- **What It Is**: Every completed query produces an immutable `QueryCard` with a canonical SHA-256 hash of the observation matrix and generates a standalone, self-contained Python script.
- **Where It Lives**: `src/siqva/fetcher.py` (`compute_canonical_data_hash`), `src/siqva/card.py` (`generate_script`, `rerun`).
- **How It Works**:
  - `compute_canonical_data_hash()` normalizes the fetched pandas DataFrame: sorts columns alphabetically, rounds floating-point numbers to 4 decimal places, sorts rows deterministically by `(PLATFORM_NUMBER, CYCLE_NUMBER, PRES)`, and serializes to newline-delimited CSV bytes before taking the SHA-256 digest.
  - `generate_script()` emits a Python script that uses only `argopy` and standard libraries. It reproduces the exact query, applies the same QC filters, and asserts that the resulting profile count matches the card.
  - `rerun()` re-fetches the query with `force_refresh=True` and produces a `DiffSummary`. If delayed-mode quality control (DMQC) operators at Coriolis or NOAA updated sensor calibrations in the intervening months, the hash diff flags the update as a scientific dataset evolution rather than an error.
- **What Problem It Solves**: Scientific reproducibility. When an oceanographer publishes a finding based on an Argo query, colleagues can execute the generated script and verify the exact observations independently.
- **How It Differs From Common Approaches**: Most analytics platforms export static PNG charts or raw CSVs without provenance, environment version snapshots (`argopy`, `xarray`), or self-verifying execution scripts.

---

### 1.3 Intent-Decoupled Cache Keys (`fetch_key` vs `spec_hash`)
- **What It Is**: A dual-hash specification design where the data caching key is decoupled from the visualization intent.
- **Where It Lives**: `src/siqva/spec.py` (lines 239–256).
- **How It Works**:
  - `spec_hash()` hashes the entire query spec, including `intent` (e.g. `profile`, `ts`, `thermocline`). This is used as the unique identifier for `QueryCard` instances in `data/cards.sqlite`.
  - `fetch_key()` explicitly strips `intent`:
    ```python
    def fetch_dict(self) -> dict[str, Any]:
        d = self.normalized_dict()
        d.pop("intent", None)
        return d
    ```
- **What Problem It Solves**: In typical caching setups, changing from a *"depth profile"* to a *"T-S diagram"* or *"time trend"* changes the query object, resulting in a cache miss that triggers a 30–60 second remote download over ERDDAP.
- **How It Differs From Common Approaches**: Decoupling the data dependency from the presentation intent ensures that once a spatial-temporal region is downloaded, users can switch between depth profiles, T-S diagrams, and contour maps with sub-millisecond local response times.

---

### 1.4 Grounded Zero-LLM Knowledge Retrieval Engine (R1)
- **What It Is**: A conceptual oceanography answering engine that answers definitions, platform physics, and quality control rules **verbatim** from verified literature notes without invoking a language model.
- **Where It Lives**: `src/siqva/knowledge.py`.
- **How It Works**:
  - Implements a pure Python BM25 inverted index with tokenization, light stemming, domain synonym expansion (`data/knowledge_synonyms.json`), and stopword removal.
  - Compares matches against verified notes (`knowledge/notes/argo_notes.yaml`, `knowledge/notes/own_sentences.yaml`) cross-checked with `knowledge/manifest.csv`.
  - Enforces 9 deterministic refusal categories (e.g. forecasting, medical advice, commercial fishing predictions, causal attribution) loaded from `data/refusal_categories.json`.
  - Returns verbatim note text and verified literature citations (e.g. *Wong et al. 2020*, *Argo Quality Control Manual v3.9*).
- **What Problem It Solves**: RAG (Retrieval-Augmented Generation) systems routinely introduce subtle hallucinations when summarizing complex physical equations or quality control flag definitions.
- **How It Differs From Common Approaches**: Almost all modern AI assistants use RAG with an LLM summarizer. SIQVA deliberately eliminates the LLM entirely: if a verified human-written note exists, it is served verbatim; if not, it refuses with an honest *"not in my notes"* disclaimer.

---

### 1.5 Physical Honesty Guardrails in TEOS-10 Calculations
- **What It Is**: Scientific constraint validation built directly into the ocean thermodynamics and acoustics pipeline.
- **Where It Lives**: `src/siqva/physics.py`.
- **How It Works**:
  - **SOFAR Channel Axis**: The SOFAR deep sound waveguide requires profile sampling depth $\ge 1000\text{ m}$ AND must be a true interior minimum with higher sound speeds both above and below (requiring at least 3 discrete measurements on each side). If a profile only reaches 600m, or if the minimum is at the very bottom level, it returns `None` rather than fabricating an artificial waveguide axis.
  - **Sonic Layer Depth (SLD)**: If the maximum sound speed occurs at the shallowest sampled level ($< 15\text{ m}$), `sld_is_surface = True` is flagged, explicitly noting that no surface acoustic duct exists.
  - **TCHP Integration**: Strictly integrates downward to the $26^\circ\text{C}$ isotherm ($Z_{26}$); deep warm thermal inversions located beneath cooler layers ($< 26^\circ\text{C}$) are mathematically excluded from cyclone heat content calculations.
- **What Problem It Solves**: Automated oceanographic code often returns misleading or unphysical numbers when profiles fail to sample the target ocean layer.
- **How It Differs From Common Approaches**: Standard scientific tutorials run mathematical formulas blindly without verifying vertical sampling completeness.

---

## 2. Standard Patterns (Just Well Executed)

### 2.1 Hybrid Rules-First Parser with LLM Tie-Breaker
- **Where It Lives**: `src/siqva/parser.py`, `src/siqva/rules_parser.py`, `src/siqva/llm_parser.py`.
- **Classification**: Standard compiler / NLP fallback pattern.
- **Why It Is Well Done**: The rule-based parser handles 90%+ of common query variations (ISO dates, year ranges, relative months, coordinates regex, canonical regions, and variable aliases). The LLM is only invoked for fields that rules leave unfilled, passing a minimal JSON schema for just those missing parameters.

### 2.2 Multi-Month Calendar Chunking
- **Where It Lives**: `src/siqva/chunking.py`.
- **Classification**: Standard time-series chunking and map-reduce assembly.
- **Why It Is Well Done**: Automatically splits oversized requests into monthly segments, fetches and caches them independently, concatenates them, and deduplicates records by `(PLATFORM_NUMBER, CYCLE_NUMBER, PRES, TIME)`.

### 2.3 Stratified Observation Downsampling for Visualizations
- **Where It Lives**: `src/siqva/plots.py` (`_stratified_sample_observations`).
- **Classification**: Standard data visualization optimization.
- **Why It Is Well Done**: When a query returns 60,000+ observations, rendering raw scatter points crashes the browser canvas. SIQVA samples at most 5,000 observations stratified evenly across depth levels within each profile, ensuring that surface boundary layers, thermoclines, and deep abyssal points remain visually representative.

### 2.4 Lightweight MLOps Guardrail Pipeline
- **Where It Lives**: `src/siqva/mlops_guardrail.py`, `scripts/train_guardrail.py`.
- **Classification**: Standard classical NLP classification pipeline.
- **Why It Is Well Done**: Uses character n-grams and word TF-IDF fed to `CalibratedClassifierCV(LinearSVC)`. It executes in $< 0.6\text{ ms}$, requires zero GPU or PyTorch dependencies, and tracks vocabulary drift (OOV ratio) and prediction confidence to flag ambiguous queries into an active learning queue.
