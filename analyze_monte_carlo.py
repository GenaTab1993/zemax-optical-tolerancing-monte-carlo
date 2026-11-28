"""
Optical System Tolerancing & Monte Carlo Yield Analysis
=======================================================
Parses raw Monte Carlo simulation outputs from Ansys Zemax OpticStudio,
computes manufacturing yield statistics, evaluates back-focus compensator
travel requirements, identifies primary sensitivity drivers via Pearson
correlation analysis, and exports both a summary text report and a 3-panel figure.
"""

import glob
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ==============================================================================
# 1. Input Configuration & Engineering Specifications
# ==============================================================================
txt_files = glob.glob("Monte_Carlo_Tolerancing_*.txt")
if not txt_files:
    raise FileNotFoundError("No 'Monte_Carlo_Tolerancing_*.txt' file found in the working directory.")

FILE_PATH = next(iter(txt_files))
SPEC_MAX_SPOT_UM = 235.0  # Maximum allowable RMS spot radius [micrometers]
OUTPUT_REPORT_TXT = "Project_10_MonteCarlo_Summary.txt"
OUTPUT_FIGURE_PNG = "Project_10_MonteCarlo_Analysis.png"

print(f"Loading simulation dataset: {FILE_PATH}")

# ==============================================================================
# 2. Data Ingestion & Header Parsing (Auto-detects UTF-16 / UTF-8 encoding)
# ==============================================================================
with open(FILE_PATH, "rb") as fb:
    raw_bytes = fb.read()

encoding = "utf-16" if raw_bytes.startswith((b"\xff\xfe", b"\xfe\xff")) or b"\x00" in raw_bytes[:100] else "utf-8"
text = raw_bytes.decode(encoding, errors="ignore")

raw_lines = [line.rstrip("\r\n").split("\t") for line in text.splitlines() if line.strip()]
lines = [row for row in raw_lines if any(cell.strip() for cell in row)]

# Extract tolerance operand types (row 0) and corresponding surface numbers (row 1)
line_iter = iter(lines)
op_types = next(line_iter)
op_surfs = next(line_iter)

col_names = ["Run_ID", "RMS_Spot_Radius_mm"]
for op, surf in zip(op_types[2:], op_surfs[2:]):
    if op.strip():
        surf_num = surf.replace("Surf:", "").replace("Surf1:", "").strip()
        col_names.append(f"{op.strip()}_S{surf_num}")

# Extract nominal baseline values from the report header
from itertools import islice
nom_row = next(row for row in lines if next(islice(row, 1, 2), "").startswith("Nominal:"))
nom_vals = [float(cell.replace("Nominal:", "").strip()) for cell in islice(nom_row, 1, 3)]
nom_iter = iter(nom_vals)
nominal_spot_mm = next(nom_iter)
nominal_comp_mm = next(nom_iter)

# Load Monte Carlo trial rows into a clean DataFrame
mc_rows = [row[:len(col_names)] for row in lines if next(iter(row)).strip().startswith("MC_")]
df = pd.DataFrame(mc_rows, columns=col_names)

for col in df.columns[1:]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

# Convert spot radius to micrometers for standard optical reporting
df["RMS_Spot_um"] = df["RMS_Spot_Radius_mm"] * 1000.0
nominal_spot_um = nominal_spot_mm * 1000.0

# ==============================================================================
# 3. Statistical Yield & Focus Compensator Travel Analysis
# ==============================================================================
mean_spot = df["RMS_Spot_um"].mean()
std_spot = df["RMS_Spot_um"].std()
min_spot = df["RMS_Spot_um"].min()
max_spot = df["RMS_Spot_um"].max()
p90_spot = np.percentile(df["RMS_Spot_um"], 90)
p95_spot = np.percentile(df["RMS_Spot_um"], 95)

yield_pct = (df["RMS_Spot_um"] <= SPEC_MAX_SPOT_UM).mean() * 100.0

comp_col = next(c for c in df.columns if c.startswith("COMP_"))
comp_delta_mm = df[comp_col] - nominal_comp_mm

# ==============================================================================
# 4. Sensitivity Analysis (Correlation with Spot Size & Focus Shift)
# ==============================================================================
tolerance_cols = [
    c for c in df.columns
    if c not in ["Run_ID", "RMS_Spot_Radius_mm", "RMS_Spot_um", comp_col]
]

# Residual spot size sensitivity (post-focus compensation)
corr_spot = df[tolerance_cols].corrwith(df["RMS_Spot_um"]).dropna()
top_spot_drivers = corr_spot.abs().sort_values(ascending=False).head(8)

# Focus compensator sensitivity (pre-compensation axial shift)
corr_comp = df[tolerance_cols].corrwith(df[comp_col]).dropna()
top_comp_drivers = corr_comp.abs().sort_values(ascending=False).head(8)

# ==============================================================================
# 5. Build & Export Clean Text Summary Report
# ==============================================================================
report_lines = [
    "=" * 64,
    "  PROJECT 10: OPTICAL TOLERANCING & MONTE CARLO SUMMARY REPORT",
    "=" * 64,
    f"Source Dataset          : {FILE_PATH}",
    f"Monte Carlo Trials (N)  : {len(df)}",
    f"Target Spec Threshold   : <= {SPEC_MAX_SPOT_UM:.2f} um (RMS Spot Radius)",
    "-" * 64,
    "1. OPTICAL PERFORMANCE STATISTICS (POST-COMPENSATION)",
    "-" * 64,
    f"Nominal RMS Spot Radius : {nominal_spot_um:.2f} um",
    f"Mean RMS Spot Radius    : {mean_spot:.2f} um (Shift: {mean_spot - nominal_spot_um:+.2f} um)",
    f"Standard Deviation (1s) : {std_spot:.2f} um",
    f"Best Trial (Minimum)    : {min_spot:.2f} um ({df.loc[df['RMS_Spot_um'].idxmin(), 'Run_ID']})",
    f"Worst Trial (Maximum)   : {max_spot:.2f} um ({df.loc[df['RMS_Spot_um'].idxmax(), 'Run_ID']})",
    f"90th Percentile Yield   : {p90_spot:.2f} um",
    f"95th Percentile Yield   : {p95_spot:.2f} um",
    f"Production Yield        : {yield_pct:.1f}%",
    "-" * 64,
    "2. MECHANICAL COMPENSATOR TRAVEL (BACK FOCUS - SURFACE 5)",
    "-" * 64,
    f"Nominal Back Focus      : {nominal_comp_mm:.3f} mm",
    f"Minimum Back Focus      : {df[comp_col].min():.3f} mm ({comp_delta_mm.min():+.3f} mm)",
    f"Maximum Back Focus      : {df[comp_col].max():.3f} mm ({comp_delta_mm.max():+.3f} mm)",
    f"Required Axial Travel   : {comp_delta_mm.min():+.3f} mm to {comp_delta_mm.max():+.3f} mm",
    "-" * 64,
    "3. TOP 5 SENSITIVITY DRIVERS - RESIDUAL SPOT SIZE (CORRELATION r)",
    "-" * 64,
]

for param in top_spot_drivers.index[:5]:
    report_lines.append(f"  {param:<14} : r = {corr_spot[param]:+.3f}")

report_lines.extend([
    "-" * 64,
    "4. TOP 5 SENSITIVITY DRIVERS - FOCUS COMPENSATION (CORRELATION r)",
    "-" * 64,
])

for param in top_comp_drivers.index[:5]:
    report_lines.append(f"  {param:<14} : r = {corr_comp[param]:+.3f}")

report_lines.append("=" * 64)

report_text = "\n".join(report_lines)

# Print to terminal and save to plain text file
print("\n" + report_text)
with open(OUTPUT_REPORT_TXT, "w", encoding="utf-8") as out_f:
    out_f.write(report_text + "\n")

print(f"\nSaved text summary report to: {OUTPUT_REPORT_TXT}")

# ==============================================================================
# 6. Engineering Visualization (3-Panel Summary Figure)
# ==============================================================================
fig, axes = plt.subplots(1, 3, figsize=(17, 5.2))
fig.suptitle(
    "Project 10: Optical Tolerancing & Monte Carlo Analysis (N = 100)",
    fontsize=14,
    fontweight="bold"
)

ax_iter = iter(axes.flat)
ax1 = next(ax_iter)
ax2 = next(ax_iter)
ax3 = next(ax_iter)

# Panel 1: Residual RMS Spot Radius Histogram
ax1.hist(df["RMS_Spot_um"], bins=14, color="#2b7bba", edgecolor="black", alpha=0.85)
ax1.axvline(nominal_spot_um, color="green", linestyle="--", linewidth=2, label=f"Nominal ({nominal_spot_um:.1f} µm)")
ax1.axvline(p90_spot, color="orange", linestyle="-.", linewidth=2, label=f"90th Pct. ({p90_spot:.1f} µm)")
ax1.axvline(SPEC_MAX_SPOT_UM, color="red", linestyle="-", linewidth=2, label=f"Max Spec ({SPEC_MAX_SPOT_UM:.1f} µm)")
ax1.set_title("RMS Spot Radius Distribution")
ax1.set_xlabel("RMS Spot Radius [µm]")
ax1.set_ylabel("Trial Count")
ax1.legend(fontsize=8.5)
ax1.grid(axis="y", linestyle=":", alpha=0.6)

# Panel 2: Back Focus Compensator Travel Histogram
ax2.hist(comp_delta_mm, bins=14, color="#4daf4a", edgecolor="black", alpha=0.85)
ax2.axvline(0, color="black", linestyle="--", linewidth=1.8, label="Nominal Focus (0.00 mm)")
ax2.set_title("Back Focus Compensator Travel (Surf 5)")
ax2.set_xlabel("Axial Focus Adjustment Δz [mm]")
ax2.set_ylabel("Trial Count")
ax2.legend(fontsize=8.5)
ax2.grid(axis="y", linestyle=":", alpha=0.6)

# Panel 3: Top Residual Spot Size Sensitivity Drivers
y_pos = np.arange(len(top_spot_drivers))
vals = [corr_spot[p] for p in top_spot_drivers.index]
colors = ["#d95f02" if v > 0 else "#7570b3" for v in vals]

ax3.barh(y_pos, vals, color=colors, edgecolor="black", alpha=0.85)
ax3.set_yticks(y_pos)
ax3.set_yticklabels(top_spot_drivers.index)
ax3.invert_yaxis()
ax3.axvline(0, color="black", linewidth=1)
ax3.set_title("Top Residual Spot Drivers (Correlation r)")
ax3.set_xlabel("Pearson Correlation Coefficient (r)")
ax3.set_xlim(-0.8, 0.8)
ax3.grid(axis="x", linestyle=":", alpha=0.6)

plt.tight_layout()
plt.savefig(OUTPUT_FIGURE_PNG, dpi=300)
print(f"Saved summary figure to: {OUTPUT_FIGURE_PNG}")
plt.show()
