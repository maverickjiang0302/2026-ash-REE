# 2026-ash-REE

Code and derived inputs for "Future rare-earth element supply from U.S. coal ash: availability, costs, and climate constraints" (Chen, Su and Jiang).

The scripts estimate how much rare-earth supply US fresh and legacy coal fly ash can give in 2025–2050, at what cost and emissions, and how that compares with using the ash in cement.

## Run

```
pip install -r requirements.txt
python 02_scenarios.py
python fig1_resource.py
python fig2_cases_demand_supply.py
python fig3_development_goals.py
python figS3_supply_demand_by_element.py
python figS4_technology_readiness.py
```

Each script reads `data/` and writes to `data/` or `figures/`. `01_legacy_class_grade.py` also needs the source data sets listed below, which are not redistributed here; its outputs (`data/v11_*.csv`) are included, so the other scripts run without it.

## Scripts

| Script | What it does |
|---|---|
| `01_legacy_class_grade.py` | Class (F or C) and cement-grade share of the fly ash in 803 US disposal units, from a mass balance of the ash each plant disposed of in 1973–2022; low, central and high cases |
| `02_scenarios.py` | Seven cases of cement use and NaOH roasting of fresh and legacy ash under two harvest ramps: cost, revenue, net CO2e, supply by element and reagent need, with low and high cost cases and a repeat with strong HCl leaching; the net-zero case; the supply goals and limits of Fig. 3; process cost and emissions per tonne and per kg |
| `fig1_resource.py` | Fig. 1: map of fresh and legacy ash, fresh ash by class and grade, rare-earth content, content against demand |
| `fig2_cases_demand_supply.py` | Fig. 2: recovery by tier, the seven cases, US demand under DOE trajectories A–D, supply as a share of demand, annual supply, reagent need against US output and consumption |
| `fig3_development_goals.py` | Fig. 3: share of magnet rare-earth demand met against net CO2e added for six supply scenarios (goals of 50 % and 100 % of demand; reagent need within 100 % and 50 % of US output; roasting capacity of 1 and 3 Mt a year) at three reagent levels, with the trade-off line over all capacities, a table of ash and reagent needs, and net cost |
| `figS3_supply_demand_by_element.py` | Supplementary Fig. 3: demand and supply of each of the 13 rare-earth items |
| `figS4_technology_readiness.py` | Supplementary Fig. 4: reported leaching efficiency against estimated technology readiness of 33 results |
| `allocation_scenarios/` | Earlier step of the same model: inputs by tier (`01_prepare_inputs.py`), the share-based and optimized allocation scenarios including the net-zero case (`02_scenarios_and_optimization.py`), Supplementary Figs. 1 and 2 and Supplementary Table 7. `01_prepare_inputs.py` reads outputs of the upstream supply model that are not included; its results are in `allocation_scenarios/data/` |

## Data in this repository

`data/v10_*.csv` are the model inputs by ash tier and year (ash available, element content, recovery, cost and net CO2e per tonne, US demand). `data/v11_*.csv` are written by the two numbered scripts. `data/lit/` holds values transcribed from the literature. `data/us_reagent_supply.csv` holds US output and consumption of NaOH and nitric acid with their sources, and `data/v11_roast_terms.csv` the cost and emission terms of roasting per tonne of ash. `data/cb_2023_us_county_20m.zip` is the US Census Bureau cartographic boundary file used for the map (public domain).

## Source data (not redistributed)

- Forms EIA-923 and EIA-860, read from the PUDL data release v2026.9.0 (Catalyst Cooperative)
- Coal purchase history of US power stations, 1973–2022 (Jin, Huang, Hower and Hsu-Kim 2025, Duke Research Data Repository)
- Coal ash stocks by state and rare-earth concentrations (Reedy et al. 2024, Int. J. Coal Sci. Technol. 11, 74)
- Coal Ash Rule Compliance Data, October 2022 (Earthjustice) and the EPA list of legacy surface impoundments (2024)
- DOE Critical Materials Assessment 2023 and USGS Mineral Commodity Summaries 2026

## Limits

The class and cement-grade shares of legacy ash are estimates from plant records, not measurements. Supply is the element mass dissolved from the ash; losses in separation and refining are not deducted. Costs are in 2024 US dollars and are not discounted.

## License

The code is released under the MIT License (see `LICENSE`). The derived data files are provided for reproducing the figures; the underlying data sets remain under the terms of their sources.
