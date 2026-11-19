"""Fig. 3 - Trade-off between the supply of the magnet rare earths (Nd, Pr, Dy, Tb) from coal ash and the emissions added.

a  share of the 2027-2050 US demand for the four elements that is met (y) against the cumulative 2025-2050 net CO2e added
   relative to using concrete-grade ash in cement only, case C1 (x). Symbols: six scenarios (roasting capacity of 1 and
   3 Mt of ash a year; reagent need within 50 % and 100 % of US output, open symbols; goals of 50 % and 100 % of demand with
   no limit). Colours: reagent use as studied, 90 % less and 99 % less. Lines: the capacity scenario at every capacity from
   0 to no limit. Inset: the lower left corner enlarged.
b  compact table of the six scenarios with reagents as studied (demand met, ash roasted in the peak year, NaOH and nitric
   acid needed in that year as multiples of US output) and, at right, the cumulative net cost relative to case C1 at the
   three reagent levels (log scale); bars = low to high cost case with reagents as studied.
Reads ./data/v11_goals_summary.csv and ./data/v11_goals_frontier.csv written by 02_scenarios.py.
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
SC = {"cap1": ("Capacity 1 Mt yr$^{-1}$", "o", 30, False), "cap3": ("Capacity 3 Mt yr$^{-1}$", "s", 30, False),
      "chem50": ("Reagents ≤ 50 % of US output", "v", 62, True), "chem100": ("Reagents ≤ US output", "^", 62, True),
      "goal50": ("Goal: 50 % of demand", "D", 28, False), "goal100": ("Goal: 100 % of demand", "*", 95, False)}
ROWS = ["goal100", "goal50", "chem100", "chem50", "cap3", "cap1"]          # table, top to bottom

g = pd.read_csv(D / "v11_goals_summary.csv")
g = g[g.demand == "central"]
cen = g[g.cost_case == "central"].set_index(["scenario", "reagent_cut_pct"])
fr = pd.read_csv(D / "v11_goals_frontier.csv")


def mark(ax, x, y, key, colour, z=4):
    _, m, s, hollow = SC[key]
    if hollow:
        ax.scatter([x], [y], marker=m, s=s, facecolor="none", edgecolor=colour, lw=1.2, zorder=z + 1, clip_on=False)
    else:
        ax.scatter([x], [y], marker=m, s=s, facecolor=colour, edgecolor="white", lw=0.5, zorder=z, clip_on=False)


def draw(ax):
    for cut, (_, col) in CUT.items():
        f = fr[fr.reagent_cut_pct == cut]
        ax.plot(f.co2_Gt, f.demand_met_pct, color=col, lw=1.5, zorder=2, solid_capstyle="round")
        for key in SC:
            r = cen.loc[(key, cut)]
            mark(ax, r.co2_Gt, r.demand_met_pct, key, col)


fig = plt.figure(figsize=(7.09, 6.35))
gs = fig.add_gridspec(2, 2, height_ratios=[1.75, 1.0], width_ratios=[1.85, 1.0], hspace=0.36, wspace=0.03,
                      left=0.085, right=0.985, top=0.97, bottom=0.085)

# ------------------------------------------------------------------ a  demand met against emissions added
ax = fig.add_subplot(gs[0, :])
draw(ax)
ax.set_xlim(-0.06, 3.5)
ax.set_ylim(-3, 108)
ax.set_yticks([0, 25, 50, 75, 100])
ax.grid(color=GRID, lw=0.5)
ax.set_axisbelow(True)
ax.tick_params(labelsize=7)
ax.set_xlabel("Net CO$_2$e added, 2025–2050, Gt", fontsize=8)
ax.set_ylabel("Demand for Nd, Pr, Dy, Tb met, 2027–2050, %", fontsize=8)
ax.text(1.66, 50.5, "50 % goal,\nas studied", fontsize=6.5, color=INK, va="top", linespacing=0.95)
ax.text(3.2, 100, "100 % goal,\nas studied", fontsize=6.5, color=INK, va="center", linespacing=0.95)
shapes = [Line2D([], [], ls="", marker=m, markersize={"*": 8.5, "v": 6.5, "^": 6.5}.get(m, 5), markeredgewidth=1.1 if h else 0.4,
                 markerfacecolor="none" if h else MUTED, markeredgecolor=MUTED if h else "white", label=lab) for lab, m, _, h in SC.values()]
l1 = ax.legend(handles=shapes, loc="upper left", bbox_to_anchor=(0.235, 1.0), fontsize=6.5, handletextpad=0.3, labelspacing=0.42, borderaxespad=0)
ax.add_artist(l1)
ax.legend(handles=[Line2D([], [], color=c, lw=1.6, label=lab) for lab, c in CUT.values()], loc="upper left", bbox_to_anchor=(0.515, 1.0),
          fontsize=6.5, handlelength=1.6, handletextpad=0.5, labelspacing=0.42, borderaxespad=0)
ax.text(0.515, 0.845, "Lines: every roasting capacity\nfrom zero to no limit", transform=ax.transAxes, fontsize=6.5, color=MUTED, va="top", linespacing=0.95)

ins = ax.inset_axes([0.585, 0.075, 0.40, 0.52])                 # lower left corner enlarged
draw(ins)
X1, Y1 = 0.64, 23.5
ins.set_xlim(-0.012, X1)
ins.set_ylim(-0.6, Y1)
ins.set_xticks([0, 0.2, 0.4, 0.6])
ins.set_yticks([0, 5, 10, 15, 20])
ins.tick_params(labelsize=6)
ins.grid(color=GRID, lw=0.5)
ins.set_axisbelow(True)
for sp in ("top", "right"):
    ins.spines[sp].set_visible(True)
for artist in ins.collections:                                  # marks outside the enlarged range are not drawn
    artist.set_clip_on(True)
ins.text(0.115, 2.75, "Capacity 1 Mt yr$^{-1}$", fontsize=6.2, color=INK, va="center")
ins.text(0.305, 8.95, "Reagents ≤ 50 % of US output", fontsize=6.2, color=INK, va="center")
ins.text(0.305, 6.95, "Capacity 3 Mt yr$^{-1}$", fontsize=6.2, color=INK, va="center")
ins.text(0.525, 20.6, "Reagents ≤ US output", fontsize=6.2, color=INK, va="center", ha="right")
ins.set_title("Lower left corner enlarged", fontsize=6.5, color=MUTED, pad=3, loc="left")
ax.plot([0, X1, X1, 0, 0], [0, 0, Y1, Y1, 0], color=MUTED, lw=0.6, ls=(0, (3, 2)), zorder=1)
ax.text(-0.075, 1.02, "a", transform=ax.transAxes, fontsize=12, fontweight="bold")

# ------------------------------------------------------------------ b  compact table and net cost
tb = fig.add_subplot(gs[1, 0])
tb.axis("off")
tb.set_xlim(0, 1)
tb.set_ylim(-0.75, 6.75)
COLS = [("demand_met_pct", "Demand\nmet, %", 0.515, "{:.0f}"), ("roast_peak_Mt", "Ash roasted,\npeak, Mt yr$^{-1}$", 0.675, "{:.1f}"),
        ("NaOH_x_output", "NaOH,\n× US output", 0.835, "{:.2f}"), ("HNO3_x_output", "Nitric acid,\n× US output", 0.985, "{:.2f}")]
tb.text(0.0, 6.0, "Scenario, reagents as studied", fontsize=6.5, color=MUTED, va="center")
for col, head, x, _ in COLS:
    tb.text(x, 6.0, head, fontsize=6.5, color=MUTED, ha="right", va="center", linespacing=0.95)
tb.plot([0, 1], [5.5, 5.5], color=MUTED, lw=0.5)
for i, key in enumerate(ROWS):
    y = 5 - i
    r = cen.loc[(key, 0)]
    mark(tb, 0.018, y, key, INK)
    tb.text(0.047, y, SC[key][0], fontsize=7, color=INK, va="center")
    for col, _, x, fmt in COLS:
        tb.text(x, y, fmt.format(r[col]), fontsize=7, color=INK, ha="right", va="center")
    if i:
        tb.plot([0, 1], [y + 0.5, y + 0.5], color=GRID, lw=0.5)
tb.text(-0.1, 1.0, "b", transform=tb.transAxes, fontsize=12, fontweight="bold")

cx = fig.add_subplot(gs[1, 1])
cx.set_ylim(-0.75, 6.75)
cx.set_xscale("log")
cx.set_xlim(2.5, 6000)
cx.set_xticks([10, 100, 1000])
cx.set_xticklabels(["10", "100", "1,000"])
cx.set_yticks([])
cx.spines["left"].set_visible(False)
cx.tick_params(labelsize=7)
cx.grid(axis="x", color=GRID, lw=0.5)
cx.set_axisbelow(True)
cx.set_xlabel("Net cost, 2025–2050, US$ bn", fontsize=8)
for i, key in enumerate(ROWS):
    y = 5 - i
    d = g[(g.scenario == key) & (g.reagent_cut_pct == 0)].set_index("cost_case").net_cost_bn
    cx.plot([d["low"], d["high"]], [y, y], color=INK, lw=2.6, alpha=0.3, solid_capstyle="butt", zorder=2)
    for cut in (99, 90, 0):
        mark(cx, cen.loc[(key, cut), "net_cost_bn"], y, key, CUT[cut][1])
    right = max(d["high"], max(cen.loc[(key, c), "net_cost_bn"] for c in CUT))
    cx.text(right * 1.3, y, f"{d['central']:,.0f}", fontsize=6.5, color=INK, va="center")
    if i:
        cx.plot([2.5, 6000], [y + 0.5, y + 0.5], color=GRID, lw=0.5, zorder=0)
cx.plot([2.5, 6000], [5.5, 5.5], color=MUTED, lw=0.5)
cx.text(0.02, 6.0, "Net cost at the three reagent levels (value: as\nstudied); bar: low to high cost case, as studied", transform=cx.get_yaxis_transform(), fontsize=6.5,
        color=MUTED, va="center", linespacing=0.95)

fig.savefig(FIG / "Fig3_DevelopmentGoals.png", dpi=300)
fig.savefig(FIG / "Fig3_DevelopmentGoals.pdf")
cols = ["co2_Gt", "demand_met_pct", "net_cost_bn", "roast_peak_Mt", "NaOH_x_output", "HNO3_x_output"]
print(cen[cols].round(2).to_string())
