"""Supplementary Table 7 - Product revenue of NaOH roasting by product (the revenue bars of Fig. 3b).

Same basis as fig3_roasting_supply_cost.py: all fresh fly ash and the legacy harvest K(t) go to NaOH roasting in
2025-2050 and every product is sold at its 2025 price. Recovered mass and revenue per tonne of ash are the v08 M4
central values (RouteResultsPerTonneAsh); non-specification ash = 77 % Class F + 23 % Class C.
Valuation (v08 m4_extraction.product_value, config/extraction.yaml, D13):
  rare earths  La, Ce, Pr, Nd, Dy and Tb as oxides at USGS 2025 prices (other lanthanides at zero), minus the Fritz et
               al. 2023 refining cost (US$19.45 per kg REE in 2022 US$, scaled to 2024)
  others       70 % of the 2025 price (30 % discount for mixed-product purity)
Recovery for roasting is 0.80 for the rare earths (D13) and the SAME value is assumed for Y, Sc, Ga, Ge, Li, Co and Ni
(extraction.yaml rule 'ree'); none of the co-product recoveries is measured for roasting.
Writes data/v10_revenue_breakdown.csv.
"""
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
D = HERE / "data"
YEARS = list(range(2025, 2051))
FC = 0.23                                                     # Class C share of non-specification ash
PROD = [("REE", "Rare earths (La–Lu)", "ree"), ("Y", "Yttrium", "ree"), ("Sc", "Scandium", "ree"),
        ("Ga", "Gallium", "co"), ("Ge", "Germanium", "co"), ("Li", "Lithium", "co"), ("Co", "Cobalt", "co"),
        ("Ni", "Nickel", "co")]

rr = pd.read_csv(HERE.parents[1] / "01_Data" / "02_Processed" / "SCM-REE_D03-D13_Processed_RouteResultsPerTonneAsh_v01.csv")
rr = rr[(rr.case == "central") & (rr.route == "alkali_roast")].set_index("ash_case")
fresh = pd.read_csv(D / "v10_ash_fresh_Mt.csv", index_col=0).loc[YEARS]
harv = pd.read_csv(D / "v10_single_tech_harvest.csv").set_index("year").legacy_harvest_Mt.loc[YEARS]
ASH = {"F": fresh.F_grade.sum(), "C": fresh.C_grade.sum(), "NS": fresh.nonspec.sum(), "L": harv.sum()}   # Mt


def tiers(col):
    f, c, l = (rr.loc[k, col] for k in ("fresh_fly_F", "fresh_fly_C", "legacy_all"))
    return {"F": f, "C": c, "NS": (1 - FC) * f + FC * c, "L": l}


rows = []
for key, name, grp in PROD:
    rec, rev = tiers(f"recovered_{key}_kg"), tiers(f"rev_{key}")
    rows.append({"product": name, "group": grp,
                 **{f"rec_g_per_t_{t}": 1e3 * rec[t] for t in ASH}, **{f"rev_usd_per_t_{t}": rev[t] for t in ASH},
                 "cum_rev_bn": sum(ASH[t] * rev[t] for t in ASH) / 1e3})
out = pd.DataFrame(rows)
for grp, name in [("ree", "Rare earths, Y and Sc"), ("co", "Co-products")]:
    s = out[out.group == grp]
    out.loc[len(out)] = {"product": name, "group": grp + "_sum",
                         **{c: (s[c].sum() if c.startswith("rev") or c == "cum_rev_bn" else float("nan"))
                            for c in out.columns if c not in ("product", "group")}}
s = out[out.group.isin(["ree", "co"])]
out.loc[len(out)] = {"product": "All products", "group": "all",
                     **{c: (s[c].sum() if c.startswith("rev") or c == "cum_rev_bn" else float("nan"))
                        for c in out.columns if c not in ("product", "group")}}
tot = out.loc[out.group == "all", "cum_rev_bn"].iloc[0]
out["share_pct"] = 100 * out.cum_rev_bn / tot
out.to_csv(D / "v10_revenue_breakdown.csv", index=False)
assert abs(tot - 63.2) < 0.1                                  # the revenue of Fig. 3b
print("ash roasted, Mt:", {k: round(v, 1) for k, v in ASH.items()}, round(sum(ASH.values()), 1))
print(out.drop(columns="group").round(2).to_string(index=False))
print("recovery implied for rare earths:", {k: round(rr.loc[c, 'recovered_REE_kg'] * 1e3 / rr.loc[c, 'conc_REE_mgkg'], 3)
                                           for k, c in [("F", "fresh_fly_F"), ("C", "fresh_fly_C"), ("L", "legacy_all")]})
