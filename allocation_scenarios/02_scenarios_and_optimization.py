"""Step 2 (v10) - single-technology scenarios (Fig. 2) and the multi-period allocation model (Figs. 3 and 4).

Ash uses per year: fresh concrete-grade Class F / Class C -> cement (SCM), NaOH roasting, strong HCl or disposal;
fresh non-specification ash -> roasting, strong HCl or disposal; legacy CCR ash -> harvested for cement, roasting or
strong HCl, or left in place. Legacy harvest is capped by K(t) and by each cohort's stock and last harvest year.
Cement can take at most 14.5 Mt of fly ash a year (2024 use: 10.5 Mt fresh + 4.0 Mt harvested; v08 m6.yaml).
Element supply = ash x content (g/t) x element-specific recovery. Coverage = supply / US demand of that element;\ncumulative coverage counts each year's supply only up to that year's demand (surplus is not stockpiled).

LP (scipy HiGHS): minimise  P * sum_y,e w_y s_ye / D_ye  +  sum_y (cost_y + lambda * CO2e_y)
  s.t. supply_ye + s_ye >= alpha * D_ye  for all 13 rare-earth items (La ... Ho-Lu, Y, Sc);  optional cap on net CO2e (annual or cumulative).
  P = 1e4 bn USD per unit of relative shortfall makes coverage lexicographically first; w_y = 1.02^(2050 - y) serves
  earlier years first when ash is short.
Outputs (./data): v10_single_tech_*.csv, v10_runs_*.csv, v10_capsweep.csv, v10_techgrid.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.sparse import lil_matrix

HERE = Path(__file__).resolve().parent
D = HERE / "data"
YEARS = list(range(2025, 2051))
EL = ["La", "Ce", "Pr", "Nd", "Sm", "Eu", "Gd", "Tb", "Dy", "Er", "HoLu", "Y", "Sc"]
TARGET = EL                                       # every rare-earth item is a coverage target, equal weight
ROUTES = ["alkali_roast", "hcl_strong"]
FRESH = ["F_grade", "C_grade", "nonspec"]
SCM_CAP = 14.5
P_SHORT = 1e4                                   # bn USD

content = pd.read_csv(D / "v10_content_g_per_t.csv", index_col=0)
FAC = pd.read_csv(D / "v10_content_factor_by_year.csv", index_col=0)              # content level by year
rec0 = pd.read_csv(D / "v10_recovery.csv").set_index(["route", "element"])
fresh = pd.read_csv(D / "v10_ash_fresh_Mt.csv", index_col=0)
coh = pd.read_csv(D / "v10_legacy_cohorts.csv")
K0 = pd.read_csv(D / "v10_harvest_cap.csv").set_index("year").K_Mt
dem = pd.read_csv(D / "v10_demand_t.csv")
DEM = {s: dem[dem.scenario == s].pivot_table(index="year", columns="element", values="demand_t") for s in dem.scenario.unique()}
opt = pd.read_csv(D / "v10_options.csv").set_index(["year", "tier", "use"])

# roasting at an optimised NaOH ratio (Wu et al. 2022, 1.2:1, 318 C) for the technology-progress grid
wu = pd.read_csv(D / "lit" / "wu2022_naoh_temp_digitized.csv", index_col=0)["318C"] / 100
wu["HoLu"] = wu[["Ho", "Tm", "Yb", "Lu"]].mean()
wu["Sc"] = wu["Y"]
WU = wu.reindex(EL)


def recovery(route, tier, e, uplift=0.0):
    r = rec0.loc[(route, e), tier]
    if route == "alkali_roast" and uplift > 0:
        r = r + uplift * (max(WU[e], r) - r)
    return r


def uses(tier):
    if tier in ("F_grade", "C_grade"):
        return ["scm", "dispose"] + ROUTES
    if tier == "nonspec":
        return ["dispose"] + ROUTES
    return ["scm"] + ROUTES                                    # legacy: harvested for these; not harvested = left


def solve(alpha=1.0, lam=0.0, cap=None, cap_mode=None, kmult=1.0, uplift=0.0, em_red=0.0, demand="central",
          routes=ROUTES):
    """Objective in billion USD; shortfall penalty P_SHORT per unit of relative shortfall in one element-year."""
    Dm = DEM[demand]
    K = K0 * kmult
    stock = coh.set_index("closure_year").stock_Mt
    idx = []
    for y in YEARS:
        for t in FRESH:
            idx += [("f", y, t, u, None) for u in uses(t) if not (u in ROUTES and u not in routes)]
        for c in stock.index:
            if c >= y:
                idx += [("l", y, "legacy", u, c) for u in uses("legacy") if not (u in ROUTES and u not in routes)]
    nx = len(idx)
    sh = [(y, e) for y in YEARS for e in TARGET] if alpha > 0 else []
    n = nx + len(sh)
    ccost, cco2 = np.zeros(nx), np.zeros(nx)               # per Mt: bn USD and Mt CO2e
    sup = {}
    for j, (k, y, t, u, c) in enumerate(idx):
        o = opt.loc[(y, t, u)]
        ccost[j] = o.cost_usd_per_t / 1e3
        cco2[j] = o.co2e_t_per_t * (1 - em_red) if u in ROUTES else o.co2e_t_per_t
        if u in ROUTES:
            for e in EL:
                sup.setdefault((y, e), []).append((j, content.loc[e, t] * FAC.loc[y, t] * recovery(u, t, e, uplift)))
    cvec = np.zeros(n)
    cvec[:nx] = ccost + lam * cco2 / 1e3                      # lam in USD per t CO2e
    for i, (y, e) in enumerate(sh):
        cvec[nx + i] = P_SHORT * 1.02 ** (2050 - y) / (alpha * Dm.loc[y, e])
    by = {}
    for j, key in enumerate(idx):
        by.setdefault(("pool", key[0], key[1], key[2]), []).append(j)
        by.setdefault(("year", key[1]), []).append(j)
        if key[3] == "scm":
            by.setdefault(("scm", key[1]), []).append(j)
        if key[0] == "l":
            by.setdefault(("coh", key[4]), []).append(j)
    Aeq = lil_matrix((len(YEARS) * len(FRESH), n)); beq = []
    r = 0
    for y in YEARS:
        for t in FRESH:
            for j in by[("pool", "f", y, t)]:
                Aeq[r, j] = 1
            beq.append(fresh.loc[y, t]); r += 1
    rows, b = [], []
    for y in YEARS:
        rows.append([(j, 1.0) for j in by.get(("pool", "l", y, "legacy"), [])]); b.append(K[y])
        rows.append([(j, 1.0) for j in by.get(("scm", y), [])]); b.append(SCM_CAP)
    for c in stock.index:
        rows.append([(j, 1.0) for j in by.get(("coh", c), [])]); b.append(stock[c])
    for i, (y, e) in enumerate(sh):
        rows.append([(j, -v) for j, v in sup.get((y, e), [])] + [(nx + i, -1.0)]); b.append(-alpha * Dm.loc[y, e])
    if cap_mode == "annual":
        for y in YEARS:
            rows.append([(j, cco2[j]) for j in by[("year", y)]]); b.append(cap * 1e3)    # cap in Gt -> Mt
    elif cap_mode == "cumulative":
        rows.append([(j, cco2[j]) for j in range(nx)]); b.append(cap * 1e3)
    Aub = lil_matrix((len(rows), n))
    for i, d in enumerate(rows):
        for j, v in d:
            Aub[i, j] = v
    res = linprog(cvec, A_ub=Aub.tocsr(), b_ub=b, A_eq=Aeq.tocsr(), b_eq=beq, bounds=(0, None), method="highs")
    if res.status != 0:
        print("LP failed:", res.message, alpha, lam, cap, cap_mode)
        return None
    x = res.x[:nx]
    alloc = pd.DataFrame([{"year": y, "tier": t, "use": u, "Mt": x[j]} for j, (k, y, t, u, c) in enumerate(idx)])
    alloc = alloc.groupby(["year", "tier", "use"], as_index=False).Mt.sum()
    ann = pd.DataFrame({"year": YEARS})
    ann["cost_bn"] = [sum(ccost[j] * x[j] for j in by[("year", y)]) for y in YEARS]
    ann["co2_Mt"] = [sum(cco2[j] * x[j] for j in by[("year", y)]) for y in YEARS]
    for e in EL:
        ann[f"sup_{e}"] = [sum(v * x[j] for j, v in sup.get((y, e), [])) for y in YEARS]
        ann[f"cov_{e}"] = ann[f"sup_{e}"] / Dm.loc[YEARS, e].values
    return alloc, ann


def cumcov(ann, els, demand="central"):
    """Cumulative coverage counting each year's supply only up to that year's demand (no stockpiling)."""
    Dm = DEM[demand]
    s = ann.set_index("year") if "year" in ann.columns else ann
    met = sum(np.minimum(s.loc[YEARS, f"sup_{e}"].values, Dm.loc[YEARS, e].values).sum() for e in els)
    return met / sum(Dm.loc[YEARS, e].sum() for e in els)


def summary(name, ann, **kw):
    dm = kw.get("demand", "central")
    d = {"run": name, **kw, "cum_cost_bn": ann.cost_bn.sum(), "cum_co2_Gt": ann.co2_Mt.sum() / 1e3,
         "cov_NdPr": cumcov(ann, ["Nd", "Pr"], dm), "cov_DyTb": cumcov(ann, ["Dy", "Tb"], dm)}
    for e in TARGET:
        d[f"cov_{e}"] = cumcov(ann, [e], dm)
    d["cov_mean"] = float(np.mean([d[f"cov_{e}"] for e in EL]))     # mean cumulative coverage of the 13 items
    d["rec_kt"] = float(sum(ann[f"sup_{e}"].sum() for e in EL) / 1e3)  # cumulative recovery of the 13 items, kt
    return d


# ---------------------------------------------------------------- Fig. 2: one technology on all applicable ash
# Every fresh tonne and the legacy harvest K(t) (earliest-closing cohorts first) go to one route.
st_rows = []
left = coh.set_index("closure_year").stock_Mt.copy()
harv = {}
for y in YEARS:
    need = K0[y]
    for c in left.index:
        if c >= y and need > 0:
            take = min(need, left[c]); left[c] -= take; need -= take
    harv[y] = K0[y] - need
for route in ROUTES:
    for y in YEARS:
        tiers = {**{t: fresh.loc[y, t] for t in FRESH}, "legacy": harv[y]}
        row = {"route": route, "year": y,
               "cost_bn": sum(a * opt.loc[(y, t, route)].cost_usd_per_t for t, a in tiers.items()) / 1e3,
               "co2_Mt": sum(a * opt.loc[(y, t, route)].co2e_t_per_t for t, a in tiers.items())}
        for e in EL:
            row[f"sup_{e}"] = sum(a * content.loc[e, t] * FAC.loc[y, t] * recovery(route, t, e) for t, a in tiers.items())
            row[f"cov_{e}"] = row[f"sup_{e}"] / DEM["central"].loc[y, e]
        st_rows.append(row)
bau = []
for y in YEARS:                                               # business as usual: grade ash to cement, no extraction
    scm = min(fresh.loc[y, "F_grade"] + fresh.loc[y, "C_grade"], SCM_CAP)
    leg = min(SCM_CAP - scm, harv[y], 4.0)
    bau.append({"route": "bau", "year": y,
                "cost_bn": (fresh.loc[y, "F_grade"] * opt.loc[(y, "F_grade", "scm")].cost_usd_per_t
                            + fresh.loc[y, "C_grade"] * opt.loc[(y, "C_grade", "scm")].cost_usd_per_t
                            + leg * opt.loc[(y, "legacy", "scm")].cost_usd_per_t) / 1e3,
                "co2_Mt": fresh.loc[y, "F_grade"] * opt.loc[(y, "F_grade", "scm")].co2e_t_per_t
                + fresh.loc[y, "C_grade"] * opt.loc[(y, "C_grade", "scm")].co2e_t_per_t
                + leg * opt.loc[(y, "legacy", "scm")].co2e_t_per_t,
                **{f"sup_{e}": 0.0 for e in EL}, **{f"cov_{e}": 0.0 for e in EL}})
single = pd.DataFrame(st_rows + bau)
single.to_csv(D / "v10_single_tech_annual.csv", index=False)
pd.DataFrame([{"year": y, "legacy_harvest_Mt": harv[y]} for y in YEARS]).to_csv(D / "v10_single_tech_harvest.csv",
                                                                                   index=False)

# ---------------------------------------------------------------- Figs. 3-4: optimisation runs
runs, annual, allocs = [], [], []


def keep(name, out, **kw):
    alloc, ann = out
    runs.append(summary(name, ann, **kw))
    annual.append(ann.assign(run=name))
    allocs.append(alloc.assign(run=name))


# Pareto set: coverage target x carbon price
for a in [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
    for lam in [0, 190, 1000]:
        out = solve(alpha=a, lam=lam)
        keep(f"pareto_a{a:.1f}_l{lam}", out, alpha=a, lam=lam)
# extra targets for the annual paths of Fig. 4c
for a in [0.05, 0.15]:
    keep(f"target_a{a:.2f}", solve(alpha=a), alpha=a, lam=0)
# representative solutions
keep("max_supply", solve(alpha=1.0), alpha=1.0, lam=0)
keep("min_cost_a25", solve(alpha=0.25), alpha=0.25, lam=0)
keep("min_carbon_a25", solve(alpha=0.25, lam=1e5), alpha=0.25, lam=1e5)
# net-zero system: net CO2e of the ash-cement system = 0 in every year 2025-2050 (the definition used throughout);
# a cumulative variant (2025-2050 total = 0, years may emit or absorb) is kept as an SI sensitivity
keep("netzero_opt", solve(alpha=1.0, cap=0.0, cap_mode="annual"), alpha=1.0, lam=0)   # optimised, net zero every year (SI)
keep("netzero_cum", solve(alpha=1.0, cap=0.0, cap_mode="cumulative"), alpha=1.0, lam=0)
# legacy harvest levels
for km, lab in [(0.0, "none"), (1.0, "v08"), (2.0, "high")]:
    keep(f"legacy_{lab}", solve(alpha=1.0, kmult=km), alpha=1.0, kmult=km)
# DOE demand trajectories for the long-term view
for s in ["A", "B", "C", "D"]:
    keep(f"opt_dem{s}", solve(alpha=1.0, demand=s), alpha=1.0, demand=s)
    keep(f"nz_dem{s}", solve(alpha=1.0, cap=0.0, cap_mode="annual", demand=s), alpha=1.0, demand=s)
# Extraction-share scenarios (rule-based, no optimisation): each year a share s of the usable ash goes to NaOH
# roasting, pro rata in every tier (fresh F, C, non-spec. and the legacy harvest K(t), earliest-closing cohorts first);
# the rest of the concrete-grade fresh ash and of the harvest goes to cement up to its cap (Class F, Class C, then
# harvested ash); remaining non-spec. ash is disposed of and unharvested legacy ash stays in place.
SHARES = {}


def share_run(sh, route="alkali_roast", kmult=1.0, em_red=0.0, uplift=0.0, demand="central"):
    """sh: one share for all years, or a number t < 0 meaning 'target': each year the smallest share that supplies every
    item at >= |t| of that year's demand given the ash offered that year (capped at 100 %).
    kmult scales the legacy harvest capacity K(t); em_red cuts the net CO2e of extraction; uplift moves roasting recovery
    towards the 1.2:1 NaOH values (Wu et al. 2022); demand selects the demand trajectory for the target rule."""
    target = -sh if sh < 0 else None
    left = coh.set_index("closure_year").stock_Mt.copy()
    rows, al = [], []
    for y in YEARS:
        open_ = sum(left[c] for c in left.index if c >= y)
        H = min(kmult * K0[y], open_)                           # legacy harvest offered this year
        if target is not None:
            offered = {**{t: fresh.loc[y, t] for t in FRESH}, "legacy": H}
            full = {e: sum(a * content.loc[e, t] * FAC.loc[y, t] * recovery(route, t, e, uplift) for t, a in offered.items())
                    for e in EL}
            sh = min(1.0, max(target * DEM[demand].loc[y, e] / full[e] for e in EL))
            SHARES[y] = sh
        use = {}
        for t in FRESH:
            use[(t, route)] = sh * fresh.loc[y, t]
        use[("legacy", route)] = sh * H
        room = SCM_CAP
        for t in ["F_grade", "C_grade"]:
            q = min((1 - sh) * fresh.loc[y, t], room); use[(t, "scm")] = q; room -= q
            use[(t, "dispose")] = (1 - sh) * fresh.loc[y, t] - q
        use[("nonspec", "dispose")] = (1 - sh) * fresh.loc[y, "nonspec"]
        q = min((1 - sh) * H, room); use[("legacy", "scm")] = q
        need = use[("legacy", route)] + q                       # actually harvested
        for c in left.index:
            if c >= y and need > 0:
                tk = min(need, left[c]); left[c] -= tk; need -= tk
        row = {"year": y, "cost_bn": sum(v * opt.loc[(y, t, u)].cost_usd_per_t for (t, u), v in use.items()) / 1e3,
               "co2_Mt": sum(v * opt.loc[(y, t, u)].co2e_t_per_t * ((1 - em_red) if u == route else 1.0)
                             for (t, u), v in use.items())}
        for e in EL:
            row[f"sup_{e}"] = sum(use[(t, route)] * content.loc[e, t] * FAC.loc[y, t] * recovery(route, t, e, uplift)
                                  for t in FRESH + ["legacy"])
            row[f"cov_{e}"] = row[f"sup_{e}"] / DEM["central"].loc[y, e]
        rows.append(row)
        al += [{"year": y, "tier": t, "use": u, "Mt": v} for (t, u), v in use.items()]
    return pd.DataFrame(al), pd.DataFrame(rows)


for sh in [0.0, 0.25, 0.5, 0.75, 1.0]:
    keep(f"share_{sh:.2f}", share_run(sh), share=sh)
# net-zero system (main text): the same rule with one extraction share for all years, chosen so that the cumulative
# 2025-2050 net CO2e of the ash-cement system is zero (bisection)
def nz_share(**kw):
    """Single extraction share for all years at which cumulative 2025-2050 net CO2e is zero (bisection)."""
    lo, hi = 0.0, 1.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if share_run(mid, **kw)[1].co2_Mt.sum() > 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


S_NZ = nz_share()
keep("netzero", share_run(S_NZ), share=S_NZ)
# 10 % target: each year the smallest share (same rule, pro rata) that supplies every item at >= 10 % of that year's
# demand from the ash offered that year, capped at 100 % when even all of it cannot (La and Ce bind)
SHARES = {}
keep("target10", share_run(-0.1), share=-0.1)
pd.DataFrame({"year": YEARS, "share": [SHARES[y] for y in YEARS]}).to_csv(D / "v10_target10_share.csv", index=False)
print("10 % target share by year:", {y: round(SHARES[y], 3) for y in (2025, 2030, 2035, 2040, 2045, 2048, 2050)})

# ---------------------------------------------------------------- sensitivities of the rule-based scenarios (SI)
SC = [("netzero", None), ("target10", -0.1), ("share_0.50", 0.5), ("share_1.00", 1.0)]
sens = []
# legacy harvest capacity: none, projected ramp, doubled ramp
for km in [0.0, 1.0, 2.0]:
    for name, sh in SC:
        shv = nz_share(kmult=km) if sh is None else sh
        sens.append({"set": "legacy", "kmult": km, **summary(name, share_run(shv, kmult=km)[1], share=shv)})
# demand trajectories A-D: same allocations (the target rule re-solved for each trajectory), coverage on that demand
for dm in ["A", "B", "C", "D", "central"]:
    for name, sh in SC:
        shv = S_NZ if sh is None else sh
        sens.append({"set": "demand", **summary(name, share_run(shv, demand=dm)[1], share=shv, demand=dm)})
pd.DataFrame(sens).to_csv(D / "v10_sensitivity.csv", index=False)
# technology progress: net-zero share and outcomes for cuts in extraction CO2e and higher roasting recovery
tgs = []
for up in [0.0, 0.25, 0.5, 0.75, 1.0]:
    for red in [0.0, 0.2, 0.4, 0.6, 0.8]:
        shv = nz_share(em_red=red, uplift=up)
        tgs.append({**summary("tech", share_run(shv, em_red=red, uplift=up)[1], share=shv), "uplift": up, "em_red": red})
pd.DataFrame(tgs).to_csv(D / "v10_techgrid_share.csv", index=False)
print(pd.DataFrame(tgs).pivot_table(index="uplift", columns="em_red", values="share").round(3))
print(pd.DataFrame(tgs).pivot_table(index="uplift", columns="em_red", values="cov_mean").round(3))
print(pd.DataFrame(sens)[["set", "kmult", "demand", "run", "share", "cum_cost_bn", "cum_co2_Gt", "cov_mean", "cov_NdPr"]].round(3).to_string(index=False))
print("net-zero extraction share:", round(S_NZ, 4))
pd.DataFrame(runs).to_csv(D / "v10_runs_summary.csv", index=False)
pd.concat(annual).to_csv(D / "v10_runs_annual.csv", index=False)
pd.concat(allocs).to_csv(D / "v10_runs_alloc.csv", index=False)

# SI: annual net-CO2e cap sweep (net CO2e <= cap in every year; max coverage, then min cost); cap = 0 = net zero
cs = []
for cap_mt in [0, 10, 20, 30, 40, 60, 80, 100, 120]:
    out = solve(alpha=1.0, cap=cap_mt / 1e3, cap_mode="annual")
    if out:
        cs.append(summary("cap", out[1], cap_Mt_per_yr=cap_mt))
pd.DataFrame(cs).to_csv(D / "v10_capsweep.csv", index=False)

# SI: technology progress under the net-zero system (net CO2e = 0 in every year, as in Figs. 3-4)
tg = []
for up in [0.0, 0.25, 0.5, 0.75, 1.0]:
    for red in [0.0, 0.2, 0.4, 0.6, 0.8]:
        out = solve(alpha=1.0, cap=0.0, cap_mode="annual", uplift=up, em_red=red)
        tg.append(summary("tech", out[1], uplift=up, em_red=red))
pd.DataFrame(tg).to_csv(D / "v10_techgrid.csv", index=False)

print(pd.DataFrame(runs)[["run", "cum_cost_bn", "cum_co2_Gt", "cov_mean", "cov_NdPr", "cov_DyTb", "cov_La", "cov_Nd", "cov_Pr", "cov_Dy",
                          "cov_Tb"]].round(3).to_string(index=False))
print(pd.DataFrame(cs)[["cap_Mt_per_yr", "cum_cost_bn", "cov_mean", "cov_NdPr", "cov_DyTb"]].round(3).to_string(index=False))
print(pd.DataFrame(tg).pivot_table(index="uplift", columns="em_red", values="cov_mean").round(3))
s = single.groupby("route")[["cost_bn", "co2_Mt"]].sum()
s["cov_NdPr"] = [cumcov(single[single.route == r], ["Nd", "Pr"]) for r in s.index]
s["cov_DyTb"] = [cumcov(single[single.route == r], ["Dy", "Tb"]) for r in s.index]
print(s.round(3))
