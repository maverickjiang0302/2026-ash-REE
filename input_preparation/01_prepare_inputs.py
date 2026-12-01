"""Step 1 (v10) - element-level inputs for the four-figure story.

Reads v08 outputs in 01_Data, the v09 prepared tables and the digitized literature tables in ./data/lit, and writes
to ./data:
  v10_content_g_per_t.csv     content of 13 REE items (La ... Lu, Y, Sc) per tonne of ash, by tier (2030 level)
  v10_content_factor_by_year.csv  content level by year relative to 2030, by tier (v09/v08 fleet and coal mix)
  v10_recovery.csv            element-specific recovery by route (NaOH roasting, strong HCl) and tier
  v10_ash_fresh_Mt.csv        fresh fly ash available per year by tier (planned retirements)
  v10_legacy_cohorts.csv      legacy CCR stock by the last year it can be harvested (v09)
  v10_harvest_cap.csv         national legacy harvest capacity K(t) (v08 ramp, v09)
  v10_demand_t.csv            US demand per element and year, DOE trajectories A-D and central
  v10_options.csv             absolute system cost (USD/t) and net CO2e (t/t) per tier, use and year

Element-specific recovery (only routes with element-level data):
  NaOH roasting  Taggart et al. 2018 SI Fig. S6A (1:1 NaOH, 450 C). Class F and legacy: measured values, mean of
                 the three Appalachian ashes (App-FA1, App-FA3, App-SA). Class C: the PRB ash reads above 100 % (total
                 digestion underestimates its content), so only its element pattern is used, normalised to its
                 content-weighted La-Lu mean and scaled to the v08 Class C central recovery (0.80).
  strong HCl     Swett et al. 2026a SI Table S8: Class F = feedstock M, Class C = feedstock S, legacy = mean of D
                 (ponded) and C (landfilled); values below 0.10 in C (La, Eu) are treated as analytical artefacts.
                 Gaps: Tb <- Dy of the same ash, Yb <- mean of Er and Lu, Y <- Dy (v08 D13 rule), Sc <- Nd (v08 rule).
Demand:
  Nd, Pr, Dy, Tb from the v08 DOE light/heavy split (A-D); Nd:Pr and Dy:Tb by world 2012 consumption (Binnemans 2018).
  Other lanthanides = US La-Lu demand minus the magnet elements, split by world 2012 consumption.
  Y and Sc held flat at the USGS 2021-2024 mean (v08 M13).
System accounting (absolute, against a reference in which all ash is disposed or left in place and cement is made
with clinker only):
  cement (SCM)   -r x 920 kg CO2e/t clinker + handling (fresh 5, harvested 60 kg/t); cost -100 USD/t sale - 50 USD/t
                 disposal avoided (fresh) or -100 + 45 USD/t beneficiation (harvested legacy)        [v08 m4/m6.yaml]
  extraction     v08 M18 ledger per tonne (incremental to business as usual) + the business-as-usual value of the
                 tier, so that diverting concrete-grade ash charges the cement credit it gives up exactly once.
  dispose/leave  0.
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PROC = ROOT / "01_Data" / "02_Processed"
RAW = ROOT / "01_Data" / "01_Raw"
V09 = ROOT / "02_Analysis_Code" / "SCM-REE_v09_DynamicOpt" / "data"
V11 = ROOT / "02_Analysis_Code" / "SCM-REE_v11_LegacyGrade" / "data"      # the data folder of this repository
LIT = HERE / "data" / "lit"
OUT = HERE / "data"
YEARS = list(range(2025, 2051))
EL = ["La", "Ce", "Pr", "Nd", "Sm", "Eu", "Gd", "Tb", "Dy", "Er", "HoLu", "Y", "Sc"]
LALU = EL[:11]
HOLU = ["Ho", "Tm", "Yb", "Lu"]

# ---------------------------------------------------------------- content per tonne of ash (g/t)
c = pd.read_csv(V09 / "ash_vs_demand_all_ree.csv", index_col=0).rename(index={"Ho+Tm+Yb+Lu": "HoLu"})
cont = c[["content_F_g_per_t", "content_C_g_per_t", "content_legacy_g_per_t"]]
cont.columns = ["F", "C", "legacy"]
rr = pd.read_csv(PROC / "SCM-REE_D03-D13_Processed_RouteResultsPerTonneAsh_v01.csv")
rr = rr[(rr.case == "central") & (rr.route == "alkali_roast")].set_index("ash_case")
cont.loc["Sc"] = [rr.loc["fresh_fly_F", "conc_Sc_mgkg"], rr.loc["fresh_fly_C", "conc_Sc_mgkg"],
                  rr.loc["legacy_all", "conc_Sc_mgkg"]]
cont = cont.loc[EL]

# share of Class C in the non-spec. tier, by ash mass, for the fleet of 2030 (v11_fresh_by_class.csv, written by
# 01_legacy_class_grade.py). The v09 tier recoveries (mild HCl 0.20 on F, 0.80 on C) give the share of the rare earths of the
# tier that is in Class C ash; it is lower because Class C ash holds less, and is printed as a check.
coef = pd.read_csv(V09 / "inputs_tier_route_year.csv")
c30 = coef[coef.year == 2030].set_index(["tier", "route"])
r_ns = c30.loc[("nonspec", "hcl_mild"), "rec_kg_per_t"] / (c30.loc[("nonspec", "alkali_roast"), "rec_kg_per_t"] / 0.8)
fC_ree = (r_ns - 0.2) / 0.6
f30 = pd.read_csv(V11 / "v11_fresh_by_class.csv", index_col=0).loc[2030]
fC = f30.C_nonspec_Mt / (f30.C_nonspec_Mt + f30.F_nonspec_Mt)
CLS = {"F_grade": {"F": 1.0}, "C_grade": {"C": 1.0}, "nonspec": {"F": 1 - fC, "C": fC}, "legacy": {"legacy": 1.0}}
content = pd.DataFrame({t: sum(w * cont[k] for k, w in m.items()) for t, m in CLS.items()})
content.index.name = "element"
content.to_csv(OUT / "v10_content_g_per_t.csv")
# year-to-year change in content: v09/v08 tier composition by boiler-year (fresh) and by remaining cohorts (legacy),
# read as the roasting yield per tonne of each tier relative to 2030 (recovery is constant, so the ratio is a content
# ratio). The 13-item pattern of each tier is kept; only its level changes with the fleet and coal mix.
_rk = coef[coef.route == "alkali_roast"].pivot_table(index="year", columns="tier", values="rec_kg_per_t").loc[YEARS]
factor = (_rk / _rk.loc[2030])[["F_grade", "C_grade", "nonspec", "legacy"]]
factor.index.name = "year"
factor.to_csv(OUT / "v10_content_factor_by_year.csv")

# ---------------------------------------------------------------- element-specific recovery
tg = pd.read_csv(LIT / "taggart2018_naoh_1to1_digitized.csv", index_col=0) / 100
tg["HoLu"] = tg[HOLU].mean(axis=1)


def norm(row, w):
    v = row[LALU]
    ok = v.notna()
    return row / (v[ok] * w[ok]).sum() * w[ok].sum()


APP = ["App-FA1", "App-FA3", "App-SA"]
roast_cls = {"F": tg.loc[APP].mean(), "legacy": tg.loc[APP].mean(),                 # measured, NaN skipped
             "C": 0.80 * norm(tg.loc["PRB-FA1"], cont.loc[LALU, "C"])}
s8 = pd.read_csv(RAW / "SCM-REE_D13_Swett2026a-SI-Extract" / "SCM-REE_D13_2026-10-17_Swett2026a-TableS8-LeachEfficiency.csv")
s8 = s8.pivot_table(index="element", columns="feedstock", values="fraction_extracted")


def swett(fs):
    v = s8[fs].copy()
    if fs == "C":
        v[v < 0.10] = np.nan                      # La 0.04, Eu 0.00 in the landfilled ash
    v["Tb"] = v.get("Tb", np.nan) if pd.notna(v.get("Tb", np.nan)) else v["Dy"]
    v["Yb"] = np.nanmean([v["Er"], v["Lu"]])
    v["HoLu"] = np.nanmean([v[e] for e in HOLU])
    v["Y"], v["Sc"] = v["Dy"], v["Nd"]
    return v.reindex(EL)


hcl = {"F": swett("M"), "C": swett("S"), "legacy": pd.concat([swett("D"), swett("C")], axis=1).mean(axis=1)}
rows = []
for cls in ["F", "C", "legacy"]:
    roast = roast_cls[cls].reindex(EL)
    for e in EL:
        rows.append({"route": "alkali_roast", "cls": cls, "element": e, "recovery": roast[e]})
        rows.append({"route": "hcl_strong", "cls": cls, "element": e, "recovery": hcl[cls][e]})
rec = pd.DataFrame(rows).pivot_table(index=["route", "element"], columns="cls", values="recovery")
recov = pd.DataFrame({t: sum(w * rec[k] for k, w in m.items()) for t, m in CLS.items()}, index=rec.index)
# a mass-weighted mix: recovery of the non-spec. tier weighted by the element mass from each class
for e in EL:
    for r in ["alkali_roast", "hcl_strong"]:
        m = {k: w * cont.loc[e, k] for k, w in CLS["nonspec"].items()}
        recov.loc[(r, e), "nonspec"] = sum(m[k] * rec.loc[(r, e), k] for k in m) / sum(m.values())
recov = recov.reset_index()
recov.to_csv(OUT / "v10_recovery.csv", index=False)

# ---------------------------------------------------------------- ash available
fresh = coef[coef.route == "alkali_roast"].pivot_table(index="year", columns="tier", values="ash_avail_Mt")
fresh = fresh[["F_grade", "C_grade", "nonspec"]].loc[YEARS]
fresh.to_csv(OUT / "v10_ash_fresh_Mt.csv")
pd.read_csv(V09 / "inputs_legacy_cohorts.csv").to_csv(OUT / "v10_legacy_cohorts.csv", index=False)
pd.read_csv(V09 / "inputs_harvest_cap.csv").to_csv(OUT / "v10_harvest_cap.csv", index=False)

# ---------------------------------------------------------------- demand per element
dem = pd.read_csv(V09 / "inputs_demand.csv").set_index("year").loc[YEARS]
us = pd.read_csv(PROC / "SCM-REE_D14-D16_Processed_USConsumption2021-2050_v01.csv")
us = us[us.year.isin(YEARS)]
bru = pd.read_csv(V09 / "demand_by_element_2012_Bru2015.csv").set_index("element").consumption_t_REO_2012
bru = bru.rename(index={"Ho+Tm+Yb+Lu": "HoLu"})
OTHER = ["La", "Ce", "Sm", "Eu", "Gd", "Er", "HoLu"]
w_oth = bru[OTHER] / bru[OTHER].sum()
nd_pr = bru["Nd"] / (bru["Nd"] + bru["Pr"])
dy_tb = bru["Dy"] / (bru["Dy"] + bru["Tb"])
drows = []
for s in ["A", "B", "C", "D", "central"]:
    ree = us[us.element_group == "REE"].set_index("year")[f"demand_{s}_t"]
    mag = us[us.element_group == "magnet_REE"].set_index("year")[f"demand_{s}_t"]
    if s == "central":
        light, heavy = dem.D_light_central_t, dem.D_heavy_central_t
    else:
        h = dem[f"heavy_to_light_{s}"]
        light = mag / (1 + h)
        heavy = mag - light
    oth = ree - mag
    for y in YEARS:
        d = {"Nd": light[y] * nd_pr, "Pr": light[y] * (1 - nd_pr), "Dy": heavy[y] * dy_tb, "Tb": heavy[y] * (1 - dy_tb)}
        d.update({e: oth[y] * w_oth[e] for e in OTHER})
        d["Y"] = us[(us.element_group == "Y") & (us.year == y)][f"demand_{s}_t"].iloc[0]
        d["Sc"] = us[(us.element_group == "Sc") & (us.year == y)][f"demand_{s}_t"].iloc[0]
        for e, v in d.items():
            drows.append({"scenario": s, "year": y, "element": e, "demand_t": v})
demand = pd.DataFrame(drows)
demand.to_csv(OUT / "v10_demand_t.csv", index=False)

# ---------------------------------------------------------------- absolute system cost and CO2e per tonne
R_SCM = {"F_grade": 0.9, "C_grade": 0.8, "legacy": 0.8}
CLINKER = 0.920
BAU = {"F_grade": (-150.0, -R_SCM["F_grade"] * CLINKER + 0.005),
       "C_grade": (-150.0, -R_SCM["C_grade"] * CLINKER + 0.005),
       "nonspec": (0.0, 0.0), "legacy": (0.0, 0.0)}
SCM_LEGACY = (-100.0 + 45.0, -R_SCM["legacy"] * CLINKER + 0.060)
orows = []
for y in YEARS:
    for t in ["F_grade", "C_grade", "nonspec", "legacy"]:
        if t in ("F_grade", "C_grade"):
            orows.append({"year": y, "tier": t, "use": "scm", "cost_usd_per_t": BAU[t][0], "co2e_t_per_t": BAU[t][1]})
        if t == "legacy":
            orows.append({"year": y, "tier": t, "use": "scm", "cost_usd_per_t": SCM_LEGACY[0],
                          "co2e_t_per_t": SCM_LEGACY[1]})
        orows.append({"year": y, "tier": t, "use": "dispose", "cost_usd_per_t": 0.0, "co2e_t_per_t": 0.0})
        for r in ["alkali_roast", "hcl_strong"]:
            k = coef[(coef.year == y) & (coef.tier == t) & (coef.route == r)].iloc[0]
            orows.append({"year": y, "tier": t, "use": r, "cost_usd_per_t": BAU[t][0] + k.sys_cost_usd_per_t,
                          "co2e_t_per_t": BAU[t][1] + k.net_co2e_t_per_t})
opts = pd.DataFrame(orows)
opts.to_csv(OUT / "v10_options.csv", index=False)

# ---------------------------------------------------------------- checks
lalu24 = (fresh.loc[2025] * content.loc[LALU, ["F_grade", "C_grade", "nonspec"]].sum()).sum()
_w = fC * cont.loc[LALU, "C"].sum() / (fC * cont.loc[LALU, "C"].sum() + (1 - fC) * cont.loc[LALU, "F"].sum())
print(f"Class C share of non-spec.: {fC:.3f} of the ash, {_w:.3f} of its La-Lu (v09 tier recoveries: {fC_ree:.3f}); "
      f"fresh La-Lu contained 2025 {lalu24:,.0f} t (M3 2024: 7,015 t)")
print("recovery (La-Lu content-weighted):")
for r in ["alkali_roast", "hcl_strong"]:
    x = recov[recov.route == r].set_index("element")
    print(" ", r, {t: round((x.loc[LALU, t] * content.loc[LALU, t]).sum() / content.loc[LALU, t].sum(), 3)
                   for t in CLS})
print(recov.round(2).to_string(index=False))
print(demand[demand.scenario == "central"].pivot_table(index="year", columns="element", values="demand_t")
      .loc[[2025, 2035, 2050], EL].round(0).to_string())
print(opts[opts.year == 2030].round(3).to_string(index=False))
