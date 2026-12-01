"""Step 2 (v11) - stoichiometric reagent demand of the ash matrix, by coal region, ash class and disposal unit.

Major-oxide composition of ash by coal region: Jin et al. 2025 (Environ. Sci. Technol. 59, 4989), SI Table S6a (Bayesian
regression coefficients, wt % oxide), transcribed in data/lit/jin2025_region_oxides.csv. As in that study, the composition
of the ash of a plant is the mix of the regional compositions weighted by the ash mass that each region supplied
(coal purchased x ash content, 1973-2022, from the coal supply data set of the same authors). The mix is taken linearly in
wt %.

Regions without a coefficient are mapped to the nearest one where the coals are similar (Southern Appalachian -> Central
Appalachian; San Juan River and Southwestern Utah -> Uinta; Hams Fork -> Green River; Bighorn Basin -> Powder River). The
lignite regions (Texas, Fort Union, Mississippi) and the remaining small regions have no analogue: they are left out and
the mix is renormalized (main case), or the lignites are given the Powder River composition (sensitivity case).

Class: ash from bituminous coal is Class F, ash from subbituminous coal and lignite is Class C, as in 01_legacy_class_grade.py.

Acid demand, kmol of H+ per tonne of ash, if the phase dissolves completely (silica and titania consume none):
  bases   2 per mol of CaO, MgO, Na2O and K2O
  iron    6 per mol of Fe2O3
  alumina 6 per mol of Al2O3
After NaOH roasting the sodium added also consumes acid unless it is washed out first: 25.0 kmol per tonne at 1 t of NaOH
per tonne of ash; at least the sodium bound to aluminium (Na:Al = 1) stays in the solid.
Alkali demand of roasting, kmol of NaOH per tonne of ash:
  low     Na:Al = 1 (sodium aluminosilicate, NaAlSiO4)
  high    all alumina to NaAlO2 and all silica to Na2SiO3
These are demands at complete dissolution or conversion; they scale with the fraction of the matrix that reacts. Calcium
present as sulfate, and unburned carbon, are not separated.

The stock-weighted values for legacy Class F and Class C ash (main case, all fly ash in the units) set the nitric acid doses
of 03_scenarios.py.

Outputs (./data): v11_reagent_floor_regions.csv, v11_reagent_floor_units.csv, v11_reagent_floor_summary.csv.
Run: python 02_reagent_floor.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
D = HERE / "data"
REF = ROOT / "01_Data" / "03_Reference"
M = {"SiO2": 60.084, "Al2O3": 101.961, "Fe2O3": 159.688, "CaO": 56.077, "MgO": 40.304, "Na2O": 61.979, "K2O": 94.196, "TiO2": 79.866}
M_NAOH, M_HNO3, M_H2SO4_PER_H = 39.997, 63.013, 49.04
NAOH_T = 1.0                                      # NaOH roasted with the ash, t per t of ash
ANALOG = {"CENTRAL APPALACHIAN": "CENTRAL APPALACHIAN", "SOUTHERN APPALACHIAN": "CENTRAL APPALACHIAN", "NORTHERN APPALACHIAN": "NORTHERN APPALACHIAN",
          "EASTERN": "EASTERN", "POWDER RIVER": "POWDER RIVER", "BIGHORN BASIN": "POWDER RIVER", "GREEN RIVER": "GREEN RIVER",
          "HAMS FORK": "GREEN RIVER", "UINTA": "UINTA", "SAN JUAN RIVER": "UINTA", "SOUTHWESTERN UTAH": "UINTA"}
LIGNITE = ["TEXAS", "FORT UNION", "MISSISSIPPI"]
RANK_CLASS = {"BIT": "F", "WC": "F", "SUB": "C", "LIG": "C"}
OX = list(M)


def demand(c):
    """Acid and alkali demand (kmol per tonne of ash) from a table of wt % oxides."""
    mol = pd.DataFrame({o: 10 * c[o] / M[o] for o in OX})          # kmol of oxide per tonne of ash
    out = pd.DataFrame(index=c.index)
    out["H_bases"] = 2 * mol[["CaO", "MgO", "Na2O", "K2O"]].sum(axis=1)
    out["H_iron"] = 6 * mol.Fe2O3
    out["H_alumina"] = 6 * mol.Al2O3
    out["H_total"] = out.H_bases + out.H_iron + out.H_alumina
    out["H_roast_no_wash"] = out.H_total + 1e3 * NAOH_T / M_NAOH
    out["H_roast_washed"] = out.H_total + 2 * mol.Al2O3
    out["NaOH_low"] = 2 * mol.Al2O3
    out["NaOH_high"] = 2 * mol.Al2O3 + 2 * mol.SiO2
    for k in ("H_bases", "H_iron", "H_alumina", "H_total", "H_roast_no_wash", "H_roast_washed"):
        out[k.replace("H_", "HNO3_t_")] = out[k] * M_HNO3 / 1e3
    out["H2SO4_t_total"] = out.H_total * M_H2SO4_PER_H / 1e3
    out["NaOH_t_low"] = out.NaOH_low * M_NAOH / 1e3
    out["NaOH_t_high"] = out.NaOH_high * M_NAOH / 1e3
    return out


def wq(v, w, q):
    """Weighted quantile."""
    o = np.argsort(v.values)
    cw = np.cumsum(w.values[o]) / w.sum()
    return float(v.values[o][np.searchsorted(cw, q)])


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    beta = pd.read_csv(D / "lit" / "jin2025_region_oxides.csv", index_col=0)[OX]
    reg = pd.concat([beta, demand(beta)], axis=1)
    reg.round(3).to_csv(D / "v11_reagent_floor_regions.csv")
    print(reg[["Al2O3", "Fe2O3", "CaO", "H_bases", "H_iron", "H_alumina", "H_total", "HNO3_t_total", "HNO3_t_roast_washed", "HNO3_t_roast_no_wash",
               "NaOH_t_low", "NaOH_t_high"]].round(2).to_string())

    # ash supplied to each plant by region and class, 1973-2022
    d = pd.read_csv(REF / "SCM-REE_D10_Duke-RDR-CoalSupply" / "CoalSupplyDataset.csv",
                    usecols=["PlantId", "Quantity", "EnergyType", "AveAsh", "CoalmineRegion"], low_memory=False)
    d = d[d.EnergyType.isin(RANK_CLASS)].copy()
    d["cls"] = d.EnergyType.map(RANK_CLASS)
    d["ash"] = d.Quantity * d.AveAsh.fillna(d.groupby("PlantId").AveAsh.transform("mean")) / 100
    d = d[d.ash > 0]
    tot = d.groupby("cls").ash.sum()
    res = {}
    for case in ("main", "lignite_as_PRB"):
        mp = dict(ANALOG, **({r: "POWDER RIVER" for r in LIGNITE} if case == "lignite_as_PRB" else {}))
        g = d.assign(region=d.CoalmineRegion.map(mp)).dropna(subset=["region"])
        cover = g.groupby("cls").ash.sum() / tot
        x = g.groupby(["PlantId", "cls", "region"]).ash.sum().unstack(fill_value=0.0)
        cov_p = x.sum(axis=1) / d.groupby(["PlantId", "cls"]).ash.sum().reindex(x.index)
        x = x.div(x.sum(axis=1), axis=0)[beta.index]
        comp = x @ beta                                            # wt % oxides by plant and class
        nat = (g.groupby(["cls", "region"]).ash.sum().unstack(fill_value=0.0)).pipe(lambda t: t.div(t.sum(axis=1), axis=0))[beta.index] @ beta
        res[case] = (comp, cov_p, nat, cover)
        print(f"\n[{case}] share of the ash covered by a regional composition:", cover.round(3).to_dict())
        print(pd.concat([nat, demand(nat)[["H_total", "HNO3_t_total", "HNO3_t_roast_washed", "HNO3_t_roast_no_wash", "NaOH_t_low", "NaOH_t_high"]]],
                        axis=1).round(2).to_string())

    # legacy disposal units
    u = pd.read_csv(D / "v11_legacy_units.csv")
    rows = []
    for case, (comp, cov_p, nat, _) in res.items():
        for cls in "FC":
            w_all = u.stock_all_Mt * (u.share_C if cls == "C" else 1 - u.share_C)
            w_harv = u.stock_harv_Mt * (u.share_C if cls == "C" else 1 - u.share_C)
            idx = pd.MultiIndex.from_arrays([u.plant_id_eia, [cls] * len(u)])
            c = comp.reindex(idx)
            own = c.SiO2.notna().values & (cov_p.reindex(idx).fillna(0).values >= 0.5)       # at least half of the ash from regions with a composition
            c = c.where(pd.Series(own, index=c.index), axis=0).fillna(nat.loc[cls])
            c.index = u.index
            dm = demand(c)
            t = pd.concat([u[["unit_id", "plant_id_eia", "state", "unit_type"]], c.round(2), dm.round(3)], axis=1)
            t = t.assign(case=case, ash_class=cls, stock_all_Mt=w_all, stock_harv_Mt=w_harv, own_mix=own)
            rows.append(t[t.stock_all_Mt > 0])
    units = pd.concat(rows, ignore_index=True)
    units.round(4).to_csv(D / "v11_reagent_floor_units.csv", index=False)
    summ = []
    for (case, cls), t in list(units.groupby(["case", "ash_class"])) + [((c_, "all"), units[units.case == c_]) for c_ in res]:
        for basis in ("stock_all_Mt", "stock_harv_Mt"):
            w = t[basis]
            r = {"case": case, "ash_class": cls, "basis": basis, "stock_Mt": w.sum(), "own_mix_share": (w * t.own_mix).sum() / w.sum()}
            for k in ("Al2O3", "Fe2O3", "CaO", "H_total", "HNO3_t_total", "HNO3_t_roast_washed", "HNO3_t_roast_no_wash", "H2SO4_t_total", "NaOH_t_low", "NaOH_t_high"):
                r[k] = (w * t[k]).sum() / w.sum()
                if k in ("H_total", "HNO3_t_total", "NaOH_t_high"):
                    r[k + "_p10"], r[k + "_p90"] = wq(t[k], w, 0.1), wq(t[k], w, 0.9)
            summ.append(r)
    summ = pd.DataFrame(summ)
    summ.round(3).to_csv(D / "v11_reagent_floor_summary.csv", index=False)
    cols = ["case", "ash_class", "basis", "stock_Mt", "own_mix_share", "Al2O3", "Fe2O3", "CaO", "H_total", "HNO3_t_total", "HNO3_t_total_p10", "HNO3_t_total_p90",
            "HNO3_t_roast_washed", "HNO3_t_roast_no_wash", "NaOH_t_low", "NaOH_t_high"]
    print("\nlegacy units, stock-weighted:")
    print(summ[cols].round(2).to_string(index=False))
