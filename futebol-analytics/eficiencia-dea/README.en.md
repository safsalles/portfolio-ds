# Efficient, Low-Cost Players

*Read in: [Português](README.md)*

**Question:** who delivers more than their minutes on the pitch and the size of their club would suggest?

**Answer:** 102 of 739 players in the 2026 Brazilian first (Série A) and second (Série B) divisions\*, or 13.8%. The score compares each player only with others in the same position, using Data Envelopment Analysis (DEA).

[Open the interactive dashboard](https://safsalles.github.io/portfolio-ds/futebol-analytics/eficiencia-dea/painel/) (in Portuguese) · [Efficient and low-priced](#efficient-and-low-priced) · [Clubs](#club-efficiency-the-2016-paper-in-2026)

![Efficient players by position](figuras/en/eficientes_por_posicao.png)

**Tools:** Python (DEA, AHP), Power BI and Tableau · **Data:** FotMob, match by match

<sub>\* Data collected on 22 November 2026, before the end of the season. Série A: rounds 1 to 35 complete plus 3 of the 10 matches of round 36 (353 of 380 matches). Série B: all 38 rounds of the regular stage, without the promotion play-offs. Copa do Brasil and Libertadores still without their finals.</sub>

<details>
<summary>Dashboard in Power BI and Tableau</summary>

Also in **Power BI** (`powerbi/eficiencia-dea.pbip`, 7 pages, in Portuguese, e.g. [home](docs/painel-1-inicio.jpg), [low-priced](docs/painel-3-baratos.jpg), [clubs](docs/painel-5-clubes.jpg), [club efficiency](docs/painel-6-clube-eficiente.jpg)). To refresh it, set the `PastaDados` parameter in Transform data to the `powerbi/dados/` folder on your machine.

And in **Tableau** ([open on Tableau Public](https://public.tableau.com/app/profile/sergio.salles/viz/VascoScout-PlayerandclubefficiencyDEA/Home); Portuguese version: [open](https://public.tableau.com/app/profile/sergio.salles/viz/VascoScout-EficinciadejogadoreseclubesDEA/Incio)), with the same 7 pages and the same numbers (e.g. [home](docs/en/home.jpg), [frontier](docs/en/frontier.jpg), [low-priced](docs/en/bargains.jpg), [player](docs/en/player.jpg), [clubs](docs/en/clubs.jpg), [club efficiency](docs/en/efficient-club.jpg)). `python tableau/gerar_tableau.py` rebuilds the workbook `tableau/vasco-scout.twb` from `powerbi/dados/`; when opening it in Tableau Public, choose "Regenerate extract" for each data source.

</details>

## Objective and source paper

The objective of this analysis comes from a paper I published in 2018 with three co-authors:

> SALLES, S. A. F.; ALMEIDA, L. C.; HORA, H. R. M.; ERTHAL JÚNIOR, M. **Análise da eficiência de jogadores dos principais campeonatos europeus de futebol através de DEA** (Efficiency analysis of players in the main European football leagues using DEA). Pesquisa Operacional para o Desenvolvimento, v. 10, n. 1, p. 9-26, 2018. [Read the paper](https://doi.org/10.4322/PODes.2018.002) (in Portuguese).

The paper measured, by position, the efficiency of players from seven European leagues in the 2015/2016 season and tested two hypotheses: the higher the market value, the more efficient the player (H1); and players are more efficient in the middle stage of their careers (H2).

Here the question is taken to Brazilian football and extended:

| | 2018 paper | This project |
| --- | --- | --- |
| Competitions | seven European leagues, 2015/2016 | 2026 Série A and B, plus cups |
| Players evaluated | 1,799 | 739 |
| Methods | DEA CCR | CCR with AHP weights, compared with five others |
| Efficient | 49% | 13.8% (52.5% without the weights) |
| H1 and H2 | no relevant relationship | no relevant relationship |
| Practical use | classification by position, league and club | also efficient low-priced players, and what makes each one efficient |

The shares of efficient players are not directly comparable, because the sample, the variables and the model all change.

A second paper, on the efficiency of **clubs** in the 2016 Brasileirão, was also redone with 2026 data: see [Club efficiency](#club-efficiency-the-2016-paper-in-2026).

## Steps and methodology

<details>
<summary>See the workflow</summary>

```mermaid
flowchart LR
    classDef fonte fill:#1f3a5f,stroke:#7aa2d6,color:#ffffff
    classDef etapa fill:#2f2f2f,stroke:#9a9a9a,color:#ffffff
    classDef extra fill:#3d3d3d,stroke:#9a9a9a,stroke-dasharray:4 3,color:#e6e6e6

    ART["2018 paper<br/>Gives: question, method,<br/>filter and hypotheses"]:::fonte
    PART["FotMob, match level*<br/>Gives: statistics and line-ups<br/>5 competitions, 40 clubs"]:::fonte
    PERF["FotMob, profile<br/>Gives: position, foot, age<br/>and market value"]:::fonte
    AHP["My judgements (AHP)<br/>Gives: weight of each category<br/>Why: without weights,<br/>52.5% would be efficient"]:::fonte
    TAB["League tables*<br/>Give: points per match"]:::fonte

    BASE["One row per player<br/>10 position groups<br/>to compare similar roles"]:::etapa
    FIL["Minutes filter<br/>739 of 1,477 players<br/>the paper's rule"]:::etapa
    OUT["Outputs by position<br/>redundant variables removed<br/>errors in one index"]:::etapa
    IN["Inputs<br/>minutes and log of<br/>squad value"]:::etapa
    XG["Attack only<br/>xG + xA as an input"]:::extra
    DEA["Main DEA<br/>weight-restricted CCR<br/>13.8% efficient"]:::etapa

    COMP["Five other methods<br/>how much the result<br/>depends on the choice"]:::etapa
    SOXG["xG only, no DEA<br/>is one measure enough?"]:::extra
    MIN["Cut-offs of 600, 1,200 and 1,500<br/>conclusions hold"]:::extra
    EXP["Why someone is efficient<br/>beyond the frontier and<br/>deciding criterion"]:::etapa
    ARV["Decision trees<br/>approximate summary"]:::extra
    BAR["Efficient and low-priced<br/>practical use"]:::etapa
    HIP["The paper's hypotheses<br/>market value and age"]:::etapa
    CLU["Clubs<br/>efficiency x points"]:::etapa

    PART --> BASE
    PERF --> BASE
    BASE --> FIL
    ART -.-> FIL
    FIL --> OUT --> DEA
    FIL --> IN --> DEA
    FIL -. "attack" .-> XG -.-> DEA
    AHP --> DEA
    FIL -. "tests the cut-off" .-> MIN
    MIN -. "checks" .-> DEA
    DEA --> COMP
    COMP -. "compares" .-> SOXG
    DEA --> EXP --> ARV
    DEA --> BAR
    PERF -- "value" --> BAR
    DEA --> HIP
    ART -. "H1 and H2" .-> HIP
    DEA --> CLU
    TAB --> CLU
```

</details>

Blue boxes are sources; dashed ones are side or checking paths.

| Step | Choice | Why |
| --- | --- | --- |
| Question | Efficiency by position | It comes from the 2018 paper; here it moves to Brazilian football, with a focus on practical use |
| Data | Match level, only players of the 40 clubs | Shows where each one played in the line-ups; the cups add observed minutes |
| Filter | Half with the most minutes | The paper's rule; avoids judging those who barely played, and other cut-offs keep the conclusions |
| Positions | Ten groups, sides split | Each player is only compared with others in a similar role |
| Variables | Log of squad value, xG + xA combined, errors in one index, cut at \|r\| ≥ 0.60 | Raw value reversed the comparison between divisions; repeated inputs and outputs make too many players look efficient |
| Weights | Fixed share per category, set by AHP | Without restrictions 52.5% would be efficient; AHP gives an established procedure, with one person's judgements |
| Model | Weight-restricted CCR | Combines several measures without letting each player pick their own weights; the comparison shows how much the method matters |
| Explanation | Beyond the frontier, deciding criterion and trees | The score stops at 1 and does not say who stands out more, or why |
| Tests | Minutes cut-offs, xG without DEA, value, age and clubs | Check whether the conclusions hold and repeat the paper's hypotheses |

## Main results

Results for the partial season\* described at the top.

- **13.8% of players are efficient** (102 of 739) in the main model. Without weight restrictions, as in 2018, it would be 52.5% (49% in the paper).
- **Clubs that earn more points have players with higher scores.** The correlation between a club's mean score and its points per match is 0.46 (0.64 in Série A and 0.35 in Série B). In 2018 the number of efficient players per club was unrelated to points (-0.06); here the correlation is 0.32.
- **Market value says little about efficiency** (r = 0.08), as in 2018.
- **Neither does age** (r = 0.06), as in 2018.

## Who is efficient, by position

A DEA score stops at 1. To show how far each efficient player goes beyond the others, the frontier is recalculated without that player: 1.60 means reaching 60% further than the frontier formed by the rest of the group. Each line also shows the deciding category, explained in the next section. Click a position to open its chart.

<details>
<summary><b>Striker</b>: 4 efficient, led by Martin Braithwaite (Grêmio), 1.60</summary>

![Striker](figuras/en/fronteira_atacante.png)

</details>

<details>
<summary><b>Winger</b>: 11 efficient, led by Adson (Vasco da Gama), 1.44</summary>

![Winger](figuras/en/fronteira_ponta.png)

</details>

<details>
<summary><b>Attacking midfielder</b>: 12 efficient, led by Juninho (Novorizontino), 1.57</summary>

![Attacking midfielder](figuras/en/fronteira_meia_atacante.png)

</details>

<details>
<summary><b>Defensive/central midfielder</b>: 12 efficient, led by Zé Vitor (Vitória), 1.45</summary>

![Defensive/central midfielder](figuras/en/fronteira_volante.png)

</details>

<details>
<summary><b>Full-back</b>: 27 efficient, led by José Rodríguez (Vasco da Gama), 1.41</summary>

![Full-back](figuras/en/fronteira_lateral.png)

</details>

<details>
<summary><b>Centre-back</b>: 24 efficient, led by João Victor (Mirassol), 1.24</summary>

![Centre-back](figuras/en/fronteira_zagueiro.png)

</details>

<details>
<summary><b>Goalkeeper</b>: 12 efficient, led by Pedro Morisco (Coritiba), 1.20</summary>

![Goalkeeper](figuras/en/fronteira_goleiro.png)

</details>

## What makes each one efficient

### Deciding category

The model is run again without one category at a time; the one whose removal lowers a player's score the most is the deciding one. 22 of the 102 efficient players stay efficient without any single category.

| Position | Efficient | Most frequent deciding category | Lose efficiency without it |
| --- | --- | --- | --- |
| Striker | 4 | goals (2) | 1 |
| Winger | 11 | goals (5) | 4 |
| Attacking midfielder | 12 | creation (5) | 5 |
| Defensive/central midfielder | 12 | defence (6) | 7 |
| Full-back | 27 | defence (14) | 16 |
| Centre-back | 24 | ground defending (11) | 16 |
| Goalkeeper | 12 | saves (8) | 6 |

### Decision trees

The trees are **not** the model. They summarise which statistics separate efficient players from the rest. “Describes” is the share of players the tree shown classifies correctly; “unseen” is measured leaving one player out at a time. Because efficient players are rare, answering “nobody is efficient” would already score high (last column), and on unseen players no tree beats that. Read them as a description of this sample, not as a prediction rule. The charts are in Portuguese.

| Position | Describes | Efficient captured | Unseen: accuracy | Unseen: efficient found | “Nobody” |
| --- | --- | --- | --- | --- | --- |
| Striker | 89% | 4 of 4 | 82% | 2 of 4 | 94% |
| Winger | 87% | 11 of 11 | 80% | 5 of 11 | 91% |
| Attacking midfielder | 85% | 12 of 12 | 69% | 9 of 12 | 81% |
| Defensive/central midfielder | 86% | 12 of 12 | 74% | 4 of 12 | 92% |
| Full-back | 90% | 24 of 27 | 69% | 10 of 27 | 80% |
| Centre-back | 83% | 24 of 24 | 74% | 16 of 24 | 84% |
| Goalkeeper | 85% | 12 of 12 | 78% | 8 of 12 | 78% |

<details>
<summary><b>Striker</b>: describes 89% of cases</summary>

![Striker](figuras/en/arvore_atacante.png)

</details>

<details>
<summary><b>Winger</b>: describes 87% of cases</summary>

![Winger](figuras/en/arvore_ponta.png)

</details>

<details>
<summary><b>Attacking midfielder</b>: describes 85% of cases</summary>

![Attacking midfielder](figuras/en/arvore_meia_atacante.png)

</details>

<details>
<summary><b>Defensive/central midfielder</b>: describes 86% of cases</summary>

![Defensive/central midfielder](figuras/en/arvore_volante.png)

</details>

<details>
<summary><b>Full-back</b>: describes 90% of cases</summary>

![Full-back](figuras/en/arvore_lateral.png)

</details>

<details>
<summary><b>Centre-back</b>: describes 83% of cases</summary>

![Centre-back](figuras/en/arvore_zagueiro.png)

</details>

<details>
<summary><b>Goalkeeper</b>: describes 85% of cases</summary>

![Goalkeeper](figuras/en/arvore_goleiro.png)

</details>

## Clubs

![Clubs](figuras/en/clubes_nota_pontos.png)

### Club efficiency: the 2016 paper in 2026

Before the player paper, the same co-authors and I wrote a paper on the **clubs** of the 2016 Brasileirão (*Measuring football club efficiency with DEA: a case study of the 2016 Brazilian Championship*, in Portuguese). The design: output-oriented DEA CCR, with **matches, squad value and budget** as inputs and **wins, goals scored, goals conceded (inverted) and points** as outputs, which are the league's own ranking criteria.

[10_clubes_dea.py](10_clubes_dea.py) first reproduces the paper's table with this project's [dea.py](dea.py) (all 20 scores match to two decimals, and the budget × points correlation gives the same 0.61), then applies the model to 2026, one frontier per division. Two new sources:

- **Final league table** ([clubes/tabela_final_2026.csv](clubes/tabela_final_2026.csv)): the Brasileirão ended on 2 December, after the player data was collected. The 38-round table comes from Wikipedia; the 20 Série B clubs match exactly the matches I had collected (matches, wins, goals and points), and Série A is consistent with the partial data. Worth checking Série A against the CBF before quoting it.
- **2025 revenue** in place of the budget ([clubes/receitas_2025.csv](clubes/receitas_2025.csv), with the source of each figure): the Sports Value report of May 2026 for 28 clubs and the clubs' own statements for 6 more. I could not find revenue for 6 Série B clubs (Cuiabá, Ponte Preta, São Bernardo, Londrina, Operário-PR and Vila Nova); they are left out of this model.

**The paper's model does not separate the clubs in 2026**: 14 of 20 Série A clubs and 7 of 14 Série B clubs sit on the frontier. Three reasons. (1) "Matches" is the same for everyone, so it is an input with no discriminating power. (2) CCR with linear inputs assumes points grow in proportion to money, and a club 25 times richer does not win 25 times more points; any cheap club becomes a reference. (3) The four outputs repeat each other (points already count wins). The same adjustments that improved the player model fix this:

| | Paper's model | Adjusted model |
| --- | --- | --- |
| Inputs | matches, squad value and revenue, linear | squad value and revenue, in log |
| Outputs | wins, goals scored, goals conceded (inverted), points | points, goals scored and goals conceded (inverted), per match |
| Weights | free | 50% points, 25% attack, 25% defence |
| Efficient in Série A / Série B | 14 of 20 / 7 of 14 | 1 of 20 / 1 of 14 |

The 50/25/25 weights are my choice (points are the league's ranking criterion) and did not go through AHP. Without the restriction there are 4 efficient clubs in Série A and 3 in B.

**But the adjusted score is still largely the league table**: the Spearman correlation between score and position is −0.88 in Série A and −0.92 in Série B. Anyone who knew the standings could predict the score without any method. So a second, simpler measure is added that answers "how much did the club do beyond what its money predicts": **points per match above expectation**. It is the residual of a regression of points per match on the log of squad value and revenue, one per division. It barely depends on how much the club earns (correlation with revenue of 0.03 in Série A and 0.13 in B) and in Série A it comes apart from the table (correlation with position of −0.54).

| | 2016 paper | Série A 2026 | Série B 2026 |
| --- | --- | --- | --- |
| Clubs in the model | 20 | 20 | 14 of 20 |
| Revenue × points per match correlation | 0.61 | 0.69 | 0.16 |
| How much money explains of points (R²) | — | 0.67 | 0.18 |
| Spearman: adjusted score × position | — | −0.88 | −0.92 |
| Spearman: above expectation × position | — | −0.54 | −0.81 |

![Points per game above or below what squad value and revenue predict, by Série A club](figuras/en/clubes_acima_do_esperado.png)

- **Who does more than money predicts**: Flamengo (+0.44 points per match), Mirassol (15th, +0.25) and Palmeiras (+0.21) in Série A; Novorizontino (+0.44), Juventude (+0.39) and Atlético-GO (6th, +0.20) in Série B. Mirassol, 15th, is the case the table alone hides.
- **Who does less**: Botafogo, third-highest revenue in the country (R$ 1.39 billion) and 17th, is the worst in Série A on both measures (score 0.50; −0.43 points per match), the role Flamengo had in 2016. Corinthians (−0.33) and Vasco (−0.24) follow. In Série B, América-MG (−0.62) and Athletic-MG and Ceará (−0.29 and −0.28).
- **Money matters more in Série A than in 2016** and hardly at all in Série B (R² of 0.18), which is why the Série B score almost repeats the table.
- **An efficient club is not a club of efficient players**: the Spearman correlation between the adjusted score and the average score of the club's players is 0.53 in Série A and 0.12 in Série B (0.42 and 0.08 for points above expectation). The club turns money into points; the player turns minutes into output.

<details>
<summary>All clubs (revenue in R$ millions; above expectation in points per match)</summary>

Final 2026 position. "Paper": the paper's model. No revenue found for the 6 Série B clubs marked n/d; their points above expectation, computed with squad value only, are in [resultados_clubes_2026.csv](clubes/resultados_clubes_2026.csv).

**Série A**

| Position | Club | 2025 revenue | Points | Adjusted score | Paper | Above expectation |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | Flamengo | 2,090 | 82 | 1.00 | 1.00 | +0.44 |
| 2 | Palmeiras | 1,696 | 75 | 0.97 | 1.00 | +0.21 |
| 3 | Cruzeiro | 677 | 72 | 0.91 | 1.00 | +0.19 |
| 4 | Fluminense | 1,022 | 63 | 0.83 | 1.00 | +0.16 |
| 5 | Bahia | 562 | 60 | 0.85 | 1.00 | −0.00 |
| 6 | Athletico Paranaense | 436 | 58 | 0.85 | 1.00 | +0.08 |
| 7 | Santos | 678 | 56 | 0.77 | 1.00 | +0.05 |
| 8 | RB Bragantino | 637 | 53 | 0.80 | 1.00 | −0.05 |
| 9 | Vasco da Gama | 570 | 53 | 0.76 | 0.89 | −0.24 |
| 10 | Atlético-MG | 670 | 52 | 0.76 | 0.94 | −0.12 |
| 11 | São Paulo | 1,085 | 49 | 0.70 | 1.00 | −0.02 |
| 12 | Corinthians | 971 | 47 | 0.70 | 0.87 | −0.33 |
| 13 | Coritiba | 139 | 47 | 0.85 | 1.00 | +0.11 |
| 14 | Vitória | 200 | 44 | 0.71 | 1.00 | +0.11 |
| 15 | Mirassol | 180 | 44 | 0.82 | 1.00 | +0.25 |
| 16 | Grêmio | 737 | 44 | 0.64 | 0.86 | −0.10 |
| 17 | Botafogo | 1,388 | 43 | 0.50 | 0.74 | −0.43 |
| 18 | Internacional | 656 | 41 | 0.62 | 0.87 | −0.21 |
| 19 | Remo | 83 | 32 | 0.64 | 1.00 | +0.04 |
| 20 | Chapecoense | 33 | 25 | 0.58 | 1.00 | −0.13 |

**Série B**

| Position | Club | 2025 revenue | Points | Adjusted score | Paper | Above expectation |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | Novorizontino | 70 | 73 | 1.00 | 1.00 | +0.44 |
| 2 | Juventude | 119 | 71 | 0.95 | 1.00 | +0.39 |
| 3 | Vila Nova | n/d | 66 | — | — | — |
| 4 | Fortaleza | 304 | 65 | 0.82 | 0.91 | +0.12 |
| 5 | Criciúma | 56 | 62 | 0.85 | 1.00 | +0.09 |
| 6 | Atlético-GO | 77 | 61 | 0.83 | 1.00 | +0.20 |
| 7 | CRB | 47 | 59 | 0.85 | 1.00 | +0.08 |
| 8 | Goiás | 48 | 58 | 0.80 | 1.00 | +0.10 |
| 9 | Sport Recife | 183 | 58 | 0.77 | 0.80 | −0.11 |
| 10 | Operário-PR | n/d | 57 | — | — | — |
| 11 | São Bernardo | n/d | 53 | — | — | — |
| 12 | Botafogo SP | 44 | 51 | 0.81 | 1.00 | +0.03 |
| 13 | Athletic Club MG | 43 | 48 | 0.77 | 0.96 | −0.29 |
| 14 | Cuiabá | n/d | 47 | — | — | — |
| 15 | Náutico | 31 | 46 | 0.77 | 1.00 | +0.12 |
| 16 | Ceará | 255 | 44 | 0.61 | 0.64 | −0.28 |
| 17 | Avaí | 42 | 43 | 0.69 | 0.88 | −0.28 |
| 18 | Londrina | n/d | 35 | — | — | — |
| 19 | América-MG | 72 | 29 | 0.43 | 0.54 | −0.62 |
| 20 | Ponte Preta | n/d | 15 | — | — | — |

</details>

Limits specific to this part: revenue is from 2025 and the league is 2026; the sources measure revenue in slightly different ways (with or without player sales, gross or net); squad value adds up only players with a value in the source; 20 clubs per division is few for DEA and for the regression; and the player analysis still uses the data collected up to 22 November 2026 (a partial snapshot of the season).

## Efficient and low-priced

Efficient players with a market value **below the median of their own group**, up to three per group, ordered by cross-efficiency. “Low-priced” is therefore relative: the same value can be cheap in one group and not in another, and some are far below the median while others are close to it. Market values are estimates published by the source.

| Position | Player (club) | Age | Market value (€ million) | Group median | % of median |
| --- | --- | --- | --- | --- | --- |
| Goalkeeper | Jandrei (Juventude) | 33 | 0.33 | 0.57 | 58% |
| Goalkeeper | Alex Alves (São Bernardo) | 40 | 0.15 | 0.57 | 26% |
| Goalkeeper | Paulo Vítor (Atlético-GO) | 37 | 0.27 | 0.57 | 48% |
| Right-back | Tinga (Coritiba) | 33 | 0.29 | 0.76 | 38% |
| Right-back | Warley (Atlético-GO) | 27 | 0.35 | 0.76 | 46% |
| Right-back | Fágner (Cruzeiro) | 37 | 0.37 | 0.76 | 48% |
| Left-back | Gabriel Feliciano (Operário-PR) | 25 | 0.52 | 0.80 | 65% |
| Left-back | Jamerson (Vitória) | 28 | 0.43 | 0.80 | 54% |
| Left-back | Reinaldo (Mirassol) | 37 | 0.56 | 0.80 | 71% |
| Right centre-back | César (Criciúma) | 33 | 0.19 | 0.58 | 34% |
| Right centre-back | Junior Barreto (Atlético-GO) | 28 | 0.35 | 0.58 | 60% |
| Right centre-back | Rodrigo (Criciúma) | 39 | 0.27 | 0.58 | 48% |
| Left centre-back | Lyncon (CRB) | 21 | 0.55 | 0.65 | 84% |
| Left centre-back | Luizão (Ceará) | 34 | 0.30 | 0.65 | 46% |
| Left centre-back | Wallace (Botafogo SP) | 32 | 0.21 | 0.65 | 32% |
| Defensive/central midfielder | Gabriel Pires (Juventude) | 33 | 0.21 | 0.90 | 24% |
| Defensive/central midfielder | Éverton Ribeiro (Bahia) | 37 | 0.67 | 0.90 | 75% |
| Defensive/central midfielder | Biel (Sport Recife) | 24 | 0.54 | 0.90 | 60% |
| Attacking midfielder | Crystopher (CRB) | 28 | 0.27 | 0.94 | 29% |
| Attacking midfielder | Marrony (Atlético-GO) | 27 | 0.33 | 0.94 | 35% |
| Attacking midfielder | Everton Morelli (Botafogo SP) | 29 | 0.91 | 0.94 | 96% |
| Right winger | Vinícius (Náutico) | 33 | 0.20 | 1.74 | 12% |
| Left winger | Bernard (Atlético-MG) | 34 | 0.66 | 0.77 | 86% |
| Striker | Martin Braithwaite (Grêmio) | 35 | 0.78 | 1.01 | 77% |

![Value and efficiency](figuras/en/valor_vs_eficiencia.png)

72 of the 739 players have no market value at the source and are left out of this chart and the list.

## DEA against a single measure

![DEA and xG](figuras/en/dea_vs_xg.png)

For strikers and wingers the score closely follows goals minus xG (Spearman from 0.76 to 0.86). This is largely a consequence of the design: goals weigh more than 60% and xG is an input. For attacking midfielders, where assists weigh as much as goals, the correlation drops to 0.37.

## Data

Match-level statistics from [FotMob](https://www.fotmob.com/) for five 2026 competitions: Série A, Série B, Copa do Brasil, Copa Libertadores and Copa Sudamericana. Only players from the 40 Série A and B clubs are included.

- **Sample:** as in the paper, the half with the most minutes (899 or more). That is 739 of 1,477 players.
- **Ten groups:** goalkeeper, centre-back, full-back, defensive/central midfielder, attacking midfielder, winger and striker, with centre-backs, full-backs and wingers split into right and left. A centre-back's side comes from the lineup positions; in case of a tie, from the preferred foot.
- **The data are not in the repository.** [FotMob's terms of use](https://www.fotmob.com/tos.txt) forbid automated collection and redistribution without written consent, so neither the data nor the collection scripts are published.

32 matches (31 from Copa do Brasil and 1 from Libertadores) have no player statistics at the source.

## Model

**Inputs (less is better):** minutes played and the market value of the club's squad, on a log scale. Strikers, wingers and attacking midfielders have a third one: xG + xA, the quality of their chances to score and to assist.

**Outputs (more is better):** chosen by position, as season totals. Within each position, variables highly correlated with others (|r| ≥ 0.60) were removed, always keeping goals, assists and big chances created. Negative actions (fouls, possession lost, times dribbled past and so on) form a single error index. The lists are in [criterios.py](criterios.py) and the removals in [cortes.json](cortes.json).

**Weights.** In classic DEA each player picks the weights that favour them most, so being the best in one variable is enough to look efficient. The main model is therefore a CCR model with virtual weight restrictions ([Wong and Beasley, 1990](https://doi.org/10.1057/jors.1990.120)): each category accounts for a fixed share of the score, and the model chooses how to split it inside the category. The shares come from an AHP with incomplete pairwise comparisons ([Harker, 1987](https://doi.org/10.1016/0270-0255(87)90503-3)), which I answered:

| Position | Category weights |
| --- | --- |
| Striker | goals 64%, assists 13%, creation 9%, defence 7%, errors 7% |
| Winger | goals 60%, assists 12%, creation 12%, defence 9%, errors 7% |
| Attacking midfielder | goals 36%, assists 36%, creation 18%, defence 7%, errors 4% |
| Defensive/central midfielder | defence 35%, errors 35%, passing 18%, assists 12% |
| Full-back | defence 30%, attacking support 30%, errors 30%, assists 10% |
| Centre-back | ground defending 24%, box defending 24%, aerial duels 24%, errors 24%, build-up 6% |
| Goalkeeper | saves 82%, command of the area 9%, passing 9% |

These are my own judgements, from a single respondent, and since each position uses one answer per category there is no consistency test. I saw the first results before settling the weights and changed two things afterwards: the weight of assists for defensive midfielders and full-backs, and moving the midfielders' aerial duels into defence.

**Method comparison:** unrestricted CCR, BCC, super-efficiency ([Andersen and Petersen, 1993](https://doi.org/10.1287/mnsc.39.10.1261)), cross-efficiency and TOPSIS. Mean Spearman correlation between rankings:

| | main | CCR | BCC | super | cross | TOPSIS |
| --- | --- | --- | --- | --- | --- | --- |
| main | 1 | 0.61 | 0.39 | 0.70 | 0.72 | 0.59 |
| CCR | | 1 | 0.61 | 0.86 | 0.68 | 0.58 |
| BCC | | | 1 | 0.57 | 0.45 | 0.41 |
| super-efficiency | | | | 1 | 0.77 | 0.68 |
| cross-efficiency | | | | | 1 | 0.69 |
| TOPSIS | | | | | | 1 |

## How much the choices change the result

Share of efficient players:

| Club value as input | Exact weights | At least half of each weight | Unrestricted CCR | Série A / B (exact weights) |
| --- | --- | --- | --- | --- |
| **Log (main)** | **13.8%** | 37.9% | 52.5% | 15% / 12% |
| Raw value | 15.7% | 43.8% | 56.0% | 11% / 21% |
| No club value | 7.2% | 27.2% | 41.7% | 9% / 6% |

The comparison between divisions flips with this choice. With the raw value, which ranges from 3 to 225 million euros, the model expects very little from the cheaper clubs and favours Série B.

## Minutes cut-off

The paper keeps the half with the most minutes. Running the main model again with other minimums:

| Minimum minutes | 600 | **899 (main)** | 1,200 | 1,500 |
| --- | --- | --- | --- | --- |
| Players | 892 | **739** | 599 | 485 |
| Efficient | 13.1% | **13.8%** | 15.5% | 18.4% |
| Série A / B efficient | 15% / 11% | **15% / 12%** | 18% / 13% | 21% / 15% |
| Club score vs. points per match | 0.56 | **0.46** | 0.46 | 0.45 |
| Market value vs. score | 0.10 | **0.08** | 0.05 | 0.04 |
| Age vs. score | 0.03 | **0.06** | 0.06 | 0.10 |
| Player order (Spearman with main) | 0.99 | **1** | 0.99 | 0.98 |
| Main-model efficient players kept | 101 of 102 | **—** | 87 of 89 | 79 of 82 |

The conclusions hold. The share of efficient players rises with higher cut-offs because the groups get smaller (the smallest goes from 55 to 31 players at 1,500 minutes). In the shortlist below, only Jandrei and Wallace stop being efficient, from 1,200 minutes on. At these higher cut-offs the winger groups fall below the usual minimum size for DEA (three players per variable): the left side at 1,200 minutes and both sides at 1,500.

## Limitations

- **Efficient does not mean best.** The score compares output with minutes, club and, in attack, chance quality, only among players in the same group.
- **Mixed competitions.** Goals in Série B or in early cup rounds count the same as goals in Série A.
- **Extreme values matter.** A player far above everyone else in one variable becomes the benchmark for almost the whole group.
- **Groups of different sizes** (55 to 147) do not have directly comparable percentages.

## How to run

```bash
pip install -r requirements.txt
```

The scripts run from this folder and expect a dataset in `../../../dados-fotmob`, which is not distributed. Without it, the code serves as documentation of the method.

| Script | What it does |
| --- | --- |
| `01_base_analise.py` | One row per player, with position, side and aggregated statistics |
| `02_correlacao.py` | Removes redundant variables by position |
| `03_rodar_dea.py` | The six methods; accepts the `log`, `valor` (raw) and `sem` (no club value) variants |
| `04_analises.py` | Methods, xG, hypotheses, clubs and shortlist |
| `05_graficos.py` | Charts in this README (add `--en` for the English ones) |
| `06_sensibilidade_minutos.py` | Runs the model again with other minute cut-offs |
| `07_explicacao.py` | Distance beyond the frontier, deciding category and decision trees (`--en` for the English charts) |
| `08_painel.py` | Builds the interactive dashboard from `painel/modelo.html` |
| `09_powerbi_dados.py` | Writes the Power BI dashboard CSVs (`powerbi/dados/`) from the HTML dashboard |
| `10_clubes_dea.py` | Club efficiency with the 2016 paper's design (revenue in `clubes/`) |
| `11_grafico_clubes.py` | Chart of points above expected by club, in Portuguese and English |
| `powerbi/construir_pbip.py` | Builds the Power BI project (TMDL model and PBIR report) |
| `tableau/gerar_tableau.py` | Builds the Tableau workbook (data, page backgrounds and dashboards) |

The models are in [dea.py](dea.py) and the weights in [ahp.py](ahp.py) and [ahp_respostas.json](ahp_respostas.json).
