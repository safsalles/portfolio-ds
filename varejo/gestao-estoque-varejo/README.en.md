# Retail Stockouts and Lost Sales

*Read in: [Português](README.md)*

**Question:** what is missing in the stores today, what does it cost and who fixes it?

**Answer:** 4.45% <!-- n:rupt_ls --> of active products are out of stock in the store, which has already cost US$ 90.4 <!-- n:perda_mil --> thousand in sales. The supplier is the most common cause, with 30.3% <!-- n:causa_FORNECEDOR --> of cases.

[Open the dashboard](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMarkets-Inventorymanagementandstockouts/Home) · [Result](#result-on-2016-05-22-last-day-of-the-data) · [The causes](#the-causes)

![Overview](docs/telas-en/painel-1-visao-geral.jpg)

Every product out of stock in a store gets a cause and a team that owns it (Purchasing, Supply, Logistics, Supplier). The dashboard also shows products that have stock but do not sell (shelf out-of-stock), the transfers between stores that fix a shortage, inventory value by ABC class and payment term, and the weight of each supplier and buyer.

> [!NOTE]
> Daily sales, prices, stores and products are **real** (M5 dataset, Walmart). Store stock, distribution center stock, orders, transit, suppliers, buyers, direct store delivery, margin and payment terms are **simulated** with rules documented here. None of these numbers describes a real operation. The company, "Vasco Mercados", is fictitious.

![Dashboard home](docs/telas-en/painel-0-inicio.jpg)

## Result on 2016-05-22 (last day of the data)

| Measure | Value |
|---|---|
| Active store × product pairs | 29522 <!-- n:series_ativas --> |
| Out of stock today | 1315 <!-- n:series_zeradas --> |
| Store × product out-of-stock rate (out of stock ÷ active) | 4.45% <!-- n:rupt_ls --> |
| Total out-of-stock rate (products out in at least one store ÷ active products) | 24.01% <!-- n:rupt_total --> |
| Sales lost so far on out-of-stock items | US$ 90.4 <!-- n:perda_mil --> thousand |
| Sales still to be lost until the product comes back | US$ 31.3 <!-- n:projetada_mil --> thousand |
| Items with shelf out-of-stock (stock on hand, no sales) | 986 <!-- n:rv_itens --> (3.5% <!-- n:rv_pct --> of items with stock) |
| Suggested transfers between stores | 360 <!-- n:transf -->, 464 <!-- n:caixas --> cases, US$ 3.8 <!-- n:evitada_mil --> thousand of loss avoided |
| Inventory value, stores + DC, at cost | US$ 4.41 <!-- n:valor_mi --> million |
| Money tied up above the ideal stock in stores | US$ 495.3 <!-- n:parado_mil --> thousand |

By cause, over the 1315 out-of-stocks:

| Cause | Share | Team |
|---|---|---|
| Purchasing | 17.6% <!-- n:causa_COMPRA --> | Purchasing |
| Supply | 16.6% <!-- n:causa_SUPPLY --> | Supply |
| Logistics | 24.0% <!-- n:causa_LOGISTICA --> | Logistics |
| Supplier | 30.3% <!-- n:causa_FORNECEDOR --> | Supplier |
| Imbalance | 11.5% <!-- n:causa_DESBALANCEAMENTO --> | Supply |

Store × product out-of-stock rate by region (one DC per region): CA 5.06% <!-- n:reg_CA -->, TX 3.95% <!-- n:reg_TX -->, WI 4.15% <!-- n:reg_WI -->.
Average lead time of the 24 suppliers, computed from delivered orders: from 6.5 <!-- n:prazo_min --> to 26.4 <!-- n:prazo_max --> days.

## How out-of-stock is counted

- **Active product** is a purchasing status, not a sales status. The data has no assortment table, so it is simulated from history: products sold in the last 12 months are candidates; some of those without sales for 90 days stay active.
- **Out-of-stock** = active product with zero stock in the store. For one product, it is stores at zero ÷ stores where it is active (2 of 10 stores = 20%).
- **Total out-of-stock** = products at zero in at least one store ÷ active products. With 10 stores it is much higher than the store × product rate; the dashboard shows both.

## The causes

For each store × product at zero, the rules below read only the state (stock, orders, transit), in this order. The first question is whether the product comes from the DC or is **delivered directly to the store** by the supplier.

**Products that go through the DC:**

| Situation | Cause |
|---|---|
| Goods in transit and the order is older than the logistics service level (DC→store lead time) | **Logistics**, *slow transit* |
| Goods in transit within the lead time (the order was placed late) | **Supply**, *late order* |
| DC has stock, replenishment order placed, nothing in transit | **Logistics**, *not dispatched* |
| DC has stock and no replenishment order | **Supply**, *no order* |
| DC at zero and another store in the region has 1 case or more above its ideal stock | **Imbalance** (a transfer fixes it) |
| DC at zero and a purchase order open for longer than the supplier's average lead time | **Supplier**, *late delivery* |
| DC at zero, no purchase order or one still within the lead time | **Purchasing** (*no order* or *late order*) |

An order within the lead time belongs to the buyer: the order was placed late and the DC ran out before it could arrive.

## Direct store delivery

About 20% of FOODS products (20.5% <!-- n:dsd_pct --> here, picked deterministically from the item code) are delivered by the supplier straight to the store. They have no DC stock and no replenishment order: the buyer places the store's order with the supplier when stock falls below the reorder point. Their ideal stock uses the supplier's average lead time. The cause follows another order:

| Situation | Cause |
|---|---|
| Store order to the supplier open for longer than the supplier's average lead time | **Supplier**, *late delivery* |
| Order open within the lead time | **Purchasing**, *late order* |
| No order and another store in the region has 1 case or more above its ideal | **Imbalance** |
| No order | **Purchasing**, *no order* |

## Lost sales

For each store × product at zero today:

- **Average daily sales** = mean of the real sales over the 90 days up to today.
- **Lost so far** = consecutive days at zero × average sales × today's price (real M5 price). The day the product ran out counts as a full day, so this is an upper bound.
- An item out because of imbalance only comes back "tomorrow" if a transfer is suggested for it; if the region's surplus was used by more urgent items, it comes back through normal replenishment.
- **Still to lose** = days until the expected return × average sales × price.

| Situation | Expected return |
|---|---|
| In transit from the DC | dispatch date + DC→store lead time (if past, tomorrow) |
| Replenishment order placed, DC has stock | today + 1 + DC→store lead time |
| No replenishment order, DC has stock | today + 1 (to order) + DC→store lead time |
| DC at zero, purchase order open | order date + supplier average lead time + DC→store lead time (if past, today + 1 + DC→store lead time) |
| DC at zero, no purchase order | today + 1 + supplier average lead time + DC→store lead time |
| Imbalance | tomorrow (transfer made today) |
| Direct delivery, order open | order date + supplier average lead time (if past, tomorrow) |
| Direct delivery, no order | today + 1 + supplier average lead time |

In the dashboard each bar shows the part already lost (black) and the part still to lose (grey).

## Shelf out-of-stock

The product is active, **has stock** in the store and has not sold for more than 3 (class A), 7 (B) or 14 (C) days in a row, with expected sales over that period of at least 3 units. The system says it is there, the shelf says it is not: the owner is the **Store** (display, product left in the back room, wrong stock count). This indicator is kept out of the out-of-stock rate.

An honest note: in M5, long runs without sales of products that usually sell are, in real life, products missing from Walmart's shelf or stock. So the indicator finds real cases in the data, not cases made up by the simulation. What is simulated is the stock that says "it's there".

## Imbalance: transfers between stores

- **Destinations**: items at zero with the Imbalance cause; then class A items below the ideal that normal replenishment cannot fix in time (DC at zero and nothing on the way to the store, or direct delivery with no order).
- **Origins**: stores in the same region with surplus (stock above the ideal, in whole cases).
- **Quantity** = the smaller of the origin's surplus and the destination's shortfall.
- **Priority**: items at zero first, by loss avoided (transfer tomorrow instead of waiting for the purchase); then class A, by daily sales in US$. A surplus is never used twice.

## Inventory management

- **Group ABC class**: by product, from 90-day sales across all stores (80/15/5 cut-offs). Class A products make 80.0% <!-- n:venda_A --> of sales and only 48.7% <!-- n:valor_A --> of inventory value.
- **Days of inventory** = total stock ÷ average daily sales, by department in the chart and by product on the Detail page. A product **sells before it is paid for** when days of inventory are below the supplier's payment term: 33.0% <!-- n:antes_pagar --> of inventory value is in that situation.
- **Unbalanced stores**, among active items with stock: 28.8% <!-- n:abaixo --> below the ideal and 19.0% <!-- n:acima --> above it (more than 1.5× the ideal and at least 1 case of surplus). Items at zero are out-of-stock and stay out of this count.

## Suppliers and buyers

- **Supplier ABC class**, from 90-day group sales of the supplier's products. For each supplier: class, average lead time, payment term, open and late orders, items at zero and loss so far.
- **4 buyers**, by department: Buyer 1 = FOODS_3; 2 = FOODS_1 and FOODS_2; 3 = HOUSEHOLD_1 and HOUSEHOLD_2; 4 = HOBBIES_1 and HOBBIES_2. For each one: out-of-stock rate of their departments, items at zero caused by Purchasing, class A items at zero and loss so far, crossed with the supplier class.

## Ideal stock

Per store × product, in cases:

- ABC class **per store**, from the last 90 days of revenue (units × price), with cumulative cut-offs at 80% / 15% / 5%.
- Service level: A 98% (Z 2.05), B 95% (Z 1.65), C 90% (Z 1.28).
- Safety stock = Z × standard deviation of daily sales × √(lead time + review interval). The lead time is DC→store, or the supplier's average lead time (from the delivery history) for direct delivery.
- Ideal = average sales × (lead time + interval) + safety stock, rounded up to whole cases, with a **minimum of 1 case** (shelf display).

## How the simulation works

The generator runs 150 days up to 2016-05-22 using each day's real sales. Stores reorder when stock falls below the reorder point; the DC dispatches Monday to Saturday and buys from suppliers on weekdays; for direct delivery, the buyer orders for the store on weekdays. So that every cause really happens, the simulation injects failures at fixed rates (in `ruptura/config.py`): supply forgetting to place the order, blocked dispatch, slow transit, late buyers (DC and direct delivery), suppliers delivering late, and replenishment orders with extra cases (which create the surplus behind imbalance). Planning (the DC reorder point and the direct-delivery ideal stock) uses the average lead time from the delivery history; each real delivery is drawn around the supplier's true lead time. The injected cause is kept only for testing: a test checks that the rule-based classification matches it in at least 90% of cases, separately for the DC flow and for direct delivery.

## Screens

| | |
|---|---|
| ![By team](docs/telas-en/painel-2-por-area.jpg) | ![Lost sales](docs/telas-en/painel-3-perda-de-venda.jpg) |
| ![Transfers](docs/telas-en/painel-4-transferencias.jpg) | ![Inventory](docs/telas-en/painel-5-estoque.jpg) |
| ![Suppliers and buyers](docs/telas-en/painel-7-fornecedores.jpg) | ![Product × store detail](docs/telas-en/painel-8-detalhe.jpg) |

## Also in Tableau

The same dashboard was rebuilt in Tableau, with the same nine pages, the same filters and the same numbers (the generator checks 14 of them against Power BI). [Open on Tableau Public](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMarkets-Inventorymanagementandstockouts/Home) (Portuguese version: [open](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMercados-Gestodeestoqueeruptura/Incio)).

Screens: [home](docs/tableau-en/tableau-0-home.jpg), [overview](docs/tableau-en/tableau-1-overview.jpg), [by area](docs/tableau-en/tableau-2-by-area.jpg), [lost sales](docs/tableau-en/tableau-3-lost-sales.jpg), [transfers](docs/tableau-en/tableau-4-transfers.jpg), [inventory](docs/tableau-en/tableau-5-inventory.jpg), [stores](docs/tableau-en/tableau-6-stores.jpg), [suppliers](docs/tableau-en/tableau-7-suppliers.jpg), [detail](docs/tableau-en/tableau-8-detail.jpg).

Where Tableau has no matching chart, I used the closest one:

| Power BI | Tableau |
|---|---|
| Waterfall (how stockout builds up by area and by department) | Floating Gantt bars with the total in black |
| Donut (share of sales and stock by curve, sells before paying) | 100% stacked bar |
| Store map by state | Bars by state in the map colors |
| Grouped ABC chart on the Detail page | Two charts side by side |
| Buyer × supplier curve matrix | Wide table, one column per curve and measure |

## Limits you should know

- Everything other than sales and prices is **simulated**. Failure rates are my assumptions, tuned so every cause shows up; they do not measure any real retailer.
- **Cost, margin and payment terms are assumptions**: cost = price × (1 − margin), with 25% margin in FOODS, 35% in HOUSEHOLD and 40% in HOBBIES; payment term drawn from 28, 45, 60 and 90 days per supplier. Inventory value, days of inventory × payment term and money tied up depend on them.
- Lost sales assume the customer does not buy a substitute and use today's price; they are an order-of-magnitude estimate.
- There are only **10 stores in 3 regions** (CA 4, TX 3, WI 3). Imbalance only applies within a region, so it rests on few stores and on the assumption of orders with extra cases.
- The day-of-week pattern (more out-of-stock on Monday) comes from two model assumptions: orders only on weekdays and dispatch Monday to Saturday. **It is not a finding** about retail.
- The out-of-stock history (90 days) is per store × product. The total rate (product in any store) is computed for today only.
- The logistics service level is the store's DC→store lead time (1 to 3 days), counted from the order date; dispatching one day late already counts as logistics.

## How to reproduce

Requirements: Python 3.12 and Power BI Desktop.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python baixar_m5.py      # downloads M5 (48 MB) into data/raw/
.venv\Scripts\python refazer.py        # simulates, classifies and writes the CSVs to powerbi/dados/
.venv\Scripts\python gerar_pbip.py     # builds the Power BI project with this machine's path
.venv\Scripts\python -m pytest         # tests (including the check of this README's numbers)
```

Open `powerbi/gestao-estoque-varejo.pbip` in Power BI Desktop and click **Refresh** to load the CSVs. The data folder is the `PastaDados` parameter (Transform data → Parameters); `gerar_pbip.py` already writes it with this machine's path.

Tableau: `.venv\Scripts\python tableau\gerar_tableau.py` (after `refazer.py`) writes `tableau/vasco-markets-inventory.twb` (EN) and `tableau/vasco-mercados-estoque.twb` (PT), with the data workbook and the page backgrounds. When opening in Tableau Public, choose "Regenerate extract" for each source.

**English version of the dashboard.** `powerbi-en/` holds the same dashboard in English (titles, measures, categories, flowchart and brand banner "Vasco Markets"); it is generated from the Portuguese one by `traduzir_en.py`, which translates the texts without touching the logic, and the screenshots above come from it. Open `powerbi-en/gestao-estoque-varejo.pbip`, set `PastaDados` to the `powerbi-en/dados/` folder and click **Refresh**. Two details depend on Power BI's own language, which here is Portuguese: the base-map labels and the "All" text of the dropdown filters.

## Source and license

Sales and prices: [M5 Forecasting Accuracy](https://zenodo.org/records/12636070) (Walmart), CC BY 4.0 license. Stock, DC, orders, transit, suppliers, buyers, margin and payment terms: simulated in this project. Fictitious company "Vasco Mercados" ("Vasco Markets" in the English dashboard).
