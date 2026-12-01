"""Supplementary Fig. 3 - U.S. rare-earth demand under DOE trajectories A-D.

Total U.S. demand for the 13 rare-earth items, flat at the 2021-2024 mean until 2025 and then under DOE trajectories A-D.
Pies = Nd, Pr, Dy, Tb and the other items (colors as in Fig. 2b) in 2025 and, for each trajectory, in 2050.
Reads ./data/v10_demand_t.csv.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
D = HERE / "data"
FIG = HERE / "figures"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
                     "font.size": 9, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
                     "xtick.major.size": 2.5, "ytick.major.size": 2.5, "axes.spines.top": True,
                     "axes.spines.right": True, "legend.frameon": False, "pdf.fonttype": 42})
EL = ["La", "Ce", "Pr", "Nd", "Sm", "Eu", "Gd", "Tb", "Dy", "Er", "HoLu", "Y", "Sc"]
MAGNET = ["Nd", "Pr", "Dy", "Tb"]                                  # order of Fig. 2b
YEARS = list(range(2025, 2051))
INK, MUTED = "#14213D", "#5A6372"
REE_COL = {"Nd": "#5B3A8E", "Pr": "#A68BD1", "Dy": "#B83A4B", "Tb": "#E8919A", "other": "#D5D9DF"}   # as in Fig. 2b
TRAJ = {"A": "#7FB3D5", "B": "#2E86C1", "C": "#E59866", "D": "#BA4A00"}

dem = pd.read_csv(D / "v10_demand_t.csv")
DEM = {s: dem[dem.scenario == s].pivot_table(index="year", columns="element", values="demand_t") for s in dem.scenario.unique()}

fig, ax = plt.subplots(figsize=(4.4, 3.1))
fig.subplots_adjust(left=0.125, right=0.975, top=0.97, bottom=0.1)
tot25 = DEM["A"].loc[2025, EL].sum() / 1e3
ax.plot([2021, 2025], [tot25, tot25], color=INK, lw=1.4, solid_capstyle="butt")
for s_, col in TRAJ.items():
    ax.plot(YEARS, DEM[s_].loc[YEARS, EL].sum(axis=1) / 1e3, color=col, lw=1.3, label=f"Trajectory {s_}")
ax.set_xlim(2021, 2058.5)
ax.set_xticks([2025, 2030, 2035, 2040, 2045, 2050])
ax.set_ylim(0, 22)
ax.set_yticks([0, 5, 10, 15, 20])
ax.tick_params(labelsize=7)
ax.set_ylabel("U.S. rare-earth demand, kt yr$^{-1}$", fontsize=8)
ax.legend(loc="upper left", fontsize=6.5, handlelength=1.2, ncol=2, columnspacing=1.0, bbox_to_anchor=(0.0, 1.02))


def demand_pie(xc, yc, s_, year, r=0.085):
    d = DEM[s_].loc[year]
    f = d[MAGNET].sum() / d[EL].sum()
    ia = ax.inset_axes([xc - r, yc - r * 1.42, 2 * r, 2 * r * 1.42])
    parts = [d[e] for e in MAGNET] + [d[EL].sum() - d[MAGNET].sum()]
    ia.pie(parts, colors=[REE_COL[e] for e in MAGNET] + [REE_COL["other"]], startangle=90, counterclock=False,
           wedgeprops=dict(lw=0.4, edgecolor="white"))
    ia.set_aspect("equal")
    return 100 * f


f25 = demand_pie(0.11, 0.62, "A", 2025)
ax.text(0.11, 0.62 + 0.14, "2025", transform=ax.transAxes, fontsize=6.5, ha="center", va="bottom", color=INK)
ax.annotate("", xy=(2025, tot25 + 0.4), xytext=(2025, tot25 + 3.6), arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.5))
share50 = {}
for i, s_ in enumerate(TRAJ):
    yc = 0.83 - 0.205 * i
    share50[s_] = demand_pie(0.905, yc, s_, 2050, r=0.07)
    ax.text(0.83, yc, f"{s_}", transform=ax.transAxes, fontsize=7, fontweight="bold", color=TRAJ[s_], ha="right", va="center")
ax.text(0.905, 0.985, "2050", transform=ax.transAxes, fontsize=6.5, ha="center", va="top", color=INK)
ax.add_artist(ax.get_legend())
ax.legend(handles=[Patch(facecolor=REE_COL[e], label=e) for e in MAGNET] + [Patch(facecolor=REE_COL["other"], label="Other rare earths, Y, Sc")],
          loc="lower center", bbox_to_anchor=(0.45, 0.03), ncol=5, fontsize=6.3, handlelength=1.0, handletextpad=0.3, columnspacing=0.7,
          title="Pie sectors", title_fontsize=6.5)

fig.savefig(FIG / "FigS3_DemandTrajectories.png", dpi=300)
fig.savefig(FIG / "FigS3_DemandTrajectories.pdf")
print("magnet share of demand, %: 2025", round(f25, 1), "| 2050", {k: round(v, 1) for k, v in share50.items()})
print("total demand, kt: 2025", round(tot25, 2), "| 2050", {s_: round(DEM[s_].loc[2050, EL].sum() / 1e3, 2) for s_ in TRAJ})
