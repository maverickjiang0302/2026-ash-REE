"""Supplementary Fig. 1 - Technology readiness map of rare-earth extraction from coal fly ash.

33 reported results from the literature review of 11 November 2026 (data/lit/technology_map_33results.csv, copied from
the review session's technology map). x = technology readiness level ESTIMATED from the scale of the published
evidence (laboratory batch 2-3, bench 3-4, continuous pilot 5-6; no source states a TRL); marks are spread sideways
within their level so that they do not overlap. y = reported leaching efficiency (from abstracts; recovery to a
salable product is lower). Symbol and color = route group; symbol area = citation count on 11 November 2026.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
D = HERE / "data" / "lit"
FIG = HERE / "figures"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
                     "font.size": 9, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
                     "xtick.major.size": 2.5, "ytick.major.size": 2.5, "axes.spines.top": True,
                     "axes.spines.right": True, "legend.frameon": False, "pdf.fonttype": 42})
SIZE_BY_CITATIONS = True                       # False draws every mark at the same size
GROUPS = [("Mineral acid", "Mineral acid (pilot-proven)", "#2A78D6", "o"),
          ("Matrix opening, then acid", "Matrix opening, then acid", "#EB6834", "s"),
          ("Green solvents", "Green solvents", "#1BAF7A", "^"),
          ("Intensified or activated", "Intensified or activated", "#EDA100", "D"),
          ("Biological and electrochemical", "Biological and electrochemical", "#E87BA4", "v")]
BANDS = [(2, 3, "Laboratory batch"), (3, 4, "Bench"), (5, 6, "Pilot plant")]

d = pd.read_csv(D / "technology_map_33results.csv")
assert len(d) == 33 and set(d.group) == {g[0] for g in GROUPS}


def area(c):
    """Symbol area in pt^2; the review map used radius = 5 + 9 * sqrt(c / 311) px on a 720 px wide chart."""
    if not SIZE_BY_CITATIONS:
        return 34.0
    return (2 * 0.62 * (5 + 9 * np.sqrt(np.asarray(c, float) / 311))) ** 2 * 0.8


fig, ax = plt.subplots(figsize=(7.09, 4.3))
fig.subplots_adjust(left=0.085, right=0.985, top=0.98, bottom=0.115)
for x0, x1, name in BANDS:
    ax.axvspan(x0 + 0.02, x1 - 0.02, color="#F1F0EC", lw=0, zorder=0)
    ax.text((x0 + x1) / 2, 110, name, ha="center", va="center", fontsize=8, color="#52514E")
for v in range(0, 101, 20):
    ax.axhline(v, color="#DDDCD5", lw=0.5, zorder=1)
for key, name, col, mk in GROUPS:
    s = d[d.group == key].sort_values("citations_2026_11_11", ascending=False)
    ax.scatter(s.trl_plot_x, s.efficiency_pct, s=area(s.citations_2026_11_11) * (0.85 if mk == "s" else 1.0),
               marker=mk, color=col, alpha=0.88, edgecolor="white", lw=0.7, zorder=3, label=name)
for _, r in d[d.label.notna()].iterrows():
    rad = np.sqrt(area(r.citations_2026_11_11)) / 2                     # pt
    off = {"l": (-rad - 3, 0), "r": (rad + 3, 0), "t": (0, rad + 3), "b": (0, -rad - 3)}[r.label_pos]
    ax.annotate(r.label, (r.trl_plot_x, r.efficiency_pct), xytext=off, textcoords="offset points", fontsize=7,
                color="#3B3A37", ha={"l": "right", "r": "left"}.get(r.label_pos, "center"),
                va={"t": "bottom", "b": "top"}.get(r.label_pos, "center"), zorder=4)
ax.set_xlim(1.9, 6.1)
ax.set_xticks([2, 3, 4, 5, 6])
ax.set_ylim(-5, 117)
ax.set_yticks(range(0, 101, 20))
ax.tick_params(labelsize=8)
ax.set_xlabel("Estimated technology readiness level", fontsize=9)
ax.set_ylabel("Reported leaching efficiency, %", fontsize=9)
h, l = ax.get_legend_handles_labels()
leg = ax.legend(h, l, loc="upper left", bbox_to_anchor=(0.515, 0.86), ncol=1, fontsize=7.5, handletextpad=0.3,
                borderaxespad=0, scatterpoints=1, labelspacing=0.6)
for hh in leg.legend_handles:
    hh.set_sizes([30])
if SIZE_BY_CITATIONS:                                                   # size key
    ax.add_artist(leg)
    hs = [ax.scatter([], [], s=area(c), color="#9A988F", edgecolor="white", lw=0.7) for c in (10, 100, 300)]
    ax.legend(hs, ["10", "100", "300"], title="Citations", title_fontsize=7.5, loc="upper left",
              bbox_to_anchor=(0.515, 0.42), ncol=3, fontsize=7.5, handletextpad=0.4, columnspacing=1.0,
              borderaxespad=0, alignment="left")

fig.savefig(FIG / "FigS1_TechnologyReadiness.png", dpi=300)
fig.savefig(FIG / "FigS1_TechnologyReadiness.pdf")
print(d.groupby("group").efficiency_pct.agg(["count", "min", "median", "max"]).round(1))
print("results at pilot level:", int((d.trl_plot_x >= 5).sum()), "| bench:", int(((d.trl_plot_x >= 3) & (d.trl_plot_x < 5)).sum()),
      "| laboratory batch:", int((d.trl_plot_x < 3).sum()))
