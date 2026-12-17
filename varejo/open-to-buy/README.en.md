# Open to buy: demand forecasting and price elasticity

*Read in: [Português](README.md)*

![Dashboard: how much is left to buy over the next 3 months](docs/dashboard-1-summary.jpg)

**Dashboard:** [open on Tableau Public](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMarkets-Howmuchtobuyopentobuy/Summary) ([in Portuguese](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMercados-Quantocompraropentobuy/Resumo)) · [what each page answers](#dashboard)

**The question:** how much should be bought, by category and by month, to cover forecast sales without overstocking? Open to buy (OTB) is the purchasing budget left after subtracting the stock already on hand and the orders already on the way. It only makes sense if the demand forecast and the way sales react to price (elasticity) come from real data.

**Where it stands.** All 4 steps are done: **demand forecasting**, **price elasticity**, **open to buy** with scenarios and the **monthly cycle**. There is also a 5-page dashboard in Power BI and Tableau. This README only holds what the script reproduces and the test checks.

> **What is real and what is an assumption.** Daily sales and prices are **real** (M5 data, Walmart, 10 stores in the US). M5 **has no stock, cost, orders or lead times**. In step 3 those items are assumptions written down here, with a sensitivity analysis. No stock or margin figure describes a real operation.

## Data

M5 Forecasting (Walmart, CC BY 4.0): 7 departments, 63 months, all complete (2011-02 to 2016-04), 65.8 million units and US$ 188.2 million in revenue (units × the week's price, summed over the 10 stores). Revenue uses full months only; the partial first and last months are left out.

## Step 1: demand forecasting

Monthly unit forecast by department, 1, 2 and 3 months ahead (the horizon of a purchase order). Validation is **rolling origin**: each month, starting from 36 months of history, the model sees only the past and forecasts the next 3 months. That is 525 forecasts per model.

The metric is **WAPE** (summed absolute error ÷ summed sales). **Bias** is forecast minus actual, over actual: positive means the model forecasts too much, that is, it would overbuy.

| Model | WAPE | Bias |
|---|---|---|
| `nivel_x_sazonal` | 5.4% | -1.7% |
| `media_3m` | 7.2% | -1.8% |
| `sazonal_ingenuo` | 9.7% | -3.8% |
| `sazonal_com_crescimento` | 9.8% | -0.8% |
| `regressao_log` | 14.1% | +10.7% |

Model names are in Portuguese in the code: `nivel_x_sazonal` is recent level × seasonal index, `media_3m` is the 3-month average, `sazonal_ingenuo` is the seasonal naive (repeat the same month of last year), `sazonal_com_crescimento` is seasonal naive scaled by last year's growth, and `regressao_log` is a log regression on trend and month.

`nivel_x_sazonal` removes seasonality from the last 3 months (each calendar month's index comes from the ratio to the 12-month moving average), computes the recent level, and puts back the index of the forecast month.

**Selection rule, set before running:** the model with the lowest WAPE wins, provided it beats the seasonal naive (repeat the same month of last year) by at least 1 percentage point; otherwise the naive stays. Result: `nivel_x_sazonal`, which wins by 4.3 percentage points.

**Transparency about the order.** The first run had 4 models and the 3-month average won (7.2%), with no seasonal model ahead. Because it is flat and does not anticipate peaks, I added `nivel_x_sazonal` after seeing that result. That counts as one extra candidate added after the first run; the selection rule did not change.

Error of `nivel_x_sazonal` by horizon and by department:

| Horizon (months) | WAPE |
|---|---|
| 1 | 4.9% |
| 2 | 5.4% |
| 3 | 6.0% |

| Department | WAPE |
|---|---|
| `FOODS_1` | 5.5% |
| `FOODS_2` | 7.9% |
| `FOODS_3` | 4.7% |
| `HOBBIES_1` | 6.6% |
| `HOBBIES_2` | 12.9% |
| `HOUSEHOLD_1` | 5.1% |
| `HOUSEHOLD_2` | 4.1% |

**What this means, with caveats:**
- Repeating the same month of last year (9.7%) loses to the simple 3-month average (7.2%), and combining the two (recent level × seasonal index) is best (5.4%). The reading is that seasonality helps, but only when applied on top of the recent level. It is a result of this dataset, not a conclusion about retail in general.
- The model that fits trend and month over the whole history (`regressao_log`) carries the past trend forward and over-forecasts (+10.7%): in an OTB, that means over-buying.
- The chosen model under-forecasts on average (bias of -1.7%): in an OTB, that points to a stock-out risk, not to overstock.
- `HOBBIES_2` is a small department (0.8% of units) and has the largest error: 12.9%.

## Step 1b: what about machine learning?

There is a lot of appetite for machine learning on everything, and sometimes there is a better path. Instead of assuming, I tested it: with the data we have (7 series of 63 months), does an ML model forecast better than `nivel_x_sazonal`?

**Protocol, fixed before running.** Same rolling-origin backtest, same 525 forecasts per model, same metric. Two ML models (`gbm_global`, gradient boosting; `floresta_global`, random forest), each **global**, trained on the 7 departments together (the fairest chance ML has with so few points) and refit at every origin using only the past. Features are on the department's level scale: sales of the last 3 months, sales of the same month last year, and month of the year. **Fixed hyperparameters**, not tuned on the test data: tuning on 63 points would leak the test. Switching would only be worth it if ML beat the best statistical model by at least 1 percentage point, the same rule as before.

| Model | WAPE | Bias | Difference from `nivel_x_sazonal` |
|---|---|---|---|
| `nivel_x_sazonal` | 5.4% | -1.7% | reference |
| `gbm_global` | 6.3% | +0.6% | +0.9 pp |
| `floresta_global` | 6.4% | +0.6% | +1.0 pp |

**Result: ML is not worth the switch.** Both are about 1 percentage point worse (0.9 and 1.0). `gbm_global` only beats `nivel_x_sazonal` in 2 of the 7 departments, and its error is worse at all three horizons (5.8%/6.5%/6.7% against 4.9%/5.4%/6.0%).

**What this means, with caveats:**
- ML is **not a bad model here**: it beats the seasonal naive by 3.4 percentage points and the 3-month average. It just does not beat a simple statistical model that already carries seasonality and the recent level as built-in structure.
- With 63 points per series, ML has to **learn from scratch** what the statistical model gets for free (that yearly seasonality exists and that the recent level matters). This is the most likely reason, but no dedicated experiment isolated it.
- The gap to `nivel_x_sazonal` **narrowed with more history**: 1.2 pp in the first half of the origins and 0.6 pp in the second (`gbm_global`; 1.2 and 0.7 for the forest). This fits the idea that data size is the limit, but it **does not prove** ML would overtake the statistical model with more data.
- ML wins in a different setting: forecasting at **item × store × day** level, with tens of thousands of series and features such as price and events, as in the M5 competition. Here the OTB decision unit is department by month, and at that level the simple model is better and easier to explain.
- This test covers **forecasting**. Since ML did not pass the rule, I did not run the ML models through the OTB backtest.

## Step 2: price elasticity

**The question:** if the price of a product group goes up 1%, by how many percent does the quantity sold change? A value of -0.5 means quantity drops about 0.5% (**inelastic** demand); below -1, quantity falls by more than the price rises (**elastic** demand).

**How it was estimated.** Regression of the log of the week's units on the log of the week's price, on 5,089,796 observations (item × store × week) from 3,049 items. Each store-item is compared with itself (series fixed effect), and a state × week effect absorbs calendar, holidays and SNAP, which varies by state. Standard errors are clustered by item, because the 10 stores of the same item are not independent.

**Rules set before running:**
- **Main** specification: weeks with at least 1 unit sold (a week with zero sales cannot enter the log).
- **Robustness**: weeks with at least 5 units. On slow-moving items, dropping zero-sales weeks pulls the estimate toward zero; robustness tests that.
- **Class:** elastic if the 95% confidence interval lies entirely below -1; inelastic if it lies entirely between -1 and 0; no evidence otherwise.

By department:

| Group | Main | 95% CI | Robustness | Class |
|---|---|---|---|---|
| `FOODS_1` | -0.85 | -1.16 to -0.55 | -1.14 | no evidence |
| `FOODS_2` | -0.34 | -0.46 to -0.23 | -0.68 | inelastic |
| `FOODS_3` | -0.46 | -0.62 to -0.31 | -0.78 | inelastic |
| `HOBBIES_1` | -0.53 | -0.73 to -0.33 | -0.62 | inelastic |
| `HOBBIES_2` | -0.34 | -0.49 to -0.19 | -0.27 | inelastic |
| `HOUSEHOLD_1` | -0.31 | -0.48 to -0.13 | -0.42 | inelastic |
| `HOUSEHOLD_2` | -0.43 | -0.56 to -0.29 | -0.41 | inelastic |

By category (sum of departments):

| Group | Main | 95% CI | Robustness | Class |
|---|---|---|---|---|
| `FOODS` | -0.48 | -0.59 to -0.37 | -0.78 | inelastic |
| `HOBBIES` | -0.45 | -0.58 to -0.32 | -0.54 | inelastic |
| `HOUSEHOLD` | -0.36 | -0.47 to -0.24 | -0.40 | inelastic |

**What this means, with caveats:**
- Only `FOODS_1` is inconclusive: its interval crosses -1, so we cannot say whether it is elastic or inelastic. In every other group the whole interval lies between -1 and 0.
- The class holds under robustness in 10 of 10 groups, but **the value changes with the filter** (for example, `FOODS_2` goes from -0.34 to -0.68). For the OTB, use the range between the two columns, not a single value.
- Inelastic demand means a promotion tends to bring less volume than the discount costs: a price cut tends to reduce the group's revenue.
- **What the data does not allow:** M5 does not say which weeks have a promotion, display or flyer, so the measured effect mixes price with whatever usually moves with it. There is no instrument or experiment: it is observed association, not a proven causal effect. The price is the week's (not each day's) and may carry measurement error, which tends to pull the estimate toward zero. The result is short-term (a week) and does not separate customers stockpiling.
- The estimate is per group, not per item.

## Step 3: open to buy

**What OTB computes.** For each department and month, how much to buy: the month's forecast sales, plus the stock we want at month end (the **coverage**, in months of next month's sales), minus the stock we will have at the start of the month (today's stock plus open orders, minus the forecast sales until then).

> **Everything that is not demand is an assumption.** M5 has no stock, cost, open orders or lead times. The values below are simulated and apply only to this analysis; none of them describes a real operation.

| Assumption | Value |
|---|---|
| Required service level | 98% of demand served |
| Lead time between deciding and receiving | 1 month |
| Gross margin on price | `FOODS` 25%, `HOUSEHOLD` 30%, `HOBBIES` 35% |
| Opening stock and open orders | coverage × average of the last 3 months; normal replenishment |
| Product cost | price × (1 − margin) |

**Coverage is not guessed.** For each forecast, the backtest looks for the **smallest coverage that still serves 98% of real demand**, month by month, from month 36 of the series, deciding with the past only. A better forecast needs less coverage, that is, less capital tied up. The "oracle" is a perfect forecast, which needs zero coverage by construction; it is the floor.

| Forecast | Coverage needed (months) | Stock-outs | Average capital tied up (US$ thousand) | Depts not reaching 98% |
|---|---|---|---|---|
| `nivel_x_sazonal` | 0.07 | 1.91% | 173 | 0 |
| `media_3m` | 0.11 | 1.91% | 259 | 1 |
| `sazonal_ingenuo` | 0.19 | 1.95% | 339 | 1 |
| `sazonal_com_crescimento` | 0.16 | 1.94% | 435 | 0 |
| `regressao_log` | 0.04 | 0.59% | 603 | 0 |
| `oraculo` | 0.00 | 0.00% | 0 | 0 |

**Result.** The model chosen in step 1 (`nivel_x_sazonal`) is the one that needs the least capital among the real forecasts: 173 thousand, against 259 thousand for the 3-month average. It wins in 9 of 9 sensitivity scenarios (lead time of 0, 1 and 2 months × service level of 95%, 98% and 99%). Watch `regressao_log`: it needs little coverage because it **over-forecasts** (+10.7% bias), and that is why it ties up the most capital. Coverage alone is misleading; capital tied up is the measure that counts.

Where 98% was not reached (right-hand column), coverage hit 1 month and there were still stock-outs in one department: `HOBBIES_2`, with `media_3m` and `sazonal_ingenuo`.

Coverage needed by `nivel_x_sazonal`, by department:

| Department | Coverage (months) |
|---|---|
| `FOODS_1` | 0.07 |
| `FOODS_2` | 0.19 |
| `FOODS_3` | 0.04 |
| `HOBBIES_1` | 0.05 |
| `HOBBIES_2` | 0.43 |
| `HOUSEHOLD_1` | 0.05 |
| `HOUSEHOLD_2` | 0.04 |

### Purchase plan for the next 3 months

With the `nivel_x_sazonal` forecast up to 2016-04 and the coverage above, the OTB of the orders arriving in 2016-06, 2016-07, 2016-08 is, in US$ thousand at cost:

| Departamento | 2016-06 | 2016-07 | 2016-08 |
|---|---|---|---|
| `FOODS_1` | 201 | 205 | 199 |
| `FOODS_2` | 438 | 469 | 480 |
| `FOODS_3` | 1,187 | 1,168 | 1,159 |
| `HOBBIES_1` | 344 | 328 | 315 |
| `HOBBIES_2` | 13 | 14 | 15 |
| `HOUSEHOLD_1` | 639 | 681 | 716 |
| `HOUSEHOLD_2` | 216 | 208 | 210 |
| **Total** | 3,038 | 3,072 | 3,094 |

This plan is **illustrative**: it treats the forecast as if it were reality and the assumptions as true, and the period has no real data to check against. What was validated is the backtest above.

### Price scenarios

Each scenario's demand is the forecast × (1 + price change) raised to the step 2 elasticity, with both estimates (main and robustness). Sum of the 7 departments over the 3 months:

| Scenario | OTB at cost (US$ mi) | Revenue (US$ mi) | Gross margin (US$ mi) |
|---|---|---|---|
| Price -10% (main) | 9.71 | 11.97 | 2.36 |
| Price -10% (robustness) | 9.97 | 12.25 | 2.41 |
| Current price | 9.20 | 12.70 | 3.52 |
| Price +10% (main) | 8.72 | 13.40 | 4.60 |
| Price +10% (robustness) | 8.47 | 13.12 | 4.51 |

**What this shows, carefully:**
- With inelastic demand, cutting the price by 10% raises volume and OTB but lowers revenue and, by much more, margin. Raising it 10% does the opposite. This follows directly from the estimated elasticity and the assumed margins.
- **This is not a recommendation to raise prices.** Applying the elasticity to a 10% change extrapolates beyond what the data showed, ignores competition and the medium-term effect, and the elasticity carries the step 2 caveats (no promotion flag, `FOODS_1` inconclusive, value that changes with the filter).
- Margin and cost come from the simulated margins: the dollar values depend on them, not on the data.

## Step 4: monthly cycle (the model "recomputes the route")

The model keeps nothing from one month to the next: each month that arrives, it is refit on the whole history. `src/ciclo.py` organizes this in 4 steps, with rules fixed before running:

1. **Refit** the models on the known history.
2. **Re-select** the model with the step 1 rule, using only forecasts whose target month is already known.
3. **Compare** the 1-month forecast made last month with the actual. **Alert** if a department's error exceeds 2.0 times its historical WAPE (same model, 1-month forecasts). An alert asks someone to look at the department; it does not switch the model by itself.
4. **Forecast** the next 3 months with the current model (`data/ciclo_proximos_meses.csv`).

I replayed the cycle month by month over the last 12 months of the data, as if each data point had just arrived (84 1-month forecasts, each made without seeing the incoming month):

| Replay result | Value |
|---|---|
| WAPE of the 1-month forecast | 4.9% |
| Alerts | 5 alerts in 4 months |
| Model switches | 0 |
| Current model at the end | `nivel_x_sazonal` |

Alerts by department: `FOODS_1` 1, `FOODS_2` 1, `FOODS_3` 2, `HOUSEHOLD_1` 1.

**How to read it, with caveats:**
- With a limit of 2.0 times the historical error, alerts are rare and point to months outside the usual pattern; they do not give a cause. Investigating is for someone who knows the business.
- The current model did not change in any of the 12 months: the selection rule is stable on this data.
- This step is **not machine learning**: it is periodic refitting of statistical models with monitoring (see step 1b).
- The data is a closed slice of M5; the cycle is replayed on it. For real use, automatic loading of the new month is missing (the loader only reads the M5 format).
- The forecast from 2016-05 on is the cycle's production forecast, but has no actuals to check yet.

## Dashboard

Built for three readers: the commercial director, the finance director and the category manager. It has 5 pages in **Power BI** and **Tableau**, in Portuguese and in English, with the same numbers. The "Vasco Markets" brand is fictional.

- Tableau Public: [English](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMarkets-Howmuchtobuyopentobuy/Summary) · [Portuguese](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMercados-Quantocompraropentobuy/Resumo)
- Power BI: open `powerbi-en/open-to-buy.pbip` (English) or `powerbi/open-to-buy.pbip` (Portuguese)

| Page | Question it answers | Answer in this data |
|---|---|---|
| Summary | How much is left to buy? | $4.92M of a $9.20M budget; 47% is already bought |
| Category | Where is it missing, and who went over budget? | In June $289K is left, and `HOUSEHOLD_2` went over by $3K |
| Scenarios | What changes if the price rises or falls by 10%? | With +10%, margin rises by $1.07M and the purchase budget falls by $485K |
| Accuracy | Can the forecast be trusted? | Average error of 4.9% on the 1-month forecast, with 5 alerts in 84 forecasts |
| Methods | What about machine learning? | It misses by 6.3% and 6.4%, against 5.4% for the chosen method, and ties up 17% to 27% more capital |

| | |
|---|---|
| ![Category](docs/dashboard-2-category.jpg) | ![Scenarios](docs/dashboard-3-scenarios.jpg) |
| ![Accuracy](docs/dashboard-4-accuracy.jpg) | ![Methods](docs/dashboard-5-methods.jpg) |

**The purchase orders are fictional.** M5 has no purchase orders. "Bought" is the OTB budget times a fraction drawn with a fixed seed: 60% to 110% in the first arrival month, 25% to 55% in the second and 0% to 20% in the third (`src/pedidos.py`). It shows how the dashboard works; it does not describe a company.

**How to read it, with caveats:**
- The price scenario has the same limits as step 3 and is not a recommendation to raise prices.
- On the Accuracy page, the "Error by months ahead" chart covers all categories together: it does not change with the filter.
- In Power BI the forecast line is smoothed; in Tableau it is straight. The values are the same.

## How to run

```powershell
pip install -r requirements.txt
py src/baixar_m5.py          # only if M5 is not on disk yet (48 MB)
py src/rodar_tudo.py         # rebuilds everything and writes data/
py -m pytest -q
py gerar_pbip.py             # rebuilds the Power BI dashboard in Portuguese
py traduzir_en.py            # rebuilds the Power BI dashboard in English
py tableau/gerar_tableau.py  # rebuilds both Tableau files (.twb)
```

When opening the `.twb` in Tableau Public, choose to regenerate the extract for each source. In Power BI, set the `PastaDados` parameter to the `powerbi-en/dados/` folder (or `data/`) on your computer.

The script looks for M5 in the `M5_RAW` environment variable, in `data/raw/`, or in `../gestao-estoque-varejo/data/raw/`.

## Structure

| Folder | Content |
|---|---|
| `src/carga.py` | reads M5 and sums by department × day and × month |
| `src/previsao.py` | models, rolling-origin validation, metrics and the selection rule |
| `src/ml.py` | ML test (gradient boosting and random forest) in the same backtest, against the statistical models |
| `src/ciclo.py` | monthly cycle: refit, re-selection, forecast vs actual comparison and alert |
| `src/elasticidade.py` | price elasticity with fixed effects and item-clustered errors |
| `src/otb.py` | OTB formula, backtest against real demand, sensitivity and a plan with price scenarios |
| `src/pedidos.py` | simulated purchase orders, for the dashboard only |
| `src/tabelas_painel.py` | tables that feed the dashboard (`data/painel_*.csv`) |
| `src/rodar_tudo.py` | rebuilds everything and writes `data/resultados.json` |
| `gerar_pbip.py`, `traduzir_en.py` | build the Power BI projects in `powerbi/` and `powerbi-en/` |
| `tableau/gerar_tableau.py` | builds the Tableau dashboard in both languages |
| `tests/` | function tests and `test_readme.py`, which checks every number in this text |
| `data/` | generated tables (raw M5 stays out of git) |

Data: M5 Forecasting Accuracy, Zenodo 12636070, license CC BY 4.0.
