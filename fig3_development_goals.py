"""Fig. 3 and Supplementary Fig. 5 - Supply goals and limits for the magnet rare earths (Nd, Pr, Dy, Tb) from coal ash.

Six scenarios from 2027: goals of 100 % and 50 % of the year's demand for each of the four elements; reagent need within
100 % and 50 % of U.S. output (the scarcer of NaOH and nitric acid sets the limit); roasting capacity of 3 and 1 Mt of ash a
year. Three reagent levels: as studied, 90 % less and 99 % less.
a  table: share of the 2027-2050 demand that is met, ash roasted in the peak year, and NaOH and nitric acid needed in that
   year as multiples of U.S. output, with reagents as studied and, in parentheses, with 90 % less reagent
b  cumulative 2025-2050 net CO2e added relative to using concrete-grade ash in cement only (case C1), log scale
c  cumulative 2025-2050 net cost relative to case C1, log scale
In b and c the symbols are the three reagent levels, the bar is the low to high cost case with reagents as studied, and
the numbers are the values as studied and, in parentheses, with 90 % less reagent.
Fig. 3 uses DOE demand trajectory A; Supplementary Fig. 5 repeats it for trajectories B, C and D.
Reads ./data/v11_goals_summary.csv written by 02_scenarios.py.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
D = HERE / "data"
FIG = HERE / "figures"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
                     "font.size": 8, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
                     "xtick.major.size": 2.5, "ytick.major.size": 2.5, "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False, "pdf.fonttype": 42})
INK, MUTED, GRID = "#14213D", "#5A6372", "#E3E6EA"
CUT = {0: ("Reagents as studied", "#5E1F66"), 90: ("90 % less reagent", "#C0559B"), 99: ("99 % less reagent", "#C9800F")}
# scenario: label, marker, marker area, open symbol (limited by reagent supply)
SC = {"goal100": ("Goal: 100 % of demand", "*", 80, False), "goal50": ("Goal: 50 % of demand", "D", 24, False),
      "chem100": ("Reagents ≤ U.S. output", "^", 50, True), "chem50": ("Reagents ≤ 50 % of U.S. output", "v", 50, True),
      "cap3": ("Capacity 3 Mt yr$^{-1}$", "s", 26, False), "cap1": ("Capacity 1 Mt yr$^{-1}$", "o", 26, False)}
ROWS = list(SC)                                                   # table, top to bottom
COLS = [("demand_met_pct", "Demand\nmet, %", 0.475, "{:.0f}"), ("roast_peak_Mt", "Peak ash,\nMt yr$^{-1}$", 0.615, "{:.1f}"),
        ("NaOH_x_output", "NaOH, ×\nU.S. output", 0.765, "{:.2f}"), ("HNO3_x_output", "Nitric acid, ×\nU.S. output", 0.905, "{:.2f}")]
CHART = {"co2_Gt": ("Net CO$_2$e added, 2025–2050, Gt", (0.004, 150), [0.01, 0.1, 1], ["0.01", "0.1", "1"], 6.5, "{:.2f}"),
         "net_cost_bn": ("Net cost, 2025–2050, US$ bn", (2.5, 90000), [10, 100, 1000], ["10", "100", "1,000"], 3200, "{:,.0f}")}
FS = 6.3

G = pd.read_csv(D / "v11_goals_summary.csv")


def mark(ax, x, y, key, color, z=4):
    _, m, s, hollow = SC[key]
    if hollow:
        ax.scatter([x], [y], marker=m, s=s, facecolor="none", edgecolor=color, lw=1.1, zorder=z + 1, clip_on=False)
    else:
        ax.scatter([x], [y], marker=m, s=s, facecolor=color, edgecolor="white", lw=0.5, zorder=z, clip_on=False)


def pair(ax, x, y, main, par, ha="right"):
    """Value with reagents as studied at x, followed by the value with 90 % less reagent in parentheses."""
    t = ax.text(x, y, main, fontsize=FS, color=INK, ha=ha, va="center")
    ax.annotate(f" ({par})", xy=(1, 0.5), xycoords=t, fontsize=FS, color=MUTED, ha="left", va="center")


def block(fig, sub, demand, letters, title=None):
    """Table and the two charts for one demand trajectory, drawn in the three cells of `sub`."""
    g = G[G.demand == demand]
    cen = g[g.cost_case == "central"].set_index(["scenario", "reagent_cut_pct"])
    tb = fig.add_subplot(sub[0])
    tb.axis("off")
    tb.set_xlim(0, 1)
    tb.set_ylim(-0.75, 6.75)
    tb.text(0.0, 6.0, "Scenario: reagents as studied\n(with 90 % less reagent)", fontsize=FS, color=MUTED, va="center", linespacing=0.95)
    for col, head, x, _ in COLS:
        tb.text(x + 0.02, 6.0, head, fontsize=FS, color=MUTED, ha="center", va="center", linespacing=0.95)
    tb.plot([0, 1], [5.5, 5.5], color=MUTED, lw=0.5)
    for i, key in enumerate(ROWS):
        y = 5 - i
        r, r90 = cen.loc[(key, 0)], cen.loc[(key, 90)]
        mark(tb, 0.02, y, key, INK)
        tb.text(0.05, y, SC[key][0], fontsize=FS + 0.2, color=INK, va="center")
        for col, _, x, fmt in COLS:
            pair(tb, x, y, fmt.format(r[col]), fmt.format(r90[col]))
        if i:
            tb.plot([0, 1], [y + 0.5, y + 0.5], color=GRID, lw=0.5)
    tb.text(-0.04, 1.0, letters[0], transform=tb.transAxes, fontsize=12, fontweight="bold")
    if title:
        tb.text(0.03, 1.035, title, transform=tb.transAxes, fontsize=8, color=INK, va="center")
    for k, (col, (xlab, xlim, ticks, tlabs, xtxt, fmt)) in enumerate(CHART.items()):
        cx = fig.add_subplot(sub[k + 1])
        cx.set_ylim(-0.75, 6.75)
        cx.set_xscale("log")
        cx.set_xlim(*xlim)
        cx.set_xticks(ticks)
        cx.set_xticklabels(tlabs)
        cx.minorticks_off()
        cx.set_yticks([])
        cx.spines["left"].set_visible(False)
        cx.tick_params(labelsize=6.5)
        cx.grid(axis="x", color=GRID, lw=0.5)
        cx.set_axisbelow(True)
        cx.set_xlabel(xlab, fontsize=7, x=0.4)
        for i, key in enumerate(ROWS):
            y = 5 - i
            d = g[(g.scenario == key) & (g.reagent_cut_pct == 0)].set_index("cost_case")[col]
            cx.plot([d["low"], d["high"]], [y, y], color=INK, lw=2.6, alpha=0.3, solid_capstyle="butt", zorder=2)
            for cut in (99, 90, 0):
                mark(cx, cen.loc[(key, cut), col], y, key, CUT[cut][1])
            pair(cx, xtxt, y, fmt.format(d["central"]), fmt.format(cen.loc[(key, 90), col]), ha="left")
            if i:
                cx.plot(xlim, [y + 0.5, y + 0.5], color=GRID, lw=0.5, zorder=0)
        cx.plot(xlim, [5.5, 5.5], color=MUTED, lw=0.5)
        cx.text(xtxt, 6.0, "As studied\n(90 % less)", fontsize=FS, color=MUTED, va="center", ha="left", linespacing=0.95)
        cx.text(0.0, 1.0, letters[k + 1], transform=cx.transAxes, fontsize=12, fontweight="bold")
    return cen


def legend(fig, y):
    h = [Line2D([], [], ls="", marker="o", markersize=4.5, markerfacecolor=c, markeredgecolor="white", markeredgewidth=0.4, label=lab) for lab, c in CUT.values()]
    h.append(Line2D([], [], color=INK, lw=2.6, alpha=0.3, solid_capstyle="butt", label="Low to high cost case, as studied"))
    fig.legend(handles=h, loc="upper right", bbox_to_anchor=(0.99, y), ncol=4, fontsize=6.5, handletextpad=0.3, columnspacing=1.2, handlelength=1.3,
               borderaxespad=0)


W = [2.5, 1.0, 1.0]
# ------------------------------------------------------------------ Fig. 3: trajectory A
fig = plt.figure(figsize=(7.09, 2.75))
gs = fig.add_gridspec(1, 3, width_ratios=W, wspace=0.04, left=0.03, right=0.99, top=0.84, bottom=0.15)
cenA = block(fig, gs, "A", "abc")
legend(fig, 0.995)
fig.savefig(FIG / "Fig3_DevelopmentGoals.png", dpi=300)
fig.savefig(FIG / "Fig3_DevelopmentGoals.pdf")

# ------------------------------------------------------------------ Supplementary Fig. 5: trajectories B, C and D
fig = plt.figure(figsize=(7.09, 7.6))
outer = fig.add_gridspec(3, 1, hspace=0.42, left=0.03, right=0.99, top=0.925, bottom=0.055)
for k, tr in enumerate("BCD"):
    block(fig, outer[k].subgridspec(1, 3, width_ratios=W, wspace=0.04), tr, ("abc"[k], "", ""), title=f"Trajectory {tr}")
legend(fig, 0.995)
fig.savefig(FIG / "FigS5_DevelopmentGoals_BCD.png", dpi=300)
fig.savefig(FIG / "FigS5_DevelopmentGoals_BCD.pdf")
cols = ["co2_Gt", "net_cost_bn", "demand_met_pct", "roast_peak_Mt", "NaOH_x_output", "HNO3_x_output"]
print(cenA[cols].round(3).to_string())
