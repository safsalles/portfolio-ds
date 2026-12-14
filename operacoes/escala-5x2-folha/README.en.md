# What ending Brazil's 6-day work week costs

*From a 44-hour to a 40-hour week: the payroll cost by sector, industry, firm size and state, with public data*

[Versão em português](README.md)

**The question:** Constitutional Amendment 141/2026 cuts Brazil's maximum work week from 44h to 42h on 16 Dec 2026 and to 40h on 16 Dec 2027, with no pay cut, and guarantees two rest days a week. How much does payroll rise, in which sectors, and who is on a 44h contract today?

**What the project shows:**
- Large public microdata (PNAD Contínua, RAIS and CAGED), tens of GB processed file by file.
- A cost model with explicit, tested assumptions.
- Checks against published studies.
- The same dashboard in Tableau and Power BI, in Portuguese and English.

![Power BI dashboard](docs/painel-setores-en.jpg)

> **Note:** "Vasco Politics" is a fictional company, used only as the dashboards' brand. The data is public and official. This is a scenario simulator, not a forecast. It shows the gross cost of fewer hours before any productivity, price or employment adjustment.

## Results

Extra cost per month for formal private and domestic workers, with payroll taxes, 13th salary and vacation:

<!-- RESULTADOS:INICIO -->
| | 42h (Dec 2026) | 40h (Dec 2027) |
|---|---:|---:|
| Hiring: extra R$ bn per month | 6.3 (3.1% of payroll) | 13.3 (6.5% of payroll) |
| Overtime: extra R$ bn per month | 11.1 (5.4% of payroll) | 23.3 (11.3% of payroll) |

- **Per year, at 40h:** from R$ 160 bn (hiring) to R$ 279 bn (overtime); hiring, 1.3% of 2025 GDP. CNI estimates R$ 178 to 267 bn.
- **Who is affected:** 31.3 million people on 44h contracts (78% of private formal jobs). Mechanical ceiling of jobs at 40h: 3.1 million.
- **Hourly pay:** R$ 14.31 on 44h contracts, against R$ 29.21 on shorter ones.
- **Firm size:** 8.4% increase in workplaces with 1 to 4 employees, 4.5% in those with 1,000 or more.
- **Industry:** in finance, IT and business services, from 1.7% (banking) to 8.6% (security). In retail and wholesale, the jobs needed for 40h equal 8 weeks of normal hiring (CAGED).
- **States:** São Paulo holds 34% of the reais, but has one of the lowest increases (5.8%).
- **World:** Brazil worked 1,994 hours per worker in 2023, against 2,364 in 1950 (Penn World Table).

| Sector | Increase at 40h, hiring | Extra R$ bn per month | Increase with overtime |
|---|---:|---:|---:|
| Agriculture | 9.3% | 0.53 | 16.2% |
| Construction | 9.2% | 0.85 | 16.0% |
| Retail and wholesale | 8.6% | 3.42 | 15.1% |
| Lodging and food | 8.6% | 0.50 | 15.1% |
| Industry | 7.0% | 3.80 | 12.2% |
| Transport | 6.9% | 0.93 | 12.1% |
| Other services | 5.1% | 0.22 | 8.9% |
| Finance, IT and business services | 4.6% | 2.13 | 8.1% |
| Domestic services | 4.2% | 0.14 | 7.3% |
| Education and health | 3.3% | 0.78 | 5.7% |

Checked against studies, same indicator:

| Indicator | Study | Ours |
|---|---:|---:|
| Ipea: hourly cost of formal jobs | 7.84% | 7.76% |
| Dieese: contracts above 40h | 75.0% | 80.6% |
| Unicamp/Cesit: work 40h | 35.5% | 35.5% |
| Unicamp/Cesit: work 44h | 20.7% | 20.8% |
<!-- RESULTADOS:FIM -->

Every number above comes from `scripts/atualizar_readme.py` and is checked by `tests/test_readme.py`.

## How the maths works

1. **Who is on a 44h contract:** contract hours for every active job in RAIS 2025, by CNAE division, legal form, Simples (the small-firm tax regime) and size. PNAD Contínua gives usual hours, domestic workers and the lower bound of the estimate. It covers 7 quarters, from 2025 to 2026.
2. **Two ways to cover the lost hours:** hire more people, so each hour costs `44/40 − 1 = 10%` more. Or pay overtime, at 50% plus weekly rest pay: `10% × 1.5 × 7/6 = 17.5%`.
3. **Payroll taxes by regime:** general, Simples, Simples annex IV, rural and domestic, with 13th salary, vacation and FGTS. The assumptions are in `config/premissas.yaml`.
4. **What the amendment already excludes:** graduates earning 2.5 times the social security cap or more (art. 8).
5. **Turnover:** CAGED data from September 2025 to August 2026 shows how many weeks of normal hiring the jobs needed for 40h equal.
6. **Checks:** against Ipea, Dieese, Unicamp/Cesit, CNI and FecomercioSP, using each study's own indicator.

## Limits

- **Not included:**
  - The second weekly rest day (art. 7, XV), which also applies to those already on 40h or less.
  - Hiring costs, benefits and payroll tax relief.
  - The rebalancing of government contracts (art. 9).
- **No second-order effects:** productivity, prices and employment are not modelled. The jobs figure is a mechanical ceiling: the lost hours divided by a 40h contract. It is not a hiring forecast.
- **A 44h contract is not the same as a 6-day schedule:** RAIS records contract hours, not the pattern of days.
- **Firm size:** this is the size of the workplace, not of the company. The art. 5 measures for small firms depend on a complementary law and are not included.
- **Informal workers:** excluded, because the amendment covers formal contracts.

## Dashboards

Tableau Public: [English](https://public.tableau.com/app/profile/sergio.salles/viz/VascoPolitics-WhatendingBrazils6-dayweekcosts/Sectors) · [Portuguese](https://public.tableau.com/app/profile/sergio.salles/viz/VascoPoltica-Quantocustaofimdaescala6x1/Setores)

Eight pages, the same in both tools:

- **Sectors:** ranking of the increase.
- **Your sector:** where the increase comes from.
- **Your industry:** CNAE divisions and turnover.
- **Who works 44h:** schooling, race, sex and pay.
- **Firm size:** size of the workplace.
- **States and countries:** where the increase weighs and how Brazil compares.
- **Your firm:** a simulator with headcount, hours, salary and tax regime.
- **Checks:** comparison with studies, with links.

| | Portuguese | English |
|---|---|---|
| Tableau | `tableau/vasco-trabalho-jornada.twb` | `tableau/vasco-labour-hours.twb` |
| Power BI | `powerbi/vasco-trabalho-jornada.pbip` | `powerbi/vasco-labour-hours.pbip` |

**Power BI:** set the `PastaDados` parameter (Transform data > Parameters) to this project's `powerbi/dados-pt` or `powerbi/dados-en` folder.

**Maps:** Tableau draws them with its built-in geography. In Power BI they are bars, because Power BI maps rely on an external service.

## How to reproduce

```
pip install -r requirements.txt
py src/rodar_tudo.py --baixar   # downloads and aggregates PNAD Contínua, RAIS, CAGED, SIDRA and OWID (hours; ~10 GB in transit)
py src/rodar_tudo.py            # rebuilds the cost, dashboards and README from data/processado
py -m pytest -q
```

The `data/` folder is not versioned. Without it, the tests that need the data are skipped, with instructions on how to get it.

## Sources

- **Law and data:**
  - EC 141/2026 (Planalto).
  - RAIS 2025 and Novo CAGED (Ministry of Labour and Employment).
  - PNAD Contínua and SIDRA table 5434 (IBGE).
  - Penn World Table, via Our World in Data.
- **Studies used in the checks:** Ipea (technical note on hours and schedules), Dieese, Unicamp/Cesit, CNI and FecomercioSP. The links are on the dashboards' Checks page.
