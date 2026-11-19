"""Fig. 1 - Coal-ash resource and rare-earth content against US demand (no technology).

a  map of fresh fly ash (2025, by plant) and legacy fly ash (all ash in the disposal units, by plant); area = amount
b  fresh fly ash per year by class and grade, 2025-2050 (announced retirements)
c  content of each rare-earth item: fresh ash summed over 2025-2050 by tier, and all legacy fly ash (1,288 Mt) split
   into Class F and Class C, cement grade and other (central estimate); the bracket is the p10-p90 range of the
   legacy content; the number left of each item is the total content divided by US demand in 2025
d  fresh-ash content / US demand per item and year (central demand); black tick and right label = first year below 1
Reads ./data written by 01_legacy_class_grade.py and the v10 inputs. Needs matplotlib, pandas, pyshp.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shapefile
from matplotlib.collections import PolyCollection
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
D = HERE / "data"
FIG = HERE / "figures"
FIG.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
                     "font.size": 9, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
                     "xtick.major.size": 2.5, "ytick.major.size": 2.5, "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False, "pdf.fonttype": 42})
EL = ["La", "Ce", "Pr", "Nd", "Sm", "Eu", "Gd", "Tb", "Dy", "Er", "HoLu", "Y", "Sc"]
LAB = {e: e for e in EL} | {"HoLu": "Ho–Lu"}
YEARS = list(range(2025, 2051))
BLUE, ORANGE, GREY, BROWN, OLIVE = "#2C5F8A", "#E08A1E", "#9AA5B1", "#8C5A2B", "#B79A1E"
INK, MUTED = "#14213D", "#5A6372"

content = pd.read_csv(D / "v10_content_g_per_t.csv", index_col=0)
FAC = pd.read_csv(D / "v10_content_factor_by_year.csv", index_col=0)
fresh = pd.read_csv(D / "v10_ash_fresh_Mt.csv", index_col=0)
fcls = pd.read_csv(D / "v11_fresh_by_class.csv", index_col=0)
dem = pd.read_csv(D / "v10_demand_t.csv")
DEM = dem[dem.scenario == "central"].pivot_table(index="year", columns="element", values="demand_t")
lcont = pd.read_csv(D / "v11_legacy_content.csv", index_col=0)
lsum = pd.read_csv(D / "v11_legacy_summary.csv").set_index("scope").loc["all fly ash in the units"]
sites = pd.read_csv(D / "v11_sites.csv")
fr = pd.DataFrame({y: (fresh.loc[y] * FAC.loc[y, fresh.columns] * content[fresh.columns]).sum(axis=1) for y in YEARS}).T

fig = plt.figure(figsize=(7.09, 9.9))
gs = fig.add_gridspec(3, 2, height_ratios=[1.08, 0.95, 1.05], hspace=0.36, wspace=0.6, left=0.1, right=0.93, top=0.995, bottom=0.05)
AX = {"a": fig.add_subplot(gs[0, :]), "b": fig.add_subplot(gs[1, 0]), "c": fig.add_subplot(gs[1, 1]), "d": fig.add_subplot(gs[2, :])}


def letter(ax, k, dx=-0.22, dy=1.04):
    ax.text(dx, dy, k, transform=ax.transAxes, fontsize=12, fontweight="bold")


# ---------------------------------------------------------------- a  map (Albers equal-area conic, contiguous US)
def albers(lon, lat, p1=29.5, p2=45.5, p0=37.5, l0=-96.0):
    lon, lat = np.radians(np.asarray(lon, float)), np.radians(np.asarray(lat, float))
    p1, p2, p0, l0 = map(np.radians, (p1, p2, p0, l0))
    n = (np.sin(p1) + np.sin(p2)) / 2
    c = np.cos(p1) ** 2 + 2 * n * np.sin(p1)
    rho, rho0 = np.sqrt(c - 2 * n * np.sin(lat)) / n, np.sqrt(c - 2 * n * np.sin(p0)) / n
    th = n * (lon - l0)
    return rho * np.sin(th), rho0 - rho * np.cos(th)


ax = AX["a"]
sf = shapefile.Reader(str(D / "cb_2023_us_county_20m.zip"))
names = [f[0] for f in sf.fields[1:]]
polys = []
for sr in sf.iterShapeRecords():
    if sr.record[names.index("STATEFP")] in ("02", "15", "60", "66", "69", "72", "78"):
        continue
    pts, parts = np.array(sr.shape.points), list(sr.shape.parts) + [len(sr.shape.points)]
    for i in range(len(parts) - 1):
        x, y = albers(pts[parts[i]:parts[i + 1], 0], pts[parts[i]:parts[i + 1], 1])
        polys.append(np.column_stack([x, y]))
ax.add_collection(PolyCollection(polys, facecolor="#E9ECEF", edgecolor="#E9ECEF", lw=0.3))
s = sites[sites.lat.between(24, 50) & sites.lon.between(-125, -66)]
K_LEG, K_FR = 9.0, 220.0                                      # points^2 per Mt (legacy stock) and per Mt a year (fresh)
lg = s[s.kind == "legacy"].sort_values("Mt", ascending=False)
x, y = albers(lg.lon, lg.lat)
ax.scatter(x, y, s=K_LEG * lg.Mt, facecolor=BROWN, edgecolor="white", lw=0.3, alpha=0.6, zorder=3)
f_ = s[s.kind == "fresh_2025"].sort_values("Mt", ascending=False)
x, y = albers(f_.lon, f_.lat)
ax.scatter(x, y, s=K_FR * f_.Mt, facecolor=BLUE, edgecolor="white", lw=0.3, alpha=0.85, zorder=4)
ax.set_aspect("equal")
ax.autoscale_view()
x0, x1 = ax.get_xlim()
ax.set_xlim(x0 - 0.16 * (x1 - x0), x1 + 0.16 * (x1 - x0))        # room for the two size keys beside the map
ax.axis("off")
h1 = [Line2D([], [], marker="o", ls="", markerfacecolor=BROWN, markeredgecolor="white", alpha=0.6, markersize=np.sqrt(K_LEG * v), label=f"{v} Mt")
      for v in (5, 20, 40)]
h2 = [Line2D([], [], marker="o", ls="", markerfacecolor=BLUE, markeredgecolor="white", alpha=0.85, markersize=np.sqrt(K_FR * v), label=f"{v} Mt yr$^{{-1}}$")
      for v in (0.1, 0.3, 0.6)]
l1 = ax.legend(handles=h1, title=f"Legacy fly ash\n({lg.Mt.sum():,.0f} Mt, {len(lg)} sites)", loc="lower left", bbox_to_anchor=(-0.03, 0.02), fontsize=7,
               title_fontsize=7, labelspacing=1.25, handletextpad=1.2, borderpad=0.4)
ax.add_artist(l1)
ax.legend(handles=h2, title=f"Fresh fly ash, 2025\n({f_.Mt.sum():.1f} Mt yr$^{{-1}}$, {len(f_)} plants)", loc="lower right", bbox_to_anchor=(1.03, 0.02),
          fontsize=7, title_fontsize=7, labelspacing=0.7, handletextpad=0.8, borderpad=0.4)
letter(ax, "a", -0.09, 0.93)

# ---------------------------------------------------------------- b  fresh fly ash by class and grade
ax = AX["b"]
LAY = [("F_grade_Mt", "Class F, concrete grade", BLUE, 1.0), ("C_grade_Mt", "Class C, concrete grade", ORANGE, 1.0),
       ("F_nonspec_Mt", "Class F, non-specification", BLUE, 0.4), ("C_nonspec_Mt", "Class C, non-specification", ORANGE, 0.4)]
base = np.zeros(len(YEARS))
for col, lab, c, a in LAY:
    v = fcls.loc[YEARS, col].values
    ax.fill_between(YEARS, base, base + v, color=c, alpha=a, lw=0, label=lab)
    base += v
ax.set_xlim(2025, 2050)
ax.set_xticks([2025, 2030, 2035, 2040, 2045, 2050])
ax.set_ylim(0, 25)
ax.set_ylabel("Fresh fly ash, Mt yr$^{-1}$")
ax.legend(loc="upper right", fontsize=6.5, handlelength=1.0)
ax.set_box_aspect(1)
letter(ax, "b")

# ---------------------------------------------------------------- c  content by item, fresh flow and all legacy ash
ax = AX["c"]
yv = np.arange(len(EL))[::-1]
left = np.zeros(len(EL))
for t, lab, c in [("F_grade", "Fresh, Class F concrete grade", BLUE), ("C_grade", "Fresh, Class C concrete grade", ORANGE),
                  ("nonspec", "Fresh, non-specification", GREY)]:
    v = ((fresh.loc[YEARS, t] * FAC.loc[YEARS, t]).sum() * content.loc[EL, t]).values / 1e3
    ax.barh(yv, v, left=left, height=0.72, color=c, lw=0, label=lab)
    left += v
fresh_tot = left.copy()
tot = lcont.loc[EL, "all_gmean_t"].values / 1e3                                    # kt in all legacy fly ash
mC = lsum.class_C_Mt * lcont.loc[EL, "C_g_per_t"].values / 1e3
mF = tot - mC
gF, gC = lsum.grade_F_central_Mt / lsum.class_F_Mt, lsum.grade_C_central_Mt / lsum.class_C_Mt
for v, lab, c, a in [(mF * gF, "Legacy, Class F cement grade", BROWN, 1.0), (mF * (1 - gF), "Legacy, Class F other", BROWN, 0.45),
                     (mC * gC, "Legacy, Class C cement grade", OLIVE, 1.0), (mC * (1 - gC), "Legacy, Class C other", OLIVE, 0.45)]:
    ax.barh(yv, v, left=left, height=0.72, color=c, alpha=a, lw=0, label=lab)
    left += v
lo = fresh_tot + lcont.loc[EL, "all_p10_t"].values / 1e3
hi = fresh_tot + lcont.loc[EL, "all_p90_t"].values / 1e3
ax.hlines(yv, lo, hi, color=INK, lw=0.8, zorder=5)
for xx in (lo, hi):
    ax.vlines(xx, yv - 0.16, yv + 0.16, color=INK, lw=0.8, zorder=5)
for yi, v, h in zip(yv, left, hi):
    ax.text(h + 4, yi, f"{v:.0f}" if v >= 10 else f"{v:.1f}", va="center", fontsize=7)
ax.set_yticks(yv)
ax.set_yticklabels([LAB[e] for e in EL], fontsize=8)
ax.tick_params(axis="y", length=0)
ax.set_xlim(0, 360)
ax.set_xticks([0, 100, 200, 300])
ax.set_xlabel("Content, kt")
ax.legend(loc="center right", fontsize=6, handlelength=1.0, bbox_to_anchor=(1.04, 0.36), labelspacing=0.3)
mult = left * 1e3 / DEM.loc[2025, EL].values                                  # total content over 2025 demand
for yi, m in zip(yv, mult):
    ax.text(-0.185, yi, f"{m:,.0f}×", transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=6.5, color=MUTED)
ax.text(-0.185, len(EL) - 0.3, "× 2025\ndemand", transform=ax.get_yaxis_transform(), ha="right", va="bottom", fontsize=6, color=MUTED,
        linespacing=0.95)
ax.set_box_aspect(1)
letter(ax, "c", -0.5)
print("content over 2025 demand:", dict(zip(EL, np.round(mult).astype(int))))

# ---------------------------------------------------------------- d  fresh-ash content / demand heatmap
ax = AX["d"]
Rt = (fr / DEM.loc[YEARS, fr.columns])[EL]
VMAX = 2.0
mesh = ax.pcolormesh(np.arange(YEARS[0] - 0.5, YEARS[-1] + 1.0), np.arange(len(EL) + 1), np.clip(Rt[EL[::-1]].T.values, 0, VMAX),
                     cmap=plt.get_cmap("RdBu"), norm=Normalize(vmin=0.0, vmax=VMAX), edgecolor="white", lw=0.5)
for r_, e in enumerate(EL[::-1]):
    v = Rt[e].values
    for j_, yr in enumerate(YEARS):
        xv = v[j_]
        ax.text(yr, r_ + 0.5, f"{xv:.0f}" if xv >= 10 else f"{xv:.1f}", ha="center", va="center", fontsize=5,
                color="white" if abs(min(xv, VMAX) - 1) > 0.6 else INK)
    below = np.where(v < 1)[0]
    if v[0] < 1:
        lab = "2025"
    elif len(below):
        lab = str(YEARS[below[0]])
        ax.plot([YEARS[below[0]] - 0.5] * 2, [r_, r_ + 1], color="k", lw=1.0)
    else:
        lab = "–"
    ax.text(2051.0, r_ + 0.5, lab, va="center", ha="left", fontsize=7, color=INK if lab != "–" else MUTED)
ax.text(2051.0, len(EL) + 0.15, "First\nyear < 1", fontsize=6.5, va="bottom", ha="left", color=MUTED)
ax.set_xlim(YEARS[0] - 0.5, YEARS[-1] + 0.5)
ax.set_ylim(0, len(EL))
ax.set_yticks(np.arange(len(EL)) + 0.5)
ax.set_yticklabels([LAB[e] for e in EL[::-1]], fontsize=8)
ax.set_xticks(YEARS)
ax.set_xticklabels([str(y_) for y_ in YEARS], rotation=90, fontsize=7)
ax.tick_params(axis="both", length=0, pad=2)
for s_ in ["left", "top", "right", "bottom"]:
    ax.spines[s_].set_visible(False)
cax = ax.inset_axes([0.52, 1.07, 0.43, 0.04])
cb = fig.colorbar(mesh, cax=cax, orientation="horizontal", extend="max")
cb.set_ticks([0, 0.5, 1, 1.5, 2])
cb.ax.tick_params(labelsize=7, length=2, pad=1)
cb.outline.set_linewidth(0.4)
cax.text(0.0, 1.5, "Shortage", transform=cax.transAxes, fontsize=7, ha="left", va="bottom", color="#B2182B")
cax.text(0.5, 1.5, "Meets demand", transform=cax.transAxes, fontsize=7, ha="center", va="bottom")
cax.text(1.0, 1.5, "Surplus", transform=cax.transAxes, fontsize=7, ha="right", va="bottom", color="#2166AC")
ax.text(0.0, 1.1, "Fresh-ash content ÷ US demand (central)", transform=ax.transAxes, fontsize=8, ha="left", va="center")
letter(ax, "d", -0.1)

fig.savefig(FIG / "Fig1_Resource.png", dpi=300)
fig.savefig(FIG / "Fig1_Resource.pdf")
print("legacy content, kt (all fly ash):", dict(zip(EL, np.round(tot, 1))))
print("legacy p10-p90, kt:", {e: (round(a, 1), round(b, 1)) for e, a, b in zip(EL, lcont.loc[EL, 'all_p10_t'] / 1e3, lcont.loc[EL, 'all_p90_t'] / 1e3)})
print("fresh 2025-2050 content, kt:", dict(zip(EL, np.round(fresh_tot, 1))))
print("legacy share of total content (Nd):", round(tot[3] / (tot[3] + fresh_tot[3]), 3), "| cement-grade share F, C:", round(gF, 3), round(gC, 3))
print("sites on the map:", len(lg), "legacy,", len(f_), "fresh; outside the map:", len(sites) - len(s))
