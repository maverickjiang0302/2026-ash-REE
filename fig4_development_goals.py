"""Fig. 4 - Six supply scenarios for the magnet rare earths (Nd, Pr, Dy, Tb) from coal ash, 2027-2050, as hexagon radars.

One hexagon per scenario: goals of 50 % and 100 % of demand; reagent need limited to 100 % and to 50 % of US output (the
scarcer of NaOH and nitric acid sets the limit); roasting capacity limited to 1 and to 3 Mt of ash a year.
Six axes, the same scales in every hexagon:
  net cost and net CO2e, 2025-2050, relative to using concrete-grade ash in cement only (case C1)   log scale
  demand met: share of the 2027-2050 demand for the four elements that is supplied                  linear, 0-100 %
  ash roasted in the peak year (the roasting capacity needed)                                       log scale
  NaOH and nitric acid needed in the peak year as multiples of US output                            log scale
Three polygons per hexagon: reagent use as studied, 90 % less and 99 % less. The bars on the cost and CO2e axes are the
low-to-high cost cases with reagents as studied. Values below the innermost ring are drawn at the centre.
Reads ./data/v11_goals_summary.csv written by 02_scenarios.py.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
D = HERE / "data"
FIG = HERE / "figures"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
                     "font.size": 8, "legend.frameon": False, "pdf.fonttype": 42})
INK, MUTED, GRID = "#14213D", "#5A6372", "#C9CED6"
CUT = {0: ("Reagents as studied", "#5E1F66"), 90: ("90 % less reagent", "#C0559B"), 99: ("99 % less reagent", "#E9A23B")}
# axis: column, label, scale, (min, max), ring tick labels (centre to rim)
AXES = [("net_cost_bn", "Net cost,\nUS$ bn", "log", (2, 2000), ["2", "20", "200", "2,000"]),
        ("co2_Gt", "Net CO$_2$e,\nGt", "log", (0.005, 5), ["0.005", "0.05", "0.5", "5"]),
        ("demand_met_pct", "Demand met,\n%", "lin", (0, 100), ["0", "33", "67", "100"]),
        ("roast_peak_Mt", "Ash roasted,\nMt yr$^{-1}$", "log", (0.05, 50), ["0.05", "0.5", "5", "50"]),
        ("NaOH_x_output", "NaOH,\n× US output", "log", (0.01, 10), ["0.01", "0.1", "1", "10"]),
        ("HNO3_x_output", "Nitric acid,\n× US output", "log", (0.01, 10), ["0.01", "0.1", "1", "10"])]
ORDER = ["goal50", "goal100", "chem100", "chem50", "cap1", "cap3"]
TITLE = {"goal50": "Goal: 50 % of demand", "goal100": "Goal: 100 % of demand", "chem100": "Reagents ≤ US output",
         "chem50": "Reagents ≤ 50 % of US output", "cap1": "Roasting capacity 1 Mt yr$^{-1}$", "cap3": "Roasting capacity 3 Mt yr$^{-1}$"}
TH = np.pi / 2 - np.arange(6) * np.pi / 3                     # first axis at the top, clockwise

g = pd.read_csv(D / "v11_goals_summary.csv")
g = g[g.demand == "central"]


def norm(v, scale, lim):
    lo, hi = lim
    r = (np.log10(max(v, 1e-12)) - np.log10(lo)) / (np.log10(hi) - np.log10(lo)) if scale == "log" else (v - lo) / (hi - lo)
    return float(np.clip(r, 0, 1))


fig, axes = plt.subplots(2, 3, figsize=(7.09, 5.75))
fig.subplots_adjust(left=0.02, right=0.98, top=0.9, bottom=0.03, hspace=0.3, wspace=0.12)
for k, (ax, key) in enumerate(zip(axes.ravel(), ORDER)):
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_xlim(-1.62, 1.62)
    ax.set_ylim(-1.42, 1.5)
    for r in (1 / 3, 2 / 3, 1):                                # hexagonal rings and spokes
        ax.plot(np.append(r * np.cos(TH), r * np.cos(TH[0])), np.append(r * np.sin(TH), r * np.sin(TH[0])), color=GRID, lw=0.5 if r < 1 else 0.8, zorder=1)
    for th in TH:
        ax.plot([0, np.cos(th)], [0, np.sin(th)], color=GRID, lw=0.5, zorder=1)
    for cut in (0, 90, 99):
        d = g[(g.scenario == key) & (g.reagent_cut_pct == cut)].set_index("cost_case")
        rr = [norm(d.loc["central", col], sc, lim) for col, _, sc, lim, _ in AXES]
        x, y = np.array(rr) * np.cos(TH), np.array(rr) * np.sin(TH)
        ax.fill(x, y, color=CUT[cut][1], alpha=0.16, zorder=2 + cut / 100, lw=0)
        ax.plot(np.append(x, x[0]), np.append(y, y[0]), color=CUT[cut][1], lw=1.3, zorder=3 + cut / 100)
        ax.scatter(x, y, s=7, color=CUT[cut][1], zorder=4, lw=0)
        if cut == 0:                                           # low-to-high cost cases on the cost and CO2e axes
            for i in (0, 1):
                col, _, sc, lim, _ = AXES[i]
                lo, hi = norm(d.loc["low", col], sc, lim), norm(d.loc["high", col], sc, lim)
                ax.plot([lo * np.cos(TH[i]), hi * np.cos(TH[i])], [lo * np.sin(TH[i]), hi * np.sin(TH[i])], color=INK, lw=2.2, alpha=0.55,
                        solid_capstyle="butt", zorder=5)
    for i, (_, lab, _, _, ticks) in enumerate(AXES):
        ha = "center" if abs(np.cos(TH[i])) < 0.1 else ("left" if np.cos(TH[i]) > 0 else "right")
        va = "bottom" if np.sin(TH[i]) > 0.5 else ("top" if np.sin(TH[i]) < -0.5 else "center")
        ax.text(1.1 * np.cos(TH[i]), 1.1 * np.sin(TH[i]), lab, ha=ha, va=va, fontsize=6.3, color=INK, linespacing=0.95)
        if k == 0:                                             # ring values, first hexagon only
            for r, tl in zip((0, 1 / 3, 2 / 3, 1), ticks):
                if r > 0:
                    ax.text(r * np.cos(TH[i]) + 0.05 * np.cos(TH[i] - np.pi / 2), r * np.sin(TH[i]) + 0.05 * np.sin(TH[i] - np.pi / 2), tl, fontsize=4.6,
                            color=MUTED, ha="center", va="center", zorder=6)
    lim_ = g[(g.scenario == key) & (g.reagent_cut_pct == 0) & (g.cost_case == "central")].ash_limit_Mt.iloc[0]
    ax.set_title(TITLE[key], fontsize=8, fontweight="bold", pad=17, color=INK)
    ax.text(0.5, 1.045, {"goal50": "no limit on ash or reagents", "goal100": "no limit on ash or reagents"}.get(
        key, f"at most {lim_:.1f} Mt of ash a year, as studied" if key.startswith("chem") else "at any reagent level"),
        transform=ax.transAxes, ha="center", va="bottom", fontsize=6.2, color=MUTED)
    ax.text(-0.02, 1.1, "abcdef"[k], transform=ax.transAxes, fontsize=11, fontweight="bold")
fig.legend(handles=[Line2D([], [], color=c, lw=1.6, marker="o", markersize=3, label=l) for l, c in CUT.values()] +
           [Line2D([], [], color=INK, lw=2.2, alpha=0.55, label="Low to high cost case, as studied")],
           loc="upper center", ncol=4, fontsize=6.8, bbox_to_anchor=(0.5, 1.0), columnspacing=1.6, handlelength=1.8)
fig.savefig(FIG / "Fig4_DevelopmentGoals.png", dpi=300)
fig.savefig(FIG / "Fig4_DevelopmentGoals.pdf")
cols = ["scenario", "reagent_cut_pct", "ash_limit_Mt"] + [a[0] for a in AXES]
print(g[g.cost_case == "central"][cols].round(2).to_string(index=False))
