"""Fig. 3 and Supplementary Fig. 5 - Supply goals and limits for the magnet rare earths (Nd, Pr, Dy, Tb) from coal ash.

Six scenarios from 2027: goals of 100 % and 50 % of the year's demand for each of the four elements; reagent need within
100 % and 50 % of U.S. output (the scarcer of NaOH and nitric acid sets the limit); roasting capacity of 3 and 1 Mt of ash a
year. Each scenario at three reagent levels: as studied, 90 % less and 99 % less (dark to light bars).
Bar table. Rows: scenarios and reagent levels. Columns, from left: share of the 2027-2050 demand that is met; ash roasted
in the peak year; NaOH and nitric acid needed in the peak year divided by U.S. annual output; cumulative 2025-2050 net CO2e
and net cost added relative to case C1. Each column has its own linear scale from zero; no numbers on the bars.
Whiskers (CO2e and cost, reagents as studied): low to high cost case. Dotted lines: 100 % of demand, and need equal to
U.S. annual output.
Fig. 3 uses DOE demand trajectory A; Supplementary Fig. 5 repeats it for trajectories B (a), C (b) and D (c) on scales
shared by the three blocks.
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
INK, MUTED = "#14213D", "#5A6372"
ROWS = ["goal100", "goal50", "chem100", "chem50", "cap3", "cap1"]          # top to bottom
NAMES3 = {"goal100": "Goal:\n100 % of demand", "goal50": "Goal:\n50 % of demand", "chem100": "Reagents ≤\nU.S. output",
          "chem50": "Reagents ≤ 50 %\nof U.S. output", "cap3": "Capacity\n3 Mt yr$^{-1}$", "cap1": "Capacity\n1 Mt yr$^{-1}$"}
LEVELS = [(0, "As studied", 0.0), (90, "−90 %", 0.45), (99, "−99 %", 0.72)]   # reagent use; tint toward white
LEVEL_NAMES = {0: "Reagents as studied", 90: "90 % less reagent", 99: "99 % less reagent"}
# column: header, unit, color, reference line, (x max, ticks) for Fig. 3, (x max, ticks) for Supplementary Fig. 5
COLS3 = [("demand_met_pct", "Demand met", "2027–2050, %", "#2F6EA6", 100, (112, [0, 50, 100]), (112, [0, 50, 100])),
         ("roast_peak_Mt", "Ash roasted", "Peak year, Mt yr$^{-1}$", "#5E8C61", None, (36, [0, 10, 20, 30]), (70, [0, 20, 40, 60])),
         ("NaOH_x_output", "NaOH need", "Peak-year need ÷\nU.S. annual output", "#B5651D", 1, (3.3, [0, 1, 2, 3]), (6.2, [0, 2, 4, 6])),
         ("HNO3_x_output", "Nitric acid need", "Peak-year need ÷\nU.S. annual output", "#5C6B7A", 1, (6.6, [0, 2, 4, 6]), (11.5, [0, 5, 10])),
         ("co2_Gt", "Net CO$_2$e added", "2025–2050, Gt", "#B83A4B", None, (4.3, [0, 1, 2, 3, 4]), (5.7, [0, 2, 4])),
         ("net_cost_bn", "Net cost added", "2025–2050, US$ bn", "#6A4C93", None, (1600, [0, 750, 1500]), (2100, [0, 1000, 2000]))]

G = pd.read_csv(D / "v11_goals_summary.csv")
ypos = {}
for gi, key in enumerate(ROWS):
    for si, (cut, _, _) in enumerate(LEVELS):
        ypos[(key, cut)] = -(gi * 4 + si)                       # one blank row between scenarios
YMIN, YMAX = -(len(ROWS) * 4 - 1) + 0.3, 0.7


def tint3(hex_, f):
    r, g, b = (int(hex_[k:k + 2], 16) for k in (1, 3, 5))
    return "#%02X%02X%02X" % tuple(round(v + (255 - v) * f) for v in (r, g, b))


def table(fig, gs, row, demand, scale, heads=True, units=True, letter=None, title=None):
    """Bar table for one demand trajectory in the 1 + 6 cells of row `row` of gridspec `gs`; scale = 5 (Fig. 3) or 6 (Fig. S5)."""
    g = G[G.demand == demand]
    cen = g[g.cost_case == "central"].set_index(["scenario", "reagent_cut_pct"])
    lab = fig.add_subplot(gs[row, 0])                                # left column: scenario names and reagent levels
    lab.axis("off")
    lab.set_xlim(0, 1)
    lab.set_ylim(YMIN, YMAX)
    for key in ROWS:
        lab.text(0.03, ypos[(key, 0)] - 1, NAMES3[key], fontsize=6.6, color=INK, va="center", ha="left", fontweight="bold", linespacing=1.0)
        for cut, name, _ in LEVELS:
            lab.text(1.0, ypos[(key, cut)], name, fontsize=6, color=MUTED, va="center", ha="right")
    if letter:
        lab.text(0.0, 1.02, letter, transform=lab.transAxes, fontsize=12, fontweight="bold", va="bottom")
    if title:
        lab.text(0.17, 1.02, title, transform=lab.transAxes, fontsize=8, color=INK, va="bottom")
    for k, col_ in enumerate(COLS3):
        col, head, unit, color, ref = col_[:5]
        xmax, xt = col_[scale]
        ax = fig.add_subplot(gs[row, k + 1])
        for gi, key in enumerate(ROWS):
            if gi % 2 == 0:                                   # light band behind every other scenario
                ax.axhspan(ypos[(key, 99)] - 0.6, ypos[(key, 0)] + 0.6, color="#F3F4F6", lw=0, zorder=0)
            for cut, _, f in LEVELS:
                ax.barh(ypos[(key, cut)], cen.loc[(key, cut), col], height=0.78, color=tint3(color, f), lw=0, zorder=2)
            if col in ("co2_Gt", "net_cost_bn"):              # whisker: low to high cost case, reagents as studied
                d = g[(g.scenario == key) & (g.reagent_cut_pct == 0)].set_index("cost_case")[col]
                y = ypos[(key, 0)]
                ax.plot([d["low"], d["high"]], [y, y], color=INK, lw=0.6, zorder=3)
                ax.plot([d["low"]] * 2, [y - 0.22, y + 0.22], color=INK, lw=0.6, zorder=3)
                ax.plot([d["high"]] * 2, [y - 0.22, y + 0.22], color=INK, lw=0.6, zorder=3)
        if ref is not None:
            ax.axvline(ref, color=INK, lw=0.6, ls=(0, (2, 2)), zorder=4)
        ax.set_xlim(0, xmax)
        ax.set_xticks(xt)
        ax.set_xticklabels([f"{v:,}" for v in xt], fontsize=6.3)
        ax.tick_params(axis="x", length=2, pad=1.5)
        ax.set_ylim(YMIN, YMAX)
        ax.set_yticks([])
        for sp in ("top", "right", "left", "bottom"):
            ax.spines[sp].set_visible(True)                   # full box around every column
        if heads:
            ax.text(0.0, 1.02, head, transform=ax.transAxes, fontsize=7, fontweight="bold", color=color, ha="left", va="bottom")
        if units:                                             # unit 0.1976 in below the axis, centred on the column
            p1 = ax.get_position()
            fig.text((p1.x0 + p1.x1) / 2, p1.y0 - 0.052 * 3.8 / fig.get_figheight(), unit, fontsize=7, ha="center", va="top",
                     linespacing=1.0)


def key(fig, y):
    hk = [Line2D([], [], color=tint3(INK, f), lw=5, label=LEVEL_NAMES[c]) for c, _, f in LEVELS]
    hk.append(Line2D([], [], color=INK, lw=0.6, ls=(0, (2, 2)), label="100 % of demand"))
    fig.legend(handles=hk, loc="upper center", bbox_to_anchor=(0.5, y), ncol=4, fontsize=6.5, handlelength=1.4, handletextpad=0.6,
               columnspacing=1.2, frameon=False)


WR = [1.75] + [1.0] * len(COLS3)
# ------------------------------------------------------------------ Fig. 3: trajectory A
fig = plt.figure(figsize=(7.09, 3.8))
gs = fig.add_gridspec(1, len(WR), width_ratios=WR, wspace=0.2, left=0.005, right=0.985, top=0.875, bottom=0.145)
table(fig, gs, 0, "A", 5)
key(fig, 0.995)
fig.savefig(FIG / "Fig3_DevelopmentGoals.png", dpi=300)
fig.savefig(FIG / "Fig3_DevelopmentGoals.pdf")

# ------------------------------------------------------------------ Supplementary Fig. 5: trajectories B, C and D
fig = plt.figure(figsize=(7.09, 8.6))
outer = fig.add_gridspec(3, len(WR), width_ratios=WR, wspace=0.2, hspace=0.16, left=0.005, right=0.985, top=0.935, bottom=0.06)
for k, tr in enumerate("BCD"):
    table(fig, outer, k, tr, 6, heads=(k == 0), units=(k == 2), letter="abc"[k], title=f"Trajectory {tr}")
key(fig, 0.998)
fig.savefig(FIG / "FigS5_DevelopmentGoals_BCD.png", dpi=300)
fig.savefig(FIG / "FigS5_DevelopmentGoals_BCD.pdf")
cols = ["demand_met_pct", "roast_peak_Mt", "NaOH_x_output", "HNO3_x_output", "co2_Gt", "net_cost_bn"]
print(G[(G.cost_case == "central") & (G.reagent_cut_pct == 0)].set_index(["demand", "scenario"])[cols].round(2).to_string())
