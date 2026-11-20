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
from matplotlib.colors import Normalize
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

fig = plt.figure(figsize=(7.09, 9.6))
outer = fig.add_gridspec(5, 1, height_ratios=[1.3, 0.64, 0.9, 0.5, 1.8], hspace=0.0, left=0.085, right=0.985, top=0.978, bottom=0.03)
top = outer[0].subgridspec(1, 2, width_ratios=[0.55, 1.6], wspace=0.3)
mid = outer[2].subgridspec(1, 3, width_ratios=[1.42, 1.0, 0.92], wspace=0.42)
heat = outer[4].subgridspec(2, 3, width_ratios=[1, 1, 0.03], wspace=0.2, hspace=0.3)

# ------------------------------------------------------------------ a  recovery by tier
TIERS = ["F_grade", "C_grade", "nonspec", "legacy"]
TCOL = {"F_grade": "#2C5F8A", "C_grade": "#E08A1E", "nonspec": "#9AA5B1", "legacy": "#8C5A2B"}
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
ax.legend(hs, [TNAME[t] for t in TIERS], loc="upper center", ncol=2, fontsize=6.5, handletextpad=0.2, columnspacing=0.8,
          bbox_to_anchor=(0.42, -0.13), borderaxespad=0)
ax.text(-0.36, 1.03, "a", transform=ax.transAxes, fontsize=12, fontweight="bold")

# ------------------------------------------------------------------ b  six cases
ax = fig.add_subplot(top[1])
K = 4.2                                                       # points^2 per kt of rare earths recovered


def pie(ax_, x, y, frac, size):
    """Circle of area `size` at (x, y) split into a wedge `frac` (magnet elements) and the rest."""
    for a0, a1, col in [(0.0, frac, C_MAG), (frac, 1.0, C_OTH)]:
        th = 2 * np.pi * np.linspace(a0, a1, 60) + np.pi / 2
        xy = np.vstack([[0, 0], np.column_stack([np.cos(th), np.sin(th)])])
        ax_.scatter([x], [y], marker=xy, s=np.abs(xy).max() ** 2 * size, facecolor=col, edgecolor="white", lw=0.3, zorder=3)


DX = {"C1": (0.10, -70), "C2": (-0.02, 95), "C3": (0.17, -55), "C4": (-0.50, 95), "C5": (0.42, -125), "C6": (-0.52, 85)}
for c, r in summ.iterrows():
    if r.REE_kt > 0:
        pie(ax, r.co2_Gt, r.net_cost_bn, r.magnet_kt / r.REE_kt, K * r.REE_kt)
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
for i, (c, n) in enumerate(NAMES.items()):
    ax.text(0.025, 0.965 - 0.062 * i, c, transform=ax.transAxes, fontsize=6.5, fontweight="bold", color=INK, va="top")
    ax.text(0.085, 0.965 - 0.062 * i, n, transform=ax.transAxes, fontsize=6.5, color=INK, va="top")
hk = [Line2D([], [], marker="o", ls="", markerfacecolor="none", markeredgecolor=MUTED, markeredgewidth=0.6, markersize=np.sqrt(K * v), label=f"{v} kt")
      for v in (50, 150, 300)]
ax.text(0.985, 0.305, "Circle area: rare earths recovered", transform=ax.transAxes, fontsize=6.5, ha="right", color=INK)
l1 = ax.legend(handles=hk, loc="lower right", fontsize=6.5, ncol=3, columnspacing=3.0,
               handletextpad=1.9, borderpad=1.4, bbox_to_anchor=(1.0, 0.085))
ax.add_artist(l1)
ax.legend(handles=[Patch(color=C_MAG, label="Nd, Pr, Dy, Tb"), Patch(color=C_OTH, label="Other rare earths, Y, Sc"),
                   Line2D([], [], marker="D", ls="", markerfacecolor="white", markeredgecolor=INK, markersize=4, label="None recovered")],
          loc="lower right", fontsize=6.5, ncol=3, handlelength=0.9, handletextpad=0.4, columnspacing=1.0, bbox_to_anchor=(1.0, -0.005))
ax.text(-0.13, 1.03, "b", transform=ax.transAxes, fontsize=12, fontweight="bold")

# ------------------------------------------------------------------ c  annual supply, case C4
CASE = "C4"
a7 = ann[ann.case == CASE].set_index("year")
GRP = [("Nd", "#1D3E6E"), ("Pr", "#6A8FC7"), ("Dy", "#2A9D8F"), ("Tb", "#8FD3C7"), ("other", "#C9CED6"), ("Y", "#A6761D"), ("Sc", "#E9C46A")]
OTHER = ["La", "Ce", "Sm", "Eu", "Gd", "Er", "HoLu"]
ax = fig.add_subplot(mid[0])
base = np.zeros(len(YEARS))
for src in ["fresh", "legacy"]:
    for g, col in GRP:
        els = OTHER if g == "other" else [g]
        vf = sum(a7.loc[YEARS, f"supf_{e}"].values for e in els) / 1e3
        v = vf if src == "fresh" else sum(a7.loc[YEARS, f"sup_{e}"].values for e in els) / 1e3 - vf
        ax.fill_between(YEARS, base, base + v, color=col, lw=0, alpha=1.0 if src == "fresh" else 0.4,
                        label=(("Other La–Lu" if g == "other" else g) if src == "fresh" else None))
        base += v
    if src == "fresh":
        fresh_top = base.copy()
        ax.plot(YEARS, base, color="white", lw=0.9)
ax.plot(YEARS, base, color=INK, lw=0.8)
ax.set_xlim(2025, 2050)
ax.set_xticks([2025, 2030, 2035, 2040, 2045, 2050])
ax.set_ylim(0, 18)
ax.set_yticks([0, 5, 10, 15])
ax.tick_params(labelsize=7)
ax.set_ylabel("Recovered in C4, kt yr$^{-1}$", fontsize=8)
ax.text(2042, fresh_top[17] + (base[17] - fresh_top[17]) * 0.5, "from legacy ash", fontsize=6.5, color=INK, va="center", ha="center")
ax.annotate("from fresh ash", xy=(2030, fresh_top[5] * 0.5), xytext=(2026.0, 6.6), fontsize=6.5, color=INK, va="center", ha="left",
            arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.5, shrinkA=1, shrinkB=0))
h, l = ax.get_legend_handles_labels()
ax.legend(h, l, loc="lower left", ncol=7, fontsize=6.3, handlelength=0.7, handletextpad=0.25, columnspacing=0.5, bbox_to_anchor=(-0.03, 1.02), borderaxespad=0)
ax.text(-0.19, 1.18, "c", transform=ax.transAxes, fontsize=12, fontweight="bold")

# ------------------------------------------------------------------ d  Nd supply as a share of Nd demand, C3 and C4 under A and D
dem25 = DEM[REF].loc[2025]
cont = pd.read_csv(D / "v10_content_g_per_t.csv", index_col=0)
fresh = pd.read_csv(D / "v10_ash_fresh_Mt.csv", index_col=0)
FAC = pd.read_csv(D / "v10_content_factor_by_year.csv", index_col=0)
lcont = pd.read_csv(D / "v11_legacy_content.csv", index_col=0)
years_of_demand = {e: (sum((fresh.loc[YEARS, t] * FAC.loc[YEARS, t]).sum() * cont.loc[e, t] for t in fresh.columns) + lcont.loc[e, "all_gmean_t"]) / dem25[e]
                   for e in MAGNET}
LIMIT = min(years_of_demand, key=years_of_demand.get)         # magnet element with the lowest content relative to 2025 demand
ax = fig.add_subplot(mid[1])
YS = [2030, 2040, 2050]
COMBO = [("C3", "A"), ("C3", "D"), ("C4", "A"), ("C4", "D")]
w = 0.19
share_d = {}
for i, (c, s_) in enumerate(COMBO):
    a_ = ann[ann.case == c].set_index("year")
    for j, yr in enumerate(YS):
        m = 100 * a_.loc[yr, f"sup_{LIMIT}"] / DEM[s_].loc[yr, LIMIT]
        share_d[(c, s_, yr)] = {e: 100 * a_.loc[yr, f"sup_{e}"] / DEM[s_].loc[yr, e] for e in MAGNET}
        x = j + (i - 1.5) * w
        ax.bar(x, m, width=w * 0.9, color=TRAJ[s_], lw=0, alpha=0.55 if c == "C3" else 1.0, hatch="////" if c == "C3" else None,
               edgecolor="white")
        ax.text(x, m + 3, f"{m:.0f}", ha="center", va="bottom", fontsize=5.2, color=INK)
ax.axhline(100, color=INK, lw=0.6, ls=(0, (3, 2)))
ax.set_xticks(range(3))
ax.set_xticklabels([str(y) for y in YS])
ax.set_ylim(0, 175)
ax.set_yticks([0, 50, 100, 150])
ax.tick_params(labelsize=7)
ax.tick_params(axis="x", length=0)
ax.set_ylabel(f"{LIMIT} supply ÷ {LIMIT} demand, %", fontsize=8)
hd = [Patch(facecolor=TRAJ[s_], alpha=0.55 if c == "C3" else 1.0, hatch="////" if c == "C3" else None, edgecolor="white", label=f"{c}, trajectory {s_}")
      for c, s_ in COMBO]
ax.legend(handles=hd, loc="lower left", fontsize=6.3, handlelength=1.1, ncol=2, columnspacing=0.8, handletextpad=0.35, labelspacing=0.3,
          bbox_to_anchor=(-0.04, 1.0), borderaxespad=0)
ax.text(-0.3, 1.18, "d", transform=ax.transAxes, fontsize=12, fontweight="bold")

# ------------------------------------------------------------------ e  reagent need of the cases against U.S. output and consumption
ax = fig.add_subplot(mid[2])
SER = [("NaOH_x_output", "NaOH ÷ U.S. output", "#B5651D", None), ("NaOH_x_consumption", "NaOH ÷ U.S. consumption", "#B5651D", "////"),
       ("HNO3_x_output", "Nitric acid ÷ U.S. output\nand consumption", "#3A6EA5", None)]
for j, c in enumerate(ROAST):
    for i, (col, lab, colr, hatch) in enumerate(SER):
        ax.bar(j + (i - 1) * 0.27, summ.loc[c, col], width=0.25, color=colr, alpha=0.55 if hatch else 1.0, hatch=hatch, edgecolor="white", lw=0)
ax.axhline(1, color=INK, lw=0.6, ls=(0, (3, 2)))
ax.set_xticks(range(len(ROAST)))
ax.set_xticklabels(ROAST)
ax.set_ylim(0, 14.5)
ax.set_yticks([0, 2, 4, 6, 8, 10, 12])
ax.tick_params(labelsize=7)
ax.tick_params(axis="x", length=0)
ax.set_ylabel("Reagent need in peak year,\nmultiple of U.S. total", fontsize=8)
ax.legend(handles=[Patch(facecolor=colr, alpha=0.55 if h else 1.0, hatch=h, edgecolor="white", label=lab) for _, lab, colr, h in SER], loc="upper left",
          fontsize=6.3, handlelength=1.1, labelspacing=0.3, bbox_to_anchor=(-0.02, 1.04))
ax.text(-0.36, 1.18, "e", transform=ax.transAxes, fontsize=12, fontweight="bold")

# ------------------------------------------------------------------ f  supply / demand by item and year, the four cases that roast ash
VMAX = 2.0
first = {}
for k, c in enumerate(ROAST):
    ax = fig.add_subplot(heat[k // 2, k % 2])
    a_ = ann[ann.case == c].set_index("year")
    Rt = pd.DataFrame({e: a_.loc[YEARS, f"sup_{e}"] / DEM[REF].loc[YEARS, e] for e in EL})
    mesh = ax.pcolormesh(np.arange(YEARS[0] - 0.5, YEARS[-1] + 1.0), np.arange(len(EL) + 1), np.clip(Rt[EL[::-1]].T.values, 0, VMAX),
                         cmap=plt.get_cmap("RdBu"), norm=Normalize(vmin=0.0, vmax=VMAX), edgecolor="white", lw=0.4)
    for r_, e in enumerate(EL[::-1]):
        v = Rt[e].values
        below = np.where(v < 1)[0]
        if v[0] < 1:
            lab = "2025"
        elif len(below):
            lab = str(YEARS[below[0]])
            ax.plot([YEARS[below[0]] - 0.5] * 2, [r_, r_ + 1], color="k", lw=1.0)
        else:
            lab = "–"
        first[(c, e)] = lab
        ax.text(2050.9, r_ + 0.5, lab, va="center", ha="left", fontsize=6, color=INK if lab != "–" else MUTED)
    ax.set_xlim(YEARS[0] - 0.5, YEARS[-1] + 0.5)
    ax.set_ylim(0, len(EL))
    ax.set_yticks(np.arange(len(EL)) + 0.5)
    ax.set_yticklabels([LAB[e] for e in EL[::-1]] if k % 2 == 0 else [], fontsize=7)
    ax.set_xticks([2025, 2030, 2035, 2040, 2045, 2050])
    ax.tick_params(axis="x", labelsize=7, length=2, pad=2)
    ax.tick_params(axis="y", length=0, pad=2)
    for s_ in ["left", "top", "right", "bottom"]:
        ax.spines[s_].set_visible(False)
    ax.text(0.0, 1.03, c, transform=ax.transAxes, fontsize=7.5, fontweight="bold", color=INK, va="bottom")
    ax.text(0.085, 1.03, NAMES[c], transform=ax.transAxes, fontsize=7, color=INK, va="bottom")
    ax.text(1.005, 1.03, "First\nyear < 1", transform=ax.transAxes, fontsize=5.8, va="bottom", ha="left", color=MUTED, linespacing=0.9)
    if k == 0:
        ax.text(-0.115, 1.27, "f", transform=ax.transAxes, fontsize=12, fontweight="bold")
        ax.text(0.0, 1.31, "Recovered supply ÷ U.S. demand (trajectory A)", transform=ax.transAxes, fontsize=8, ha="left", va="center")
    if k == 1:
        cax = ax.inset_axes([0.33, 1.26, 0.6, 0.05])
        cb = fig.colorbar(mesh, cax=cax, orientation="horizontal", extend="max")
        cb.set_ticks([0, 0.5, 1, 1.5, 2])
        cb.ax.tick_params(labelsize=6.5, length=2, pad=1)
        cb.outline.set_linewidth(0.4)
        cax.text(0.0, 1.4, "Shortage", transform=cax.transAxes, fontsize=6.5, ha="left", va="bottom", color="#B2182B")
        cax.text(0.5, 1.4, "Meets demand", transform=cax.transAxes, fontsize=6.5, ha="center", va="bottom")
        cax.text(1.0, 1.4, "Surplus", transform=cax.transAxes, fontsize=6.5, ha="right", va="bottom", color="#2166AC")

fig.savefig(FIG / "Fig2_CasesDemandSupply.png", dpi=300)
fig.savefig(FIG / "Fig2_CasesDemandSupply.pdf")
print("content over 2025 demand (trajectory A):", {e: round(v) for e, v in years_of_demand.items()}, "| limiting element:", LIMIT)
for (c, s_, yr), d in share_d.items():
    print(c, s_, yr, {e: round(v) for e, v in d.items()}, "| lowest:", min(d, key=d.get))
print(CASE, "annual supply, kt: 2025", round(base[0], 2), "| max", round(base.max(), 2), "in", YEARS[int(base.argmax())], "| 2050", round(base[-1], 2))
print("first year below demand:", {c: {e: first[(c, e)] for e in MAGNET} for c in ROAST})
