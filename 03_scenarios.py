"""Step 3 (v11) - cement use and extraction of US fresh and legacy fly ash, 2025-2050.

Fresh fly ash by tier (concrete-grade Class F, concrete-grade Class C, non-specification), per-tonne cost and net CO2e of
each use, element content, recovery and demand are the v10 inputs. Legacy ash is the harvestable stock (792 Mt) in four
tiers from 01_legacy_class_grade.py: Class F cement grade, Class F other, Class C cement grade, Class C other.

Legacy harvest capacity (Mt a year):
  extraction       zero before 2027, 4 Mt in 2027, +4 Mt a year up to the level that empties the whole stock by 2050; units
                   are assumed closed by removal, so closure dates do not limit extraction
  cement only (C2) 4 Mt a year to 2027, then +1 Mt a year to 15 Mt; ash left in a unit at its closure date is lost
                   (earliest-closing units first)
Cement takes at most 14.5 Mt of fly ash a year.

Cases (Fig. 2b):
  C1  cement, fresh ash only            concrete-grade fresh ash to cement; everything else disposed of or left in place
  C2  cement, fresh + legacy            C1 plus cement-grade legacy ash to cement
  C3  C1 + rest of fresh ash extracted  non-specification fresh ash extracted
  C4  C3 + legacy ash extracted
  C5  cement first                      cement-grade fresh and legacy ash to cement; all other fresh and legacy ash extracted
  C6  all ash extracted

Routes: NaOH roasting (main results) and strong HCl leaching (robustness check).
Ranges: low and high cost cases use the favorable and unfavorable per-tonne cost, emissions and revenue of the route;
low and high grade cases use the low and high cement-grade estimates of legacy ash.

Reagents: roasting uses 1.0 t of NaOH per tonne of ash and nitric acid at the stoichiometric floor of the ash matrix, 1.33 t
per tonne of Class F ash and 1.56 t per tonne of Class C ash (02_reagent_floor.py). The need is compared with US output
and consumption (data/us_reagent_supply.csv).

US demand follows DOE trajectory A (reference); trajectories B-D are sensitivity cases.

Supply scenarios (Fig. 3), from 2027, magnet elements Nd, Pr, Dy and Tb, each of trajectories A-D:
  goal 50 %, goal 100 %      enough ash is roasted for each magnet element to reach that share of the year's demand
  chemicals 100 %, 50 %      as the 100 % goal, but the reagent need may not exceed that share of US output (the scarcer
                             of NaOH and nitric acid sets the limit)
  capacity 1 Mt, 3 Mt        as the 100 % goal, but at most that much ash is roasted a year
Non-specification fresh ash is roasted first, then legacy ash (one pool, no closure limit), then concrete-grade fresh
ash. Three reagent levels: the stoichiometric floor (as in the cases); without base wash, where the acid also neutralizes
the NaOH added (2.90 and 3.13 t per tonne of Class F and Class C ash); and 90 % below the floor (0.133 and 0.156 t of
nitric acid and 0.1 t of NaOH). Cost and emissions are reported relative to case C1.

Outputs (./data): v11_cases_summary.csv, v11_cases_annual.csv, v11_ramps.csv, v11_goals_summary.csv, v11_goals_annual.csv,
v11_process_lca_tea.csv.
Run: python 03_scenarios.py (after 02_reagent_floor.py)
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
_f30 = pd.read_csv(D / "v11_fresh_by_class.csv", index_col=0).loc[2030]
FC_NS = float(_f30.C_nonspec_Mt / (_f30.C_nonspec_Mt + _f30.F_nonspec_Mt))   # Class C share of non-specification ash, by mass, in 2030 (as in the v10 inputs)
CASES = {"C1": "Cement, fresh ash only", "C2": "Cement, fresh and legacy ash", "C3": "Cement + rest of fresh ash extracted",
         "C4": "C3 + legacy ash extracted", "C5": "Cement first, all other ash extracted", "C6": "All ash extracted"}
REF = "A"                                         # DOE demand trajectory used as the reference; B-D are sensitivity cases
TRAJ = ["A", "B", "C", "D"]
NAOH_REF, HNO3_REF = 1.0, 1.26                    # doses built into the per-tonne inputs (v10_options, v11_roast_terms), t per t of ash
LEVELS = {"floor": "Stoichiometric floor", "no_wash": "Without base wash", "floor90": "90 % below the floor"}
CLASS_C = {"F_grade": 0.0, "C_grade": 1.0, "nonspec": FC_NS, "LF_g": 0.0, "LF_o": 0.0, "LC_g": 1.0, "LC_o": 1.0}     # Class C share of each tier

content = pd.read_csv(D / "v10_content_g_per_t.csv", index_col=0)
FAC = pd.read_csv(D / "v10_content_factor_by_year.csv", index_col=0)
REC = pd.read_csv(D / "v10_recovery.csv").set_index(["route", "element"])
fresh = pd.read_csv(D / "v10_ash_fresh_Mt.csv", index_col=0)
opt = pd.read_csv(D / "v10_options.csv").set_index(["year", "tier", "use"])
dem = pd.read_csv(D / "v10_demand_t.csv")
DEM = {s: dem[dem.scenario == s].pivot_table(index="year", columns="element", values="demand_t") for s in dem.scenario.unique()}
lcont = pd.read_csv(D / "v11_legacy_content.csv", index_col=0)
US = pd.read_csv(D / "us_reagent_supply.csv").set_index("reagent")
TERMS = pd.read_csv(D / "v11_roast_terms.csv").set_index(["route", "case", "ash_case"])
ASH_CASE = {"F_grade": {"fresh_fly_F": 1.0}, "C_grade": {"fresh_fly_C": 1.0}, "nonspec": {"fresh_fly_F": 1 - FC_NS, "fresh_fly_C": FC_NS},
            "LF_g": {"legacy_all": 1.0}, "LF_o": {"legacy_all": 1.0}, "LC_g": {"legacy_all": 1.0}, "LC_o": {"legacy_all": 1.0}}
REV_ASH = {**ASH_CASE, "LC_g": {"fresh_fly_C": 1.0}, "LC_o": {"fresh_fly_C": 1.0}}
# product values: oxide prices in 2025 (US$ per kg of oxide) and oxide mass per unit of element; the other lanthanides have no value
PRICE_OX = {"La": 1.0, "Ce": 1.71, "Pr": 69.0, "Nd": 69.0, "Dy": 239.0, "Tb": 1010.0}
OXIDE = {"La": 1.1728, "Ce": 1.2284, "Pr": 1.2082, "Nd": 1.1664, "Dy": 1.1477, "Tb": 1.1762}
CO_PRODUCTS = ["rev_Ga", "rev_Ge", "rev_Li", "rev_Co", "rev_Ni"]
_t = TERMS.loc[("alkali_roast", "central", "fresh_fly_F")]
REFINE = (_t.rev_REE_gross_basket - _t.rev_REE) / _t.recovered_REE_kg      # refining cost deducted, US$ per kg of La-Lu
UNIT = {"Y": _t.rev_Y / _t.recovered_Y_kg, "Sc": _t.rev_Sc / _t.recovered_Sc_kg}   # US$ per kg of element (70 % of the 2025 price)
COST_CASE = {"central": "central", "low": "favorable", "high": "unfavorable"}
_fl = pd.read_csv(D / "v11_reagent_floor_summary.csv")
_fl = _fl[(_fl.case == "main") & (_fl.basis == "stock_all_Mt")].set_index("ash_class")
FLOOR = {c: round(float(_fl.loc[c, "HNO3_t_total"]), 2) for c in "FC"}              # t of nitric acid per t of ash: matrix dissolved completely
NO_WASH = {c: round(float(_fl.loc[c, "HNO3_t_roast_no_wash"]), 2) for c in "FC"}    # as above, plus the NaOH added in roasting


def dose(tier, level="floor"):
    """NaOH and nitric acid (t per t of ash) for a tier at a reagent level."""
    c = CLASS_C[tier]
    acid = {k: (1 - c) * v["F"] + c * v["C"] for k, v in (("floor", FLOOR), ("no_wash", NO_WASH))}
    return {"floor": (NAOH_REF, acid["floor"]), "no_wash": (NAOH_REF, acid["no_wash"]), "floor90": (0.1 * NAOH_REF, 0.1 * acid["floor"])}[level]


def term(route, cost_case, tier, col, mapping=ASH_CASE):
    return sum(w * TERMS.loc[(route, COST_CASE[cost_case], a), col] for a, w in mapping[tier].items())


def per_tonne(route, cost_case, tier, y, level="floor"):
    """Cost (US$), net CO2e (t) and revenue (US$) per tonne of tier extracted in year y, at a reagent level."""
    o = opt.loc[(y, tier if tier in FRESH else "legacy", route)]
    dc = term(route, cost_case, tier, "cost_processing") - term(route, "central", tier, "cost_processing")
    dg = (term(route, cost_case, tier, "em_net") - term(route, "central", tier, "em_net")) / 1e3
    if route == R:                                  # reagent terms scale with the dose
        n, a = dose(tier, level)
        kn, ka = n / NAOH_REF - 1, a / HNO3_REF - 1
        dc += kn * term(route, cost_case, tier, "cost_naoh") + ka * term(route, cost_case, tier, "cost_hno3")
        dg += (kn * term(route, cost_case, tier, "em_naoh") + ka * term(route, cost_case, tier, "em_hno3")) / 1e3
    rv = revenue(tier, y, route)["total"] if cost_case == "central" else term(route, cost_case, tier, "rev_total", REV_ASH)
    return o.cost_usd_per_t + dc, o.co2e_t_per_t + dg, rv




def grams(e, t, y, route=R):
    """g of element e recovered per tonne of tier t extracted in year y."""
    if t in FRESH:
        return content.loc[e, t] * FAC.loc[y, t] * REC.loc[(route, e), t]
    if t.startswith("LF"):
        return lcont.loc[e, "F_g_per_t"] * REC.loc[(route, e), "legacy"]
    return lcont.loc[e, "C_g_per_t"] * REC.loc[(route, e), "C_grade"]


def revenue(tier, y, route=R):
    """Central product revenue, US$ per tonne of tier extracted in year y, by product group.

    Rare earths, Y and Sc use the element-specific recovery of the scenario model; the co-products (Ga, Ge, Li, Co, Ni) keep
    the value of the per-tonne cost model, which assumes one recovery for all of them because no measured values exist."""
    g = {e: grams(e, tier, y, route) / 1e3 for e in EL}                               # kg per t
    ree = sum(g[e] * OXIDE[e] * PRICE_OX[e] for e in PRICE_OX) - REFINE * sum(v for e, v in g.items() if e not in ("Y", "Sc"))
    out = {"ree": ree, "Y": g["Y"] * UNIT["Y"], "Sc": g["Sc"] * UNIT["Sc"], "co": sum(term(route, "central", tier, c, REV_ASH) for c in CO_PRODUCTS)}
    return {**out, "total": sum(out.values())}


def cohorts(case="central"):
    c = pd.read_csv(D / "v11_legacy_cohorts.csv")
    return c[(c.case == case) & (c.basis == "harvestable")].set_index("last_year")[LEG]


def ramps(stock_total):
    """Harvest capacity for cement in C2 (k1) and for extraction (k2), and the plateau of the extraction ramp."""
    k1 = pd.Series({y: (0.0 if y < Y_EXT else min(4.0 + (y - Y_EXT), 15.0)) for y in YEARS})
    lo, hi = 4.0, 200.0
    for _ in range(60):                             # plateau at which the extraction ramp empties the stock by 2050
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if sum(min(4.0 * (y - Y_EXT + 1), mid) for y in YEARS if y >= Y_EXT) < stock_total else (lo, mid)
    k2 = pd.Series({y: (0.0 if y < Y_EXT else min(4.0 * (y - Y_EXT + 1), hi)) for y in YEARS})
    return k1, k2, hi


def run(case, grade_case="central", route=R, cost_case="central"):
    """One case."""
    base = case
    coh = cohorts(grade_case).copy()
    k1, k2, _ = ramps(coh.values.sum())
    binding = base == "C2"                          # closure dates limit the harvest for cement
    K = k1 if binding else k2
    rows = []
    for y in YEARS:
        use = {}
        f = fresh.loc[y]
        if base == "C6":
            for t in FRESH:
                use[(t, route)] = f[t]
            room = 0.0
        else:
            room = CAP
            for t in ["F_grade", "C_grade"]:
                q = min(f[t], room); use[(t, "scm")] = q; room -= q
                use[(t, "dispose")] = f[t] - q
            use[("nonspec", "dispose" if base in ("C1", "C2") else route)] = f.nonspec
        acc = coh[coh.index >= y] if binding else coh       # cohorts that can still be harvested
        take = pd.DataFrame(0.0, index=coh.index, columns=[f"{t}:{u}" for t in LEG for u in ("scm", "ext")])
        cap_y = max(K[y], 4.0) if (base in ("C2", "C5") and y < Y_EXT) else K[y]
        if base in ("C2", "C5"):                            # cement use of cement-grade legacy ash
            need = min(room, cap_y)
            for t in ("LF_g", "LC_g"):
                for c in acc.index:
                    q = min(need, coh.loc[c, t]); take.loc[c, f"{t}:scm"] += q; coh.loc[c, t] -= q; need -= q
            cap_y -= take.filter(like=":scm").values.sum()
            room -= take.filter(like=":scm").values.sum()
        if base in ("C4", "C5", "C6") and y >= Y_EXT and cap_y > 1e-9:
            if base == "C5":                               # keep the cement-grade ash that cement can still take later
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
        row["naoh_Mt"] = sum(v * dose(t)[0] for (t, u), v in use.items() if u == R)
        row["hno3_Mt"] = sum(v * dose(t)[1] for (t, u), v in use.items() if u == R)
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


def cumcov(ann, els, demand=REF, years=YEARS):
    Dm = DEM[demand]
    s = ann.set_index("year")
    met = sum(np.minimum(s.loc[years, f"sup_{e}"].values, Dm.loc[years, e].values).sum() for e in els)
    return 100 * met / sum(Dm.loc[years, e].sum() for e in els)


def reagents(a):
    """Ash roasted and reagent need in their peak years (Mt), and the need as multiples of US output and consumption."""
    roast = a.roast_fresh_Mt + a.roast_legacy_Mt
    pk = float(roast.max())
    out = {"roast_peak_Mt": pk, "roast_peak_year": int(YEARS[int(np.argmax(roast.values))]), "roast_mean_Mt": float(roast[roast > 0].mean()) if pk > 0 else 0.0}
    for name, col in (("NaOH", "naoh_Mt"), ("HNO3", "hno3_Mt")):
        need = float(a[col].max())
        out[f"{name}_peak_Mt"] = need
        out[f"{name}_x_output"] = need / US.loc[name, "us_output_Mt"]
        out[f"{name}_x_consumption"] = need / US.loc[name, "us_consumption_Mt"]
        out[f"{name}_cum_Mt"] = float(a[col].sum())
    return out


def summarise(ann, case, grade_case="central", route=R, cost_case="central"):
    mag = sum(ann[f"sup_{e}"].sum() for e in MAGNET) / 1e3
    tot = sum(ann[f"sup_{e}"].sum() for e in EL) / 1e3
    d = {"case": case, "label": CASES[case], "route": route, "grade_case": grade_case, "cost_case": cost_case,
         "cost_bn": ann.cost_bn.sum(), "revenue_bn": ann.revenue_bn.sum(), "net_cost_bn": ann.cost_bn.sum() - ann.revenue_bn.sum(),
         "co2_Gt": ann.co2_Mt.sum() / 1e3, "REE_kt": tot, "magnet_kt": mag, "other_kt": tot - mag,
         "roast_fresh_Mt": ann.roast_fresh_Mt.sum(), "roast_legacy_Mt": ann.roast_legacy_Mt.sum(),
         "cement_fresh_Mt": ann.cement_fresh_Mt.sum(), "cement_legacy_Mt": ann.cement_legacy_Mt.sum(),
         "legacy_left_Mt": ann.legacy_left_Mt.iloc[-1], "cov_NdPr": cumcov(ann, ["Nd", "Pr"]), "cov_DyTb": cumcov(ann, ["Dy", "Tb"]),
         "cov_mean13": float(np.mean([cumcov(ann, [e]) for e in EL]))}
    if route == R:
        d.update(reagents(ann))
    return d


# ---------------------------------------------------------------- supply scenarios of Fig. 3
SCEN = {"goal50": ("Goal: 50 % of demand", dict(target=0.5)), "goal100": ("Goal: 100 % of demand", dict(target=1.0)),
        "chem100": ("Reagents within US output", dict(target=1.0, chem=1.0)), "chem50": ("Reagents within 50 % of US output", dict(target=1.0, chem=0.5)),
        "cap1": ("Roasting capacity 1 Mt a year", dict(target=1.0, cap=1.0)), "cap3": ("Roasting capacity 3 Mt a year", dict(target=1.0, cap=3.0))}


def supply_run(target, level="floor", chem=None, cap=None, demand=REF, cost_case="central", grade_case="central"):
    """Supply scenario at a reagent level. chem: reagent need as a share of US output that may not be exceeded; cap: Mt of ash a year."""
    Dm = DEM[demand]
    pool = cohorts(grade_case).sum()                                   # legacy, four tiers, no closure limit
    rows = []
    for y in YEARS:
        f = fresh.loc[y]
        use = {(t, R): 0.0 for t in FRESH + LEG}
        if y >= Y_EXT:
            need = pd.Series({e: target * Dm.loc[y, e] for e in MAGNET})
            g = lambda t: pd.Series({e: grams(e, t, y) for e in MAGNET})
            left = {"ash": np.inf if cap is None else cap,
                    "naoh": np.inf if chem is None else chem * US.loc["NaOH", "us_output_Mt"], "hno3": np.inf if chem is None else chem * US.loc["HNO3", "us_output_Mt"]}

            def take(avail, gmix, n, a):
                """Ash that may still be roasted from a source with supply gmix (g per t) and doses n, a (t per t)."""
                q = max(min(avail, float((need / gmix).max()), left["ash"], left["naoh"] / n, left["hno3"] / a), 0.0)
                left["ash"] -= q; left["naoh"] -= q * n; left["hno3"] -= q * a
                return q

            q = take(f.nonspec, g("nonspec"), *dose("nonspec", level))                # 1. non-specification fresh ash
            use[("nonspec", R)] = q
            need = (need - q * g("nonspec")).clip(lower=0)
            if need.max() > 1e-9 and pool.sum() > 1e-9:                              # 2. legacy ash, pro rata over the four tiers
                gl = sum(pool[t] * g(t) for t in LEG) / pool.sum()
                nl, al = (sum(pool[t] * dose(t, level)[k] for t in LEG) / pool.sum() for k in (0, 1))
                q = take(pool.sum(), gl, nl, al)
                fr = q / pool.sum()
                for t in LEG:
                    use[(t, R)] = fr * pool[t]
                pool = pool * (1 - fr)
                need = (need - q * gl).clip(lower=0)
            if need.max() > 1e-9:                                                    # 3. concrete-grade fresh ash
                tot = f.F_grade + f.C_grade
                gg = (f.F_grade * g("F_grade") + f.C_grade * g("C_grade")) / tot
                ng, ag = ((f.F_grade * dose("F_grade", level)[k] + f.C_grade * dose("C_grade", level)[k]) / tot for k in (0, 1))
                q = take(tot, gg, ng, ag)
                use[("F_grade", R)], use[("C_grade", R)] = q * f.F_grade / tot, q * f.C_grade / tot
        row = {"year": y, "cost_bn": 0.0, "co2_Mt": 0.0, "revenue_bn": 0.0}
        for (t, u), v in use.items():
            c_, g_, r_ = per_tonne(R, cost_case, t, y, level)
            row["cost_bn"] += v * c_ / 1e3
            row["co2_Mt"] += v * g_
            row["revenue_bn"] += v * r_ / 1e3
        for t in ("F_grade", "C_grade"):                                           # the rest of the concrete-grade ash goes to cement
            o = opt.loc[(y, t, "scm")]
            row["cost_bn"] += (f[t] - use[(t, R)]) * o.cost_usd_per_t / 1e3
            row["co2_Mt"] += (f[t] - use[(t, R)]) * o.co2e_t_per_t
        row["roast_fresh_Mt"] = sum(use[(t, R)] for t in FRESH)
        row["roast_legacy_Mt"] = sum(use[(t, R)] for t in LEG)
        row["naoh_Mt"] = sum(v * dose(t, level)[0] for (t, u), v in use.items())
        row["hno3_Mt"] = sum(v * dose(t, level)[1] for (t, u), v in use.items())
        for e in EL:
            row[f"sup_{e}"] = sum(v * grams(e, t, y) for (t, u), v in use.items())
        rows.append(row)
    a = pd.DataFrame(rows)
    a["legacy_left_Mt"] = np.nan
    a.loc[a.index[-1], "legacy_left_Mt"] = pool.sum()
    return a


def supply_summary(a, base, demand=REF):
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
            "magnet_kt": mag, "REE_kt": sum(a[f"sup_{e}"].sum() for e in EL) / 1e3, "years_below_100": short, **reagents(a)}


def process_table(route=R):
    """Cost and emissions of a route per tonne of ash and per kg of product (Class F fresh ash; legacy)."""
    f, l = TERMS.loc[(route, "central", "fresh_fly_F")].copy(), TERMS.loc[(route, "central", "legacy_all")].copy()
    if route == R:                                  # nitric acid at the floor of Class F ash
        k = FLOOR["F"] / HNO3_REF - 1
        for x in (f, l):
            dc, dg = k * x.cost_hno3, k * x.em_hno3
            x["cost_hno3"] += dc; x["cost_processing"] += dc
            x["em_hno3"] += dg; x["em_gross"] += dg; x["em_net"] += dg
    acid = [("NaOH", "cost_naoh", "em_naoh"), ("Nitric acid", "cost_hno3", "em_hno3")] if route == R else \
        [("HCl", "cost_hcl", "em_hcl"), ("NaOH", "cost_naoh", "em_naoh")]
    rows = [{"group": "cost", "item": n, "fresh_F": f[c], "legacy": l[c]} for n, c, _ in acid]
    rows += [{"group": "cost", "item": n, "fresh_F": f[k], "legacy": l[k]} for n, k in
             [("Electricity", "cost_electricity"), ("Heat", "cost_heat"), ("Water and wastewater", "cost_water"), ("Labor", "cost_labor"),
              ("Maintenance", "cost_maintenance"), ("Overhead", "cost_overhead"), ("Taxes and insurance", "cost_taxes_insurance"),
              ("Capital, annualized", "cost_capital_annualized"), ("Total processing", "cost_processing")]]
    rows += [{"group": "co2e", "item": n, "fresh_F": f[e], "legacy": l[e]} for n, _, e in acid]
    rows += [{"group": "co2e", "item": n, "fresh_F": f[k], "legacy": l[k]} for n, k in
             [("Electricity", "em_electricity"), ("Heat", "em_heat"), ("Water", "em_water"), ("Plant steel", "em_capital_steel"),
              ("Excavation", "em_excavation"), ("Gross", "em_gross"), ("Credits for displaced products", "em_credits"), ("Net", "em_net")]]
    kg = {k: {e: grams(e, t, 2030, route) / 1e3 for e in EL} for k, t in (("f", "F_grade"), ("l", "LF_g"))}      # recovered, kg per t, as in the scenarios
    rey = {k: sum(v.values()) for k, v in kg.items()}
    ree = {k: sum(x for e, x in v.items() if e not in ("Y", "Sc")) for k, v in kg.items()}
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
    pd.DataFrame({"year": YEARS, "cement_C2_Mt": [max(k1[y], 4.0) for y in YEARS], "extraction_Mt": k2.values}).round(3).to_csv(D / "v11_ramps.csv", index=False)
    print(f"legacy stock {cohorts().values.sum():.1f} Mt; extraction plateau {plateau:.1f} Mt a year from {int(min(y for y in YEARS if k2[y] >= plateau - 1e-6))}")
    main = summ[(summ.route == R) & (summ.grade_case == "central") & (summ.cost_case == "central")].set_index("case")
    assert abs(main.loc["C6", "REE_kt"] - 362.13) < 0.05 and abs(main.loc["C1", "net_cost_bn"] + 27.54) < 0.05           # reference values of this version
    cols = ["net_cost_bn", "co2_Gt", "REE_kt", "magnet_kt", "roast_fresh_Mt", "roast_legacy_Mt", "cement_legacy_Mt", "cov_NdPr", "cov_DyTb"]
    print(main[cols].round(2).to_string())
    rngc = summ[(summ.route == R) & (summ.grade_case == "central")].pivot_table(index="case", columns="cost_case", values=["net_cost_bn", "co2_Gt"])
    print(rngc.round(2).to_string())
    print(summ[summ.route == "hcl_strong"].pivot_table(index="case", columns="cost_case", values=["net_cost_bn", "co2_Gt", "REE_kt", "cov_NdPr"]).round(2).to_string())
    print(main[["roast_peak_Mt", "roast_peak_year", "NaOH_peak_Mt", "HNO3_peak_Mt", "NaOH_x_output", "NaOH_x_consumption", "HNO3_x_output"]].round(2).to_string())

    # supply scenarios under each demand trajectory
    base = {"central": main.loc["C1"]}
    for cc in ("low", "high"):
        base[cc] = summ[(summ.route == R) & (summ.grade_case == "central") & (summ.cost_case == cc) & (summ.case == "C1")].iloc[0]
    gs, ga = [], []
    for tr in TRAJ:
        for key, (label, kw) in SCEN.items():
            for lvl in LEVELS:
                for cc in ("central", "low", "high"):
                    a = supply_run(level=lvl, cost_case=cc, demand=tr, **kw)
                    gs.append({"scenario": key, "label": label, "reagent_level": lvl, "cost_case": cc, "demand": tr, **supply_summary(a, base[cc], tr)})
                    if cc == "central" and tr == REF:
                        ga.append(a.assign(scenario=key, reagent_level=lvl))
    gs = pd.DataFrame(gs)
    gs.round(4).to_csv(D / "v11_goals_summary.csv", index=False)
    pd.concat(ga).round(5).to_csv(D / "v11_goals_annual.csv", index=False)
    gc = ["scenario", "reagent_level", "net_cost_bn", "co2_Gt", "system_net_cost_bn", "system_co2_Gt", "demand_met_pct", "roast_peak_Mt", "roast_peak_year",
          "roast_cum_Mt", "NaOH_x_output", "HNO3_x_output", "years_below_100"]
    print(gs[(gs.cost_case == "central") & (gs.demand == REF)][gc].round(3).to_string(index=False))
    print(gs[gs.demand == REF].pivot_table(index=["scenario", "reagent_level"], columns="cost_case", values=["net_cost_bn", "co2_Gt"]).round(2).to_string())
    print(gs[(gs.demand != REF) & (gs.cost_case == "central")][["scenario", "demand", "reagent_level", "net_cost_bn", "co2_Gt", "demand_met_pct", "roast_peak_Mt",
                                                                  "NaOH_x_output", "HNO3_x_output"]].round(2).to_string(index=False))
    # product revenue per tonne by tier (2030) and cumulative in case C6
    c6 = annual[list(CASES).index("C6")]
    TI = [("F", "F_grade"), ("C", "C_grade"), ("NS", "nonspec"), ("LF", "LF_g"), ("LC", "LC_g")]
    rb = []
    for prod, key, els in (("Rare earths (La-Lu)", "ree", [e for e in EL if e not in ("Y", "Sc")]), ("Yttrium", "Y", ["Y"]), ("Scandium", "Sc", ["Sc"]),
                           ("Co-products (Ga, Ge, Li, Co, Ni)", "co", [])):
        r = {"product": prod}
        for lab, t in TI:
            r[f"rec_g_per_t_{lab}"] = sum(grams(e, t, 2030) for e in els) if els else np.nan
            r[f"rev_usd_per_t_{lab}"] = revenue(t, 2030)[key]
        rb.append(r)
    rb = pd.DataFrame(rb)
    cum_el = {e: c6[f"sup_{e}"].sum() for e in EL}                                          # t recovered in C6; t x US$ per kg / 1e6 = US$ bn
    cum = {"ree": (sum(cum_el[e] * OXIDE[e] * PRICE_OX[e] for e in PRICE_OX) - REFINE * sum(v for e, v in cum_el.items() if e not in ("Y", "Sc"))) / 1e6,
           "Y": cum_el["Y"] * UNIT["Y"] / 1e6, "Sc": cum_el["Sc"] * UNIT["Sc"] / 1e6}
    cum["co"] = main.loc["C6", "revenue_bn"] - sum(cum.values())
    rb["cum_rev_C6_bn"] = [cum[k] for k in ("ree", "Y", "Sc", "co")]
    rb["share_pct"] = 100 * rb.cum_rev_C6_bn / rb.cum_rev_C6_bn.sum()
    rb.round(3).to_csv(D / "v11_revenue_breakdown.csv", index=False)
    print(rb.round(2).to_string(index=False))
    print(f"refining deduction US$ {REFINE:.2f} per kg of La-Lu; Y US$ {UNIT['Y']:.2f} and Sc US$ {UNIT['Sc']:.0f} per kg; "
          f"revenue per t, F_grade 2030: {revenue('F_grade', 2030)['total']:.1f} (cost model {_t.rev_total:.1f})")
    chk = sum(0.8 * content.loc[e, "F_grade"] / 1e3 * OXIDE[e] * PRICE_OX[e] for e in PRICE_OX)
    print(f"check of prices: gross basket at a flat 80 % recovery {chk:.2f} against {_t.rev_REE_gross_basket:.2f} US$ per t in the cost model")
    pt = pd.concat([process_table(R), process_table("hcl_strong")])
    pt.round(3).to_csv(D / "v11_process_lca_tea.csv", index=False)
    print(pt[pt.item.isin(["Total processing", "Gross", "Net", "Processing cost, US$ per kg of La-Lu, Y and Sc", "Net CO2e, kg per kg of La-Lu, Y and Sc",
                           "Recovered La-Lu, Y and Sc, kg per t of ash"])].round(2).to_string(index=False))
    print("nitric acid, t per t of ash: floor", FLOOR, "| without base wash", NO_WASH)
    for t_ in ("F_grade", "C_grade", "nonspec", "LF_g", "LC_g"):
        print(t_, {lv: tuple(round(v, 3) for v in per_tonne(R, "central", t_, 2030, lv)[:2]) for lv in LEVELS},
              "| low, high:", [tuple(round(v, 2) for v in per_tonne(R, cc, t_, 2030)[:2]) for cc in ("low", "high")])
