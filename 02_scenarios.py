"""Step 2 (v11) - seven cases of cement use and NaOH roasting of US fresh and legacy fly ash, 2025-2050.

Fresh fly ash by tier (concrete-grade Class F, concrete-grade Class C, non-specification), per-tonne cost and net CO2e of
each use, element content, recovery and demand are the v10 inputs. Legacy ash is the harvestable stock (792 Mt) in four
tiers from 01_legacy_class_grade.py: Class F cement grade, Class F other, Class C cement grade, Class C other.

Legacy harvest capacity (Mt a year; zero before 2027 for extraction):
  ramp 1   4 Mt in 2027, +1 Mt a year to 15 Mt; ash left in a unit at its closure date is lost (earliest-closing first)
  ramp 2   4 Mt in 2027, +4 Mt a year up to the level that empties the whole stock by 2050; units are assumed closed by
           removal, so closure dates do not limit extraction
Cement takes at most 14.5 Mt of fly ash a year. Harvest of legacy ash for cement continues at 4 Mt a year in 2025-2026.

Cases:
  C1  cement, fresh ash only            concrete-grade fresh ash to cement; everything else disposed of or left in place
  C2  cement, fresh + legacy            C1 plus cement-grade legacy ash to cement (ramp 1)
  C3  C1 + rest of fresh ash roasted    non-specification fresh ash roasted
  C4  C3 + legacy ash roasted, ramp 1
  C5  C3 + legacy ash roasted, ramp 2
  C6  cement first, ramp 2              cement-grade fresh and legacy ash to cement; all other fresh and legacy ash roasted
  C7  all ash roasted, ramp 2           every tonne of fresh and legacy ash roasted

Reagents: roasting uses 1.0 t of NaOH and 1.26 t of nitric acid (100 %) per tonne of ash. The need of each case is compared
with US output and consumption (data/us_reagent_supply.csv).

Development goals: the ash that must be roasted each year from 2027 so that the supply of each magnet element (Nd, Pr,
Dy, Tb) reaches 50 % or 100 % of that year's central US demand. Non-specification fresh ash is roasted first, then
legacy ash (one pool, no closure limit, as in ramp 2), then concrete-grade fresh ash. Three reagent levels: as studied,
90 % less and 99 % less; the cut lowers the reagent cost, the reagent emissions and the reagent need, nothing else.

Outputs (./data): v11_cases_summary.csv, v11_cases_annual.csv, v11_ramps.csv, v11_goals_summary.csv,
v11_goals_annual.csv, v11_process_lca_tea.csv.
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
CASES = {"C1": "Cement, fresh ash only", "C2": "Cement, fresh and legacy ash", "C3": "Cement + rest of fresh ash roasted",
         "C4": "C3 + legacy ash roasted, ramp 1", "C5": "C3 + legacy ash roasted, ramp 2",
         "C6": "Cement first, all other ash roasted, ramp 2", "C7": "All ash roasted, ramp 2"}

content = pd.read_csv(D / "v10_content_g_per_t.csv", index_col=0)
FAC = pd.read_csv(D / "v10_content_factor_by_year.csv", index_col=0)
rec = pd.read_csv(D / "v10_recovery.csv")
rec = rec[rec.route == R].set_index("element")
fresh = pd.read_csv(D / "v10_ash_fresh_Mt.csv", index_col=0)
opt = pd.read_csv(D / "v10_options.csv").set_index(["year", "tier", "use"])
dem = pd.read_csv(D / "v10_demand_t.csv")
DEM = {s: dem[dem.scenario == s].pivot_table(index="year", columns="element", values="demand_t") for s in dem.scenario.unique()}
rev = pd.read_csv(D / "v10_revenue_breakdown.csv").set_index("product").loc["All products"]
lcont = pd.read_csv(D / "v11_legacy_content.csv", index_col=0)
NAOH_T, HNO3_T = 1.0, 1.26                          # t of reagent per t of ash roasted (100 % basis)
US = pd.read_csv(D / "us_reagent_supply.csv").set_index("reagent")
TERMS = pd.read_csv(D / "v11_roast_terms.csv", index_col=0)
CHEM_COST = TERMS.loc["cost_naoh", "fresh_fly_F"] + TERMS.loc["cost_hno3", "fresh_fly_F"]          # US$ per t of ash
CHEM_CO2 = (TERMS.loc["em_naoh", "fresh_fly_F"] + TERMS.loc["em_hno3", "fresh_fly_F"]) / 1e3       # t CO2e per t of ash
REV = {"F_grade": rev.rev_usd_per_t_F, "C_grade": rev.rev_usd_per_t_C, "nonspec": rev.rev_usd_per_t_NS,
       "LF_g": rev.rev_usd_per_t_L, "LF_o": rev.rev_usd_per_t_L, "LC_g": rev.rev_usd_per_t_C, "LC_o": rev.rev_usd_per_t_C}


def grams(e, t, y):
    """g of element e recovered per tonne of tier t roasted in year y."""
    if t in FRESH:
        return content.loc[e, t] * FAC.loc[y, t] * rec.loc[e, t]
    if t.startswith("LF"):
        return lcont.loc[e, "F_g_per_t"] * rec.loc[e, "legacy"]
    return lcont.loc[e, "C_g_per_t"] * rec.loc[e, "C_grade"]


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


def run(case, grade_case="central"):
    coh = cohorts(grade_case).copy()
    k1, k2, _ = ramps(coh.values.sum())
    binding = case in ("C2", "C4")                  # closure dates limit harvest (ramp 1)
    K = k1 if binding else k2
    rows = []
    for y in YEARS:
        use = {}
        f = fresh.loc[y]
        if case == "C7":
            for t in FRESH:
                use[(t, R)] = f[t]
            room = 0.0
        else:
            room = CAP
            for t in ["F_grade", "C_grade"]:
                q = min(f[t], room); use[(t, "scm")] = q; room -= q
                use[(t, "dispose")] = f[t] - q
            use[("nonspec", "dispose" if case in ("C1", "C2") else R)] = f.nonspec
        acc = coh[coh.index >= y] if binding else coh       # cohorts that can still be harvested
        take = pd.DataFrame(0.0, index=coh.index, columns=[f"{t}:{u}" for t in LEG for u in ("scm", R)])
        cap_y = max(K[y], 4.0) if (case in ("C2", "C6") and y < Y_EXT) else K[y]
        # cement use of cement-grade legacy ash
        if case in ("C2", "C6"):
            need = min(room, cap_y)
            for t in ("LF_g", "LC_g"):
                for c in acc.index:
                    q = min(need, coh.loc[c, t]); take.loc[c, f"{t}:scm"] += q; coh.loc[c, t] -= q; need -= q
            cap_y -= take.filter(like=":scm").values.sum()
            room -= take.filter(like=":scm").values.sum()
        # roasting of legacy ash
        if case in ("C4", "C5", "C6", "C7") and y >= Y_EXT and cap_y > 1e-9:
            if case == "C6":                           # keep the cement-grade ash that cement can still take later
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
                if binding:                            # earliest-closing units first
                    left = q
                    for c in acc.index:
                        s = coh.loc[c, tiers].sum()
                        if s <= 0 or left <= 0:
                            continue
                        fr = min(left / s, 1.0)
                        for t in tiers:
                            take.loc[c, f"{t}:{R}"] += fr * coh.loc[c, t]
                        left -= fr * s
                        coh.loc[c, tiers] = coh.loc[c, tiers] * (1 - fr)
                else:                                  # one pool, pro rata
                    fr = q / avail.values.sum()
                    for t in tiers:
                        take.loc[acc.index, f"{t}:{R}"] += fr * coh.loc[acc.index, t]
                    coh.loc[acc.index, tiers] = coh.loc[acc.index, tiers] * (1 - fr)
                need -= q
        for t in LEG:
            use[(t, "scm")] = take[f"{t}:scm"].sum()
            use[(t, R)] = take[f"{t}:{R}"].sum()
        row = {"case": case, "year": y, "cost_bn": 0.0, "co2_Mt": 0.0, "revenue_bn": 0.0}
        for (t, u), v in use.items():
            o = opt.loc[(y, t if t in FRESH else "legacy", u)]
            row["cost_bn"] += v * o.cost_usd_per_t / 1e3
            row["co2_Mt"] += v * o.co2e_t_per_t
            if u == R:
                row["revenue_bn"] += v * REV[t] / 1e3
        row["roast_fresh_Mt"] = sum(v for (t, u), v in use.items() if u == R and t in FRESH)
        row["roast_legacy_Mt"] = sum(v for (t, u), v in use.items() if u == R and t in LEG)
        row["cement_fresh_Mt"] = sum(v for (t, u), v in use.items() if u == "scm" and t in FRESH)
        row["cement_legacy_Mt"] = sum(v for (t, u), v in use.items() if u == "scm" and t in LEG)
        for e in EL:
            row[f"sup_{e}"] = sum(v * grams(e, t, y) for (t, u), v in use.items() if u == R)
            row[f"supf_{e}"] = sum(v * grams(e, t, y) for (t, u), v in use.items() if u == R and t in FRESH)   # from fresh ash
        rows.append(row)
    ann = pd.DataFrame(rows)
    ann["legacy_left_Mt"] = np.nan
    ann.loc[ann.index[-1], "legacy_left_Mt"] = coh.values.sum()
    return ann


def cumcov(ann, els, demand="central"):
    Dm = DEM[demand]
    s = ann.set_index("year")
    met = sum(np.minimum(s.loc[YEARS, f"sup_{e}"].values, Dm.loc[YEARS, e].values).sum() for e in els)
    return 100 * met / sum(Dm.loc[YEARS, e].sum() for e in els)


def summarise(ann, case, grade_case):
    mag = sum(ann[f"sup_{e}"].sum() for e in MAGNET) / 1e3
    tot = sum(ann[f"sup_{e}"].sum() for e in EL) / 1e3
    return {"case": case, "label": CASES[case], "grade_case": grade_case, "cost_bn": ann.cost_bn.sum(), "revenue_bn": ann.revenue_bn.sum(),
            "net_cost_bn": ann.cost_bn.sum() - ann.revenue_bn.sum(), "co2_Gt": ann.co2_Mt.sum() / 1e3,
            "REE_kt": tot, "magnet_kt": mag, "other_kt": tot - mag,
            "roast_fresh_Mt": ann.roast_fresh_Mt.sum(), "roast_legacy_Mt": ann.roast_legacy_Mt.sum(),
            "cement_fresh_Mt": ann.cement_fresh_Mt.sum(), "cement_legacy_Mt": ann.cement_legacy_Mt.sum(),
            "legacy_left_Mt": ann.legacy_left_Mt.iloc[-1], "cov_NdPr": cumcov(ann, ["Nd", "Pr"]), "cov_DyTb": cumcov(ann, ["Dy", "Tb"]),
            "cov_mean13": float(np.mean([cumcov(ann, [e]) for e in EL])), **reagents(ann.roast_fresh_Mt + ann.roast_legacy_Mt)}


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


def goal_run(target, cut=0.0, demand="central", grade_case="central"):
    """Ash roasted each year from Y_EXT so that every magnet element reaches `target` x that year's demand."""
    Dm = DEM[demand]
    pool = cohorts(grade_case).sum()                                   # legacy, four tiers, no closure limit
    rows = []
    for y in YEARS:
        f = fresh.loc[y]
        use = {(t, R): 0.0 for t in FRESH + LEG}
        short = 0.0
        if y >= Y_EXT:
            need = pd.Series({e: target * Dm.loc[y, e] for e in MAGNET})
            g = lambda t: pd.Series({e: grams(e, t, y) for e in MAGNET})
            # 1. non-specification fresh ash
            q = min(f.nonspec, float((need / g("nonspec")).max()))
            use[("nonspec", R)] = q
            need = (need - q * g("nonspec")).clip(lower=0)
            # 2. legacy ash, pro rata over the four tiers
            if need.max() > 1e-9 and pool.sum() > 1e-9:
                gl = sum(pool[t] * g(t) for t in LEG) / pool.sum()
                q = min(pool.sum(), float((need / gl).max()))
                fr = q / pool.sum()
                for t in LEG:
                    use[(t, R)] = fr * pool[t]
                pool = pool * (1 - fr)
                need = (need - q * gl).clip(lower=0)
            # 3. concrete-grade fresh ash
            if need.max() > 1e-9:
                tot = f.F_grade + f.C_grade
                gg = (f.F_grade * g("F_grade") + f.C_grade * g("C_grade")) / tot
                q = min(tot, float((need / gg).max()))
                use[("F_grade", R)], use[("C_grade", R)] = q * f.F_grade / tot, q * f.C_grade / tot
                need = (need - q * gg).clip(lower=0)
            short = float((need / pd.Series({e: Dm.loc[y, e] for e in MAGNET})).max())
        scm = {t: f[t] - use[(t, R)] for t in ("F_grade", "C_grade")}       # the rest of the concrete-grade ash goes to cement
        row = {"target": target, "cut": cut, "year": y, "cost_bn": 0.0, "co2_Mt": 0.0, "revenue_bn": 0.0, "shortfall": short}
        for (t, u), v in use.items():
            o = opt.loc[(y, t if t in FRESH else "legacy", R)]
            row["cost_bn"] += v * (o.cost_usd_per_t - cut * CHEM_COST) / 1e3
            row["co2_Mt"] += v * (o.co2e_t_per_t - cut * CHEM_CO2)
            row["revenue_bn"] += v * REV[t] / 1e3
        for t, v in scm.items():
            o = opt.loc[(y, t, "scm")]
            row["cost_bn"] += v * o.cost_usd_per_t / 1e3
            row["co2_Mt"] += v * o.co2e_t_per_t
        row["roast_fresh_Mt"] = sum(use[(t, R)] for t in FRESH)
        row["roast_legacy_Mt"] = sum(use[(t, R)] for t in LEG)
        for e in EL:
            row[f"sup_{e}"] = sum(v * grams(e, t, y) for (t, u), v in use.items())
        rows.append(row)
    a = pd.DataFrame(rows)
    a["legacy_left_Mt"] = np.nan
    a.loc[a.index[-1], "legacy_left_Mt"] = pool.sum()
    return a


def goal_summary(a, target, cut):
    roast = a.roast_fresh_Mt + a.roast_legacy_Mt
    mag = sum(a[f"sup_{e}"].sum() for e in MAGNET) / 1e3
    return {"target_pct": 100 * target, "reagent_cut_pct": 100 * cut, "cost_bn": a.cost_bn.sum(), "revenue_bn": a.revenue_bn.sum(),
            "net_cost_bn": a.cost_bn.sum() - a.revenue_bn.sum(), "co2_Gt": a.co2_Mt.sum() / 1e3, "roast_cum_Mt": roast.sum(),
            "roast_fresh_Mt": a.roast_fresh_Mt.sum(), "roast_legacy_Mt": a.roast_legacy_Mt.sum(), "legacy_left_Mt": a.legacy_left_Mt.iloc[-1],
            "magnet_kt": mag, "REE_kt": sum(a[f"sup_{e}"].sum() for e in EL) / 1e3, "years_short": int((a.shortfall > 1e-6).sum()),
            "net_cost_usd_per_kg_magnet": (a.cost_bn.sum() - a.revenue_bn.sum()) * 1e9 / (mag * 1e6) if mag > 0 else np.nan,
            **reagents(roast, cut)}


def process_table():
    """Cost and emissions of NaOH roasting per tonne of ash and per kg of product (Class F fresh ash; legacy in brackets)."""
    f, l = TERMS["fresh_fly_F"], TERMS["legacy_all"]
    rows = []
    for grp, items in [("cost", [("NaOH", "cost_naoh"), ("Nitric acid", "cost_hno3"), ("Electricity", "cost_electricity"), ("Heat", "cost_heat"),
                                 ("Water and wastewater", "cost_water"), ("Labour", "cost_labor"), ("Maintenance", "cost_maintenance"),
                                 ("Overhead", "cost_overhead"), ("Taxes and insurance", "cost_taxes_insurance"),
                                 ("Capital, annualized", "cost_capital_annualized"), ("Total processing", "cost_processing")]),
                       ("co2e", [("NaOH", "em_naoh"), ("Nitric acid", "em_hno3"), ("Electricity", "em_electricity"), ("Heat", "em_heat"),
                                 ("Water", "em_water"), ("Plant steel", "em_capital_steel"), ("Excavation", "em_excavation"), ("Gross", "em_gross"),
                                 ("Credits for displaced products", "em_credits"), ("Net", "em_net")])]:
        for name, k in items:
            rows.append({"group": grp, "item": name, "fresh_F": f[k], "legacy": l[k]})
    t_ = pd.DataFrame(rows)
    rey = {c: TERMS.loc[["recovered_REE_kg", "recovered_Y_kg", "recovered_Sc_kg"], c].sum() for c in ("fresh_fly_F", "legacy_all")}
    ree = {c: TERMS.loc["recovered_REE_kg", c] for c in ("fresh_fly_F", "legacy_all")}
    extra = [{"group": "per_kg", "item": "Recovered La-Lu, kg per t of ash", "fresh_F": ree["fresh_fly_F"], "legacy": ree["legacy_all"]},
             {"group": "per_kg", "item": "Recovered La-Lu, Y and Sc, kg per t of ash", "fresh_F": rey["fresh_fly_F"], "legacy": rey["legacy_all"]},
             {"group": "per_kg", "item": "Processing cost, US$ per kg of La-Lu, Y and Sc", "fresh_F": f.cost_processing / rey["fresh_fly_F"],
              "legacy": l.cost_processing / rey["legacy_all"]},
             {"group": "per_kg", "item": "Processing cost, US$ per kg of La-Lu", "fresh_F": f.cost_processing / ree["fresh_fly_F"],
              "legacy": l.cost_processing / ree["legacy_all"]},
             {"group": "per_kg", "item": "Net CO2e, kg per kg of La-Lu, Y and Sc", "fresh_F": f.em_net / rey["fresh_fly_F"], "legacy": l.em_net / rey["legacy_all"]},
             {"group": "per_kg", "item": "Net CO2e, kg per kg of La-Lu", "fresh_F": f.em_net / ree["fresh_fly_F"], "legacy": l.em_net / ree["legacy_all"]}]
    return pd.concat([t_, pd.DataFrame(extra)], ignore_index=True)


if __name__ == "__main__":
    out, annual = [], []
    for gc in ("central", "low", "high"):
        for c in CASES:
            a = run(c, gc)
            out.append(summarise(a, c, gc))
            if gc == "central":
                annual.append(a)
    summ = pd.DataFrame(out)
    summ.round(4).to_csv(D / "v11_cases_summary.csv", index=False)
    pd.concat(annual).round(5).to_csv(D / "v11_cases_annual.csv", index=False)
    k1, k2, plateau = ramps(cohorts().values.sum())
    pd.DataFrame({"year": YEARS, "ramp1_Mt": k1.values, "ramp2_Mt": k2.values}).round(3).to_csv(D / "v11_ramps.csv", index=False)
    pd.set_option("display.width", 250)
    print(f"legacy stock {cohorts().values.sum():.1f} Mt; open in 2025 {cohorts()[cohorts().index >= 2025].values.sum():.1f} Mt; "
          f"ramp 2 plateau {plateau:.1f} Mt a year from {int(min(y for y in YEARS if k2[y] >= plateau - 1e-6))}")
    cols = ["case", "net_cost_bn", "cost_bn", "revenue_bn", "co2_Gt", "REE_kt", "magnet_kt", "roast_fresh_Mt", "roast_legacy_Mt",
            "cement_fresh_Mt", "cement_legacy_Mt", "legacy_left_Mt", "cov_NdPr", "cov_DyTb", "cov_mean13"]
    print(summ[summ.grade_case == "central"][cols].round(2).to_string(index=False))
    print(summ[summ.case.isin(["C2", "C6"])][["case", "grade_case"] + cols[1:6] + ["cement_legacy_Mt"]].round(2).to_string(index=False))
    rc = ["case", "roast_peak_Mt", "roast_peak_year", "NaOH_peak_Mt", "NaOH_x_output", "NaOH_x_consumption", "HNO3_peak_Mt", "HNO3_x_output",
          "NaOH_cum_Mt", "HNO3_cum_Mt"]
    print(summ[summ.grade_case == "central"][rc].round(2).to_string(index=False))
    # development goals
    gs, ga = [], []
    for target in (0.5, 1.0):
        for cut in (0.0, 0.9, 0.99):
            a = goal_run(target, cut)
            gs.append(goal_summary(a, target, cut))
            if cut == 0.0:
                ga.append(a)
    for tr in ("A", "D"):                                             # range over the demand trajectories, reagents as studied
        for target in (0.5, 1.0):
            gs.append({**goal_summary(goal_run(target, 0.0, demand=tr), target, 0.0), "demand": tr})
    gs = pd.DataFrame(gs)
    gs["demand"] = gs["demand"].fillna("central") if "demand" in gs else "central"
    gs.round(4).to_csv(D / "v11_goals_summary.csv", index=False)
    pd.concat(ga).round(5).to_csv(D / "v11_goals_annual.csv", index=False)
    gc = ["target_pct", "reagent_cut_pct", "demand", "net_cost_bn", "co2_Gt", "roast_cum_Mt", "roast_peak_Mt", "roast_peak_year", "roast_mean_Mt",
          "legacy_left_Mt", "magnet_kt", "years_short", "NaOH_x_output", "NaOH_x_consumption", "HNO3_x_output", "net_cost_usd_per_kg_magnet"]
    print(gs[gc].round(2).to_string(index=False))
    pt = process_table()
    pt.round(3).to_csv(D / "v11_process_lca_tea.csv", index=False)
    print(pt.round(2).to_string(index=False))
    print(f"reagent terms per t of ash: US$ {CHEM_COST:.0f}, {CHEM_CO2:.3f} t CO2e")
