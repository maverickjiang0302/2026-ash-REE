"""Fig. 2 - Recovery, cost and emissions of the six cases, annual supply, supply against demand and reagent need.

a  element-specific recovery (%) of NaOH roasting for the four ash tiers
b  six cases: cumulative 2025-2050 net CO2e (x) and net cost after product revenue (y); circle area = rare earths
   recovered, split into the magnet elements (Nd, Pr, Dy, Tb; clean-energy-transition rare earths) and the other items
c  annual recovered supply by element in case C4 (fresh ash that cement does not use and all legacy ash roasted)
d  recovered supply of Nd as a share of its demand in 2030, 2040 and 2050 for cases C3 and C4 under trajectories A and D;
   Nd is the magnet element with the lowest content relative to 2025 demand (Fig. 1c)
e  NaOH and nitric acid needed in the peak year of each case, as multiples of U.S. output and U.S. consumption
f  recovered supply divided by U.S. demand (trajectory A) for each item and year in the four cases that roast ash;
   black tick and label at right = first year below 1
U.S. demand under trajectories A-D is drawn in figS2_demand_trajectories.py (Supplementary Fig. 2).
Reads ./data written by 02_scenarios.py and the v10 inputs.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
D = HERE / "data"
FIG = HERE / "figures"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
                     "font.size": 9, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
                     "xtick.major.size": 2.5, "ytick.major.size": 2.5, "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False, "pdf.fonttype": 42})
EL = ["La", "Ce", "Pr", "Nd", "Sm", "Eu", "Gd", "Tb", "Dy", "Er", "HoLu", "Y", "Sc"]
LAB = {e: e for e in EL} | {"HoLu": "Ho–Lu"}
MAGNET = ["Nd", "Pr", "Dy", "Tb"]
YEARS = list(range(2025, 2051))
REF = "A"                                                     # reference demand trajectory
INK, MUTED = "#14213D", "#5A6372"
C_MAG, C_OTH = "#1D3E6E", "#C9CED6"
# rare-earth groups (b): light magnet REEs in purple, heavy magnet REEs in red; ash tiers (a) keep the Fig. 1 colours
LEG = dict(fontsize=6.5, handlelength=1.0, handletextpad=0.4, labelspacing=0.3, borderaxespad=0.4, frameon=True,
           facecolor="white", edgecolor="none", framealpha=1.0)              # legend style shared by all panels
REE_COL = {"Nd": "#5B3A8E", "Pr": "#A68BD1", "Dy": "#B83A4B", "Tb": "#E8919A", "other": "#D5D9DF"}
TRAJ = {"A": "#7FB3D5", "B": "#2E86C1", "C": "#E59866", "D": "#BA4A00"}
NAMES = {"C1": "Cement: fresh ash", "C2": "Cement: fresh and legacy ash", "C3": "Cement + rest of fresh ash roasted",
         "C4": "C3 + legacy ash roasted", "C5": "Cement first, all other ash roasted", "C6": "All ash roasted"}
ROAST = ["C3", "C4", "C5", "C6"]

rec = pd.read_csv(D / "v10_recovery.csv").set_index(["route", "element"])
sall = pd.read_csv(D / "v11_cases_summary.csv")
sall = sall[(sall.route == "alkali_roast") & (sall.grade_case == "central")]
summ = sall[sall.cost_case == "central"].set_index("case")
ann = pd.read_csv(D / "v11_cases_annual.csv")
dem = pd.read_csv(D / "v10_demand_t.csv")
DEM = {s: dem[dem.scenario == s].pivot_table(index="year", columns="element", values="demand_t") for s in dem.scenario.unique()}

fig = plt.figure(figsize=(7.09, 8.97))
# layout in inches (panel widths and gaps are set directly, so that the space between panels is the same everywhere)
outer = fig.add_gridspec(5, 1, height_ratios=[2.33, 0.58, 1.70, 0.72, 3.17], hspace=0.0, left=0.085, right=0.985, top=0.978, bottom=0.03)
top = outer[0].subgridspec(1, 3, width_ratios=[1.42, 0.76, 4.20], wspace=0.0)                 # a | gap | b
mid = outer[2].subgridspec(1, 5, width_ratios=[2.14, 0.68, 1.49, 0.70, 1.37], wspace=0.0)     # c | gap | d | gap | e
heat = outer[4].subgridspec(2, 4, width_ratios=[2.78, 0.51, 2.78, 0.31], wspace=0.0, hspace=0.28)   # f: two heat maps per row

# ------------------------------------------------------------------ a  recovery by tier
TIERS = ["F_grade", "C_grade", "nonspec", "legacy"]
TCOL = {"F_grade": "#2C5F8A", "C_grade": "#3A9A93", "nonspec": "#9AA5B1", "legacy": "#8C5A2B"}         # as in Fig. 1
TNAME = {"F_grade": "Class F", "C_grade": "Class C", "nonspec": "Non-spec.", "legacy": "Legacy"}
OFF = {"F_grade": 0.24, "C_grade": 0.08, "nonspec": -0.08, "legacy": -0.24}
ax = fig.add_subplot(top[0])
yy = np.arange(len(EL))[::-1]
for yi, e in zip(yy, EL):
    v = [100 * rec.loc[("alkali_roast", e), t] for t in TIERS]
    ax.plot([min(v), max(v)], [yi, yi], color="#C9CED6", lw=1.6, solid_capstyle="round", zorder=1)
    for t, x in zip(TIERS, v):
        ax.scatter(x, yi + OFF[t], s=14, zorder=3, lw=0, color=TCOL[t])
ax.set_xlim(0, 100)
ax.set_xticks([0, 25, 50, 75, 100])
ax.set_ylim(-0.6, len(EL) - 0.4)
ax.set_yticks(yy)
ax.set_yticklabels([LAB[e] for e in EL], fontsize=8)
ax.tick_params(axis="y", length=0)
ax.tick_params(axis="x", labelsize=7)
ax.grid(axis="x", color="#E3E6EA", lw=0.5)
for sp in ["top", "right"]:
    ax.spines[sp].set_visible(True)
ax.set_axisbelow(True)
ax.set_xlabel("Recovery, %", fontsize=8)
hs = [plt.scatter([], [], s=16, color=TCOL[t]) for t in TIERS]
ax.legend(hs, [TNAME[t] for t in TIERS], loc="lower left", **LEG)
ax.text(-0.36, 1.03, "a", transform=ax.transAxes, fontsize=12, fontweight="bold")

# ------------------------------------------------------------------ b  six cases
ax = fig.add_subplot(top[2])
K = 4.2                                                       # points^2 per kt of rare earths recovered


def pie(ax_, x, y, parts, size):
    """Circle of area `size` at (x, y) split into wedges [(fraction, colour), ...], clockwise from 12 o'clock."""
    a0 = 0.0
    for frac, col in parts:
        th = np.pi / 2 - 2 * np.pi * np.linspace(a0, a0 + frac, max(int(120 * frac), 2))
        xy = np.vstack([[0, 0], np.column_stack([np.cos(th), np.sin(th)])])
        ax_.scatter([x], [y], marker=xy, s=np.abs(xy).max() ** 2 * size, facecolor=col, edgecolor="none", lw=0, zorder=3)
        a0 += frac
    ax_.scatter([x], [y], s=size, facecolor="none", edgecolor="white", lw=0.4, zorder=4)


CUM = {c: {e: ann[ann.case == c][f"sup_{e}"].sum() / 1e3 for e in EL} for c in summ.index}   # kt recovered 2025-2050


DX = {"C1": (0.10, -70), "C2": (-0.02, 95), "C3": (0.27, -15), "C4": (-0.50, 95), "C5": (0.42, -125), "C6": (-0.52, 85)}
for c, r in summ.iterrows():
    if r.REE_kt > 0:
        tot = sum(CUM[c].values())
        parts = [(CUM[c][e] / tot, REE_COL[e]) for e in MAGNET] + [(1 - sum(CUM[c][e] for e in MAGNET) / tot, REE_COL["other"])]
        pie(ax, r.co2_Gt, r.net_cost_bn, parts, K * r.REE_kt)
    else:
        ax.scatter([r.co2_Gt], [r.net_cost_bn], marker="D", s=16, facecolor="white", edgecolor=INK, lw=0.8, zorder=4)
    ax.annotate(c, (r.co2_Gt, r.net_cost_bn), xytext=(r.co2_Gt + DX[c][0], r.net_cost_bn + DX[c][1]), fontsize=7.5, fontweight="bold",
                color=INK, ha="center", va="center")
ax.axhline(0, color="#B8BEC7", lw=0.5, zorder=0)
ax.axvline(0, color="#B8BEC7", lw=0.5, zorder=0)
ax.set_xlim(-0.6, 5.0)
ax.set_ylim(-220, 1800)
ax.set_yticks([0, 500, 1000, 1500])
ax.tick_params(labelsize=7)
ax.set_xlabel("Net CO$_2$e, 2025–2050, Gt", fontsize=8)
ax.set_ylabel("Net cost, 2025–2050, US$ bn", fontsize=8)
ax.spines[["top", "right"]].set_visible(True)
for i, (c, n) in enumerate(NAMES.items()):
    ax.text(0.025, 0.965 - 0.062 * i, c, transform=ax.transAxes, fontsize=6.5, fontweight="bold", color=INK, va="top")
    ax.text(0.085, 0.965 - 0.062 * i, n, transform=ax.transAxes, fontsize=6.5, color=INK, va="top")
hk = [Line2D([], [], marker="o", ls="", markerfacecolor="none", markeredgecolor=MUTED, markeredgewidth=0.6, markersize=np.sqrt(K * v), label=f"{v} kt")
      for v in (50, 150, 300)]
ax.text(0.985, 0.305, "Circle area: rare earths recovered", transform=ax.transAxes, fontsize=6.5, ha="right", color=INK)
l1 = ax.legend(handles=hk, loc="lower right", fontsize=6.5, ncol=3, columnspacing=3.0,
               handletextpad=1.9, borderpad=1.4, bbox_to_anchor=(1.0, 0.085))
ax.add_artist(l1)
ax.legend(handles=[Patch(color=REE_COL[e], label=e) for e in MAGNET] + [Patch(color=REE_COL["other"], label="Other rare earths, Y, Sc"),
                   Line2D([], [], marker="D", ls="", markerfacecolor="white", markeredgecolor=INK, markersize=4, label="None recovered")],
          loc="lower right", fontsize=6.5, ncol=6, handlelength=0.9, handletextpad=0.3, columnspacing=0.7, bbox_to_anchor=(1.0, -0.005))
ax.text(-0.13, 1.03, "b", transform=ax.transAxes, fontsize=12, fontweight="bold")

# ------------------------------------------------------------------ c  annual supply, case C4
CASE = "C4"
a7 = ann[ann.case == CASE].set_index("year")
GRP = [("Nd", REE_COL["Nd"]), ("Pr", REE_COL["Pr"]), ("Dy", REE_COL["Dy"]), ("Tb", REE_COL["Tb"]), ("other", "#B9BFC8"), ("Y", "#8C7A3E"), ("Sc", "#D9B95B")]


def tint(hex_, f=0.55):
    """Solid lighter version of a colour (mixed with white), used for the legacy-ash part."""
    r, g, b = (int(hex_[k:k + 2], 16) for k in (1, 3, 5))
    return "#%02X%02X%02X" % tuple(round(v + (255 - v) * f) for v in (r, g, b))

OTHER = ["La", "Ce", "Sm", "Eu", "Gd", "Er", "HoLu"]
ax = fig.add_subplot(mid[0])
base = np.zeros(len(YEARS))
for src in ["fresh", "legacy"]:
    for g, col in GRP:
        els = OTHER if g == "other" else [g]
        vf = sum(a7.loc[YEARS, f"supf_{e}"].values for e in els) / 1e3
        v = vf if src == "fresh" else sum(a7.loc[YEARS, f"sup_{e}"].values for e in els) / 1e3 - vf
        ax.fill_between(YEARS, base, base + v, color=col if src == "fresh" else tint(col), lw=0,
                        label=(("Other La–Lu" if g == "other" else g) if src == "fresh" else None))
        base += v
    if src == "fresh":
        fresh_top = base.copy()
        ax.plot(YEARS, base, color="white", lw=0.9)
ax.plot(YEARS, base, color=INK, lw=0.8)
ax.set_xlim(2025, 2050)
ax.set_xticks([2025, 2030, 2035, 2040, 2045, 2050])
ax.set_ylim(0, 20)
ax.set_yticks([0, 5, 10, 15, 20])
ax.spines[["top", "right"]].set_visible(True)
ax.tick_params(labelsize=7)
ax.set_ylabel("Recovered in C4, kt yr$^{-1}$", fontsize=8)
ax.text(2042, fresh_top[17] + (base[17] - fresh_top[17]) * 0.5, "from legacy ash", fontsize=6.5, color=INK, va="center", ha="center")
ax.annotate("from fresh ash", xy=(2030, fresh_top[5] * 0.5), xytext=(2026.0, 6.6), fontsize=6.5, color=INK, va="center", ha="left",
            arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.5, shrinkA=1, shrinkB=0))
h, l = ax.get_legend_handles_labels()
ax.legend(h, l, loc="upper left", ncol=4, columnspacing=0.8, **LEG)
ax.text(-0.19, 1.03, "c", transform=ax.transAxes, fontsize=12, fontweight="bold")

# ------------------------------------------------------------------ d  Nd supply as a share of Nd demand, C3 and C4 under A and D
dem25 = DEM[REF].loc[2025]
cont = pd.read_csv(D / "v10_content_g_per_t.csv", index_col=0)
fresh = pd.read_csv(D / "v10_ash_fresh_Mt.csv", index_col=0)
FAC = pd.read_csv(D / "v10_content_factor_by_year.csv", index_col=0)
lcont = pd.read_csv(D / "v11_legacy_content.csv", index_col=0)
years_of_demand = {e: (sum((fresh.loc[YEARS, t] * FAC.loc[YEARS, t]).sum() * cont.loc[e, t] for t in fresh.columns) + lcont.loc[e, "all_gmean_t"]) / dem25[e]
                   for e in MAGNET}
LIMIT = min(years_of_demand, key=years_of_demand.get)         # magnet element with the lowest content relative to 2025 demand
ax = fig.add_subplot(mid[2])
# d  Nd supply / Nd demand in 2030, 2040 and 2050 for C3 and C4: dumbbell joining trajectories A and D
DCOL = {("C3", "A"): "#9CC3E4", ("C4", "A"): "#2F6EA6", ("C3", "D"): "#F2B48F", ("C4", "D"): "#C4581C"}   # blue = A, orange = D; light = C3, dark = C4
YS = [2030, 2040, 2050]
DOFF = {"C3": -0.15, "C4": 0.15}
share_d = {}
for c in ["C3", "C4"]:
    a_ = ann[ann.case == c].set_index("year")
    for j_, yr in enumerate(YS):
        share_d[(c, "A", yr)] = {e: 100 * a_.loc[yr, f"sup_{e}"] / DEM["A"].loc[yr, e] for e in MAGNET}
        share_d[(c, "D", yr)] = {e: 100 * a_.loc[yr, f"sup_{e}"] / DEM["D"].loc[yr, e] for e in MAGNET}
        vA, vD = share_d[(c, "A", yr)][LIMIT], share_d[(c, "D", yr)][LIMIT]
        x = j_ + DOFF[c]
        ax.plot([x, x], [vD, vA], color="#C9CED6", lw=1.4, zorder=2, solid_capstyle="butt")
        ax.scatter([x], [vA], s=26, facecolor=DCOL[(c, "A")], edgecolor="white", lw=0.5, zorder=3)
        ax.scatter([x], [vD], s=26, facecolor=DCOL[(c, "D")], edgecolor="white", lw=0.5, zorder=3)
ax.axhline(100, color=INK, lw=0.6, ls=(0, (3, 2)), zorder=0)
ax.set_xlim(-0.5, 2.6)
ax.set_xticks(range(3))
ax.set_xticklabels([str(y) for y in YS])
ax.tick_params(axis="x", length=0)
ax.grid(axis="x", color="#E3E6EA", lw=0.5)
ax.set_axisbelow(True)
ax.set_ylim(0, 200)
ax.set_yticks([0, 50, 100, 150, 200])
ax.tick_params(labelsize=7)
ax.spines[["top", "right"]].set_visible(True)
ax.set_ylabel(f"{LIMIT} supply ÷ {LIMIT} demand, %", fontsize=8)
ax.legend(handles=[Line2D([], [], ls="", marker="o", markersize=5, markerfacecolor=DCOL[(c, s_)], markeredgecolor="white",
                          label=f"{c}, trajectory {s_}") for c, s_ in [("C3", "A"), ("C3", "D"), ("C4", "A"), ("C4", "D")]],
          loc="upper left", ncol=2, **(LEG | dict(fontsize=6.3, columnspacing=0.35, handlelength=0.7, handletextpad=0.15, borderaxespad=0.25)))
ax.text(-0.32, 1.03, "d", transform=ax.transAxes, fontsize=12, fontweight="bold")

# ------------------------------------------------------------------ e  reagent need of the cases against U.S. output and consumption
ax = fig.add_subplot(mid[4])
SER = [("NaOH_x_output", "NaOH ÷ U.S. output", "#1F6F78"), ("NaOH_x_consumption", "NaOH ÷ U.S. consumption", "#9FD0CC"),
       ("HNO3_x_output", "Nitric acid ÷ U.S. output\n(≈ consumption)", "#4A5363")]
for j, c in enumerate(ROAST):
    for i, (col, lab, colr) in enumerate(SER):
        ax.bar(j + (i - 1) * 0.26, summ.loc[c, col], width=0.26, color=colr, edgecolor="white", lw=0.6, zorder=2)
for xs in (0.5, 1.5, 2.5):
    ax.axvline(xs, color="#E3E6EA", lw=0.5, zorder=1)
ax.axhline(1, color=INK, lw=0.6, ls=(0, (3, 2)), zorder=3)
ax.set_xticks(range(len(ROAST)))
ax.set_xticklabels(ROAST)
ax.set_xlim(-0.5, 3.5)
ax.set_ylim(0, 14)
ax.set_yticks([0, 2, 4, 6, 8, 10, 12, 14])
ax.spines[["top", "right"]].set_visible(True)
ax.tick_params(labelsize=7)
ax.tick_params(axis="x", length=0)
ax.set_ylabel("Peak-year need ÷\nU.S. annual total", fontsize=8)
ax.legend(handles=[Patch(facecolor=colr, label=lab) for _, lab, colr in SER], loc="upper left", **LEG)
ax.text(-0.36, 1.03, "e", transform=ax.transAxes, fontsize=12, fontweight="bold")

# ------------------------------------------------------------------ f  supply / demand by item and year, the four cases that roast ash
# discrete classes of supply / demand: four shades of shortage (red) and four of surplus (blue), equal width in the key
BOUNDS = [0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 5.0, 1e9]
HCOL = ["#B2182B", "#D6604D", "#F4A582", "#FDDBC7", "#D1E5F0", "#92C5DE", "#4393C3", "#2166AC"]
HCMAP = ListedColormap(HCOL)
HNORM = BoundaryNorm(BOUNDS, HCMAP.N)
first = {}
for k, c in enumerate(ROAST):
    ax = fig.add_subplot(heat[k // 2, 2 * (k % 2)])
    a_ = ann[ann.case == c].set_index("year")
    Rt = pd.DataFrame({e: a_.loc[YEARS, f"sup_{e}"] / DEM[REF].loc[YEARS, e] for e in EL})
    mesh = ax.pcolormesh(np.arange(YEARS[0] - 0.5, YEARS[-1] + 1.0), np.arange(len(EL) + 1), Rt[EL[::-1]].T.values,
                         cmap=HCMAP, norm=HNORM, edgecolor="white", lw=0.3)
    for r_, e in enumerate(EL[::-1]):
        v = Rt[e].values
        below = np.where(v < 1)[0]
        if v[0] < 1:
            lab = "2025"
        elif len(below):
            lab = str(YEARS[below[0]])
            ax.plot([YEARS[below[0]] - 0.5] * 2, [r_ + 0.06, r_ + 0.94], color=INK, lw=1.1, solid_capstyle="butt")
        else:
            lab = "–"
        first[(c, e)] = lab
        ax.text(2050.9, r_ + 0.5, lab, va="center", ha="left", fontsize=6, color=INK if lab != "–" else MUTED)
    ax.set_xlim(YEARS[0] - 0.5, YEARS[-1] + 0.5)
    ax.set_ylim(0, len(EL))
    ax.set_yticks(np.arange(len(EL)) + 0.5)
    ax.set_yticklabels([LAB[e] for e in EL[::-1]] if k % 2 == 0 else [], fontsize=7)
    for tl in ax.get_yticklabels():
        if tl.get_text() in MAGNET:
            tl.set_fontweight("bold")                         # magnet elements
    ax.set_xticks([2025, 2030, 2035, 2040, 2045, 2050])
    ax.tick_params(axis="x", labelsize=7, length=2, pad=2)
    ax.tick_params(axis="y", length=0, pad=2)
    for s_ in ["left", "top", "right", "bottom"]:
        ax.spines[s_].set_visible(True)
        ax.spines[s_].set_linewidth(0.5)
        ax.spines[s_].set_color(INK)
    ax.text(0.0, 1.03, c, transform=ax.transAxes, fontsize=7.5, fontweight="bold", color=INK, va="bottom")
    ax.text(0.085, 1.03, NAMES[c], transform=ax.transAxes, fontsize=7, color=INK, va="bottom")
    ax.text(1.012, 1.03, "First\nshortfall", transform=ax.transAxes, fontsize=5.8, va="bottom", ha="left", color=MUTED, linespacing=0.9)
    if k == 0:
        ax.text(-0.115, 1.2, "f", transform=ax.transAxes, fontsize=12, fontweight="bold")
        ax.text(0.0, 1.24, "Recovered supply ÷ U.S. demand (trajectory A)", transform=ax.transAxes, fontsize=8, ha="left", va="center")
    if k == 1:
        cax = ax.inset_axes([0.25, 1.2, 0.72, 0.045])
        cb = fig.colorbar(mesh, cax=cax, orientation="horizontal", spacing="uniform")
        cb.set_ticks(BOUNDS[:-1])
        cb.set_ticklabels(["0", "0.25", "0.5", "0.75", "1", "1.5", "2", "5"])
        cax.text(1.02, 0.5, "> 5", transform=cax.transAxes, fontsize=6.5, ha="left", va="center")
        cb.ax.tick_params(labelsize=6.5, length=2, pad=1)
        cb.outline.set_linewidth(0.4)
        cax.text(0.25, 1.45, "Shortage", transform=cax.transAxes, fontsize=6.5, ha="center", va="bottom", color="#B2182B")
        cax.text(0.75, 1.45, "Surplus", transform=cax.transAxes, fontsize=6.5, ha="center", va="bottom", color="#2166AC")

fig.savefig(FIG / "Fig2_CasesDemandSupply.png", dpi=300)
fig.savefig(FIG / "Fig2_CasesDemandSupply.pdf")
print("content over 2025 demand (trajectory A):", {e: round(v) for e, v in years_of_demand.items()}, "| limiting element:", LIMIT)
for (c, s_, yr), d in share_d.items():
    print(c, s_, yr, {e: round(v) for e, v in d.items()}, "| lowest:", min(d, key=d.get))
print(CASE, "annual supply, kt: 2025", round(base[0], 2), "| max", round(base.max(), 2), "in", YEARS[int(base.argmax())], "| 2050", round(base[-1], 2))
print("first year below demand:", {c: {e: first[(c, e)] for e in MAGNET} for c in ROAST})
