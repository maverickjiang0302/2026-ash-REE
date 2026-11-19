"""Fig. 3 - Recovery, cost and emissions of the seven cases, US rare-earth demand, and annual supply.

a  element-specific recovery (%) of NaOH roasting for the four ash tiers
b  seven cases: cumulative 2025-2050 net CO2e (x) and net cost after product revenue (y); circle area = rare earths
   recovered, split into the magnet elements (Nd, Pr, Dy, Tb; clean-energy-transition rare earths) and the other items
c  total US rare-earth demand (13 items), flat at the 2021-2024 mean until 2025 and then under DOE trajectories A-D;
   pies = magnet elements against the other items in 2025 and, for each trajectory, in 2050
d  recovered supply as a share of demand in 2030, 2040 and 2050 for cases C4 and C5 under trajectories A and D:
   bars = the magnet elements together, circles = all 13 items
e  annual recovered supply by element in case C4 (legacy ash roasted under ramp 1, central estimates)
f  NaOH and nitric acid needed in the peak year of each case, as multiples of US output and US consumption
Reads ./data written by 02_scenarios.py and the v10 inputs.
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
                     "axes.spines.right": False, "legend.frameon": False, "pdf.fonttype": 42})
EL = ["La", "Ce", "Pr", "Nd", "Sm", "Eu", "Gd", "Tb", "Dy", "Er", "HoLu", "Y", "Sc"]
LAB = {e: e for e in EL} | {"HoLu": "Ho–Lu"}
MAGNET = ["Nd", "Pr", "Dy", "Tb"]
YEARS = list(range(2025, 2051))
INK, MUTED = "#14213D", "#5A6372"
C_MAG, C_OTH = "#1D3E6E", "#C9CED6"
TRAJ = {"A": "#7FB3D5", "B": "#2E86C1", "C": "#E59866", "D": "#BA4A00"}

rec = pd.read_csv(D / "v10_recovery.csv").set_index(["route", "element"])
sall = pd.read_csv(D / "v11_cases_summary.csv")
sall = sall[(sall.route == "alkali_roast") & (sall.grade_case == "central")]
summ = sall[sall.cost_case == "central"].set_index("case")
RNG = {cc: sall[sall.cost_case == cc].set_index("case") for cc in ("low", "high")}        # favourable and unfavourable cost cases
ann = pd.read_csv(D / "v11_cases_annual.csv")
dem = pd.read_csv(D / "v10_demand_t.csv")
DEM = {s: dem[dem.scenario == s].pivot_table(index="year", columns="element", values="demand_t") for s in dem.scenario.unique()}

fig = plt.figure(figsize=(7.09, 8.8))
outer = fig.add_gridspec(3, 1, height_ratios=[1.25, 0.95, 0.9], hspace=0.36, left=0.085, right=0.985, top=0.975, bottom=0.05)
top = outer[0].subgridspec(1, 2, width_ratios=[0.55, 1.6], wspace=0.3)
mid = outer[1].subgridspec(1, 2, width_ratios=[1.25, 1.0], wspace=0.3)
bot = outer[2].subgridspec(1, 2, width_ratios=[1.55, 1.0], wspace=0.27)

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

# ------------------------------------------------------------------ b  seven cases
ax = fig.add_subplot(top[1])
K = 4.2                                                       # points^2 per kt of rare earths recovered


def pie(ax_, x, y, frac, size):
    """Circle of area `size` at (x, y) split into a wedge `frac` (magnet elements) and the rest."""
    for a0, a1, col in [(0.0, frac, C_MAG), (frac, 1.0, C_OTH)]:
        th = 2 * np.pi * np.linspace(a0, a1, 60) + np.pi / 2
        xy = np.vstack([[0, 0], np.column_stack([np.cos(th), np.sin(th)])])
        ax_.scatter([x], [y], marker=xy, s=np.abs(xy).max() ** 2 * size, facecolor=col, edgecolor="white", lw=0.3, zorder=3)


DX = {"C1": (0.13, -85), "C2": (-0.02, 120), "C3": (0.22, -70), "C4": (0.34, -95), "C5": (-0.6, 70), "C6": (0.52, -150), "C7": (-0.66, 105)}
for c, r in summ.iterrows():
    if r.REE_kt > 0:                                              # range of the low and high cost cases
        ax.plot([RNG["low"].loc[c, "co2_Gt"], RNG["high"].loc[c, "co2_Gt"]], [RNG["low"].loc[c, "net_cost_bn"], RNG["high"].loc[c, "net_cost_bn"]],
                color=INK, lw=0.7, zorder=2, alpha=0.75)
        for cc in ("low", "high"):
            ax.scatter([RNG[cc].loc[c, "co2_Gt"]], [RNG[cc].loc[c, "net_cost_bn"]], marker="_", s=14, color=INK, lw=0.7, zorder=2)
    if r.REE_kt > 0:
        pie(ax, r.co2_Gt, r.net_cost_bn, r.magnet_kt / r.REE_kt, K * r.REE_kt)
    else:
        ax.scatter([r.co2_Gt], [r.net_cost_bn], marker="D", s=16, facecolor="white", edgecolor=INK, lw=0.8, zorder=4)
    ax.annotate(c, (r.co2_Gt, r.net_cost_bn), xytext=(r.co2_Gt + DX[c][0], r.net_cost_bn + DX[c][1]), fontsize=7.5, fontweight="bold",
                color=INK, ha="center", va="center")
ax.axhline(0, color="#B8BEC7", lw=0.5, zorder=0)
ax.axvline(0, color="#B8BEC7", lw=0.5, zorder=0)
ax.set_xlim(-0.6, 6.6)
ax.set_ylim(-260, 2400)
ax.set_yticks([0, 500, 1000, 1500, 2000])
ax.tick_params(labelsize=7)
ax.set_xlabel("Net CO$_2$e, 2025–2050, Gt", fontsize=8)
ax.set_ylabel("Net cost, 2025–2050, US$ bn", fontsize=8)
NAMES = {"C1": "Cement: fresh ash", "C2": "Cement: fresh and legacy ash", "C3": "Cement + rest of fresh ash roasted",
         "C4": "C3 + legacy ash roasted, ramp 1", "C5": "C3 + legacy ash roasted, ramp 2",
         "C6": "Cement first, rest roasted, ramp 2", "C7": "All ash roasted, ramp 2"}
for i, (c, n) in enumerate(NAMES.items()):
    ax.text(0.025, 0.965 - 0.062 * i, c, transform=ax.transAxes, fontsize=6.5, fontweight="bold", color=INK, va="top")
    ax.text(0.085, 0.965 - 0.062 * i, n, transform=ax.transAxes, fontsize=6.5, color=INK, va="top")
hk = [Line2D([], [], marker="o", ls="", markerfacecolor="none", markeredgecolor=MUTED, markeredgewidth=0.6, markersize=np.sqrt(K * v), label=f"{v} kt")
      for v in (50, 150, 300)]
ax.text(0.985, 0.305, "Circle area: rare earths recovered; lines: low to high cost case", transform=ax.transAxes, fontsize=6.5, ha="right", color=INK)
l1 = ax.legend(handles=hk, loc="lower right", fontsize=6.5, ncol=3, columnspacing=3.0,
               handletextpad=1.9, borderpad=1.4, bbox_to_anchor=(1.0, 0.085))
ax.add_artist(l1)
ax.legend(handles=[Patch(color=C_MAG, label="Nd, Pr, Dy, Tb"), Patch(color=C_OTH, label="Other rare earths, Y, Sc"),
                   Line2D([], [], marker="D", ls="", markerfacecolor="white", markeredgecolor=INK, markersize=4, label="None recovered")],
          loc="lower right", fontsize=6.5, ncol=3, handlelength=0.9, handletextpad=0.4, columnspacing=1.0, bbox_to_anchor=(1.0, -0.005))
ax.text(-0.13, 1.03, "b", transform=ax.transAxes, fontsize=12, fontweight="bold")

# ------------------------------------------------------------------ c  total demand with pies
ax = fig.add_subplot(mid[0])
tot25 = DEM["A"].loc[2025, EL].sum() / 1e3
ax.plot([2021, 2025], [tot25, tot25], color=INK, lw=1.4, solid_capstyle="butt")
for s_, col in TRAJ.items():
    ax.plot(YEARS, DEM[s_].loc[YEARS, EL].sum(axis=1) / 1e3, color=col, lw=1.3, label=f"Trajectory {s_}")
ax.set_xlim(2021, 2058.5)
ax.set_xticks([2025, 2030, 2035, 2040, 2045, 2050])
ax.set_ylim(0, 22)
ax.set_yticks([0, 5, 10, 15, 20])
ax.tick_params(labelsize=7)
ax.set_ylabel("US rare-earth demand, kt yr$^{-1}$", fontsize=8)
ax.legend(loc="upper left", fontsize=6.5, handlelength=1.2, ncol=2, columnspacing=1.0, bbox_to_anchor=(0.0, 1.02))


def demand_pie(xc, yc, s_, year, r=0.085, label=None):
    d = DEM[s_].loc[year]
    f = d[MAGNET].sum() / d[EL].sum()
    ia = ax.inset_axes([xc - r, yc - r * 1.42, 2 * r, 2 * r * 1.42])
    ia.pie([f, 1 - f], colors=[C_MAG, C_OTH], startangle=90, counterclock=False, wedgeprops=dict(lw=0.4, edgecolor="white"))
    ia.set_aspect("equal")
    if label:
        ax.text(xc, yc - r * 1.42 - 0.012, label, transform=ax.transAxes, fontsize=6.5, ha="center", va="top", color=INK)
    return 100 * f


f25 = demand_pie(0.11, 0.62, "A", 2025)
ax.text(0.11, 0.62 + 0.14, f"2025\n{f25:.0f} %", transform=ax.transAxes, fontsize=6.5, ha="center", va="bottom", color=INK)
ax.annotate("", xy=(2025, tot25 + 0.4), xytext=(2025, tot25 + 3.6), arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.5))
share50 = {}
for i, s_ in enumerate(TRAJ):
    xc = 0.865 + (0.075 if i % 2 else -0.045) + 0.0
    yc = 0.83 - 0.205 * i
    share50[s_] = demand_pie(0.905, yc, s_, 2050, r=0.07)
    ax.text(0.83, yc, f"{s_}", transform=ax.transAxes, fontsize=7, fontweight="bold", color=TRAJ[s_], ha="right", va="center")
    ax.text(0.985, yc, f"{share50[s_]:.0f} %", transform=ax.transAxes, fontsize=6.5, color=INK, ha="left", va="center", clip_on=False)
ax.text(0.905, 0.985, "2050", transform=ax.transAxes, fontsize=6.5, ha="center", va="top", color=INK)
ax.text(0.30, 0.10, "Pies: share of Nd, Pr, Dy, Tb", transform=ax.transAxes, fontsize=6.5, color=MUTED)
ax.text(-0.14, 1.04, "c", transform=ax.transAxes, fontsize=12, fontweight="bold")

# ------------------------------------------------------------------ d  supply as a share of demand, C4 and C5 under A and D
ax = fig.add_subplot(mid[1])
YS = [2030, 2040, 2050]
COMBO = [("C4", "A"), ("C4", "D"), ("C5", "A"), ("C5", "D")]
w = 0.19
share_d = {}
for i, (c, s_) in enumerate(COMBO):
    a_ = ann[ann.case == c].set_index("year")
    for j, yr in enumerate(YS):
        d = DEM[s_].loc[yr]
        m = 100 * sum(a_.loc[yr, f"sup_{e}"] for e in MAGNET) / d[MAGNET].sum()
        t = 100 * sum(a_.loc[yr, f"sup_{e}"] for e in EL) / d[EL].sum()
        share_d[(c, s_, yr)] = (m, t)
        x = j + (i - 1.5) * w
        ax.bar(x, m, width=w * 0.9, color=TRAJ[s_], lw=0, alpha=0.55 if c == "C4" else 1.0, hatch="////" if c == "C4" else None,
               edgecolor="white")
        ax.scatter([x], [t], s=11, facecolor="white", edgecolor=INK, lw=0.7, zorder=4)
        ax.text(x, m + 4, f"{m:.0f}", ha="center", va="bottom", fontsize=5.5, color=INK)
ax.axhline(100, color=INK, lw=0.6, ls=(0, (3, 2)))
ax.set_xticks(range(3))
ax.set_xticklabels([str(y) for y in YS])
ax.set_ylim(0, 215)
ax.set_yticks([0, 50, 100, 150, 200])
ax.tick_params(labelsize=7)
ax.tick_params(axis="x", length=0)
ax.set_ylabel("Supply ÷ demand, %", fontsize=8)
hd = [Patch(facecolor=TRAJ[s_], alpha=0.55 if c == "C4" else 1.0, hatch="////" if c == "C4" else None, edgecolor="white", label=f"{c} + {s_}")
      for c, s_ in COMBO]
hd.append(Line2D([], [], marker="o", ls="", markerfacecolor="white", markeredgecolor=INK, markeredgewidth=0.7, markersize=3.5, label="All 13 items"))
ax.legend(handles=hd, loc="upper left", fontsize=6.5, handlelength=1.1, ncol=3, columnspacing=0.9, handletextpad=0.4, bbox_to_anchor=(-0.02, 1.03))
ax.text(0.02, 0.73, "Bars: Nd, Pr,\nDy, Tb together", transform=ax.transAxes, fontsize=6.5, ha="left", color=MUTED, linespacing=0.95)
ax.text(-0.2, 1.04, "d", transform=ax.transAxes, fontsize=12, fontweight="bold")

# ------------------------------------------------------------------ e  annual supply, case C4
CASE = "C4"
a7 = ann[ann.case == CASE].set_index("year")
GRP = [("Nd", "#1D3E6E"), ("Pr", "#6A8FC7"), ("Dy", "#2A9D8F"), ("Tb", "#8FD3C7"), ("other", "#C9CED6"), ("Y", "#A6761D"), ("Sc", "#E9C46A")]
OTHER = ["La", "Ce", "Sm", "Eu", "Gd", "Er", "HoLu"]
ax = fig.add_subplot(bot[0])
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
ax.set_ylim(0, 8)
ax.set_yticks([0, 2, 4, 6, 8])
ax.tick_params(labelsize=7)
ax.set_ylabel("Recovered, kt yr$^{-1}$", fontsize=8)
ax.text(2038, fresh_top[13] + (base[13] - fresh_top[13]) * 0.5, "from legacy ash (ramp 1)", fontsize=7, color=INK, va="center", ha="center")
ax.text(2029, fresh_top[4] * 0.5, "from fresh ash", fontsize=7, color=INK, va="center", ha="center")
ax.text(2046.2, 7.7, "open units\nclosed", fontsize=6.5, color=MUTED, va="top", ha="left")
h, l = ax.get_legend_handles_labels()
ax.legend(h, l, loc="lower left", ncol=7, fontsize=6.5, handlelength=0.8, handletextpad=0.25, columnspacing=0.6, bbox_to_anchor=(-0.02, 1.02), borderaxespad=0)
ax.text(-0.125, 1.1, "e", transform=ax.transAxes, fontsize=12, fontweight="bold")

# ------------------------------------------------------------------ f  reagent need of the cases against US output and consumption
ax = fig.add_subplot(bot[1])
SER = [("NaOH_x_output", "NaOH ÷ US output", "#B5651D", None), ("NaOH_x_consumption", "NaOH ÷ US consumption", "#B5651D", "////"),
       ("HNO3_x_output", "Nitric acid ÷ US output\nand consumption", "#3A6EA5", None)]
RC = ["C3", "C4", "C5", "C6", "C7"]
for j, c in enumerate(RC):
    for i, (col, lab, colr, hatch) in enumerate(SER):
        ax.bar(j + (i - 1) * 0.27, summ.loc[c, col], width=0.25, color=colr, alpha=0.55 if hatch else 1.0, hatch=hatch, edgecolor="white", lw=0)
ax.axhline(1, color=INK, lw=0.6, ls=(0, (3, 2)))
ax.set_xticks(range(len(RC)))
ax.set_xticklabels(RC)
ax.set_ylim(0, 14.5)
ax.set_yticks([0, 2, 4, 6, 8, 10, 12])
ax.tick_params(labelsize=7)
ax.tick_params(axis="x", length=0)
ax.set_ylabel("Reagent need in peak year,\nmultiple of US total", fontsize=8)
ax.legend(handles=[Patch(facecolor=colr, alpha=0.55 if h else 1.0, hatch=h, edgecolor="white", label=lab) for _, lab, colr, h in SER], loc="upper left",
          fontsize=6.3, handlelength=1.1, labelspacing=0.3, bbox_to_anchor=(-0.02, 1.04))
ax.text(-0.27, 1.1, "f", transform=ax.transAxes, fontsize=12, fontweight="bold")

fig.savefig(FIG / "Fig3_CasesDemandSupply.png", dpi=300)
fig.savefig(FIG / "Fig3_CasesDemandSupply.pdf")
print("magnet share of demand, %: 2025", round(f25, 1), "| 2050", {k: round(v, 1) for k, v in share50.items()})
for (c, s_, yr), (m, t) in share_d.items():
    print(c, s_, yr, "magnet", round(m), "% | all 13 items", round(t), "%")
print(CASE, "annual supply, kt: 2025", round(base[0], 2), "| max", round(base.max(), 2), "in", YEARS[int(base.argmax())], "| 2050", round(base[-1], 2))
print(CASE, "Nd t/yr 2030, 2040, 2050:", [round(a7.loc[y, 'sup_Nd']) for y in YS], "| central Nd demand:", [round(DEM['central'].loc[y, 'Nd']) for y in YS])
