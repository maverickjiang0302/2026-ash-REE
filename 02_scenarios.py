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

Outputs (./data): v11_cases_summary.csv, v11_cases_annual.csv, v11_ramps.csv.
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
            "cov_mean13": float(np.mean([cumcov(ann, [e]) for e in EL]))}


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
