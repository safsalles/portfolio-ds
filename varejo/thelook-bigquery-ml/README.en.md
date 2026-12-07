# Customers and demand of an e-commerce store in BigQuery (SQL + machine learning)

[Versão em português](README.md)

**Question:** using only SQL in BigQuery, can we (1) split an online store's customers into useful groups, (2) flag who is most likely to buy again within 90 days, and (3) forecast next weeks' revenue by category?

Everything runs inside BigQuery (SQL and BigQuery ML) without moving the data out. Python only triggers the SQL files and exports the results. The dashboard is built in Tableau Public under the fictional brand Vasco Fashion: **[open the interactive dashboard](https://public.tableau.com/app/profile/sergio.salles/viz/VascoFashion-Customersrepurchaseanddemand/Home)** (Portuguese version: [open](https://public.tableau.com/app/profile/sergio.salles/viz/VascoModa-Clientesrecompraedemanda/Incio)).

![Repurchase page of the Tableau dashboard](imagens/painel-recompra.png)

Other dashboard pages: [Home](imagens/painel-inicio.png) · [Customers](imagens/painel-clientes.png) · [Demand](imagens/painel-demanda.png) · [Method and limits](imagens/painel-metodo.png)

The same dashboard also exists in **Power BI** (folder `powerbi/`), with the same five pages and numbers (in Portuguese): [Home](imagens/powerbi-inicio.jpg) · [Customers](imagens/powerbi-clientes.jpg) · [Repurchase](imagens/powerbi-recompra.jpg) · [Demand](imagens/powerbi-demanda.jpg) · [Method and limits](imagens/powerbi-metodo.jpg)

## Data

`bigquery-public-data.thelook_ecommerce`, a **synthetic** clothing store from Google. I took a snapshot into my own dataset (`thelook_ml`) cut at 2026-12-01, because the public table is regenerated daily and the numbers would drift. The snapshot has **175,474** items sold, **121,421** orders and **77,895** customers, from 2019-01-11 to 2026-11-30. Of the items, **15.0%** were cancelled and **10.0%** returned.

> Warning: the data is synthetic. Patterns (seasonality, buying behavior) come from a simulator, so the results show the method, not real customer behavior.

## Results

### 1. RFM segmentation (k-means)

Recency, frequency and spend for **64,502** customers (non-cancelled items, positive value), grouped into 4 segments:

| Segment | Customers | Avg. recency (days) | Orders per customer | Avg. spend | Share of revenue |
|---|---|---|---|---|---|
| High-value loyal | 10,932 | 365 | 2.83 | US$ 298.43 | 41.5% |
| Recent one-time buyers | 28,174 | 209 | 1.32 | US$ 87.66 | 31.4% |
| At risk | 16,694 | 873 | 1.16 | US$ 78.47 | 16.7% |
| Lost | 8,702 | 1,810 | 1.13 | US$ 94.32 | 10.4% |

Loyal customers are 17% of the base and bring 41.5% of revenue. "At risk" (last purchase about 2 years ago) is the cheapest group to win back before it becomes "Lost".

**Choosing k:** I trained 3 to 7 groups and compared the Davies-Bouldin index (lower is better): 1.27 / 1.13 / 1.10 / 1.18 / 1.11. The gap between 4 and 5 groups is small, so I kept **4** for business readability, not because it has the best index. BigQuery ML has no random seed for k-means; I used fixed initial seeds so the result is identical on every run.

### 2. Who buys again within 90 days

Each row is a customer at a quarterly cutoff date; features use only the past and the label is "bought in the following 90 days". Training: **327,656** rows (cutoffs up to 2025-10-01), repurchase rate **4.1%**. Test: **159,385** rows (2026 cutoffs), rate **5.8%**. The test period is always after training.

| Model | Test AUC |
|---|---|
| Logistic regression (baseline) | 0.673 |
| Boosted trees | 0.679 |

Boosted trees add little. The useful result is **lift**: the top 10% of customers by probability repurchase **2.74** times more than average and hold **27.4%** of all repurchases; the top 30% hold **57.8%**. The bottom 10% have lift **0.34**. Because repurchase is rare, the default 0.5 threshold does not separate classes for the trees (zero precision and recall), so I evaluate with AUC and lift, not accuracy.

Most important features: `dias_desde_cadastro` (days since signup), `recencia_dias` (recency) and `frequencia` (frequency). The list of **70,192** customers scored today is in `resultados/recompra_scores.csv`; **1,394** have repurchase probability above 15%.

### 3. Weekly revenue forecast (ARIMA_PLUS)

Weekly net revenue series for the top 8 categories and the total. I trained up to 2026-08-24 and forecast the next 13 weeks, which the model had not seen. I compared against a naive model (mean of the last 4 weeks).

Total error (WAPE): **22.1%** for ARIMA_PLUS vs **23.1%** for the naive model. By category, ARIMA_PLUS was better in **5 of 9** series and worse in Jeans, Sweaters, Sleep & Lounge and Shorts. So the model barely beats the naive one here; it is a starting point, not a forecast to trust on its own.

## How it works

```mermaid
flowchart LR
  A[thelook_ecommerce<br/>public data] --> B[01 snapshot in my dataset]
  B --> C[02 exploration]
  B --> D[03 RFM + k-means]
  B --> E[04 repurchase table] --> F[05 logistic vs boosting]
  B --> G[06 ARIMA_PLUS]
  C & D & F & G --> H[CSVs in resultados/ for Tableau]
```

## Limitations

- The data has no cancellation date. A "purchase" is any item **not cancelled today**; an order cancelled after a cutoff disappears from that cutoff's history.
- Net revenue = items neither cancelled nor returned. Recent weeks have not had time to accumulate returns, so their revenue is slightly optimistic.
- Trees run without row sampling (no `subsample`) and k-means with fixed seeds, so two runs give the same result; logistic regression varies in the sixth decimal of AUC.
- Synthetic data: it does not generalize to a real business.
- The free BigQuery sandbox rejects `INSERT` and deletes tables and models after 60 days; that is why everything is rebuilt by script.

## How to run

1. Install the Google Cloud SDK, run `gcloud auth application-default login` and have a Google Cloud project (sandbox mode is enough).
2. `pip install -r requirements.txt`
3. Set `BQ_PROJECT=<your-project-id>` (PowerShell: `$env:BQ_PROJECT="<id>"`)
4. `python scripts/rodar_tudo.py` (rebuilds everything; the models take about 10 minutes and process ~35 GB, within the free 1 TB per month)
5. `python -m pytest -q` checks every number in this README against `resultados/resultados.json`.

### Tableau dashboard

Tableau Public cannot connect to BigQuery, so the dashboard reads `resultados/tableau.xlsx` (written in step 4).

1. `python tableau/desenhar_paginas.py` draws each page's background (header, KPIs, text and static tables) into `tableau/fundos/`.
2. `python tableau/gerar_twb.py` builds `tableau/vasco-moda.twb`: six charts and five 1400×800 pages, with charts, the category filter and navigation buttons placed on each card.
3. Open the file in Tableau Public. The first time it warns that the extract is missing: choose **Regenerate extract** for each data source.

The `.twb` stores paths from this machine, so it stays out of git; the scripts rebuild it on any computer.

### Power BI dashboard

1. `python powerbi/gerar_pbip.py` prepares the tables in `powerbi/dados/` (from `resultados/`) and builds the project `powerbi/vasco-moda.pbip` (model and five pages).
2. Open the `.pbip` in Power BI Desktop, set the `PastaDados` parameter (Transform data > Manage parameters) to the `powerbi/dados/` folder on your machine and click Refresh.

## Structure

```
sql/          01 snapshot · 02 exploration · 03 RFM · 04 repurchase table · 05 models · 06 forecast
scripts/      rodar.py (runs the SQL) · exportar.py (CSV) · rodar_tudo.py (all + json)
resultados/   CSVs, tableau.xlsx and resultados.json
tableau/      desenhar_paginas.py (backgrounds) · gerar_twb.py (workbook) · assets/ (logo)
powerbi/      gerar_pbip.py (builds the dashboard) · dados/ (dashboard tables) · vasco-moda.pbip
imagens/      screenshots of the five dashboard pages (Tableau and Power BI)
tests/        test_readme.py
```

Data: Google's public `thelook_ecommerce` dataset, used under the public dataset's terms on Google Cloud.
