# What ending Brazil's 6-day work week costs

*Read in: [Português](README.md)*

**Question:** Constitutional Amendment 141/2026 cuts Brazil's maximum work week from 44h to 42h on 16 Dec 2026 and to 40h on 16 Dec 2027, with no pay cut. How much does payroll rise, and in which sectors?

**Answer:** at 40h, from R$ 13.3 bn a month (6.5% of payroll) by hiring to R$ 23.3 bn (11.3%) by paying overtime. 31.3 million people are on 44h contracts, 78% of private formal jobs.

[Open the dashboard](https://public.tableau.com/app/profile/sergio.salles/viz/VascoPolitics-WhatendingBrazils6-dayweekcosts/Sectors) · [Results](#results) · [How the work was done](#how-the-work-was-done)

![Dashboard: cost by sector](docs/painel-setores-en.jpg)

**Tools:** Python, Power BI and Tableau, with the same numbers in Portuguese and English · **Data:** RAIS, CAGED and PNAD Contínua, tens of GB processed file by file and checked against published studies

> [!NOTE]
> "Vasco Politics" is a fictional company, used only as the dashboards' brand. The data is public and official. This is a scenario simulator, not a forecast. It shows the gross cost of fewer hours before any productivity, price or employment adjustment.

## How the work was done

<!-- FLUXO:INICIO -->
<details>
<summary>See the workflow</summary>

```mermaid
flowchart TD
    classDef fonte fill:#1f3a5f,stroke:#7aa2d6,color:#ffffff
    classDef etapa fill:#2f2f2f,stroke:#9a9a9a,color:#ffffff
    classDef extra fill:#3d3d3d,stroke:#9a9a9a,stroke-dasharray:4 3,color:#e6e6e6

    LEI["Amendment 141/2026 (Planalto)<br/>Gives: 44h → 42h → 40h<br/>and who is left out (art. 8)"]:::fonte
    RAIS["RAIS 2025 (MTE)<br/>Gives: contract hours and pay<br/>of every job, industry and size"]:::fonte
    PNAD["PNAD Contínua (IBGE)<br/>7 quarters, 2025 to 2026<br/>Gives: usual hours, domestic workers,<br/>schooling, race and sex"]:::fonte
    CAGED["Novo CAGED (MTE)<br/>Sep 2025 to Aug 2026<br/>Gives: hires each month"]:::fonte
    PWT["Penn World Table (OWID)<br/>Gives: hours per year<br/>in each country"]:::fonte

    AGR["Aggregates file by file<br/>tens of GB become<br/>small tables"]:::etapa
    Q44["Who is on a 44h contract<br/>by sector, industry, size and state"]:::etapa
    ISE["Removes who the amendment exempts<br/>university degree and pay<br/>of 2.5 social security caps or more"]:::etapa
    DUAS["Two ways to cover the hours<br/>hiring: hour 10% dearer<br/>overtime: 17.5% dearer"]:::etapa
    ENC["Payroll taxes by regime<br/>general, Simples, rural, domestic<br/>with 13th salary, vacation and FGTS"]:::etapa
    CUS["Payroll cost<br/>by sector, industry, size and state"]:::etapa
    ROT["Turnover<br/>jobs ÷ normal hiring"]:::etapa
    PAI["Tableau and Power BI dashboards<br/>Portuguese and English"]:::etapa

    OFI["Official MTE total<br/>active jobs on 31 Dec"]:::extra
    SID["SIDRA 5434 and IBGE dictionary<br/>employed by sector, quarter by quarter"]:::extra
    RVP["RAIS × PNAD<br/>two independent sources"]:::extra
    EST["Published studies<br/>Ipea, Dieese, Unicamp/Cesit,<br/>CNI and FecomercioSP,<br/>each on its own indicator"]:::extra
    TES["Tests<br/>every README number<br/>comes from a script"]:::extra

    RAIS --> AGR
    PNAD --> AGR
    CAGED --> AGR
    AGR --> Q44 --> ISE --> DUAS --> CUS
    LEI --> ISE
    LEI --> DUAS
    ENC --> CUS
    CUS --> ROT
    CUS --> PAI
    ROT --> PAI
    PWT --> PAI
    AGR -. "checked against" .-> OFI
    AGR -. "checked against" .-> SID
    Q44 -. "checked against" .-> RVP
    CUS -. "checked against" .-> EST
    PAI -. "checked against" .-> TES
```

</details>
<!-- FLUXO:FIM -->

Blue: public data. Grey: steps of the calculation. Dashed: checks.

**Why these choices:**
- **RAIS for hours:** it records the contract of every formal job, with industry and establishment size. PNAD covers what RAIS lacks (domestic workers and hours actually worked) and serves as a second source.
- **Two ways to cover the hours:** a firm can hire or pay overtime. The real outcome sits between the two, so the dashboard shows both.
- **On each study's own indicator:** each study measures something different (hourly cost, share of contracts, annual cost). The check recomputes the number on the same basis instead of comparing totals that are not comparable.

**Public data:** [Amendment 141/2026](https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/emc141.htm) · [RAIS and Novo CAGED (MTE)](https://www.gov.br/trabalho-e-emprego/pt-br/acesso-a-informacao/acoes-e-programas/programas-projetos-acoes-obras-e-atividades/estatisticas-trabalho/microdados-rais-e-caged) · [PNAD Contínua (IBGE)](https://www.ibge.gov.br/estatisticas/sociais/trabalho/17270-pnad-continua.html) · [SIDRA, table 5434](https://sidra.ibge.gov.br/tabela/5434) · [Penn World Table, via Our World in Data](https://ourworldindata.org/grapher/annual-working-hours-per-worker)

| Check | Against what |
|---|---|
| RAIS active jobs on 31 Dec 2025 | [RAIS 2025 executive summary (MTE)](https://www.gov.br/trabalho-e-emprego/pt-br/acesso-a-informacao/acoes-e-programas/programas-projetos-acoes-obras-e-atividades/estatisticas-trabalho/rais/rais-2025/sumario-executivo_rais-2025.pdf) |
| PNAD employed by sector, each quarter | [SIDRA, table 5434 (IBGE)](https://sidra.ibge.gov.br/tabela/5434) |
| RAIS formal employees × PNAD employees with a work card | The two sources, against each other |
| CAGED: hires minus separations | Each month's net balance |
| Hourly cost of a formal employee | [Ipea, technical note](https://www.gov.br/planalto/pt-br/acompanhe-o-planalto/central-de-conteudo/textos/nt-jornada-e-escala-versaolimpaformatadav_09_02-1.pdf/@@download/file) |
| Share of contracts above 40h | [Dieese, Emprego em Pauta](https://www.dieese.org.br/boletimempregoempauta/2026/boletimEmpregoPauta32.pdf) |
| Who works 40h and 44h | [Unicamp/Cesit](https://pesquisa.ie.unicamp.br/wp-content/uploads/sites/62/2024/11/NotaCesit.pdf) |
| Annual cost to firms | [CNI](https://noticias.portaldaindustria.com.br/noticias/economia/reducao-da-jornada-de-trabalho-pode-aumentar-custo-empresarial-em-ate-r-267-bilhoes-ao-ano/) · [CNI, GDP effect](https://noticias.portaldaindustria.com.br/noticias/institucional/reducao-da-jornada-de-trabalho-ameaca-perda-de-r-76-bilhoes-ao-pib-alerta-cni/) · [FecomercioSP](https://www.fecomercio.com.br/noticia/reducao-de-jornada-de-trabalho-para-40-horas-custaria-r-158-bilhoes-as-empresas) |
| Further reading | [FGV Ibre](https://blogdoibre.fgv.br/posts/o-impacto-economico-imediato-do-fim-da-escala-de-trabalho-6x1) |

The result of each check is under [Results](#results) and on the dashboards' Checks page.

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
- **Overtime or hire** (example: 10 people on 44h, salary of R$ 2,800 and R$ 1,000 in benefits each): at 42h, 20 weekly hours are missing. Overtime alone costs an extra R$ 3,521 a month; hiring one person, R$ 5,225; cutting one and working more overtime, R$ 5,689. Overtime wins in teams of up to 14 people. At 40h it flips: up to 7 people, and for these 10 hiring costs R$ 5,225, against R$ 7,394 of overtime.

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
6. **Overtime or hire:** overtime costs 1.75 times a regular hour but brings no benefits. Each hire is a whole person, with salary, payroll taxes and benefits. The calculation (`cobertura`, in `src/custo.py`) compares every option, with up to 10 overtime hours per person a week (labour code, art. 59).
7. **Checks:** against Ipea, Dieese, Unicamp/Cesit, CNI and FecomercioSP, using each study's own indicator.

## Limits

- **Not included:**
  - The second weekly rest day (art. 7, XV), which also applies to those already on 40h or less.
  - Hiring costs, benefits (only on the Overtime or hire page) and payroll tax relief.
  - The rebalancing of government contracts (art. 9).
- **No second-order effects:** productivity, prices and employment are not modelled. The jobs figure is a mechanical ceiling: the lost hours divided by a 40h contract. It is not a hiring forecast.
- **Benefits per person:** what counts is what the firm actually pays, net of what is deducted from the employee (charged canteen meals, part of the health plan), and each firm has its own policy. The R$ 1,000 a month is a starting point, not a statistic. It adds an [average meal allowance of R$ 537 (Pluxee, 2025)](https://contadores.cnt.br/projetos/34/noticias/empresariais/2025/09/19/mesmo-recebendo-vale-alimentacao-custo-das-refeicoes-pesa-no-bolso-do-trabalhador-mostra-pesquisa.html) and an assumed R$ 460 or so for a health plan, for which we found no official average. Replace it with your firm's figure. Hiring and severance costs, and higher overtime set by union agreements, are not included.
- **A 44h contract is not the same as a 6-day schedule:** RAIS records contract hours, not the pattern of days.
- **Firm size:** this is the size of the workplace, not of the company. The art. 5 measures for small firms depend on a complementary law and are not included.
- **Informal workers:** excluded, because the amendment covers formal contracts.

## Dashboards

Tableau Public: [English](https://public.tableau.com/app/profile/sergio.salles/viz/VascoPolitics-WhatendingBrazils6-dayweekcosts/Sectors) · [Portuguese](https://public.tableau.com/app/profile/sergio.salles/viz/VascoPoltica-Quantocustaofimdaescala6x1/Setores)

Nine pages, the same in both tools:

- **Sectors:** ranking of the increase.
- **Your sector:** where the increase comes from.
- **Your industry:** CNAE divisions and turnover.
- **Who works 44h:** schooling, race, sex and pay.
- **Firm size:** size of the workplace.
- **States and countries:** where the increase weighs and how Brazil compares.
- **Your firm:** a simulator with headcount, hours, salary and tax regime.
- **Overtime or hire:** how far overtime pays off, when to hire, and what happens when the team size changes, with the benefits each hire receives.
- **Checks:** comparison with studies, with links.

| | Portuguese | English |
|---|---|---|
| Tableau | `tableau/vasco-trabalho-jornada.twb` | `tableau/vasco-labour-hours.twb` |
| Power BI | `powerbi/vasco-trabalho-jornada.pbip` | `powerbi/vasco-labour-hours.pbip` |

![Overtime or hire](docs/painel-extra-ou-contratar-en.jpg)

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
