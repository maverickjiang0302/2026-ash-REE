"""Supplementary Fig. 2 - Annual and cumulative system cost and net CO2e of the allocation scenarios, 2025-2050.

These are panels b-e of fig3_annual_supply_demand.py, moved from the main text to the SI and relabelled a-d
(PI comments of 2026-11-17 on v19); the scenarios and values are unchanged.
a  annual system cost; b  annual net CO2e; c, d  cumulative system cost and net CO2e from 2025 (2050 values labelled)
Scenarios: cement only (0 % of ash roasted), net zero (10.3 %), enough ash for 10 % of each item's demand, 50 % of
ash and all ash. Reads ./data/v10_runs_annual.csv written by 02_scenarios_and_optimization.py.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
D = HERE / "data"
FIG = HERE / "figures"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
                     "font.size": 9, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
                     "xtick.major.size": 2.5, "ytick.major.size": 2.5, "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False, "pdf.fonttype": 42})
YEARS = list(range(2025, 2051))
ann = pd.read_csv(D / "v10_runs_annual.csv")
PATHS = [("share_0.00", "Cement only", "#4D9221", "-"),
         ("netzero", "Net zero (10.3 % of ash)", "#2A9D8F", "--"),
         ("target10", "Enough for 10 % of each REE’s demand", "#9E9AC8", "-"),
         ("share_0.50", "50 % of ash", "#6A51A3", "-"),
         ("share_1.00", "All ash", "#3F007D", "-")]
A = {r: ann[ann.run == r].set_index("year").loc[YEARS] for r, *_ in PATHS}
PAN = [("cost_bn", False, "Cost, US\\$ bn yr$^{-1}$", (-10, 50), range(-10, 51, 10)),
       ("co2_Mt", False, "Net CO$_2$e, Mt yr$^{-1}$", (-20, 140), range(-20, 141, 40)),
       ("cost_bn", True, "Cumulative cost, US\\$ bn", (-100, 900), range(0, 901, 300)),
       ("co2_Mt", True, "Cumulative net CO$_2$e, Gt", (-0.5, 2.5), [-0.5, 0, 0.5, 1, 1.5, 2, 2.5])]

fig = plt.figure(figsize=(7.09, 5.0))
gb = fig.add_gridspec(2, 2, wspace=0.3, hspace=0.3, left=0.085, right=0.94, top=0.81, bottom=0.065)
for k, (col, cum, lab, lim, ticks) in enumerate(PAN):
    ax = fig.add_subplot(gb[k // 2, k % 2])
    for run, name, c, ls in PATHS:
        v = A[run][col].values
        if cum:
            v = np.cumsum(v) / (1e3 if col == "co2_Mt" else 1)
        ax.plot(YEARS, v, color=c, lw=1.2, ls=ls, label=name)
        if cum:
            t_ = f"{v[-1]:.0f}" if col == "cost_bn" else f"{v[-1] + 0.0:.2f}".replace("-0.00", "0.00")
            ax.text(2050.4, v[-1], t_.replace("-", "−"), fontsize=6.5, va="center", ha="left", color=c)
    ax.axhline(0, color="k", lw=0.5)
    ax.set_xlim(2025, 2050)
    ax.set_xticks([2025, 2030, 2035, 2040, 2045, 2050])
    if k < 2:
        ax.set_xticklabels([])
    ax.set_ylim(*lim)
    ax.set_yticks(list(ticks))
    ax.tick_params(labelsize=7)
    ax.set_ylabel(lab, fontsize=8)
    ax.text(-0.2, 1.06, "abcd"[k], transform=ax.transAxes, fontsize=12, fontweight="bold")
    if k == 0:
        h, l = ax.get_legend_handles_labels()
fig.legend(h, l, loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=3, fontsize=7.5, handlelength=1.8,
           handletextpad=0.5, columnspacing=1.6, title="Ash sent to NaOH roasting", title_fontsize=8)

fig.savefig(FIG / "FigS2_ScenarioCostEmissions.png", dpi=300)
fig.savefig(FIG / "FigS2_ScenarioCostEmissions.pdf")
for run, name, _, _ in PATHS:
    print(name, "cost 2030/2040/2050", [round(A[run].loc[y, "cost_bn"], 1) for y in (2030, 2040, 2050)],
          "co2", [round(A[run].loc[y, "co2_Mt"]) for y in (2030, 2040, 2050)],
          "| cumulative", round(A[run].cost_bn.sum()), round(A[run].co2_Mt.sum() / 1e3, 2))
