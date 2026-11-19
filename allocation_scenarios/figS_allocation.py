"""Supplementary figure - allocation of coal ash between NaOH roasting, cement and disposal, 2025-2050.

a  4 x 4 bubble grid: one panel per rare-earth item (plus all 13 together); circles = 0, 25, 50, 75 and 100 % of each
   year's usable ash (fresh ash and the legacy harvest K(t), pro rata in every tier) sent to NaOH roasting, the rest
   to cement up to its cap and the remainder disposed of / left in place; x = cumulative system cost, y = cumulative
   net CO2e; bubble area = cumulative recovery of the item relative to the largest in the panel (labelled, kt);
   colour = share of cumulative US demand met; star = net-zero share (one share for all years, cumulative
   2025-2050 net CO2e = 0); dashed line = cumulative net CO2e of zero
b  cumulative ash use in the four scenarios of Fig. 3: net zero, >= 10 % of each REE's demand, 50 % and 100 % extracted
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize

HERE = Path(__file__).resolve().parent
D = HERE / "data"
FIG = HERE / "figures"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
                     "font.size": 9, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
                     "xtick.major.size": 2.5, "ytick.major.size": 2.5, "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False, "pdf.fonttype": 42})
SRC = [("F_grade", "Class F, concrete grade", "#2C5F8A"), ("C_grade", "Class C, concrete grade", "#E08A1E"),
       ("nonspec", "Non-specification", "#9AA5B1"), ("legacy", "Legacy (accessible)", "#8C5A2B")]
USE = [("scm", "Cement (SCM)", "#4D9221"), ("alkali_roast", "NaOH roasting", "#7B2C83"),
       ("hcl_strong", "Strong HCl", "#B2182B"), ("dispose", "Disposal / left in place", "#C9CED6")]

alloc = pd.read_csv(D / "v10_runs_alloc.csv")
runs = pd.read_csv(D / "v10_runs_summary.csv").set_index("run")
coh = pd.read_csv(D / "v10_legacy_cohorts.csv")
LEG = coh.stock_Mt.sum()


def flows(run):
    a = alloc[alloc.run == run].groupby(["tier", "use"]).Mt.sum()
    f = {(t, u): a.get((t, u), 0.0) for t, _, _ in SRC for u, _, _ in USE}
    f[("legacy", "dispose")] = LEG - sum(a.get(("legacy", u), 0.0) for u in ["scm", "alkali_roast", "hcl_strong"])
    return f


fig = plt.figure(figsize=(7.09, 8.8))
gs = fig.add_gridspec(2, 1, height_ratios=[2.1, 1], hspace=0.2, left=0.09, right=0.97, top=0.97, bottom=0.06)
gbot = gs[1].subgridspec(1, 2, width_ratios=[1.5, 1], wspace=0.05)
annual = pd.read_csv(D / "v10_runs_annual.csv")
dem = pd.read_csv(D / "v10_demand_t.csv")
DC = dem[dem.scenario == "central"].pivot_table(index="year", columns="element", values="demand_t")
YEARS = list(range(2025, 2051))

# a  cumulative recovery of every rare-earth item along the frontier (element ratios in ash are fixed)
EL = ["La", "Ce", "Pr", "Nd", "Sm", "Eu", "Gd", "Tb", "Dy", "Er", "HoLu", "Y", "Sc"]
ELAB = {e: e for e in EL} | {"HoLu": "Ho–Lu"}
ECOL = {"La": "#6BAED6", "Ce": "#4292C6", "Pr": "#2171B5", "Nd": "#08306B",
        "Sm": "#74C476", "Eu": "#41AB5D", "Gd": "#006D2C",
        "Tb": "#807DBA", "Dy": "#6A51A3", "Er": "#9E9AC8", "HoLu": "#3F007D",
        "Y": "#A6761D", "Sc": "#E6AB02"}
p0 = runs.loc[["share_0.00", "share_0.25", "share_0.50", "share_0.75", "share_1.00"]]   # extraction shares 0-100 %
xc = p0.cum_cost_bn.values
yc = p0.cum_co2_Gt.values
rec, use = {e: [] for e in EL}, {e: [] for e in EL}
for rn in p0.index:
    a_ = annual[annual.run == rn].set_index("year")
    for e in EL:
        sup = a_.loc[YEARS, f"sup_{e}"].values
        rec[e].append(sup.sum() / 1e3)
        use[e].append(np.minimum(sup, DC.loc[YEARS, e].values).sum() / 1e3)

# coverage of demand, %
cov = {e: 100 * np.array(use[e]) / (DC.loc[YEARS, e].sum() / 1e3) for e in EL}
rec["all"] = list(np.sum([rec[e] for e in EL], axis=0))
cov["all"] = 100 * np.sum([use[e] for e in EL], axis=0) / (DC.loc[YEARS, EL].values.sum() / 1e3)
ELAB["all"] = "All 13 REE"
cmap = LinearSegmentedColormap.from_list("cov", ["#F2F0F7", "#9E9AC8", "#54278F", "#2D004B"])
norm = Normalize(0, 100)
# net-zero share (cumulative net CO2e = 0), shown as a star on every panel
nz = annual[annual.run == "netzero"].set_index("year")
NZX, NZY = runs.loc["netzero", "cum_cost_bn"], runs.loc["netzero", "cum_co2_Gt"]
nz_rec = {e: nz.loc[YEARS, f"sup_{e}"].sum() / 1e3 for e in EL}
nz_use = {e: np.minimum(nz.loc[YEARS, f"sup_{e}"].values, DC.loc[YEARS, e].values).sum() / 1e3 for e in EL}
DEMT = {e: DC.loc[YEARS, e].sum() / 1e3 for e in EL}
nz_rec["all"], nz_use["all"], DEMT["all"] = sum(nz_rec[e] for e in EL), sum(nz_use[e] for e in EL), sum(DEMT[e] for e in EL)
PANELS = ["all"] + EL


def kt(v):
    return f"{v:.1f}" if v < 10 else f"{v:.0f}"
ga = gs[0].subgridspec(4, 4, hspace=0.42, wspace=0.28)
for i, e in enumerate(PANELS):
    r_, c_ = divmod(i, 4)
    ax = fig.add_subplot(ga[r_, c_])
    v = np.array(rec[e])
    vmax = v.max()
    ax.plot(xc, yc, color="#C9CED6", lw=0.8, zorder=1)
    ax.axhline(0, color="k", lw=0.5, ls="--", zorder=0)
    ax.scatter(xc, yc, s=260 * v / vmax + 4, c=cov[e], cmap=cmap, norm=norm, edgecolor="k", lw=0.4, zorder=3)
    ax.text(xc[-1] - 30, yc[-1] + 0.4, f"{kt(vmax)} kt", fontsize=6.5, ha="right", va="bottom")
    ax.scatter([NZX], [NZY], marker="*", s=90, c=[100 * nz_use[e] / DEMT[e]], cmap=cmap, norm=norm, edgecolor="#2A9D8F",
               lw=0.8, zorder=4)
    ax.annotate(f"net zero: {kt(nz_rec[e])} kt", xy=(NZX, NZY), xytext=(330, -0.45), fontsize=6.3, color="#1F7A70",
                va="center", arrowprops=dict(arrowstyle="-", lw=0.4, color="#2A9D8F"))
    ax.text(0.04, 0.78, f"demand {kt(DEMT[e])} kt", transform=ax.transAxes, fontsize=6.5, va="top", color="#3A4558")
    ax.set_xlim(-150, 1000)
    ax.set_xticks([0, 300, 600, 900])
    ax.set_ylim(-0.6, 3)
    ax.set_yticks([0, 1, 2, 3])
    ax.tick_params(labelsize=7, pad=1.5)
    ax.text(0.04, 0.95, ELAB[e], transform=ax.transAxes, fontsize=8.5, fontweight="bold", va="top")
    if r_ < 3 and not (r_ == 2 and c_ >= 2):
        ax.set_xticklabels([])
    if c_ > 0:
        ax.set_yticklabels([])
    if i == 0:
        ax.text(-0.3, 1.1, "a", transform=ax.transAxes, fontsize=12, fontweight="bold")
fig.text(0.035, (gs[0].get_position(fig).y0 + gs[0].get_position(fig).y1) / 2, "Cumulative net CO$_2$e, Gt (2025–2050)",
         rotation=90, va="center", ha="center", fontsize=8)
# legend cells: bubble size and colour
axl = fig.add_subplot(ga[3, 2:])
axl.axis("off")
for k, f_ in enumerate([0.25, 0.5, 1.0]):
    axl.scatter(0.1 + 0.13 * k, 0.55, s=260 * f_ + 4, facecolor="white", edgecolor="k", lw=0.4,
                transform=axl.transAxes, clip_on=False)
    axl.text(0.1 + 0.13 * k, 0.25, f"{f_:.0%}".replace("%", " %"), transform=axl.transAxes, ha="center",
             fontsize=6.5)
axl.text(0.01, 0.78, "Bubble area: recovery relative to the\nlargest in each panel (labelled, kt)",
         transform=axl.transAxes, fontsize=6.5, va="bottom")
cax = axl.inset_axes([0.55, 0.5, 0.42, 0.1])
cb = fig.colorbar(ScalarMappable(norm, cmap), cax=cax, orientation="horizontal")
cb.set_ticks([0, 25, 50, 75, 100])
cb.ax.tick_params(labelsize=6.5, length=2)
cb.outline.set_linewidth(0.4)
cax.set_title("Colour: share of US demand met, %", fontsize=6.5, pad=3)
axl.scatter(0.03, -0.02, marker="*", s=90, facecolor="white", edgecolor="#2A9D8F", lw=0.8, transform=axl.transAxes,
            clip_on=False)
axl.text(0.07, -0.02, "Net zero (10.3 % of ash; cumulative net CO$_2$e = 0)", transform=axl.transAxes, fontsize=6.5, va="center")
axl.plot([0.0, 0.06], [-0.16, -0.16], color="k", lw=0.5, ls="--", transform=axl.transAxes, clip_on=False)
axl.text(0.07, -0.16, "Cumulative net CO$_2$e = 0", transform=axl.transAxes,
         fontsize=6.5, va="center")
axl.text(0.55, 0.04, "Circles: 0–100 % of ash extracted\n(25 % steps); demand: 2025–2050", transform=axl.transAxes,
         fontsize=6.5, va="bottom")
fig.text(0.5, gs[0].get_position(fig).y0 - 0.035, "Cumulative system cost, US\\$ billion (2025–2050)",
         ha="center", fontsize=8)

# b  ash use in the four scenarios
REC = {rn: annual[annual.run == rn][[f"sup_{e}" for e in EL]].values.sum() / 1e3 for rn in runs.index}
runs["rec_kt"] = pd.Series(REC)
ax = fig.add_subplot(gbot[0])
REP = [("netzero", "Net zero\n(10.3 %)"), ("target10", "≥ 10 % of\neach REE"),
       ("share_0.50", "50 %\nextracted"), ("share_1.00", "All ash\nextracted")]
x = np.arange(len(REP))
for i, (rn, _) in enumerate(REP):
    f = flows(rn)
    base = 0.0
    for u, lab, col in USE:
        v = sum(f[(t, u)] for t, _, _ in SRC)
        used = any(sum(flows(r_)[(t, u)] for t, _, _ in SRC) > 0.5 for r_, _ in REP)
        ax.bar(i, v, bottom=base, width=0.62, color=col, lw=0, label=lab if (i == 0 and used) else None)
        base += v
    r = runs.loc[rn]
    ax.text(i, base + 15, f"REE {REC[rn]:.0f} kt\n${r.cum_cost_bn:.0f} bn\n{r.cum_co2_Gt:.2f} Gt",
            ha="center", va="bottom", fontsize=6.5)
ax.set_xticks(x)
ax.set_xticklabels([lab for _, lab in REP], fontsize=7)
ax.tick_params(axis="x", length=0)
ax.set_ylim(0, 1250)
ax.set_yticks([0, 250, 500, 750, 1000, 1250])
ax.set_ylabel("Ash, Mt (2025–2050)")
h_, l_ = ax.get_legend_handles_labels()
axk = fig.add_subplot(gbot[1])
axk.axis("off")
axk.legend(h_[::-1], l_[::-1], loc="center left", fontsize=7.5, handlelength=1.2, title="Use of ash, 2025–2050",
           title_fontsize=7.5, alignment="left")
ax.text(-0.13, 1.04, "b", transform=ax.transAxes, fontsize=12, fontweight="bold")

fig.savefig(FIG / "FigS_Allocation.png", dpi=300)
fig.savefig(FIG / "FigS_Allocation.pdf")
print(runs.loc[[r for r, _ in REP], ["cum_cost_bn", "cum_co2_Gt", "cov_mean", "cov_NdPr", "cov_DyTb", "rec_kt"]].round(3))
