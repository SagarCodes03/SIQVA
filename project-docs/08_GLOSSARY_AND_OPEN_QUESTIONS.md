# 08 Glossary and Open Questions: SIQVA

## 1. Domain & Project-Specific Glossary

- **Argo Program**: A global array of ~4,000 autonomous robotic profiling floats that drift in the deep ocean, measuring temperature, salinity, and pressure from the surface down to 2,000 meters every 10 days.
- **WMO ID**: World Meteorological Organization 7-digit identification number uniquely assigned to each physical profiling float (e.g. `2902388`).
- **Cycle Number**: Sequential ascent count for a given float. Cycle 0 represents initial deployment; subsequent cycles represent 10-day cycles of descent, parking, and ascending profile measurement.
- **Profile**: A single vertical trajectory of seawater measurements taken by a float as it ascends from depth to the ocean surface. A profile is uniquely identified by `(PLATFORM_NUMBER, CYCLE_NUMBER)`.
- **CTD**: Conductivity, Temperature, and Depth sensor package mounted on the head of an Argo float. Conductivity is converted to practical salinity; pressure is converted to depth.
- **dbar (decibar)**: Oceanographic unit of hydrostatic pressure. One decibar roughly corresponds to one meter of ocean depth ($1\text{ dbar} \approx 1\text{ m}$). Core Argo floats profile to 2,000 dbar.
- **PSU / PSS-78**: Practical Salinity Unit under the Practical Salinity Scale 1978. A dimensionless conductivity ratio calibrated against standard seawater.
- **TEOS-10**: The International Thermodynamic Equation of Seawater 2010, the official UNESCO/IOC standard replacing EOS-80. Defines Absolute Salinity ($S_A$, $\text{g/kg}$), Conservative Temperature ($\Theta$, $^\circ\text{C}$), and potential density anomaly ($\sigma_0$).
- **GSW**: Gibbs SeaWater oceanographic toolbox (`gsw` in Python), the official reference library implementing TEOS-10 equations.
- **Data Modes (`R`, `A`, `D`)**:
  - **Real-Time (`R`)**: Data uploaded via satellite within 24 hours of float surfacing; subjected only to automated gross-error quality checks.
  - **Adjusted (`A`)**: Real-time data with preliminary sensor drift calibrations applied.
  - **Delayed-Mode (`D`)**: High-accuracy data subjected to in-depth scientific quality control (DMQC) by oceanographers ~12 months after collection, comparing against historical shipboard CTD references.
- **Quality Control (QC) Flags (0–9)**: Standard Argo flag scale:
  - `1`: Good data (passed all tests).
  - `2`: Probably good data.
  - `3`: Bad data that may be correctable.
  - `4`: Bad data (must be discarded).
  - `9`: Missing or unmeasured value.
- **SIQVA User Data Modes**:
  - **`research`**: Strict delayed-mode data only (`DATA_MODE == 'D'`), requiring `QC = 1` for all variables and merging adjusted corrections into primary columns.
  - **`standard`**: Combines real-time and delayed-mode data, retaining `QC = 1` and `QC = 2`.
  - **`expert`**: Complete unfiltered dataset with all QC flags (0–9) and raw unadjusted values intact.
- **MLD (Mixed Layer Depth)**: The depth of the quasi-homogeneous upper ocean layer mixed by winds and surface cooling. In SIQVA, defined as the first level where potential density increases by $\Delta\sigma_0 = +0.03\text{ kg/m}^3$ relative to 10m (*de Boyer Montégut et al., 2004*).
- **ILD (Isothermal Layer Depth)**: The depth where ocean temperature drops by $\Delta T = -0.2^\circ\text{C}$ relative to 10m.
- **BLT (Barrier Layer Thickness)**: The difference $\max(0, \text{ILD} - \text{MLD})$. Occurs when strong freshwater plumes (e.g. Bay of Bengal monsoon runoff) stratify the upper layer, trapping heat beneath a shallow salinity halocline.
- **$Z_{20}$ Thermocline Proxy**: The depth of the $20.0^\circ\text{C}$ isotherm, acting as a physical proxy for the core of the tropical thermocline.
- **$Z_{26}$ & TCHP**: Depth of the $26.0^\circ\text{C}$ isotherm and Tropical Cyclone Heat Potential. Measures upper ocean thermal energy integrated relative to $26^\circ\text{C}$ in $\text{kJ/cm}^2$ available to fuel hurricane intensification (*Leipper & Volgenau, 1972*).
- **Sonic Layer Depth (SLD)**: Near-surface depth of maximum sound speed in the acoustic surface duct.
- **SOFAR Channel Axis**: Sound Fixing and Ranging deep sound speed minimum waveguide, enabling low-frequency acoustic signals to propagate transoceanic distances.
- **QueryCard**: An immutable record of an executed query stored in `data/cards.sqlite`, linking the exact parameters, data mode, versions (`argopy`, `xarray`), cryptographic SHA-256 data hash, and a standalone runnable Python script.
- **Cost Cap Guardrail**: Safety limit capping queries at **15,000 cost units** ($\text{Area} \times \text{Days} \times [\text{Depth} / 500\text{ dbar}]$) to prevent overloading remote ERDDAP servers.
- **Antimeridian Crossing (180°)**: Bounding boxes where `lon_min > lon_max` crossing the 180th meridian (e.g. central Pacific / Fiji). Explicitly rejected by SIQVA's validator with guidance to split into eastern and western boxes.
- **Grounded Knowledge Engine (R1)**: Subsystem answering oceanographic definitions and platform rules verbatim from verified notes with zero LLM generation.

---

## 2. Open Questions for the Codebase Author

1. **Scikit-Learn Production Pinning & Model Regeneration**:
   - `models/guardrail_prod.joblib` was serialized with scikit-learn `1.9.1`, while `requirements.txt` specifies `scikit-learn>=1.3.0` (which installs `1.8.0` in this environment), emitting 500+ deserialization warnings. What is the target scikit-learn version for production deployments, and should `scripts/train_guardrail.py` be executed as part of the container build?

2. **Float Index Refresh Strategy in Production**:
   - `data/float_index.parquet` is currently a static snapshot created on 2026-11-14. Is it intended to be refreshed periodically via a scheduled cron job running `scripts/build_float_index.py`, or will production environments fetch index updates dynamically?

3. **Status of Biogeochemical (BGC) and Deep Argo Scope**:
   - `Variable.DOXY` (dissolved oxygen) and `Intent.OMZ` (Oxygen Minimum Zone) exist in `spec.py` and `plots.py`, but `AGENTS.md` labels BGC and Deep Argo as post-MVP. Are these intended for upcoming feature sprints, or should they be hidden from UI dropdowns to avoid queries against unsupported BGC endpoints?

4. **Multi-User Deployment & SQLite Concurrency**:
   - Currently, `data/cards.sqlite` and `data/telemetry.sqlite` handle all card storage, persistent chat history, and MLOps logging. If SIQVA is deployed to a multi-user public server, concurrent write transactions may cause SQLite database locking errors. Is there a roadmap to migrate the storage layer to PostgreSQL, or is SIQVA primarily intended for single-user/internal research workstations?

5. **Sidebar MLOps Gating Intended Behavior**:
   - In `app/ui.py`, line 1474 defines `is_admin`, but the sidebar button `nav_mlops_btn` on line 1525 was left unguarded by `if is_admin:`. Was this intentional for local developer convenience during recent testing, or an accidental oversight that should be locked down behind `SIQVA_ADMIN=1`?
