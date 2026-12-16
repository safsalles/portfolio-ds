# portfolio-ds

*Read in: [Português](README.md)*

Data analyst with a master's degree, focused on retail, operations and data-driven decisions. Each project starts from a business question and ends in an answer you can check: one script rebuilds everything from scratch and tests verify the numbers in the READMEs.

[![Tests](https://github.com/safsalles/portfolio-ds/actions/workflows/testes.yml/badge.svg)](https://github.com/safsalles/portfolio-ds/actions/workflows/testes.yml)

## Start here

| Project | The question | The answer | Data |
| --- | --- | --- | --- |
| [E-commerce Pricing and Revenue](varejo/pricing-olist/README.en.md) | Which categories lose sales if the price goes up, and which do not need a promotion? | Price elasticity for 28 categories, with confidence intervals, and a list of priority products | Real (Olist) |
| [Retail Stockouts and Lost Sales](varejo/gestao-estoque-varejo/README.en.md) | What is missing in the stores, what does it cost, and who fixes it? | Each stockout becomes a cause with an owner and a suggested transfer between stores | Real sales, simulated stock |
| [Call Center Staffing](operacoes/dimensionamento-equipe/README.en.md) | How many people to schedule each hour to answer the calls? | Demand forecast on 2 million calls and Erlang C staffing (queueing theory), with a simulator | Real calls, fictional team |

*Each project opens with the question and a one-page answer. The "Data" column in each table says what is real and what is fictional.*

## Projects

### Retail

| Project | What it does | Technologies | Data |
| --- | --- | --- | --- |
| [E-commerce Pricing and Revenue](varejo/pricing-olist/README.en.md) | Using Olist's public data, shows where the revenue comes from (region, ABC curve), estimates price elasticity for 28 categories, separates those that need price monitoring from those that do not need discounts and lists priority products; a 6-page Power BI dashboard, also on [Tableau Public](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMarkets-Pricingandrevenueine-commerce/Home), and a demand forecast with an openly reported negative result | Power BI, Power Query (M), DAX, Tableau, Python, pandas, pytest | Real (Olist) |
| [Product Photos from Barcodes](varejo/fotos-por-codigo-de-barras/README.en.md) | For retail, e-commerce and CRM apps: starts from a product list with barcodes, searches the web for each product's photo, assigns a confidence level and sets aside what needs review; tested on supermarket, cosmetics and medicine samples, with hit rates and limits published | Python, image search API (Serper), pytest | Real samples |
| [Retail Stockouts and Lost Sales](varejo/gestao-estoque-varejo/README.en.md) | Shows what is missing in the stores today, what it costs in lost sales and where stock is in the wrong place; each stockout gets a cause and an owning team, with suggested store-to-store transfers; a 9-page dashboard in Power BI and Tableau on real M5 (Walmart) sales and simulated stock | Python, numpy, Power BI, DAX, Tableau, pytest | Real sales, simulated stock |
| [How Much to Buy: Open to Buy](varejo/open-to-buy/README.en.md) | Forecasts demand for 7 departments, estimates price elasticity and works out how much to buy each month, with price scenarios; tests machine learning against a simple method, which was more accurate, and repeats the selection every month with error alerts; a five-page dashboard in Power BI and on [Tableau Public](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMarkets-Howmuchtobuyopentobuy/Summary) ([Portuguese](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMercados-Quantocompraropentobuy/Resumo)) | Python, pandas, scikit-learn, time series, Power BI, DAX, Tableau, pytest | Real sales and prices (M5, Walmart); simulated stock, cost and orders |
| [Customers and Demand with SQL and BigQuery ML](varejo/thelook-bigquery-ml/README.en.md) | Using only SQL in BigQuery, splits an online store's customers into 4 RFM segments (k-means), flags who is most likely to buy again within 90 days (logistic regression vs. boosted trees, judged by lift) and forecasts weekly revenue by category (ARIMA_PLUS) against a naive model; a five-page [Tableau Public dashboard](https://public.tableau.com/app/profile/sergio.salles/viz/VascoFashion-Customersrepurchaseanddemand/Home) built by script | SQL, BigQuery ML, Python, Tableau, pytest | Synthetic (thelook, Google) |

### Operations and logistics

| Project | What it does | Technologies | Data |
| --- | --- | --- | --- |
| [Call Center Staffing](operacoes/dimensionamento-equipe/README.en.md) | Workforce Management: aggregates 2 million NYC 311 calls by hour, forecasts demand, sizes the team (Erlang C) and simulates the queue with a choice of distributions, fitted to real service times (Technion data), in an app that shows the effect of hiring or letting people go. Team and assumptions are fictional | Python, PySpark, Databricks, time series, Erlang C, simulation, Streamlit, pytest | Real calls, fictional team |

### Football Analytics

| Project | What it does | Technologies | Data |
| --- | --- | --- | --- |
| [Best Lineup and Signings](futebol-analytics/escalacao-e-contratacoes/README.en.md) | Lineup (MEM-GA) and signings (GA-MEM) with 2017 Brazilian Championship data, from my master's dissertation, using mem-ga | Python, NumPy, genetic algorithm | Real (2017 Brazilian league) |
| [Efficient, Low-Cost Players](futebol-analytics/eficiencia-dea/README.en.md) | Measures the efficiency of 739 players from the 2026 Brazilian first and second divisions by position, with AHP-based weights, compares six methods and lists efficient, low-priced players; revisits my 2018 paper; dashboard in Power BI and on [Tableau Public](https://public.tableau.com/app/profile/sergio.salles/viz/VascoScout-PlayerandclubefficiencyDEA/Home) | Python, DEA, AHP, TOPSIS, linear programming (SciPy), Matplotlib, Power BI, Tableau | Real (2026 Series A and B) |

### Public sector

| Project | What it does | Technologies | Data |
| --- | --- | --- | --- |
| [How Brazil's Congress Really Votes](setor-publico/votacao-camara-kmeans/README.en.md) | Redoes the ENMC 2019 paper: clusters 498 deputies by 195 votes in 2016 and shows votes split into 2 blocs, not 25 parties; a decision tree singles out PEC 241 as the key vote | Python, scikit-learn, k-means, decision tree | Real (2016 votes) |
| [What ending Brazil's 6-day week costs](setor-publico/escala-5x2-folha/README.en.md) | Measures how much payroll rises when the work week drops from 44h to 40h (Amendment 141/2026), by sector, industry, firm size and state, from RAIS, CAGED and PNAD Contínua microdata; checked against Ipea, Dieese, Unicamp and CNI studies. Tableau and Power BI dashboards with a firm simulator | Python, pandas, public microdata, Tableau, Power BI, pytest | Real public data, fictional brand |

### Group Formation Method

| Project | What it does | Technologies | Data |
| --- | --- | --- | --- |
| [Group Formation Method (memga)](metodo-formacao-grupos/README.en.md) | The Multiple Choice Method as a package for Python ([PyPI](https://pypi.org/project/memga/)), R ([R-universe](https://safsalles.r-universe.dev/memga)) and MATLAB ([File Exchange](https://www.mathworks.com/matlabcentral/fileexchange/185196-memga-multiple-choice-method-for-selecting-sets-of-alternatives)), with two scoring rules, exhaustive search and a genetic algorithm, two fictional examples and a [DOI](https://doi.org/10.5281/zenodo.24062574) | Python, R, MATLAB, genetic algorithm | Fictional examples |

## Other projects

### Shared resources

| Project | What it does | Technologies | Data |
| --- | --- | --- | --- |
| [Dashboard Brand Kit](auxiliar/marca-vasco/README.en.md) | Brand system for the fictional companies used in the dashboards: logo, banner, colors and Power BI theme generated by a script from the line of business and the symbol | Python, Pillow, Power BI (theme), pytest | Fictional |

### Everyday life

| Project | What it does | Technologies | Data |
| --- | --- | --- | --- |
| [Job Finder](qualidade-de-vida/job-finder/README.en.md) | Double-click Windows program (no Python needed) that searches 8 job sources (LinkedIn, Gupy, Glassdoor, InfoJobs, Vagas.com, Remotar, Sólides and GeekHunter); each person sets job titles and filters per work model (remote, hybrid, on-site) and sees the jobs on a local page, with an application history | Python, Playwright, PyInstaller, pytest | Live job listings, personal use |
| [Flight and Miles Tracker](qualidade-de-vida/monitor-passagens/README.en.md) | Checks every day the price of the trip you configure (destinations, dates, passengers, baggage and minimum layover), including open-jaw returns; keeps the price history, alerts on price drops or cheap miles promotions and compares cash and miles; has a browser interface that saves every consultation to review the next day | Python, SerpApi, Streamlit, pytest, Windows Task Scheduler | Live prices, sample trip |
| [Multilingual Résumé Generator](qualidade-de-vida/gerador-curriculos/README.en.md) | Generates PDF résumés in 3 languages and role-specific versions from a single database of my career, with validation and automatic checks | Python, YAML, python-docx, pytest | Personal data |
