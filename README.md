# Optical System Tolerancing & Monte Carlo Yield Analysis

**Ansys Zemax OpticStudio • Statistical Manufacturing Analysis • Python Post-Processing**

---

## 1. Project Overview
Ideal optical designs achieved during nominal optimization rarely reflect real-world manufacturing realities. Variations in glass melt properties, surface grinding, polishing irregularities, and optomechanical barrel assembly inevitably degrade image quality.

In this project, a multi-element wide-field imaging lens assembly (cemented N-BK7/N-SF11 doublet + N-BK7 meniscus field flattener operating at 20°C, EPD = 20.0 mm) was subjected to a comprehensive **Manufacturing Tolerance & Monte Carlo Analysis (N = 100 trials)** in **Ansys Zemax OpticStudio**. A custom **Python** post-processing pipeline (`analyze_monte_carlo.py`) was developed to parse raw simulation outputs, cross-validate analytical Root-Sum-Square (`RSS`) predictions against Monte Carlo runs, evaluate production yield against optical spot-size specifications, and quantify mechanical focus compensation travel.

---

## 2. Tolerance Budget & Simulation Architecture
Industrial precision-grade fabrication and alignment tolerances were assigned across all 5 optical surfaces in the Zemax Tolerance Data Editor (`TDE`):

| Tolerance Category | Zemax Operands | Applied Range | Engineering Scope |
| :--- | :--- | :--- | :--- |
| **Surface Curvature Radii** | `TRAD` (Surfaces 1–5) | ±0.050 mm | Grinding & polishing curvature accuracy |
| **Element & Air Thicknesses** | `TTHI` (Surfaces 1–4) | ±0.050 mm | Center thickness & air-space machining |
| **Surface Irregularity** | `TIRR` (Surfaces 1–5) | ±0.500 Fringes | Spherical power & astigmatic figure error |
| **Surface Decenter & Tilt** | `TSDX/Y`, `TSTX/Y` | ±0.020 mm / ±0.030° | Optical centration & wedge control |
| **Element Decenter & Tilt** | `TEDX/Y`, `TETX/Y` | ±0.050 mm / ±0.050° | Mechanical seat & lens barrel clearance |
| **Glass Melt Properties** | `TIND`, `TABB` | ±0.0005 / ±0.500% | Refractive index & Abbe dispersion batch variance |
| **Focus Compensator** | `COMP` (Surface 5) | ±1.000 mm | Axial sensor back-focus alignment (`DLS`) |

* **Evaluation Criterion:** RMS Spot Radius across Y-Symmetric fields (0.0°, 9.8°, 14.0°).
* **Statistical Distribution:** Normal (Gaussian), N = 100 Monte Carlo trials with active Damped Least Squares (`DLS`) back-focus optimization per trial.

![Zemax Tolerance Data Editor](images/tolerance_data_editor.png)

*Figure 1: Ansys Zemax Tolerance Data Editor (TDE) configuration, showing active back-focus compensation on Surface 5 (`COMP`) alongside precision-grade radius, thickness, and alignment tolerances.*

---

## 3. Key Results & Engineering Findings

### A. Manufacturing Yield vs. Analytical RSS Prediction
Post-processing the raw 100-trial Zemax dataset via `analyze_monte_carlo.py` confirmed strong alignment between Zemax's analytical Root-Sum-Square (`RSS`) estimate (~234 µm) and empirical Monte Carlo execution:

| Metric | Measured Value | Engineering Interpretation |
| :--- | :--- | :--- |
| **Nominal RMS Spot Radius** | `231.89 µm` | Ideal design baseline without fabrication errors |
| **Zemax Analytical RSS Estimate** | `~234.00 µm` | Linearized sensitivity RSS prediction (+2 µm shift) |
| **Monte Carlo Mean** | `232.07 µm` | Negligible mean shift of +0.18 µm (+0.08%) |
| **Standard Deviation (1σ)** | `0.96 µm` | Tight performance clustering across production lots |
| **Best Trial (`MC_39`)** | `230.16 µm` | Favorable error cancellation improves nominal spot |
| **Worst Trial (`MC_73`)** | `234.56 µm` | Maximum degradation bounded to +1.15% |
| **90th / 95th Percentile** | `233.49 µm` / `233.77 µm` | High confidence margin below specification limit |
| **Production Yield (<= 235.0 µm)** | **`100.0%`** | All 100 simulated assemblies pass acceptance testing |

### B. Optomechanical Compensator Requirements
* **Nominal Back Focus (Surface 5):** `2.327 mm`
* **Simulated Back Focus Envelope:** `2.091 mm` to `2.560 mm`
* **Required Axial Travel (Δz):** **`-0.236 mm` to `+0.233 mm`**
* **Design Recommendation:** Incorporate a fine-pitch threaded lens barrel or precision shim stack providing at least **`±0.35 mm`** of axial adjustment around the nominal `2.327 mm` flange distance.

### C. Dominant Sensitivity Drivers (Zemax Worst Offenders & Python Correlation)
Linear correlation analysis across all 50 tolerance operands in Python independently reproduced Zemax's native `Worst Offenders` ranking:
1. **Cemented Doublet Interface Radius (`TRAD_S2`, r = +0.657):** Primary driver of both residual spot degradation and axial focus shift (r = +0.613), caused by the steep refractive index step between N-BK7 and N-SF11. Tightening `TRAD_S2` to ±0.025 mm (or test-plate matching) is recommended on the fabrication print.
2. **Field Flattener Curvature Radii (`TRAD_S4`, r = -0.367; `TRAD_S5`, r = +0.365):** Secondary contributors to residual spherical and coma balance.
3. **Doublet Surface Tilts (`TSTX_S3`, r = +0.289; `TSTX_S1`, r = -0.259):** Main drivers of asymmetric off-axis coma that cannot be compensated by axial sensor translation alone.

![Zemax Worst Offenders and RSS Report](images/tolerancing_results_summary.png)

*Figure 2: Native Ansys Zemax Tolerance Analysis Report excerpt showing sensitivity Worst Offenders, analytical Root-Sum-Square (RSS) estimate, and Surface 5 compensator statistics.*

---

## 4. Visual Statistical Dashboard
![Monte Carlo Statistical Analysis](images/Project_10_MonteCarlo_Analysis.png)

*Figure 3: Three-panel Python post-processing summary (N = 100 trials), illustrating (left) post-compensation RMS spot radius distribution against the 235.0 µm specification ceiling, (center) required axial back-focus compensator travel, and (right) dominant sensitivity drivers ranked by Pearson correlation coefficient.*

---

## 5. Repository Structure & Usage

```text
zemax-optical-tolerancing-monte-carlo/
├── Project_10_MonteCarloTolerancing.zmx          # Zemax optical & tolerance model
├── Monte_Carlo_Tolerancing_Resuts_Project 10.txt  # Raw 100-run Zemax Monte Carlo export
├── analyze_monte_carlo.py                        # Automated Python statistical & sensitivity script
├── Project_10_MonteCarlo_Summary.txt             # Generated plain-text engineering report
├── images/
│   ├── tolerance_data_editor.png                     # TDE setup screenshot
│   ├── tolerancing_results_summary.png               # Native Zemax Worst Offenders & RSS report
│   └── Project_10_MonteCarlo_Analysis.png            # High-resolution 3-panel Python figure
└── README.md                                     # Project documentation
```

### Running the Post-Processing Pipeline
1. Install required dependencies (`Python 3.8+`):
   ```bash
   pip install numpy pandas matplotlib
   ```
2. Run the analysis script from the repository root:
   ```bash
   python analyze_monte_carlo.py
   ```
---

## 6. Full Electro-Optics Engineering Portfolio
For complete optical design reports, acceptance test procedure (ATP) logs, thermal wavefront analyses, and multi-system validation documentation across additional projects, view the full portfolio:

* **[Engineering Portfolio – Genady Tabachnik (Google Docs)](https://docs.google.com/document/d/1Tb6pgupiTu2QQavw6dolYQGQl6Y3FALmsouG02qJByU/edit?tab=t.0)**
