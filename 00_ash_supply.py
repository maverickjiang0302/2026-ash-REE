"""Step 0 - U.S. coal fly ash supply: fresh ash by boiler 2008-2050 and legacy ash by disposal unit.

This script rebuilds, from the public source data, the ash quantities that the scenarios start from, and checks them
against the tables in ./data that the other scripts read.

Fresh fly ash
  1. Ash generated per boiler and year = coal burned (EIA-923 boiler fuel) x its ash content x (1 - unburned loss).
     The fly-ash part depends on the firing type of the boiler (EIA-860).
  2. Ash class from the main coal rank of the boiler-year (bituminous and waste coal: Class F; subbituminous and
     lignite: Class C; ASTM C618).
  3. Concrete-grade share of a plant-year = fly ash sold or used off site divided by fly ash generated (EIA-923
     Schedule 8A); zero for plants without sales in 2019-2024 and for fluidized-bed boilers. The shares are scaled by
     one national factor so that concrete-grade fresh fly ash in 2024 equals 10.5 Mt (ACAA survey total of 13.2 Mt
     used in concrete, less harvested and imported ash).
  4. Projection: every boiler keeps its 2022-2024 mean until its retirement year (planned or actual date in EIA-860;
     otherwise 60 years after its first operation), then drops to zero.
  5. Check: the bottom-up fly ash of 2015-2024 against the fly-ash dispositions that plants report in Schedule 8A.

Legacy fly ash
  6. The accessible fly-ash stock of each state (Reedy et al. 2024, Table S9) is spread over the state's coal-ash
     disposal units (Earthjustice 2022; EPA list of legacy surface impoundments 2024) in proportion to their reported
     volume, and multiplied by a harvestable fraction (0.5 for impoundments, 0.7 for landfills).
  7. Each unit gets the last year in which its ash can be harvested, from its closure method and status and the
     federal closure rules (40 CFR 257.102). Units are then grouped into cohorts by that year.

Reads (not redistributed; see README): the EIA-923 and EIA-860 tables of the PUDL data release v2026.9.0, the
Earthjustice Coal Ash Rule Compliance Data (October 2022), the EPA list of legacy surface impoundments (2024) and the
supplementary workbook of Reedy et al. (2024), all under 01_Data/03_Reference.
Writes ./data/v00_fresh_ash_by_boiler.csv, v00_fresh_ash_by_year.csv, v00_backcast_schedule8a.csv,
v00_legacy_units.csv and v00_legacy_cohorts.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REF = ROOT / "01_Data" / "03_Reference"
PUDL = REF / "SCM-REE_D03_PUDL-EIA"
EARTHJUSTICE = REF / "SCM-REE_D04_Earthjustice-CCRCompliance" / "CCRRuleCompliance-Oct2022.xlsx"
EPA_LEGACY = REF / "SCM-REE_D04_EPA-CCR-Universe" / "EPA-HQ-OLEM-2020-0107-1029_content.xlsx"
REEDY_SI = REF / "SCM-REE_D04_UTAustin-CoalAshInventory" / "40789_2024_710_MOESM2_ESM.xlsx"
D = HERE / "data"
YEARS = list(range(2025, 2051))
SHORT_TON = 0.90718474                                         # t per short ton (EIA masses are in short tons)

# ---------------------------------------------------------------- parameters
COAL = ["BIT", "SUB", "LIG", "RC", "WC", "PC"]                 # EIA energy source codes counted as coal
FIRING = {"DB": "pc", "TF": "pc", "WF": "pc", "VF": "pc", "CB": "cyclone", "SS": "stoker", "DS": "stoker", "OS": "stoker",
          "FB": "fbc", "CF": "fbc", "BF": "fbc"}               # EIA-860 firing type -> firing class
FLY_SHARE = {"pc": 0.80, "cyclone": 0.30, "stoker": 0.35, "fbc": 0.80, "default": 0.80}   # fly ash share of total ash
ASH_CLASS = {"BIT": "F", "SUB": "C", "LIG": "C", "RC": "F", "WC": "F", "PC": "F"}          # coal rank -> ash class
DISPOSITIONS = ["disposal_landfill", "disposal_offsite", "disposal_ponds", "sold", "stored_offsite", "stored_onsite",
                "used_offsite", "used_onsite"]                 # the dispositions of Schedule 8A
UNBURNED = 0.05                                                # share of the ash mass lost as unburned carbon
ANCHOR_2024_T = 10.5e6                                         # concrete-grade fresh fly ash in 2024, t
TECH_LIFE = 60                                                 # years of operation when EIA-860 gives no retirement date
HARVESTABLE = {"landfill": 0.7, "impoundment": 0.5}
LAST_YEAR = {"removal": 2050,                                  # closure by removal: the ash is excavated
             "in_place_closed": 2024,                          # already capped in place: not harvestable from 2025
             "in_place_closing": 2028,                         # notice of intent to close, or Part A or B unit
             "legacy_unit": 2037,                              # EPA legacy impoundments: closure started by 2032, plus 5 years
             "open_fallback": 2040}                            # open units without a plant retirement year
PLANT_LIFE_DATA_YEAR = 2022                                    # year of the remaining plant life in the Earthjustice data
COMPLETION = {"landfill": 1, "impoundment": 5}                 # years allowed to complete closure (40 CFR 257.102(f))
REMOVAL_SHARE_OF_MIXED = 0.5                                   # units closed partly by removal and partly in place


def pudl(name, columns=None):
    d = pd.read_parquet(PUDL / f"{name}.parquet", columns=columns)
    if "report_date" in d.columns:
        d["report_date"] = pd.to_datetime(d["report_date"].astype(str))
        d["year"] = d["report_date"].dt.year
    return d


# ---------------------------------------------------------------- 1-2  ash generated per boiler and year
def boiler_ash():
    bf = pudl("core_eia923__monthly_boiler_fuel")
    bf = bf[bf.energy_source_code.isin(COAL)].copy()
    bf["coal_t"] = bf.fuel_consumed_units.astype(float) * SHORT_TON
    bf = bf.dropna(subset=["coal_t"])
    bf["ash_t"] = bf.coal_t * bf.ash_content_pct.fillna(0) / 100.0
    g = (bf.groupby(["plant_id_eia", "boiler_id", "year"], as_index=False, observed=True)
         .agg(coal_t=("coal_t", "sum"), ash_t=("ash_t", "sum"), main_rank=("energy_source_code", lambda s: s.mode().iat[0])))
    g["ash_t"] *= 1.0 - UNBURNED
    bo = pudl("core_eia860__scd_boilers")
    col = next(c for c in ["firing_type_1", "boiler_type"] if c in bo.columns)
    latest = bo.sort_values("year").drop_duplicates(["plant_id_eia", "boiler_id"], keep="last")
    latest["firing_class"] = latest[col].map(FIRING).fillna("default")
    g = g.merge(latest[["plant_id_eia", "boiler_id", "firing_class"]], on=["plant_id_eia", "boiler_id"], how="left")
    g["firing_class"] = g.firing_class.fillna("default")
    g["ash_fly_t"] = g.ash_t * g.firing_class.map(FLY_SHARE).astype(float)
    g["ash_class"] = g.main_rank.astype(str).map(ASH_CLASS).fillna("F")
    return g


# ---------------------------------------------------------------- 3  concrete-grade share
def schedule_8a():
    """Fly-ash dispositions reported by plants, t per plant and year (long)."""
    d = pudl("_core_eia923__yearly_byproduct_disposition")
    d = d[(d.byproduct_units == "tons") & d.byproduct_description.astype(str).str.startswith("Fly ash")]
    cols = [f"{c}_units" for c in DISPOSITIONS]
    long = d.melt(id_vars=["plant_id_eia", "year"], value_vars=cols, var_name="disposition", value_name="t")
    long["t"] = long.t.astype(float) * SHORT_TON
    long["disposition"] = long.disposition.str.replace("_units", "", regex=False)
    return long.dropna(subset=["t"])


def grade_share(s8a):
    p = s8a.pivot_table(index=["plant_id_eia", "year"], columns="disposition", values="t", aggfunc="sum").fillna(0.0)
    total = p.sum(axis=1).clip(lower=0)
    sold = p["sold"] + p["used_offsite"]
    g = pd.DataFrame({"sold_t": sold, "g_raw": (sold / total.replace(0.0, np.nan)).clip(0, 1)}).reset_index()
    recent = g[g.year.between(2019, 2024)].groupby("plant_id_eia").sold_t.sum()
    g.loc[g.plant_id_eia.isin(recent[recent <= 0].index), "g_raw"] = 0.0
    return g


def calibrate(b):
    """One national factor on the plant shares so that concrete-grade fly ash in 2024 equals the anchor (bisection,
    because shares are capped at 1)."""
    d24 = b[b.year == 2024]
    total = lambda s: ((d24.g_raw * s).clip(0, 1) * d24.ash_fly_t).sum()
    lo, hi = 0.25, 8.0
    for _ in range(60):
        s = (lo + hi) / 2
        lo, hi = (s, hi) if total(s) < ANCHOR_2024_T else (lo, s)
    return s


# ---------------------------------------------------------------- 4  retirement year and projection
def retirement_year():
    g = pudl("core_eia860__scd_generators", ["plant_id_eia", "generator_id", "report_date", "operational_status",
                                             "generator_retirement_date", "planned_generator_retirement_date"])
    g = g[g.report_date == g.report_date.max()]
    e = pd.read_parquet(PUDL / "core_eia__entity_generators.parquet", columns=["plant_id_eia", "generator_id", "generator_operating_date"])
    g = g.merge(e, on=["plant_id_eia", "generator_id"], how="left")
    for c in ["generator_retirement_date", "planned_generator_retirement_date", "generator_operating_date"]:
        g[c] = pd.to_datetime(g[c].astype(str), errors="coerce")
    r = g.planned_generator_retirement_date.dt.year.fillna(g.generator_retirement_date.dt.year)
    r = r.fillna(g.generator_operating_date.dt.year + TECH_LIFE)
    g["retire_year"] = r.fillna(2051).clip(upper=2051)
    retired = g.operational_status == "retired"
    g.loc[retired, "retire_year"] = g.loc[retired, "generator_retirement_date"].dt.year.fillna(2024)
    a = pudl("core_eia860__assn_boiler_generator")
    a = a.sort_values("year").drop_duplicates(["plant_id_eia", "boiler_id", "generator_id"], keep="last")
    a = a.merge(g[["plant_id_eia", "generator_id", "retire_year"]], on=["plant_id_eia", "generator_id"], how="left")
    out = a.groupby(["plant_id_eia", "boiler_id"], as_index=False, observed=True).agg(retire_year=("retire_year", "max"))
    return out.fillna({"retire_year": 2051})


def fresh_ash():
    b = boiler_ash()
    b = b[b.year.between(2008, 2024)]
    s8a = schedule_8a()
    b = b.merge(grade_share(s8a)[["plant_id_eia", "year", "g_raw"]], on=["plant_id_eia", "year"], how="left")
    b["g_raw"] = pd.to_numeric(b.g_raw, errors="coerce").fillna(0.0)
    b.loc[b.firing_class == "fbc", "g_raw"] = 0.0
    scale = calibrate(b)
    b["ash_fly_grade_t"] = b.ash_fly_t * (b.g_raw * scale).clip(0, 1)
    # boilers: 2022-2024 mean, class of the last year with coal burn, retirement year
    k = ["plant_id_eia", "boiler_id"]
    base = b[b.year.between(2022, 2024)].groupby(k, observed=True)[["ash_fly_t", "ash_fly_grade_t", "ash_t"]].mean().reset_index()
    base = base[base.ash_t > 0]
    cls = b.sort_values("year").drop_duplicates(k, keep="last")[k + ["ash_class", "firing_class"]]
    base = base.merge(cls, on=k, how="left").merge(retirement_year(), on=k, how="left")
    base["retire_year"] = base.retire_year.fillna(2051).clip(lower=2025).astype(int)
    base["ash_fly_grade_t"] = base[["ash_fly_grade_t", "ash_fly_t"]].min(axis=1)
    # backcast against Schedule 8A
    rep = s8a[s8a.year.between(2015, 2024)].groupby("year").t.sum() / 1e6
    mod = b[b.year.between(2015, 2024)].groupby("year").ash_fly_t.sum() / 1e6
    back = pd.DataFrame({"model_Mt": mod, "schedule8a_Mt": rep})
    back["difference_pct"] = (back.model_Mt / back.schedule8a_Mt - 1) * 100
    return b, base, back, scale


def by_year(base):
    rows = []
    for y in YEARS:
        a = base[base.retire_year > y]
        f, c = a[a.ash_class == "F"], a[a.ash_class == "C"]
        rows.append({"year": y, "F_grade": f.ash_fly_grade_t.sum() / 1e6, "C_grade": c.ash_fly_grade_t.sum() / 1e6,
                     "nonspec": (a.ash_fly_t - a.ash_fly_grade_t).sum() / 1e6,
                     "nonspec_F": (f.ash_fly_t - f.ash_fly_grade_t).sum() / 1e6, "boilers": len(a)})
    return pd.DataFrame(rows).set_index("year")


# ---------------------------------------------------------------- 6-7  legacy ash by disposal unit
def kind(unit_type):
    return "landfill" if str(unit_type).strip().lower().startswith("landfill") else "impoundment"


def last_year(method, status, unit_type, life):
    m, s = str(method).strip().lower(), str(status).strip().lower()
    if m == "removal":
        return LAST_YEAR["removal"]
    if m == "in place":
        if s.startswith("closed"):
            return LAST_YEAR["in_place_closed"]
        if s.startswith("notice") or "part a" in s or "part b" in s:
            return LAST_YEAR["in_place_closing"]
    if pd.isna(life):                                          # still open: retirement of the plant plus the closure period
        return LAST_YEAR["open_fallback"]
    return PLANT_LIFE_DATA_YEAR + int(round(float(life))) + COMPLETION[kind(unit_type)]


def legacy_units():
    ej = pd.read_excel(EARTHJUSTICE, sheet_name="CCR RULE COMPLIANCE DATA")
    ej.columns = [str(c).strip() for c in ej.columns]
    vol = next(c for c in ej.columns if c.startswith("Total Volume"))
    u = pd.DataFrame({"plant": ej[ej.columns[0]], "unit": ej[ej.columns[1]], "unit_type": ej[ej.columns[2]].astype(str).str.strip(),
                      "state": ej["State"].astype(str).str.strip(), "lat": pd.to_numeric(ej["Lat"], errors="coerce"),
                      "lon": pd.to_numeric(ej["Long"], errors="coerce"), "volume_cy": pd.to_numeric(ej[vol], errors="coerce"),
                      "closure_status": ej["Closure Status"].astype(str).str.strip(),
                      "closure_method": ej["Proposed or Actual Closure Method"].astype(str).str.strip(),
                      "plant_life_y": pd.to_numeric(ej["Maximum Remaining Plant Life (estimated years)"], errors="coerce"),
                      "source": "Earthjustice 2022"})
    mixed = u.closure_method.str.lower().str.startswith("in place & removal")
    rem = u[mixed].assign(closure_method="Removal", volume_cy=lambda d: d.volume_cy * REMOVAL_SHARE_OF_MIXED)
    inp = u[mixed].assign(closure_method="In Place", volume_cy=lambda d: d.volume_cy * (1 - REMOVAL_SHARE_OF_MIXED))
    u = pd.concat([u[~mixed], rem, inp], ignore_index=True)
    lg = pd.read_excel(EPA_LEGACY)
    lg = pd.DataFrame({"plant": lg["Plant Name"], "unit": lg["Unit Name"], "unit_type": "Pond", "state": lg["State"].astype(str).str.strip(),
                       "lat": pd.to_numeric(lg["Latitude"], errors="coerce"), "lon": pd.to_numeric(lg["Longitude"], errors="coerce"),
                       "volume_cy": np.nan, "closure_status": "Legacy (2024 rule)", "closure_method": "Undetermined",
                       "source": "EPA 2024 legacy impoundments"})
    u = pd.concat([u, lg], ignore_index=True).dropna(subset=["lat", "lon"])
    u["last_year"] = [LAST_YEAR["legacy_unit"] if src.startswith("EPA") else last_year(m, s, t, life)
                      for m, s, t, life, src in zip(u.closure_method, u.closure_status, u.unit_type, u.plant_life_y, u.source)]
    u["volume_cy"] = u.volume_cy.fillna(u.groupby("state").volume_cy.transform("median")).fillna(u.volume_cy.median())
    u["harvestable_fraction"] = u.unit_type.map(lambda t: HARVESTABLE[kind(t)])
    st = pd.read_excel(REEDY_SI, sheet_name="Table S9", header=None, skiprows=5, usecols=[8, 14])
    st.columns = ["state", "accessible_fly_Mt"]
    st = st[st.state.astype(str).str.len() == 2].dropna()
    u = u.merge(st, on="state", how="inner")
    tot, n = u.groupby("state").volume_cy.transform("sum"), u.groupby("state").volume_cy.transform("size")
    share = np.where(tot > 0, u.volume_cy / tot.where(tot > 0, 1.0), 1.0 / n)   # no volumes in a state: equal split
    u["stock_all_Mt"] = u.accessible_fly_Mt * share
    u["stock_harvestable_Mt"] = u.stock_all_Mt * u.harvestable_fraction
    u.insert(0, "unit_id", ["ccr_%04d" % i for i in range(len(u))])
    return u.drop(columns=["accessible_fly_Mt"])


def cohorts(u):
    a = u[(u.last_year >= YEARS[0]) & (u.stock_harvestable_Mt > 0)]
    c = a.groupby(a.last_year.clip(upper=YEARS[-1])).stock_harvestable_Mt.sum().rename("stock_Mt").rename_axis("closure_year")
    return c.reset_index()


# ---------------------------------------------------------------- run and check
if __name__ == "__main__":
    b, base, back, scale = fresh_ash()
    yr = by_year(base)
    u = legacy_units()
    coh = cohorts(u)
    base.round(3).to_csv(D / "v00_fresh_ash_by_boiler.csv", index=False)
    yr.round(6).to_csv(D / "v00_fresh_ash_by_year.csv")
    back.round(3).to_csv(D / "v00_backcast_schedule8a.csv")
    u.round(6).to_csv(D / "v00_legacy_units.csv", index=False)
    coh.round(6).to_csv(D / "v00_legacy_cohorts.csv", index=False)

    print(f"fly ash 2024: {b[b.year == 2024].ash_fly_t.sum() / 1e6:.1f} Mt from {len(b[b.year == 2024])} boilers; "
          f"concrete grade {b[b.year == 2024].ash_fly_grade_t.sum() / 1e6:.2f} Mt (factor on plant shares {scale:.3f})")
    print(f"fresh fly ash, Mt: 2025 {yr.loc[2025, ['F_grade', 'C_grade', 'nonspec']].sum():.1f} | 2050 {yr.loc[2050, ['F_grade', 'C_grade', 'nonspec']].sum():.1f}")
    print(f"bottom-up fly ash against Schedule 8A, 2015-2024: {back.difference_pct.max():.0f} to {back.difference_pct.min():.0f} % "
          f"(mean {back.difference_pct.mean():.0f} %)")
    print(f"legacy units: {len(u)}; fly ash {u.stock_all_Mt.sum():,.0f} Mt, harvestable {u.stock_harvestable_Mt.sum():,.0f} Mt, "
          f"accessible from 2025 {coh.stock_Mt.sum():,.0f} Mt in {len(coh)} cohorts")
    # the tables that the scenarios read must be reproduced
    used = pd.read_csv(D / "v10_ash_fresh_Mt.csv", index_col=0)
    dev = (yr[used.columns] - used).abs().max().max()
    print(f"largest difference from data/v10_ash_fresh_Mt.csv: {dev:.2e} Mt")
    assert dev < 1e-6
    used = pd.read_csv(D / "v11_legacy_units.csv").set_index("unit_id")
    mine = u.set_index("unit_id")
    assert list(used.index) == list(mine.index) and (used.last_year == mine.last_year).all()
    dev = (used.stock_all_Mt - mine.stock_all_Mt).abs().max()
    print(f"largest difference from data/v11_legacy_units.csv: {dev:.2e} Mt")
    assert dev < 1e-4
