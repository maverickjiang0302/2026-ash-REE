"""Supplementary Fig. 2 - Stoichiometric acid demand of the ash matrix, by coal region and for legacy ash.

Bars: nitric acid consumed if the alumina, the iron oxide and the Ca, Mg, Na and K oxides of the ash dissolve completely
(the stoichiometric floor used in the scenarios), for ash from six coal regions (Jin et al. 2025) and, weighted by stock,
for the legacy ash of each class. Diamonds: the demand after NaOH roasting at 1 t of NaOH per tonne of ash, with the free
sodium washed out before leaching (open) and without a wash (filled, the upper reagent level of Fig. 3).
Reads ./data/v11_reagent_floor_regions.csv and v11_reagent_floor_units.csv written by 02_reagent_floor.py.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
D = HERE / "data"
FIG = HERE / "figures"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"], "font.size": 8,
                     "axes.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "pdf.fonttype": 42})
INK, MUTED, GRID = "#14213D", "#5A6372", "#E3E6EA"
COL = {"HNO3_t_alumina": ("Alumina", "#2C5F8A"), "HNO3_t_iron": ("Iron oxide", "#B5651D"), "HNO3_t_bases": ("Ca, Mg, Na and K oxides", "#9AA5B1")}

reg = pd.read_csv(D / "v11_reagent_floor_regions.csv", index_col=0)
u = pd.read_csv(D / "v11_reagent_floor_units.csv")
u = u[u.case == "main"]
rows = [(n, reg.loc[k]) for n, k in [("Central Appalachian", "CENTRAL APPALACHIAN"), ("Northern Appalachian", "NORTHERN APPALACHIAN"),
                                     ("Eastern (Illinois Basin)", "EASTERN"), ("Uinta", "UINTA"), ("Green River", "GREEN RIVER"), ("Powder River", "POWDER RIVER")]]
for cls, lab in (("F", "Legacy ash, Class F"), ("C", "Legacy ash, Class C")):
    t = u[u.ash_class == cls]
    w = t.stock_all_Mt
    rows.append((f"{lab} ({w.sum():,.0f} Mt)", t[[c for c in t.columns if c.startswith("HNO3_t")]].mul(w, axis=0).sum() / w.sum()))

fig, ax = plt.subplots(figsize=(7.09, 3.4))
fig.subplots_adjust(left=0.27, right=0.97, top=0.82, bottom=0.14)
ys = [8.6, 7.6, 6.6, 5.6, 4.6, 3.6, 2.0, 1.0]
for y, (name, r) in zip(ys, rows):
    left = 0.0
    for k, (_, c) in COL.items():
        ax.barh(y, r[k], left=left, height=0.62, color=c, lw=0)
        left += r[k]
    ax.text(left + 0.03, y, f"{left:.2f}", va="center", fontsize=7, color=INK)
    ax.scatter([r.HNO3_t_roast_washed], [y], marker="D", s=22, facecolor="white", edgecolor=INK, lw=0.9, zorder=4)
    ax.scatter([r.HNO3_t_roast_no_wash], [y], marker="D", s=22, facecolor=INK, edgecolor="white", lw=0.5, zorder=4)
    ax.text(r.HNO3_t_roast_no_wash + 0.05, y, f"{r.HNO3_t_roast_no_wash:.2f}", va="center", fontsize=7, color=INK)
    ax.text(-0.04, y, name, va="center", ha="right", fontsize=8, color=INK, fontweight="bold" if name.startswith("Legacy") else None)
ax.text(-0.04, 9.25, "Ash by coal region", ha="right", va="bottom", fontsize=7, color=MUTED)
ax.set_xlim(0, 3.7)
ax.set_ylim(0.4, 9.15)
ax.set_yticks([])
ax.spines["left"].set_visible(False)
ax.grid(axis="x", color=GRID, lw=0.5)
ax.set_axisbelow(True)
ax.set_xlabel("Nitric acid consumed at complete dissolution, t per t of ash")
h = [Patch(color=c, label=l) for l, c in COL.values()]
h += [Line2D([], [], marker="D", ls="", markerfacecolor="white", markeredgecolor=INK, markersize=4.5, label="After NaOH roasting, free sodium washed out"),
      Line2D([], [], marker="D", ls="", markerfacecolor=INK, markeredgecolor="white", markersize=5, label="After NaOH roasting, without base wash")]
fig.legend(handles=h, loc="upper left", bbox_to_anchor=(0.27, 1.0), ncol=3, fontsize=7, handlelength=1.1, columnspacing=1.2, handletextpad=0.5)
fig.savefig(FIG / "FigS2_ReagentFloor.png", dpi=300)
fig.savefig(FIG / "FigS2_ReagentFloor.pdf")
print("legacy ash:", {n: (round(r[list(COL)].sum(), 2), round(r.HNO3_t_roast_washed, 2), round(r.HNO3_t_roast_no_wash, 2)) for n, r in rows[-2:]})
