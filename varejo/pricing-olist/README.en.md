# E-commerce Pricing and Revenue

*Read in: [Português](README.md)*

**The question:** in an e-commerce business, which categories are more and less price-sensitive, where does the revenue come from, and what does that suggest for each group's pricing policy?

**What the project shows:** Power Query (M code), Power BI modeling and DAX, a dashboard that answers business questions, applied statistics in Python (ABC curve, price elasticity with fixed effects, time-based forecast validation), automated tests, and storytelling with the limitations stated up front.

![Dashboard: home page](docs/painel-0-inicio.jpg)

> **No margin, on purpose.** The dataset has no product cost, and freight is paid by the customer (the amount paid is exactly price + freight). So the project uses revenue, ticket size, freight as a % of price and elasticity, and never talks about margin.

## The answer on one page

Among the **12 categories with 3% or more of revenue** (together, 69.0% of the total):

| Group | Categories | Revenue | What to do |
| --- | --- | ---: | --- |
| **Watch the competition** | watches_gifts (-1.39), bed_bath_table (-1.35), toys (-1.13) | 20.1% | Quantity falls more than proportionally when price goes up. Track competitors' prices closely. |
| **Discounts pay off less** | health_beauty (-0.89), computers_accessories (-0.75), furniture_decor (-0.76), housewares (-0.66), cool_stuff (-0.99), garden_tools (-0.90), baby (-0.58) | 37.2% | Quantity reacts little to price. Discounts tend to bring little extra volume. |
| **No evidence** | sports_leisure (-0.29), auto (-0.41) | 11.6% | The estimate is inconclusive. Do not base pricing decisions on it. |

The number in parentheses is the category's price elasticity: -1.39 means that 1% higher price goes with about 1.39% lower quantity. Be careful with cool_stuff, garden_tools and health_beauty: their estimate is close to -1 and the 95% interval includes -1, so "discounts pay off less" there is a caution, not a proof.

Within those categories, the dashboard lists the **10 highest-revenue A-high products** (A in the ABC curve and frequently sold) on each side: the ones that need price monitoring and the ones that do not need discounts.

## Main results

**Base.** Items from orders that were not canceled or unavailable, Jan/2017 to Aug/2018 (20 months, the only period with volume): 111,752 items, 97,905 orders, revenue of R$ 13,449,529.68, average ticket of R$ 137.37, and freight equal to 16.6% of price.

**Where the revenue is.**
- Southeast 65.4%, South and Center-West 20.7%, North and Northeast 13.9% (customer region).
- 18 of the 74 categories make 81.3% of revenue (class A in the ABC curve); the top 10 make 62.4%.
- 8,430 of the 32,578 products make 80% of revenue. And 59.3% of products had a single order: it is a long-tail catalog.

**Price sensitivity.** 28 categories have enough volume to estimate elasticity; in 15 of them the 95% interval excludes zero. The median is -0.66.

![Sensitivity by category](docs/painel-3-sensibilidade-por-categoria.jpg)

**Product priority.** Each product gets one of six classes: ABC curve (A, B, C) crossed with sales frequency (high = sold in 4 months or more, the top quartile among products sold in 2 months or more). The 2,821 A-high products make 44.3% of revenue. Of those, 716 are in price-sensitive categories, 1,269 in low-sensitivity categories and 836 in categories without a conclusive estimate.

**Demand forecast: a negative result.** We tested four methods on the monthly revenue of the 18 class-A categories, with rolling-origin validation (each forecast only uses earlier months; 2,160 forecasts). The rule, set before running, was to recommend a model only if it beat the naive forecast (repeat last month).

| WAPE | 1 month | 2 months | 3 months |
| --- | ---: | ---: | ---: |
| Naive (benchmark) | 24.3% | 27.8% | 34.2% |
| Simple exponential smoothing | 23.6% | 28.5% | 33.6% |
| 3-month moving average | 25.7% | 30.7% | 32.9% |
| Holt with damped trend | 24.9% | 31.4% | 37.0% |

Simple smoothing wins by a little at 1 month (+2.9%) and at 3 months (+1.8%) but loses at 2 months (-2.5%); the moving average only wins at 3 months; Holt loses at every horizon. **No model wins consistently, so none is recommended.** Twenty months are not enough to estimate yearly seasonality, and the 2017 Black Friday shows up only once.

## The dashboard (Power BI)

Six pages, each with the business question at the top and a one-line answer. A menu in the banner links every page, the logo goes back to the home page, and each page ends with a button to the next step:

| Page | Question |
| --- | --- |
| Início (home) | Where is Vasco Mercados' revenue and what to do about price? (the four steps below, each with a number and a mini chart) |
| Receita | Where and when does Vasco Mercados make revenue? |
| Preço | In which categories does price weigh on sales? |
| Sensibilidade | How reliable is each category's sensitivity? |
| Produtos | Which products to follow closely? |
| Limites | What the dashboard does not show, and why |

| | |
| --- | --- |
| ![Revenue](docs/painel-1-visao-geral.jpg) | ![Price](docs/painel-2-vigiar-ou-promover-menos.jpg) |
| ![Products](docs/painel-4-produtos-prioritarios.jpg) | ![Limits](docs/painel-5-limites-da-analise.jpg) |

**Vasco Mercados is a fictional company** (see the [Vasco brand](../../auxiliar/marca-vasco/README.en.md)): the dashboard uses a made-up retailer to show a complete design, with its own banner, menu and theme. All data comes from Olist.

The dashboard itself is in Portuguese.

**How it was built.**
- **Power Query:** eleven M queries (`powerquery/`) read the CSVs, filter status and period, join items, orders, products, categories and customers, and build the macro-region. The Power BI totals matched Python: revenue, items, orders and items by region.
- **Model:** an item fact table, a month dimension, an elasticity table (related by category) and a product classification table, used without a relationship because each product appears in up to four cuts.
- **DAX:** measures for revenue, orders, ticket, freight as % of price, previous month, share by class, and the action-group column (`powerquery/medidas.dax`).
- **Text-based project (PBIP):** the dashboard is also saved as a Power BI project (`powerbi/pbip/`), with the model in TMDL and the pages in PBIR. Formats, descriptions and helper columns were set through the Power BI modeling MCP server; the theme and layout by editing the project files.

**Also in Tableau** ([open on Tableau Public](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMarkets-Pricingandrevenueine-commerce/Home); Portuguese version: [open](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMercados-Preoereceitanoe-commerce/Incio)), with the same six pages and the same numbers (screenshots in Portuguese: [home](docs/tableau-0-inicio.jpg), [revenue](docs/tableau-1-receita.jpg), [price](docs/tableau-2-preco.jpg), [sensitivity](docs/tableau-3-sensibilidade.jpg), [products](docs/tableau-4-produtos.jpg), [limits](docs/tableau-5-limites.jpg)). The region filter on the Revenue page changes the numbers, the line and the top 10 categories together. On the Sensitivity page, the bar and the 95% interval share one axis (dual axis), as in Power BI.

## Steps and methods

```mermaid
flowchart LR
    classDef fonte fill:#1f3a5f,stroke:#7aa2d6,color:#ffffff
    classDef etapa fill:#2f2f2f,stroke:#9a9a9a,color:#ffffff

    RAW["Olist CSVs<br/>orders, items, products,<br/>categories, customers"]:::fonte
    PQ["Power Query<br/>cleaning and joins"]:::etapa
    PY["Python<br/>same base, cross-checked"]:::etapa
    ABC["ABC curve<br/>and monthly deviations"]:::etapa
    EL["Elasticity<br/>log-log by category"]:::etapa
    CL["Classification<br/>ABC x frequency"]:::etapa
    PR["Forecast<br/>rolling origin"]:::etapa
    PBI["Power BI dashboard"]:::etapa

    RAW --> PQ --> PBI
    RAW --> PY --> ABC --> CL
    PY --> EL --> CL
    PY --> PR
    EL --> PBI
    CL --> PBI
```

- **ABC curve:** class A up to 80% of cumulative revenue, B up to 95%, C the rest; the item that crosses a cut stays in the earlier class.
- **Monthly deviations:** each month's revenue against the average of the 6 previous months, flagged above 3 standard deviations. Upward flags partly reflect the business growth over the period.
- **Elasticity:** log-log regression of each product's monthly quantity on its average monthly price, with product fixed effects (each product compared with itself) and month fixed effects (trend and seasonality), and standard errors clustered by product. Only categories with 30 products and 150 observations. The method was tested on synthetic data with known elasticity.
- **Classification:** six classes per product, one overall and one per customer macro-region.
- **Forecast:** naive, moving average, simple smoothing and damped Holt, with at least 9 months of training and error measured by WAPE.

The step-by-step analysis with charts is in the [notebook](notebooks/analise.ipynb) (in Portuguese).

## Limitations

- **No cost, no margin.** The dataset has no cost; "price minus freight" is not margin, because the customer pays the freight.
- **No sales channels.** Every order goes through the same marketplace. Cuts are by customer macro-region.
- **Elasticity is association, not causation.** This is observational data: sellers may raise prices when demand is already high, which pulls the estimate toward zero. The estimate is per category, not per product, and 46 of the 74 categories lack the volume to estimate it.
- **Long tail.** Since most products had a single order, most fall into class C with low frequency. That is a property of the dataset, not of the method.
- **Forecast.** Twenty months are too few for yearly seasonality, hence the negative result.

## How to run

1. Download the [dataset from Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) and extract the 9 CSVs into `data/raw/`.
2. Install the dependencies and run, in the project folder:

```
pip install -r requirements.txt
py src/rodar_tudo.py
py -m pytest -q
```

`rodar_tudo.py` redoes the whole analysis from the raw CSVs and writes to `data/` the tables used by Power BI and `resultados.json`. A test checks that the numbers in this README and in the Portuguese README come from that file.

3. Power BI: follow `powerquery/README.md` (set the path in `00_PastaDados.m`) or open the project `powerbi/pbip/pricing-olist.pbip` and, in Transform data, change the `PastaDados` query to the `data\` folder on your computer before refreshing.
4. Tableau: `py tableau/gerar_tableau.py` rebuilds the workbook `tableau/vasco-mercados.twb` (data sheet, page backgrounds and dashboards) from the raw CSVs and `data/`. When opening it in Tableau Public, choose "Regenerate extract" for each data source.

## Structure

```
src/            loading, base, ABC curve, elasticity, classification, forecast, action group, rodar_tudo
tests/          tests with hand-built and synthetic data
notebooks/      step-by-step analysis
powerquery/     M queries, DAX measures and the Power BI guide
powerbi/pbip/   Power BI project in text format (TMDL model and PBIR pages)
tableau/        generator for the Tableau version of the dashboard (the script rebuilds the workbook)
data/           output tables, resultados.json and ACHADOS.md (raw CSVs stay out of git)
docs/           dashboard screenshots
```

Data: Brazilian E-Commerce Public Dataset by Olist, [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0 license.
