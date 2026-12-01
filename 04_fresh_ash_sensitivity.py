"""Step 4 - Sensitivity of the cases to the fresh fly ash total.

The bottom-up fly ash of 00_ash_supply.py is 7-14 % (mean 10 %) below the fly-ash dispositions that plants report in
EIA-923 Schedule 8A for 2015-2024 (./data/v00_backcast_schedule8a.csv). Here the fresh fly ash of every year is raised
so that the bottom-up total would match the reported one, and the six cases are run again. Concrete-grade ash is set
by the ACAA anchor and does not change, so all the added ash is non-specification ash.
Reads ./data/v00_backcast_schedule8a.csv and the inputs of 03_scenarios.py. Writes ./data/v11_fresh_ash_sensitivity.csv.
"""
import importlib.util
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("scenarios", HERE / "03_scenarios.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

back = pd.read_csv(HERE / "data" / "v00_backcast_schedule8a.csv", index_col=0)
gap = -back.difference_pct / 100                                   # share by which the bottom-up total is lower
GAPS = {"as modeled": 0.0, "smallest gap": gap.min(), "mean gap": gap.mean(), "largest gap": gap.max()}
fresh0 = m.fresh.copy()
rows = []
for name, g in GAPS.items():
    f = fresh0.copy()
    f["nonspec"] += (1 / (1 - g) - 1) * fresh0.sum(axis=1)
    m.fresh = f
    for c in m.CASES:
        s = m.summarise(m.run(c), c)
        rows.append({"fresh_ash": name, "gap_pct": 100 * g, "fresh_2025_Mt": f.loc[2025].sum(), "fresh_cum_Mt": f.sum().sum(), "case": c,
                     **{k: s[k] for k in ("net_cost_bn", "co2_Gt", "REE_kt", "magnet_kt", "roast_fresh_Mt", "roast_legacy_Mt", "cov_NdPr")},
                     **{k: s.get(k, float("nan")) for k in ("roast_peak_Mt", "NaOH_x_output", "HNO3_x_output")}})
m.fresh = fresh0
out = pd.DataFrame(rows)
out.round(4).to_csv(HERE / "data" / "v11_fresh_ash_sensitivity.csv", index=False)
pd.set_option("display.width", 250)
print(out.round(2).to_string(index=False))
ref = out[out.fresh_ash == "as modeled"].set_index("case")
for name in ("smallest gap", "mean gap", "largest gap"):
    d = out[out.fresh_ash == name].set_index("case")
    ch = (100 * (d[["net_cost_bn", "co2_Gt", "REE_kt", "roast_peak_Mt"]] / ref[["net_cost_bn", "co2_Gt", "REE_kt", "roast_peak_Mt"]] - 1)).round(1)
    print(f"\nchange in % with the {name} ({100 * GAPS[name]:.1f} %):\n{ch.to_string()}")
