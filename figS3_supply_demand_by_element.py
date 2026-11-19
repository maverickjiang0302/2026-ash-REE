"""Supplementary Fig. 3 - Annual US demand and coal-ash supply of each rare-earth item, 2025-2050.

One panel per item. Thin lines: US demand under DOE trajectories A-D. Thick lines: recovered supply in the cases of
Fig. 3b that roast ash (C3-C7); cases C1 and C2 recover none. Log scale, because supply and demand differ by orders of
magnitude for some items. Reads ./data written by 02_scenarios.py and the v10 inputs.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.ticker import NullFormatter

HERE = Path(__file__).resolve().parent
D = HERE / "data"
FIG = HERE / "figures"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
                     "font.size": 8, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
                     "xtick.major.size": 2.5, "ytick.major.size": 2.5, "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False, "pdf.fonttype": 42})
EL = ["Nd", "Pr", "Dy", "Tb", "La", "Ce", "Sm", "Eu", "Gd", "Er", "HoLu", "Y", "Sc"]
LAB = {e: e for e in EL} | {"HoLu": "Ho–Lu"}
YEARS = list(range(2025, 2051))
TRAJ = {"A": "#7FB3D5", "B": "#2E86C1", "C": "#E59866", "D": "#BA4A00"}
CASE = {"C3": ("#9AA5B1", "C3  Cement + rest of fresh ash roasted"), "C4": ("#6C8E5E", "C4  C3 + legacy ash roasted, ramp 1"),
        "C5": ("#3D7A4A", "C5  C3 + legacy ash roasted, ramp 2"), "C6": ("#7B4FA3", "C6  Cement first, all other ash roasted, ramp 2"),
        "C7": ("#14213D", "C7  All ash roasted, ramp 2")}

ann = pd.read_csv(D / "v11_cases_annual.csv")
dem = pd.read_csv(D / "v10_demand_t.csv")
DEM = {s: dem[dem.scenario == s].pivot_table(index="year", columns="element", values="demand_t") for s in TRAJ}

fig, axes = plt.subplots(4, 4, figsize=(7.09, 7.6), sharex=True)
fig.subplots_adjust(left=0.085, right=0.985, top=0.965, bottom=0.05, hspace=0.32, wspace=0.42)
flat = axes.ravel()
for ax, e in zip(flat, EL):
    for c, (col, _) in CASE.items():
        a = ann[ann.case == c].set_index("year")[f"sup_{e}"]
        ax.plot(YEARS, a.loc[YEARS].clip(lower=1e-3), color=col, lw=1.5)
    for s_, col in TRAJ.items():
        ax.plot(YEARS, DEM[s_].loc[YEARS, e], color=col, lw=0.9, ls=(0, (3, 1.5)))
    ax.set_yscale("log")
    ax.yaxis.set_minor_formatter(NullFormatter())
    lo_, hi_ = ax.get_ylim()
    ax.set_ylim(10 ** np.floor(np.log10(lo_)), 10 ** np.ceil(np.log10(hi_)))
    ax.set_title(LAB[e], fontsize=9, fontweight="bold", loc="left", pad=3)
    ax.set_xlim(2025, 2050)
    ax.set_xticks([2025, 2035, 2045])
    ax.tick_params(labelsize=7)
    ax.grid(axis="y", color="#E3E6EA", lw=0.4)
    ax.set_axisbelow(True)
for ax in flat[len(EL):]:
    ax.axis("off")
for ax in axes[:, 0]:
    ax.set_ylabel("t yr$^{-1}$", fontsize=8)
for ax in flat[9:13]:
    ax.tick_params(labelbottom=True)
h1 = [Line2D([], [], color=col, lw=1.5, label=lab) for col, lab in CASE.values()]
h2 = [Line2D([], [], color=col, lw=0.9, ls=(0, (3, 1.5)), label=f"Demand, trajectory {s_}") for s_, col in TRAJ.items()]
fig.legend(handles=h1, loc="lower left", bbox_to_anchor=(0.30, 0.085), fontsize=7, title="Supply", title_fontsize=7.5, alignment="left")
fig.legend(handles=h2, loc="lower left", bbox_to_anchor=(0.30, 0.012), fontsize=7, ncol=2, title="US demand", title_fontsize=7.5, alignment="left",
           columnspacing=1.2)
fig.savefig(FIG / "FigS3_SupplyDemandByElement.png", dpi=300)
fig.savefig(FIG / "FigS3_SupplyDemandByElement.pdf")
print("saved")
