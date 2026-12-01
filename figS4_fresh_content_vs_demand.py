"""Supplementary Fig. 4 - Fresh-ash rare-earth content against U.S. demand by item and year.

Content of the fresh fly ash generated in each year divided by U.S. demand for each item in that year (DOE trajectory A).
Eight classes as in Fig. 2f. The black tick marks the first year in which content falls below demand.
No recovery losses are applied. Reads the v10 inputs in ./data.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap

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

# discrete classes as in Fig. 2f: four shades of shortage (red) and four of surplus (blue), equal width in the key
BOUNDS = [0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 5.0, 1e9]
HCOL = ["#B2182B", "#D6604D", "#F4A582", "#FDDBC7", "#D1E5F0", "#92C5DE", "#4393C3", "#2166AC"]
HCMAP = ListedColormap(HCOL)
HNORM = BoundaryNorm(BOUNDS, HCMAP.N)
fig, ax = plt.subplots(figsize=(7.09, 3.0))
fig.subplots_adjust(left=0.075, right=0.985, top=0.84, bottom=0.09)
Rt = (fr / DEM.loc[YEARS, fr.columns])[EL]
mesh = ax.pcolormesh(np.arange(YEARS[0] - 0.5, YEARS[-1] + 1.0), np.arange(len(EL) + 1), Rt[EL[::-1]].T.values,
                     cmap=HCMAP, norm=HNORM, edgecolor="white", lw=0.4)
for r_, e in enumerate(EL[::-1]):
    v = Rt[e].values
    below = np.where(v < 1)[0]
    if v[0] >= 1 and len(below):                              # black tick: first year below demand
        ax.plot([YEARS[below[0]] - 0.5] * 2, [r_ + 0.06, r_ + 0.94], color=INK, lw=1.1, solid_capstyle="butt")
ax.set_xlim(YEARS[0] - 0.5, YEARS[-1] + 0.5)
ax.set_ylim(0, len(EL))
ax.set_yticks(np.arange(len(EL)) + 0.5)
ax.set_yticklabels([LAB[e] for e in EL[::-1]], fontsize=7)
for tl in ax.get_yticklabels():
    if tl.get_text() in ("Nd", "Pr", "Dy", "Tb"):
        tl.set_fontweight("bold")                             # magnet elements
ax.set_xticks([2025, 2030, 2035, 2040, 2045, 2050])
ax.tick_params(axis="x", labelsize=7, length=2, pad=2)
ax.tick_params(axis="y", length=0, pad=2)
for s_ in ["left", "top", "right", "bottom"]:
    ax.spines[s_].set_visible(True)
    ax.spines[s_].set_linewidth(0.5)
    ax.spines[s_].set_color(INK)
ax.text(0.0, 1.13, "Fresh-ash content ÷ U.S. demand (trajectory A)", transform=ax.transAxes, fontsize=8, ha="left", va="center")
cax = ax.inset_axes([0.56, 1.1, 0.4, 0.045])
cb = fig.colorbar(mesh, cax=cax, orientation="horizontal", spacing="uniform")
cb.set_ticks(BOUNDS[:-1])
cb.set_ticklabels(["0", "0.25", "0.5", "0.75", "1", "1.5", "2", "5"])
cax.text(1.02, 0.5, "> 5", transform=cax.transAxes, fontsize=6.5, ha="left", va="center")
cb.ax.tick_params(labelsize=6.5, length=2, pad=1)
cb.outline.set_linewidth(0.4)
cax.text(0.25, 1.45, "Shortage", transform=cax.transAxes, fontsize=6.5, ha="center", va="bottom", color="#B2182B")
cax.text(0.75, 1.45, "Surplus", transform=cax.transAxes, fontsize=6.5, ha="center", va="bottom", color="#2166AC")

fig.savefig(FIG / "FigS4_FreshContentVsDemand.png", dpi=300)
fig.savefig(FIG / "FigS4_FreshContentVsDemand.pdf")
print("first year below demand:", {e: next((y for y in YEARS if Rt.loc[y, e] < 1), None) for e in EL})
