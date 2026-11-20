"""Supplementary Fig. 3 - Fresh-ash rare-earth content against U.S. demand by item and year.

Content of the fresh fly ash generated in each year divided by U.S. demand for each item in that year (DOE trajectory A).
The black tick and the label at right mark the first year in which content falls below demand (-, never before 2050).
No recovery losses are applied. Reads the v10 inputs in ./data.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import Normalize

HERE = Path(__file__).resolve().parent
D = HERE / "data"
FIG = HERE / "figures"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
                     "font.size": 9, "axes.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False, "pdf.fonttype": 42})
EL = ["La", "Ce", "Pr", "Nd", "Sm", "Eu", "Gd", "Tb", "Dy", "Er", "HoLu", "Y", "Sc"]
LAB = {e: e for e in EL} | {"HoLu": "Ho–Lu"}
YEARS = list(range(2025, 2051))
INK, MUTED = "#14213D", "#5A6372"

content = pd.read_csv(D / "v10_content_g_per_t.csv", index_col=0)
FAC = pd.read_csv(D / "v10_content_factor_by_year.csv", index_col=0)
fresh = pd.read_csv(D / "v10_ash_fresh_Mt.csv", index_col=0)
dem = pd.read_csv(D / "v10_demand_t.csv")
DEM = dem[dem.scenario == "A"].pivot_table(index="year", columns="element", values="demand_t")
fr = pd.DataFrame({y: (fresh.loc[y] * FAC.loc[y, fresh.columns] * content[fresh.columns]).sum(axis=1) for y in YEARS}).T

fig, ax = plt.subplots(figsize=(7.09, 3.55))
fig.subplots_adjust(left=0.07, right=0.93, top=0.85, bottom=0.12)
Rt = (fr / DEM.loc[YEARS, fr.columns])[EL]
VMAX = 2.0
mesh = ax.pcolormesh(np.arange(YEARS[0] - 0.5, YEARS[-1] + 1.0), np.arange(len(EL) + 1), np.clip(Rt[EL[::-1]].T.values, 0, VMAX),
                     cmap=plt.get_cmap("RdBu"), norm=Normalize(vmin=0.0, vmax=VMAX), edgecolor="white", lw=0.5)
for r_, e in enumerate(EL[::-1]):
    v = Rt[e].values
    for j_, yr in enumerate(YEARS):
        xv = v[j_]
        ax.text(yr, r_ + 0.5, f"{xv:.0f}" if xv >= 10 else f"{xv:.1f}", ha="center", va="center", fontsize=5,
                color="white" if abs(min(xv, VMAX) - 1) > 0.6 else INK)
    below = np.where(v < 1)[0]
    if v[0] < 1:
        lab = "2025"
    elif len(below):
        lab = str(YEARS[below[0]])
        ax.plot([YEARS[below[0]] - 0.5] * 2, [r_, r_ + 1], color="k", lw=1.0)
    else:
        lab = "–"
    ax.text(2051.0, r_ + 0.5, lab, va="center", ha="left", fontsize=7, color=INK if lab != "–" else MUTED)
ax.text(2051.0, len(EL) + 0.15, "First\nyear < 1", fontsize=6.5, va="bottom", ha="left", color=MUTED)
ax.set_xlim(YEARS[0] - 0.5, YEARS[-1] + 0.5)
ax.set_ylim(0, len(EL))
ax.set_yticks(np.arange(len(EL)) + 0.5)
ax.set_yticklabels([LAB[e] for e in EL[::-1]], fontsize=8)
ax.set_xticks(YEARS)
ax.set_xticklabels([str(y_) for y_ in YEARS], rotation=90, fontsize=7)
ax.tick_params(axis="both", length=0, pad=2)
for s_ in ["left", "top", "right", "bottom"]:
    ax.spines[s_].set_visible(False)
cax = ax.inset_axes([0.52, 1.07, 0.43, 0.04])
cb = fig.colorbar(mesh, cax=cax, orientation="horizontal", extend="max")
cb.set_ticks([0, 0.5, 1, 1.5, 2])
cb.ax.tick_params(labelsize=7, length=2, pad=1)
cb.outline.set_linewidth(0.4)
cax.text(0.0, 1.5, "Shortage", transform=cax.transAxes, fontsize=7, ha="left", va="bottom", color="#B2182B")
cax.text(0.5, 1.5, "Meets demand", transform=cax.transAxes, fontsize=7, ha="center", va="bottom")
cax.text(1.0, 1.5, "Surplus", transform=cax.transAxes, fontsize=7, ha="right", va="bottom", color="#2166AC")
ax.text(0.0, 1.1, "Fresh-ash content ÷ U.S. demand (trajectory A)", transform=ax.transAxes, fontsize=8, ha="left", va="center")

fig.savefig(FIG / "FigS3_FreshContentVsDemand.png", dpi=300)
fig.savefig(FIG / "FigS3_FreshContentVsDemand.pdf")
print("first year below demand:", {e: next((y for y in YEARS if Rt.loc[y, e] < 1), None) for e in EL})
