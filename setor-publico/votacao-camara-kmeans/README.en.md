# How Brazil's Congress Really Votes

*Read in: [Português](README.md)*

**Question:** in 2016 the Chamber had 25 parties with deputies voting. How many voting blocs actually existed, and what separated them?

**Answer:** two, one with 374 deputies and the other with 124. A single vote, on the spending cap (PEC 241/2016), almost separates them: 88.8% of one bloc voted yes, against 3.2% of the other.

[Open the dashboard](https://public.tableau.com/app/profile/sergio.salles/viz/VascoPolitics-VotingblocsinBrazilsChamber/Home) · [Results](#one-page-answer) · [How to run](#how-to-run)

![Share of each bloc that voted yes on the three votes that matter most: 88.8% against 3.2% on PEC 241/2016](data/votos_que_separam_en.png)

**Tools:** Python (k-means, decision tree), Power BI and Tableau · **Data:** votes of 498 deputies on 195 roll calls, from the Chamber of Deputies

> [!NOTE]
> It grew out of a paper of mine presented at XXII ENMC (2019): *Political grouping by ideological affinity: decision modeling of Federal Chamber deliberative sessions* (Salles, Almeida, Gualhano, Erthal Junior and da Hora, IFFluminense). Here the analysis was redone from scratch, in more detail, and runs with one command.

## How the work was done

<details>
<summary>See the workflow</summary>

```mermaid
flowchart TD
    A["Chamber of Deputies<br/>plenary roll-call report, 2016<br/>(public data)"] --> B["Deputy × vote sheet<br/>yes = 1, no or absent = 0"]
    B --> C["Matrix: 498 deputies × 195 votes<br/>(no names: only id, party and votes)"]
    C --> D["K-means with k from 1 to 25<br/>elbow + mean silhouette"]
    D --> E["k = 2 groups"]
    E --> F["Groups × parties<br/>who sits where"]
    E --> G["Decision tree<br/>which votes separate the groups"]
    F --> H["data/resultados.json"]
    G --> H
    H --> I["Tests: every README number<br/>comes from the json"]
```

</details>

**Collection:** per-deputy plenary roll-call report from the Chamber's website, 2016 only. 2015 was left out because of the impeachment, which could distort behavior. Each deputy became a row and each vote a column. Absence counts as "no" (0).

## One-page answer

| Question | Result |
|---|---|
| How many voting blocs exist? | 2, by both elbow and silhouette (0.20, the highest between k = 2 and k = 25) |
| Bloc sizes | G1 with 374 deputies (75.1%) and G2 with 124 (24.9%) |
| Do parties split across blocs? | Little: 11 of 25 parties sit entirely in one bloc and 94.0% of deputies are in their party's majority bloc |
| Which vote separates the blocs? | The second-round vote on PEC 241/2016 (new fiscal regime): 88.8% of G1 voted yes, against 3.2% of G2 |
| How well does the tree reproduce the blocs? | 99.6% (2 errors out of 498), with 11 leaves and 9 votes |

## What the data show

### 1. Two blocs, not 25 parties
Within-cluster variance falls from 16,373 (one group) to 13,393 (two) and then slows down. Mean silhouette peaks at k = 2 (0.20) and drops to 0.13 at k = 3. Even with 25 parties, the voting pattern supports only two clear clusters. The average "yes" rate is 38.1% in G1 and 31.0% in G2, 36.3% overall.

![Two measures for choosing the number of groups: both point to 2](data/cotovelo_silhueta_en.png)

### 2. Who is in each bloc
G2 gathers PT (all 57 deputies), PCdoB, PSOL, REDE and almost all of PDT: parties that opposed the government in 2016. G1 holds the rest, with PMDB (57 of 60), PP, PSDB, PR, PSD, DEM and others. The most divided party among those with 5 or more deputies is AVANTE, with 66.7% in its majority bloc.

![Parties by group](data/partidos_por_grupo_en.png)

The parties that split are mostly centrist ones, such as PSB, PDT and PODE. The full table is in `data/partidos_por_grupo.csv`.

### 3. What separates the blocs
Of the 195 votes, 56 differ by more than 50 percentage points between blocs in the "yes" share, and 76 differ by less than 10 points (many are procedural motions, and 47 get under 10% "yes" overall). The sorted table is in `data/votacoes_que_separam.csv`.

### 4. Decision tree
The tree uses only 9 votes and gets 99.6% of deputies right on the data it was trained on. With 10-fold cross-validation accuracy is 94.2%, the figure that matters more. The PEC 241 vote alone carries 59.8% of the importance, and the simple rule "voted yes on PEC 241 = G1, otherwise G2" gets 90.8% of deputies right. Next come PEC 4/2015 (DRU extension) and the aggregating amendment to PL 4567/2016.

With 25 groups instead of 2, the same tree gets only 89.2% right (54 errors): splitting into more groups is not supported by the votes. Text rules are in `data/arvore_regras.txt` and the main votes, with descriptions, in `data/arvore_votacoes_principais.csv`.

## Dashboards in Power BI and Tableau

The analysis also became a dashboard, under the fictional brand Vasco Politics: the same six pages (home, blocs, parties, votes, tree, method and limits) and the same numbers in Power BI and Tableau, in English and Portuguese.

- Tableau Public: [English](https://public.tableau.com/app/profile/sergio.salles/viz/VascoPolitics-VotingblocsinBrazilsChamber/Home) · [Portuguese](https://public.tableau.com/app/profile/sergio.salles/viz/VascoPoltica-BlocosdevotonaCmara/Incio)
- Power BI: `powerbi-en/vasco-politica.pbip` (English) and `powerbi/vasco-politica.pbip` (Portuguese)

![Tree page of the Power BI dashboard](docs/powerbi-en-tree.jpg)

## Limitations

- Absence counts as "no" (0): the matrix does not tell voting against from not showing up.
- Voting measures similarity of behavior, not ideology. Reading G2 as the government opposition is my interpretation, based on the parties that form it.
- 2016 only, one legislature. The tree is scored on its own training data; the cross-validation result is the more realistic one.
- In the original spreadsheet some cells for repeated votes were summed (values from 2 to 7). Here they count as 1 (voted yes).

## How to run

```powershell
pip install -r requirements.txt
py src/rodar_tudo.py      # rebuilds tables, figures and data/resultados.json
py -m pytest -q           # checks every number in this README comes from the json
py powerbi/gerar_pbip.py     # Power BI dashboard in Portuguese (powerbi/)
py powerbi/traduzir_en.py    # English version (powerbi-en/)
py tableau/gerar_tableau.py  # Tableau dashboards in Portuguese and English (tableau/)
```

`src/preparar_dados.py` built `data/votacoes_2016.csv` from the original spreadsheet. The notebook `notebooks/analise.ipynb` shows the step by step with charts.

In Power BI, open the `.pbip` and click **Refresh** to load the CSV files; the data folder is the `PastaDados` parameter (Transform data → Parameters), which the scripts write with your machine's path. In Tableau Public, choose "Regenerate extract" for each source.

## Layout

```
data/        votes, vote descriptions, tables, figures and resultados.json
notebooks/   analise.ipynb
src/         analise.py (functions), rodar_tudo.py, preparar_dados.py
tests/       test_readme.py
powerbi/     gerar_pbip.py, traduzir_en.py, PT dashboard (.pbip) and dados/
powerbi-en/  EN dashboard (built by traduzir_en.py)
tableau/     gerar_tableau.py and page backgrounds (the .twb is rebuilt by the script)
docs/        dashboard screenshots
```

Vote source: Câmara dos Deputados (public data).
