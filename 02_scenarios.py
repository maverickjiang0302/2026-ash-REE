"""Step 2 (v11) - cement use and extraction of US fresh and legacy fly ash, 2025-2050.

Fresh fly ash by tier (concrete-grade Class F, concrete-grade Class C, non-specification), per-tonne cost and net CO2e of
each use, element content, recovery and demand are the v10 inputs. Legacy ash is the harvestable stock (792 Mt) in four
tiers from 01_legacy_class_grade.py: Class F cement grade, Class F other, Class C cement grade, Class C other.

Legacy harvest capacity (Mt a year; zero before 2027 for extraction):
  ramp 1   4 Mt in 2027, +1 Mt a year to 15 Mt; ash left in a unit at its closure date is lost (earliest-closing first)
  ramp 2   4 Mt in 2027, +4 Mt a year up to the level that empties the whole stock by 2050; units are assumed closed by
           removal, so closure dates do not limit extraction
Cement takes at most 14.5 Mt of fly ash a year. Harvest of legacy ash for cement continues at 4 Mt a year in 2025-2026.

Cases (Fig. 2b):
  C1  cement, fresh ash only            concrete-grade fresh ash to cement; everything else disposed of or left in place
  C2  cement, fresh + legacy            C1 plus cement-grade legacy ash to cement (ramp 1)
  C3  C1 + rest of fresh ash extracted  non-specification fresh ash extracted
  C4  C3 + legacy ash extracted, ramp 1
  C5  C3 + legacy ash extracted, ramp 2
  C6  cement first, ramp 2              cement-grade fresh and legacy ash to cement; all other fresh and legacy ash extracted
  C7  all ash extracted, ramp 2
  NZ  net zero                          C2 plus the share of non-specification fresh ash at which cumulative net CO2e is zero

Routes: NaOH roasting (main results) and strong HCl leaching (robustness check).
Ranges: low and high cost cases use the favourable and unfavourable per-tonne cost, emissions and revenue of the route;
low and high grade cases use the low and high cement-grade estimates of legacy ash.

Reagents: roasting uses 1.0 t of NaOH and 1.26 t of nitric acid (100 %) per tonne of ash. The need is compared with US
output and consumption (data/us_reagent_supply.csv).

Supply scenarios (Fig. 3), from 2027, magnet elements Nd, Pr, Dy and Tb, central demand:
  goal 50 %, goal 100 %      enough ash is roasted for each magnet element to reach that share of the year's demand
  chemicals 100 %, 50 %      as the 100 % goal, but the reagent need may not exceed that share of US output (the scarcer
                             of NaOH and nitric acid sets the limit)
  capacity 1 Mt, 3 Mt        as the 100 % goal, but at most that much ash is roasted a year
Non-specification fresh ash is roasted first, then legacy ash (one pool, no closure limit), then concrete-grade fresh
ash. Three reagent levels: as studied, 90 % less and 99 % less. Cost and emissions are reported relative to case C1.
The capacity scenario is repeated for capacities from 0 to 40 Mt a year (the trade-off line of Fig. 3a).

Outputs (./data): v11_cases_summary.csv, v11_cases_annual.csv, v11_ramps.csv, v11_netzero.csv, v11_goals_summary.csv,
v11_goals_annual.csv, v11_goals_frontier.csv, v11_process_lca_tea.csv.
Run: python 02_scenarios.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent / "data"
YEARS = list(range(2025, 2051))
EL = ["La", "Ce", "Pr", "Nd", "Sm", "Eu", "Gd", "Tb", "Dy", "Er", "HoLu", "Y", "Sc"]
MAGNET = ["Nd", "Pr", "Dy", "Tb"]                 # clean-energy-transition rare earths
FRESH = ["F_grade", "C_grade", "nonspec"]
LEG = ["LF_g", "LF_o", "LC_g", "LC_o"]
R = "alkali_roast"
CAP = 14.5                                        # Mt of fly ash a year that cement can take
Y_EXT = 2027                                      # first year of legacy extraction
FC_NS = 0.23                                      # Class C share of non-specification ash (v10 inputs)
CASES = {"C1": "Cement, fresh ash only", "C2": "Cement, fresh and legacy ash", "C3": "Cement + rest of fresh ash extracted",
         "C4": "C3 + legacy ash extracted, ramp 1", "C5": "C3 + legacy ash extracted, ramp 2",
         "C6": "Cement first, all other ash extracted, ramp 2", "C7": "All ash extracted, ramp 2"}
NAOH_T, HNO3_T = 1.0, 1.26                        # t of reagent per t of ash roasted (100 % basis)

content = pd.read_csv(D / "v10_content_g_per_t.csv", index_col=0)
FAC = pd.read_csv(D / "v10_content_factor_by_year.csv", index_col=0)
REC = pd.read_csv(D / "v10_recovery.csv").set_index(["route", "element"])
fresh = pd.read_csv(D / "v10_ash_fresh_Mt.csv", index_col=0)
opt = pd.read_csv(D / "v10_options.csv").set_index(["year", "tier", "use"])
dem = pd.read_csv(D / "v10_demand_t.csv")
DEM = {s: dem[dem.scenario == s].pivot_table(index="year", columns="element", values="demand_t") for s in dem.scenario.unique()}
rev = pd.read_csv(D / "v10_revenue_breakdown.csv").set_index("product").loc["All products"]
lcont = pd.read_csv(D / "v11_legacy_content.csv", index_col=0)
US = pd.read_csv(D / "us_reagent_supply.csv").set_index("reagent")
TERMS = pd.read_csv(D / "v11_roast_terms.csv").set_index(["route", "case", "ash_case"])
ASH_CASE = {"F_grade": {"fresh_fly_F": 1.0}, "C_grade": {"fresh_fly_C": 1.0}, "nonspec": {"fresh_fly_F": 1 - FC_NS, "fresh_fly_C": FC_NS},
            "LF_g": {"legacy_all": 1.0}, "LF_o": {"legacy_all": 1.0}, "LC_g": {"legacy_all": 1.0}, "LC_o": {"legacy_all": 1.0}}
REV_ASH = {**ASH_CASE, "LC_g": {"fresh_fly_C": 1.0}, "LC_o": {"fresh_fly_C": 1.0}}
REV_V10 = {"F_grade": rev.rev_usd_per_t_F, "C_grade": rev.rev_usd_per_t_C, "nonspec": rev.rev_usd_per_t_NS,
           "LF_g": rev.rev_usd_per_t_L, "LF_o": rev.rev_usd_per_t_L, "LC_g": rev.rev_usd_per_t_C, "LC_o": rev.rev_usd_per_t_C}
COST_CASE = {"central": "central", "low": "favorable", "high": "unfavorable"}


def term(route, cost_case, tier, col, mapping=ASH_CASE):
    return sum(w * TERMS.loc[(route, COST_CASE[cost_case], a), col] for a, w in mapping[tier].items())


def per_tonne(route, cost_case, tier, y):
    """Cost (US$), net CO2e (t) and revenue (US$) per tonne of tier extracted in year y."""
    o = opt.loc[(y, tier if tier in FRESH else "legacy", route)]
    dc = term(route, cost_case, tier, "cost_processing") - term(route, "central", tier, "cost_processing")
    dg = (term(route, cost_case, tier, "em_net") - term(route, "central", tier, "em_net")) / 1e3
    if route == R and cost_case == "central":
        rv = REV_V10[tier]
    else:
        rv = term(route, cost_case, tier, "rev_total", REV_ASH)
    return o.cost_usd_per_t + dc, o.co2e_t_per_t + dg, rv


CHEM_COST = TERMS.loc[(R, "central", "fresh_fly_F"), "cost_naoh"] + TERMS.loc[(R, "central", "fresh_fly_F"), "cost_hno3"]      # US$ per t
CHEM_CO2 = (TERMS.loc[(R, "central", "fresh_fly_F"), "em_naoh"] + TERMS.loc[(R, "central", "fresh_fly_F"), "em_hno3"]) / 1e3  # t per t


def grams(e, t, y, route=R):
    """g of element e recovered per tonne of tier t extracted in year y."""
    if t in FRESH:
        return content.loc[e, t] * FAC.loc[y, t] * REC.loc[(route, e), t]
    if t.startswith("LF"):
        return lcont.loc[e, "F_g_per_t"] * REC.loc[(route, e), "legacy"]
    return lcont.loc[e, "C_g_per_t"] * REC.loc[(route, e), "C_grade"]


def cohorts(case="central"):
    c = pd.read_csv(D / "v11_legacy_cohorts.csv")
    return c[(c.case == case) & (c.basis == "harvestable")].set_index("last_year")[LEG]


def ramps(stock_total):
    k1 = pd.Series({y: (0.0 if y < Y_EXT else min(4.0 + (y - Y_EXT), 15.0)) for y in YEARS})
    lo, hi = 4.0, 200.0
    for _ in range(60):                             # plateau at which ramp 2 empties the stock by 2050
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if sum(min(4.0 * (y - Y_EXT + 1), mid) for y in YEARS if y >= Y_EXT) < stock_total else (lo, mid)
    k2 = pd.Series({y: (0.0 if y < Y_EXT else min(4.0 * (y - Y_EXT + 1), hi)) for y in YEARS})
    return k1, k2, hi


def run(case, grade_case="central", route=R, cost_case="central", ns_share=1.0):
    """One case. ns_share: share of non-specification fresh ash extracted (used by the net-zero case, which is C2 + ns_share)."""
    base = "C2" if case == "NZ" else case
    coh = cohorts(grade_case).copy()
    k1, k2, _ = ramps(coh.values.sum())
    binding = base in ("C2", "C4")                  # closure dates limit harvest (ramp 1)
    K = k1 if binding else k2
    rows = []
    for y in YEARS:
        use = {}
        f = fresh.loc[y]
        if base == "C7":
            for t in FRESH:
                use[(t, route)] = f[t]
            room = 0.0
        else:
            room = CAP
            for t in ["F_grade", "C_grade"]:
                q = min(f[t], room); use[(t, "scm")] = q; room -= q
                use[(t, "dispose")] = f[t] - q
            if case == "NZ":
                use[("nonspec", route)] = ns_share * f.nonspec
                use[("nonspec", "dispose")] = (1 - ns_share) * f.nonspec
            else:
                use[("nonspec", "dispose" if base in ("C1", "C2") else route)] = f.nonspec
        acc = coh[coh.index >= y] if binding else coh       # cohorts that can still be harvested
        take = pd.DataFrame(0.0, index=coh.index, columns=[f"{t}:{u}" for t in LEG for u in ("scm", "ext")])
        cap_y = max(K[y], 4.0) if (base in ("C2", "C6") and y < Y_EXT) else K[y]
        if base in ("C2", "C6"):                            # cement use of cement-grade legacy ash
            need = min(room, cap_y)
            for t in ("LF_g", "LC_g"):
                for c in acc.index:
                    q = min(need, coh.loc[c, t]); take.loc[c, f"{t}:scm"] += q; coh.loc[c, t] -= q; need -= q
            cap_y -= take.filter(like=":scm").values.sum()
            room -= take.filter(like=":scm").values.sum()
        if base in ("C4", "C5", "C6", "C7") and y >= Y_EXT and cap_y > 1e-9:
            if base == "C6":                               # keep the cement-grade ash that cement can still take later
                later = sum(max(CAP - fresh.loc[t, ["F_grade", "C_grade"]].sum(), 0.0) for t in YEARS if t > y)
                spare = max(coh[["LF_g", "LC_g"]].values.sum() - later, 0.0)
                order = [(["LF_o", "LC_o"], None), (["LF_g", "LC_g"], spare)]
            else:
                order = [(LEG, None)]
            need = cap_y
            for tiers, limit in order:
                avail = coh.loc[acc.index, tiers]
                q = min(need, avail.values.sum() if limit is None else min(limit, avail.values.sum()))
                if q <= 1e-12:
                    continue
                if binding:                                # earliest-closing units first
                    left = q
                    for c in acc.index:
                        s = coh.loc[c, tiers].sum()
                        if s <= 0 or left <= 0:
                            continue
                        fr = min(left / s, 1.0)
                        for t in tiers:
                            take.loc[c, f"{t}:ext"] += fr * coh.loc[c, t]
                        left -= fr * s
                        coh.loc[c, tiers] = coh.loc[c, tiers] * (1 - fr)
                else:                                      # one pool, pro rata
                    fr = q / avail.values.sum()
                    for t in tiers:
                        take.loc[acc.index, f"{t}:ext"] += fr * coh.loc[acc.index, t]
                    coh.loc[acc.index, tiers] = coh.loc[acc.index, tiers] * (1 - fr)
                need -= q
        for t in LEG:
            use[(t, "scm")] = take[f"{t}:scm"].sum()
            use[(t, route)] = take[f"{t}:ext"].sum()
        row = {"case": case, "year": y, "cost_bn": 0.0, "co2_Mt": 0.0, "revenue_bn": 0.0}
        for (t, u), v in use.items():
            if u == route:
                c_, g_, r_ = per_tonne(route, cost_case, t, y)
                row["cost_bn"] += v * c_ / 1e3
                row["co2_Mt"] += v * g_
                row["revenue_bn"] += v * r_ / 1e3
            else:
                o = opt.loc[(y, t if t in FRESH else "legacy", u)]
                row["cost_bn"] += v * o.cost_usd_per_t / 1e3
                row["co2_Mt"] += v * o.co2e_t_per_t
        row["roast_fresh_Mt"] = sum(v for (t, u), v in use.items() if u == route and t in FRESH)
        row["roast_legacy_Mt"] = sum(v for (t, u), v in use.items() if u == route and t in LEG)
        row["cement_fresh_Mt"] = sum(v for (t, u), v in use.items() if u == "scm" and t in FRESH)
        row["cement_legacy_Mt"] = sum(v for (t, u), v in use.items() if u == "scm" and t in LEG)
        for e in EL:
            row[f"sup_{e}"] = sum(v * grams(e, t, y, route) for (t, u), v in use.items() if u == route)
            row[f"supf_{e}"] = sum(v * grams(e, t, y, route) for (t, u), v in use.items() if u == route and t in FRESH)   # from fresh ash
        rows.append(row)
    ann = pd.DataFrame(rows)
    ann["legacy_left_Mt"] = np.nan
    ann.loc[ann.index[-1], "legacy_left_Mt"] = coh.values.sum()
    return ann


def cumcov(ann, els, demand="central", years=YEARS):
    Dm = DEM[demand]
    s = ann.set_index("year")
    met = sum(np.minimum(s.loc[years, f"sup_{e}"].values, Dm.loc[years, e].values).sum() for e in els)
    return 100 * met / sum(Dm.loc[years, e].sum() for e in els)


def reagents(roast, cut=0.0):
    """Peak-year reagent need (Mt) and its multiples of US output and consumption."""
    pk = float(roast.max())
    out = {"roast_peak_Mt": pk, "roast_peak_year": int(YEARS[int(np.argmax(roast.values))]), "roast_mean_Mt": float(roast[roast > 0].mean()) if pk > 0 else 0.0}
    for name, dose in (("NaOH", NAOH_T), ("HNO3", HNO3_T)):
        need = pk * dose * (1 - cut)
        out[f"{name}_peak_Mt"] = need
        out[f"{name}_x_output"] = need / US.loc[name, "us_output_Mt"]
        out[f"{name}_x_consumption"] = need / US.loc[name, "us_consumption_Mt"]
        out[f"{name}_cum_Mt"] = float(roast.sum()) * dose * (1 - cut)
    return out


def summarise(ann, case, grade_case="central", route=R, cost_case="central"):
    mag = sum(ann[f"sup_{e}"].sum() for e in MAGNET) / 1e3
    tot = sum(ann[f"sup_{e}"].sum() for e in EL) / 1e3
    d = {"case": case, "label": CASES.get(case, "Net zero"), "route": route, "grade_case": grade_case, "cost_case": cost_case,
         "cost_bn": ann.cost_bn.sum(), "revenue_bn": ann.revenue_bn.sum(), "net_cost_bn": ann.cost_bn.sum() - ann.revenue_bn.sum(),
         "co2_Gt": ann.co2_Mt.sum() / 1e3, "REE_kt": tot, "magnet_kt": mag, "other_kt": tot - mag,
         "roast_fresh_Mt": ann.roast_fresh_Mt.sum(), "roast_legacy_Mt": ann.roast_legacy_Mt.sum(),
         "cement_fresh_Mt": ann.cement_fresh_Mt.sum(), "cement_legacy_Mt": ann.cement_legacy_Mt.sum(),
         "legacy_left_Mt": ann.legacy_left_Mt.iloc[-1], "cov_NdPr": cumcov(ann, ["Nd", "Pr"]), "cov_DyTb": cumcov(ann, ["Dy", "Tb"]),
         "cov_mean13": float(np.mean([cumcov(ann, [e]) for e in EL]))}
    if route == R:
        d.update(reagents(ann.roast_fresh_Mt + ann.roast_legacy_Mt))
    return d


def net_zero(grade_case="central", route=R, cost_case="central"):
    """C2 plus the share of non-specification fresh ash whose extraction brings cumulative net CO2e to zero (bisection)."""
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if run("NZ", grade_case, route, cost_case, ns_share=mid).co2_Mt.sum() > 0 else (mid, hi)
    s = (lo + hi) / 2
    a = run("NZ", grade_case, route, cost_case, ns_share=s)
    nd = a.set_index("year").sup_Nd
    return {**summarise(a, "NZ", grade_case, route, cost_case), "ns_share": s, "Nd_t_min": nd.min(), "Nd_t_max": nd.max(),
            "co2_Mt_yr_min": a.co2_Mt.min(), "co2_Mt_yr_max": a.co2_Mt.max()}, a


# ---------------------------------------------------------------- supply scenarios of Fig. 3
SCEN = {"goal50": ("Goal: 50 % of demand", dict(target=0.5)), "goal100": ("Goal: 100 % of demand", dict(target=1.0)),
        "chem100": ("Reagents within US output", dict(target=1.0, chem=1.0)), "chem50": ("Reagents within 50 % of US output", dict(target=1.0, chem=0.5)),
        "cap1": ("Roasting capacity 1 Mt a year", dict(target=1.0, cap=1.0)), "cap3": ("Roasting capacity 3 Mt a year", dict(target=1.0, cap=3.0))}
FRONTIER_CAPS = [0, 0.5, 1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 18, 21, 24, 27, 30, 33, 36, 40]      # Mt of ash a year; 40 is above the largest need


def ash_limit(cut, chem=None, cap=None):
    """Most ash that may be roasted in a year (Mt)."""
    lim = np.inf
    if chem is not None and cut < 1:
        lim = min(chem * US.loc["NaOH", "us_output_Mt"] / (NAOH_T * (1 - cut)), chem * US.loc["HNO3", "us_output_Mt"] / (HNO3_T * (1 - cut)))
    if cap is not None:
        lim = min(lim, cap)
    return lim


def supply_run(target, cut=0.0, chem=None, cap=None, demand="central", cost_case="central", grade_case="central"):
    Dm = DEM[demand]
    pool = cohorts(grade_case).sum()                                   # legacy, four tiers, no closure limit
    limit = ash_limit(cut, chem, cap)
    rows = []
    for y in YEARS:
        f = fresh.loc[y]
        use = {(t, R): 0.0 for t in FRESH + LEG}
        if y >= Y_EXT:
            need = pd.Series({e: target * Dm.loc[y, e] for e in MAGNET})
            g = lambda t: pd.Series({e: grams(e, t, y) for e in MAGNET})
            left = limit
            q = min(f.nonspec, float((need / g("nonspec")).max()), left)             # 1. non-specification fresh ash
            use[("nonspec", R)] = q
            left -= q
            need = (need - q * g("nonspec")).clip(lower=0)
            if need.max() > 1e-9 and pool.sum() > 1e-9 and left > 1e-9:               # 2. legacy ash, pro rata over the four tiers
                gl = sum(pool[t] * g(t) for t in LEG) / pool.sum()
                q = min(pool.sum(), float((need / gl).max()), left)
                fr = q / pool.sum()
                for t in LEG:
                    use[(t, R)] = fr * pool[t]
                pool = pool * (1 - fr)
                left -= q
                need = (need - q * gl).clip(lower=0)
            if need.max() > 1e-9 and left > 1e-9:                                     # 3. concrete-grade fresh ash
                tot = f.F_grade + f.C_grade
                gg = (f.F_grade * g("F_grade") + f.C_grade * g("C_grade")) / tot
                q = min(tot, float((need / gg).max()), left)
                use[("F_grade", R)], use[("C_grade", R)] = q * f.F_grade / tot, q * f.C_grade / tot
        row = {"year": y, "cost_bn": 0.0, "co2_Mt": 0.0, "revenue_bn": 0.0}
        for (t, u), v in use.items():
            c_, g_, r_ = per_tonne(R, cost_case, t, y)
            row["cost_bn"] += v * (c_ - cut * CHEM_COST) / 1e3
            row["co2_Mt"] += v * (g_ - cut * CHEM_CO2)
            row["revenue_bn"] += v * r_ / 1e3
        for t in ("F_grade", "C_grade"):                                           # the rest of the concrete-grade ash goes to cement
            o = opt.loc[(y, t, "scm")]
            row["cost_bn"] += (f[t] - use[(t, R)]) * o.cost_usd_per_t / 1e3
            row["co2_Mt"] += (f[t] - use[(t, R)]) * o.co2e_t_per_t
        row["roast_fresh_Mt"] = sum(use[(t, R)] for t in FRESH)
        row["roast_legacy_Mt"] = sum(use[(t, R)] for t in LEG)
        for e in EL:
            row[f"sup_{e}"] = sum(v * grams(e, t, y) for (t, u), v in use.items())
        rows.append(row)
    a = pd.DataFrame(rows)
    a["legacy_left_Mt"] = np.nan
    a.loc[a.index[-1], "legacy_left_Mt"] = pool.sum()
    return a


def supply_summary(a, base, cut, demand="central"):
    """Cost and emissions relative to case C1 (base); demand met over the years from Y_EXT."""
    roast = a.roast_fresh_Mt + a.roast_legacy_Mt
    yrs = [y for y in YEARS if y >= Y_EXT]
    mag = sum(a[f"sup_{e}"].sum() for e in MAGNET) / 1e3
    s = a.set_index("year")
    short = int(sum(any(s.loc[y, f"sup_{e}"] < 0.999 * DEM[demand].loc[y, e] for e in MAGNET) for y in yrs))
    net = a.cost_bn.sum() - a.revenue_bn.sum()
    return {"net_cost_bn": net - base["net_cost_bn"], "co2_Gt": a.co2_Mt.sum() / 1e3 - base["co2_Gt"],
            "system_net_cost_bn": net, "system_co2_Gt": a.co2_Mt.sum() / 1e3,
            "demand_met_pct": cumcov(a, MAGNET, demand, yrs), "roast_cum_Mt": roast.sum(), "legacy_left_Mt": a.legacy_left_Mt.iloc[-1],
            "magnet_kt": mag, "REE_kt": sum(a[f"sup_{e}"].sum() for e in EL) / 1e3, "years_below_100": short, **reagents(roast, cut)}


def process_table(route=R):
    """Cost and emissions of a route per tonne of ash and per kg of product (Class F fresh ash; legacy)."""
    f, l = TERMS.loc[(route, "central", "fresh_fly_F")], TERMS.loc[(route, "central", "legacy_all")]
    acid = [("NaOH", "cost_naoh", "em_naoh"), ("Nitric acid", "cost_hno3", "em_hno3")] if route == R else \
        [("HCl", "cost_hcl", "em_hcl"), ("NaOH", "cost_naoh", "em_naoh")]
    rows = [{"group": "cost", "item": n, "fresh_F": f[c], "legacy": l[c]} for n, c, _ in acid]
    rows += [{"group": "cost", "item": n, "fresh_F": f[k], "legacy": l[k]} for n, k in
             [("Electricity", "cost_electricity"), ("Heat", "cost_heat"), ("Water and wastewater", "cost_water"), ("Labour", "cost_labor"),
              ("Maintenance", "cost_maintenance"), ("Overhead", "cost_overhead"), ("Taxes and insurance", "cost_taxes_insurance"),
              ("Capital, annualized", "cost_capital_annualized"), ("Total processing", "cost_processing")]]
    rows += [{"group": "co2e", "item": n, "fresh_F": f[e], "legacy": l[e]} for n, _, e in acid]
    rows += [{"group": "co2e", "item": n, "fresh_F": f[k], "legacy": l[k]} for n, k in
             [("Electricity", "em_electricity"), ("Heat", "em_heat"), ("Water", "em_water"), ("Plant steel", "em_capital_steel"),
              ("Excavation", "em_excavation"), ("Gross", "em_gross"), ("Credits for displaced products", "em_credits"), ("Net", "em_net")]]
    rey = {k: v[["recovered_REE_kg", "recovered_Y_kg", "recovered_Sc_kg"]].sum() for k, v in (("f", f), ("l", l))}
    ree = {"f": f.recovered_REE_kg, "l": l.recovered_REE_kg}
    rows += [{"group": "per_kg", "item": "Recovered La-Lu, kg per t of ash", "fresh_F": ree["f"], "legacy": ree["l"]},
             {"group": "per_kg", "item": "Recovered La-Lu, Y and Sc, kg per t of ash", "fresh_F": rey["f"], "legacy": rey["l"]},
             {"group": "per_kg", "item": "Processing cost, US$ per kg of La-Lu, Y and Sc", "fresh_F": f.cost_processing / rey["f"], "legacy": l.cost_processing / rey["l"]},
             {"group": "per_kg", "item": "Processing cost, US$ per kg of La-Lu", "fresh_F": f.cost_processing / ree["f"], "legacy": l.cost_processing / ree["l"]},
             {"group": "per_kg", "item": "Net CO2e, kg per kg of La-Lu, Y and Sc", "fresh_F": f.em_net / rey["f"], "legacy": l.em_net / rey["l"]},
             {"group": "per_kg", "item": "Net CO2e, kg per kg of La-Lu", "fresh_F": f.em_net / ree["f"], "legacy": l.em_net / ree["l"]}]
    return pd.DataFrame(rows).assign(route=route)


if __name__ == "__main__":
    pd.set_option("display.width", 260)
    out, annual = [], []
    for c in CASES:                                                    # main route: central, cost range, grade range
        a = run(c)
        out.append(summarise(a, c))
        annual.append(a)
        for cc in ("low", "high"):
            out.append(summarise(run(c, cost_case=cc), c, cost_case=cc))
        for gc in ("low", "high"):
            out.append(summarise(run(c, grade_case=gc), c, grade_case=gc))
        for cc in ("central", "low", "high"):                          # robustness: strong HCl leaching
            out.append(summarise(run(c, route="hcl_strong", cost_case=cc), c, route="hcl_strong", cost_case=cc))
    summ = pd.DataFrame(out)
    summ.round(4).to_csv(D / "v11_cases_summary.csv", index=False)
    pd.concat(annual).round(5).to_csv(D / "v11_cases_annual.csv", index=False)
    k1, k2, plateau = ramps(cohorts().values.sum())
    pd.DataFrame({"year": YEARS, "ramp1_Mt": k1.values, "ramp2_Mt": k2.values}).round(3).to_csv(D / "v11_ramps.csv", index=False)
    print(f"legacy stock {cohorts().values.sum():.1f} Mt; ramp 2 plateau {plateau:.1f} Mt a year from {int(min(y for y in YEARS if k2[y] >= plateau - 1e-6))}")
    main = summ[(summ.route == R) & (summ.grade_case == "central") & (summ.cost_case == "central")].set_index("case")
    assert abs(main.loc["C7", "net_cost_bn"] - 1512.94) < 0.1 and abs(main.loc["C4", "REE_kt"] - 125.77) < 0.05      # unchanged central results
    cols = ["net_cost_bn", "co2_Gt", "REE_kt", "magnet_kt", "roast_fresh_Mt", "roast_legacy_Mt", "cement_legacy_Mt", "cov_NdPr", "cov_DyTb"]
    print(main[cols].round(2).to_string())
    rngc = summ[(summ.route == R) & (summ.grade_case == "central")].pivot_table(index="case", columns="cost_case", values=["net_cost_bn", "co2_Gt"])
    print(rngc.round(2).to_string())
    print(summ[summ.route == "hcl_strong"].pivot_table(index="case", columns="cost_case", values=["net_cost_bn", "co2_Gt", "REE_kt", "cov_NdPr"]).round(2).to_string())
    print(main[["roast_peak_Mt", "NaOH_x_output", "NaOH_x_consumption", "HNO3_x_output"]].round(2).to_string())

    # net-zero case
    nz = []
    for route in (R, "hcl_strong"):
        for gc in ("central", "low", "high"):
            d, a = net_zero(gc, route)
            nz.append(d)
    nz = pd.DataFrame(nz)
    nz.round(4).to_csv(D / "v11_netzero.csv", index=False)
    print(nz[["route", "grade_case", "ns_share", "roast_fresh_Mt", "cement_legacy_Mt", "REE_kt", "net_cost_bn", "co2_Gt", "cov_NdPr", "cov_DyTb",
              "Nd_t_min", "Nd_t_max", "co2_Mt_yr_min", "co2_Mt_yr_max"]].round(3).to_string(index=False))

    # supply scenarios
    base = {"central": main.loc["C1"]}
    for cc in ("low", "high"):
        base[cc] = summ[(summ.route == R) & (summ.grade_case == "central") & (summ.cost_case == cc) & (summ.case == "C1")].iloc[0]
    gs, ga = [], []
    for key, (label, kw) in SCEN.items():
        for cut in (0.0, 0.9, 0.99):
            for cc in ("central", "low", "high"):
                a = supply_run(cut=cut, cost_case=cc, **kw)
                gs.append({"scenario": key, "label": label, "reagent_cut_pct": 100 * cut, "cost_case": cc, "demand": "central",
                           "ash_limit_Mt": ash_limit(cut, kw.get("chem"), kw.get("cap")), **supply_summary(a, base[cc], cut)})
                if cc == "central":
                    ga.append(a.assign(scenario=key, reagent_cut_pct=100 * cut))
        for tr in ("A", "D"):
            a = supply_run(cut=0.0, demand=tr, **kw)
            gs.append({"scenario": key, "label": label, "reagent_cut_pct": 0.0, "cost_case": "central", "demand": tr,
                       "ash_limit_Mt": ash_limit(0.0, kw.get("chem"), kw.get("cap")), **supply_summary(a, base["central"], 0.0, tr)})
    gs = pd.DataFrame(gs)
    gs.round(4).to_csv(D / "v11_goals_summary.csv", index=False)
    pd.concat(ga).round(5).to_csv(D / "v11_goals_annual.csv", index=False)
    fr = []                                                            # trade-off line of Fig. 3a: every roasting capacity from 0 to no limit
    for cut in (0.0, 0.9, 0.99):
        for cap in FRONTIER_CAPS:
            a = supply_run(target=1.0, cut=cut, cap=cap)
            fr.append({"reagent_cut_pct": 100 * cut, "cap_Mt": cap, **supply_summary(a, base["central"], cut)})
    fr = pd.DataFrame(fr)
    fr.round(4).to_csv(D / "v11_goals_frontier.csv", index=False)
    print(fr[fr.reagent_cut_pct == 0][["cap_Mt", "demand_met_pct", "co2_Gt", "net_cost_bn", "roast_peak_Mt"]].round(2).to_string(index=False))
    gc = ["scenario", "reagent_cut_pct", "ash_limit_Mt", "net_cost_bn", "co2_Gt", "demand_met_pct", "roast_peak_Mt", "roast_mean_Mt", "roast_cum_Mt",
          "NaOH_x_output", "HNO3_x_output", "NaOH_x_consumption", "years_below_100"]
    print(gs[(gs.cost_case == "central") & (gs.demand == "central")][gc].round(2).to_string(index=False))
    print(gs[(gs.reagent_cut_pct == 0) & (gs.demand == "central")].pivot_table(index="scenario", columns="cost_case", values=["net_cost_bn", "co2_Gt"]).round(2).to_string())
    print(gs[gs.demand != "central"][["scenario", "demand", "net_cost_bn", "co2_Gt", "demand_met_pct", "roast_peak_Mt", "years_below_100"]].round(2).to_string(index=False))
    pt = pd.concat([process_table(R), process_table("hcl_strong")])
    pt.round(3).to_csv(D / "v11_process_lca_tea.csv", index=False)
    print(pt[pt.item.isin(["Total processing", "Gross", "Net", "Processing cost, US$ per kg of La-Lu, Y and Sc", "Net CO2e, kg per kg of La-Lu, Y and Sc",
                           "Recovered La-Lu, Y and Sc, kg per t of ash"])].round(2).to_string(index=False))
    print(f"reagent terms per t of ash: US$ {CHEM_COST:.0f}, {CHEM_CO2:.3f} t CO2e")
