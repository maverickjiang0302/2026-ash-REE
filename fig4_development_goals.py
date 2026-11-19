"""Fig. 4 - What it takes to meet 50 % or 100 % of US demand for the magnet rare earths from coal ash, 2027-2050.

Each year from 2027 enough ash is roasted for the supply of Nd, Pr, Dy and Tb each to reach the target share of that
year's central demand (non-specification fresh ash first, then legacy ash without closure limit, then concrete-grade
fresh ash). Three reagent levels: as studied (1.0 t NaOH and 1.26 t nitric acid per t of ash), 90 % less and 99 % less.
a  cumulative 2025-2050 net cost after product revenue; whisker = DOE trajectories A and D, reagents as studied
b  cumulative net CO2e
c  ash roasted each year (the roasting capacity needed), central demand; dotted = fresh fly ash generated
d  reagent need in the peak year as a multiple of US output and of US consumption (log scale)
Reads ./data/v11_goals_*.csv written by 02_scenarios.py.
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
                     "font.size": 9, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
                     "xtick.major.size": 2.5, "ytick.major.size": 2.5, "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False, "pdf.fonttype": 42, "hatch.linewidth": 0.5})
INK, MUTED = "#14213D", "#5A6372"
CUT = {0: ("As studied", "#5E1F66"), 90: ("90 % less reagent", "#A566AE"), 99: ("99 % less reagent", "#DCC3E0")}
TGT = {50: "#2A9D8F", 100: "#1D3E6E"}
YEARS = list(range(2025, 2051))

g = pd.read_csv(D / "v11_goals_summary.csv")
c = g[g.demand == "central"].set_index(["target_pct", "reagent_cut_pct"])
rng = g[g.demand != "central"].groupby("target_pct")
ann = pd.read_csv(D / "v11_goals_annual.csv")
fresh = pd.read_csv(D / "v10_ash_fresh_Mt.csv", index_col=0).sum(axis=1)

fig, axes = plt.subplots(2, 2, figsize=(7.09, 5.9))
fig.subplots_adjust(left=0.09, right=0.985, top=0.94, bottom=0.085, hspace=0.42, wspace=0.3)
w = 0.25


def bars(ax, col, ylab, fmt, letter):
    for j, t in enumerate((50, 100)):
        for i, k in enumerate(CUT):
            v = c.loc[(t, k), col]
            x = j + (i - 1) * w
            ax.bar(x, v, width=w * 0.9, color=CUT[k][1], lw=0)
            ax.text(x + (0.03 if i == 0 else 0), v + ax.get_ylim()[1] * 0.012, fmt(v), ha="center", va="bottom", fontsize=6.5, color=INK)
        lo, hi = rng.get_group(t)[col].min(), rng.get_group(t)[col].max()
        ax.plot([j - w - 0.09] * 2, [lo, hi], color=INK, lw=0.8)
        for yy in (lo, hi):
            ax.plot([j - w - 0.115, j - w - 0.065], [yy, yy], color=INK, lw=0.8)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["50 % of demand", "100 % of demand"])
    ax.tick_params(axis="x", length=0)
    ax.tick_params(labelsize=7.5)
    ax.set_ylabel(ylab, fontsize=8)
    ax.text(-0.17, 1.05, letter, transform=ax.transAxes, fontsize=12, fontweight="bold")


ax = axes[0, 0]
ax.set_ylim(0, 1450)
bars(ax, "net_cost_bn", "Net cost, 2025–2050, US$ bn", lambda v: f"{v:,.0f}", "a")
ax.legend(handles=[Patch(color=col, label=lab) for lab, col in CUT.values()] + [Line2D([], [], color=INK, lw=0.8, label="Trajectories A–D, as studied")],
          loc="upper left", fontsize=6.5, handlelength=1.0)
ax = axes[0, 1]
ax.set_ylim(0, 4.2)
bars(ax, "co2_Gt", "Net CO$_2$e, 2025–2050, Gt", lambda v: f"{v:.2f}", "b")

# c  roasting capacity needed
ax = axes[1, 0]
ax.plot(YEARS, fresh.loc[YEARS], color=MUTED, lw=0.9, ls=(0, (1, 1.5)), label="Fresh fly ash generated")
for t in (50, 100):
    a = ann[np.isclose(ann.target, t / 100)].set_index("year")
    r = (a.roast_fresh_Mt + a.roast_legacy_Mt).loc[YEARS]
    ax.plot(YEARS, r, color=TGT[t], lw=1.6, label=f"{t} % of demand")
    ax.text(2050.4, r.iloc[-1], f"{r.iloc[-1]:.0f}", fontsize=7, color=TGT[t], va="center")
ax.set_xlim(2025, 2050)
ax.set_xticks([2025, 2030, 2035, 2040, 2045, 2050])
ax.set_ylim(0, 45)
ax.tick_params(labelsize=7.5)
ax.set_ylabel("Ash roasted, Mt yr$^{-1}$", fontsize=8)
ax.legend(loc="upper left", fontsize=6.5, handlelength=1.4)
ax.text(-0.17, 1.05, "c", transform=ax.transAxes, fontsize=12, fontweight="bold")

# d  reagent need against US output and consumption
ax = axes[1, 1]
SER = [("NaOH_x_output", "NaOH ÷ US output", "#B5651D", None), ("NaOH_x_consumption", "NaOH ÷ US consumption", "#B5651D", "////"),
       ("HNO3_x_output", "Nitric acid ÷ US output\nand consumption", "#3A6EA5", None)]
xt, xl = [], []
k_ = 0
for t in (50, 100):
    for cut in CUT:
        for i, (col, lab, colr, hatch) in enumerate(SER):
            v = c.loc[(t, cut), col]
            ax.bar(k_ + (i - 1) * 0.27, v, width=0.25, color=colr, alpha=0.55 if hatch else 1.0, hatch=hatch, edgecolor="white", lw=0)
        xt.append(k_)
        xl.append({0: "as\nstudied", 90: "−90 %", 99: "−99 %"}[cut])
        k_ += 1
    k_ += 0.5
ax.axhline(1, color=INK, lw=0.6, ls=(0, (3, 2)))
ax.set_yscale("log")
ax.set_ylim(0.01, 30)
ax.set_yticks([0.01, 0.1, 1, 10])
ax.set_yticklabels(["0.01", "0.1", "1", "10"])
ax.set_xticks(xt)
ax.set_xticklabels(xl, fontsize=7)
ax.tick_params(axis="x", length=0)
ax.tick_params(axis="y", labelsize=7.5)
ax.set_ylabel("Reagent need in peak year,\nmultiple of US total", fontsize=8)
ax.text(1.0, -0.19, "50 % of demand", transform=ax.get_xaxis_transform(), ha="center", fontsize=7.5)
ax.text(4.5, -0.19, "100 % of demand", transform=ax.get_xaxis_transform(), ha="center", fontsize=7.5)
ax.legend(handles=[Patch(facecolor=colr, alpha=0.55 if h else 1.0, hatch=h, edgecolor="white", label=lab) for _, lab, colr, h in SER],
          loc="upper right", fontsize=6.3, handlelength=1.1, bbox_to_anchor=(1.02, 1.08), labelspacing=0.3)
ax.text(-0.2, 1.05, "d", transform=ax.transAxes, fontsize=12, fontweight="bold")

fig.savefig(FIG / "Fig4_DevelopmentGoals.png", dpi=300)
fig.savefig(FIG / "Fig4_DevelopmentGoals.pdf")
cols = ["net_cost_bn", "co2_Gt", "roast_peak_Mt", "roast_mean_Mt", "roast_cum_Mt", "NaOH_x_output", "NaOH_x_consumption", "HNO3_x_output"]
print(c[cols].round(2).to_string())
print(g[g.demand != "central"][["target_pct", "demand", "net_cost_bn", "co2_Gt", "roast_peak_Mt", "years_short"]].round(2).to_string(index=False))
