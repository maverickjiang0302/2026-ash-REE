# 2026-ash-REE

Code and derived inputs for "Future rare-earth element supply from U.S. coal ash: availability, costs, climate and capacity constraints" (Chen, Su and Jiang).

The scripts estimate how much rare-earth supply U.S. fresh and legacy coal fly ash can give in 2025–2050, at what cost and emissions, and how that compares with using the ash in cement. U.S. demand follows DOE trajectory A; trajectories B–D are sensitivity cases.

## Run

```
pip install -r requirements.txt
python 03_scenarios.py
python 04_fresh_ash_sensitivity.py
python fig1_resource.py
python fig2_cases_demand_supply.py
python fig3_development_goals.py
python figS1_technology_readiness.py
python figS2_reagent_floor.py
python figS3_demand_trajectories.py
python figS4_fresh_content_vs_demand.py
python figS5_supply_demand_by_element.py
```

Each script reads `data/` and writes to `data/` or `figures/`. `00_ash_supply.py`, `01_legacy_class_grade.py` and `02_reagent_floor.py` also need the source data sets listed below, which are not redistributed here; they expect them under `01_Data/03_Reference/` two folders above the scripts. Their outputs (`data/v00_*.csv`, `data/v11_*.csv`) are included, so the other scripts run without the source data. `04_fresh_ash_sensitivity.py` runs after `03_scenarios.py`.

## Scripts

| Script | What it does |
|---|---|
| `00_ash_supply.py` | Fresh fly ash by boiler for 2008–2024 from EIA fuel and ash records, its class and concrete-grade share, and its projection to 2050 under announced retirements; legacy fly ash in 803 disposal units with the last year each can be harvested. Checks the bottom-up fly ash against EIA-923 Schedule 8A and reproduces `data/v10_ash_fresh_Mt.csv` and the stocks and closure years of `data/v11_legacy_units.csv` |
| `01_legacy_class_grade.py` | Class (F or C) and cement-grade share of the fly ash in 803 US disposal units, from a mass balance of the ash each plant disposed of in 1973–2022; low, central and high cases |
| `02_reagent_floor.py` | Stoichiometric acid and alkali demand of the ash matrix by coal region, ash class and disposal unit, from the regional ash compositions of Jin et al. (2025) and each plant's coal history; gives the nitric acid doses of the scenarios (1.33 and 1.56 t per tonne of Class F and Class C ash) |
| `03_scenarios.py` | Six cases of cement use and NaOH roasting of fresh and legacy ash: cost, revenue, net CO2e, supply by element and reagent need, with low and high cost cases and a repeat with strong HCl leaching; the supply goals and limits of Fig. 3 under demand trajectories A–D at three reagent levels (without base wash, stoichiometric floor, 90 % below the floor); process cost and emissions per tonne and per kg; product revenue with the element-specific recoveries of the supply |
| `04_fresh_ash_sensitivity.py` | The six cases with fresh fly ash raised to the level that plants report in Schedule 8A (7–14 % above the bottom-up total), all added as non-specification ash |
| `fig1_resource.py` | Fig. 1: map of fresh and legacy ash, fresh ash by class and grade, rare-earth content with its multiple of 2025 demand |
| `fig2_cases_demand_supply.py` | Fig. 2: recovery by tier, the six cases, annual supply, Nd supply as a share of Nd demand, reagent need against U.S. output and consumption, and supply against demand by element and year for the four cases that roast ash |
| `fig3_development_goals.py` | Fig. 3: six supply scenarios (goals of 100 % and 50 % of demand; reagent need within 100 % and 50 % of U.S. output; roasting capacity of 3 and 1 Mt a year) at three reagent levels under trajectory A: demand met, ash and reagent needs, net CO2e added and net cost. Also writes Supplementary Fig. 6, the same for trajectories B–D |
| `figS1_technology_readiness.py` | Supplementary Fig. 1: reported leaching efficiency against estimated technology readiness of 33 results |
| `figS2_reagent_floor.py` | Supplementary Fig. 2: stoichiometric acid demand of the ash matrix by coal region and for legacy ash of each class |
| `figS3_demand_trajectories.py` | Supplementary Fig. 3: U.S. rare-earth demand under DOE trajectories A–D, with the shares of Nd, Pr, Dy and Tb in 2025 and 2050 |
| `figS4_fresh_content_vs_demand.py` | Supplementary Fig. 4: rare-earth content of fresh ash divided by demand, by element and year |
| `figS5_supply_demand_by_element.py` | Supplementary Fig. 5: demand and supply of each of the 13 rare-earth items |
| `input_preparation/` | Earlier step of the same model: inputs by tier (`01_prepare_inputs.py`) and an earlier product revenue table at a flat 80 % recovery (`tabS6_revenue_breakdown.py`; Supplementary Table 6 now comes from `03_scenarios.py`, `data/v11_revenue_breakdown.csv`). Both read outputs of an earlier version of the per-tonne cost and emission model that are not included; their results are in `input_preparation/data/` |

## Data in this repository

`data/v10_*.csv` are the model inputs by ash tier and year (ash available, element content, recovery, cost and net CO2e per tonne, US demand). `data/v00_*.csv` are written by `00_ash_supply.py` (ash by boiler and year, the check against Schedule 8A, legacy units and cohorts) and `data/v11_*.csv` by the other numbered scripts. `data/lit/` holds values transcribed from the literature. `data/us_reagent_supply.csv` holds U.S. output and consumption of NaOH and nitric acid with their sources, and `data/v11_roast_terms.csv` the cost and emission terms of roasting per tonne of ash. `data/cb_2023_us_county_20m.zip` is the U.S. Census Bureau cartographic boundary file used for the map (public domain).

## Source data (not redistributed)

- Forms EIA-923 and EIA-860, read from the PUDL data release v2026.9.0 (Catalyst Cooperative)
- Coal purchase history of U.S. power stations, 1973–2022 (Jin, Huang, Hower and Hsu-Kim 2025, Duke Research Data Repository)
- Coal ash stocks by state and rare-earth concentrations (Reedy et al. 2024, Int. J. Coal Sci. Technol. 11, 74)
- Coal Ash Rule Compliance Data, October 2022 (Earthjustice) and the EPA list of legacy surface impoundments (2024)
- DOE Critical Materials Assessment 2023 and USGS Mineral Commodity Summaries 2026

## Limits

The class and cement-grade shares of legacy ash are estimates from plant records, not measurements. Supply is the element mass dissolved from the ash; losses in separation and refining are not deducted. Costs are in 2024 US dollars and are not discounted.

## License

The code is released under the MIT License (see `LICENSE`). The derived data files are provided for reproducing the figures; the underlying data sets remain under the terms of their sources.
