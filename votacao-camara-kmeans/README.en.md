**English** · [Português](README.md)

# Brazilian Chamber of Deputies: do parties reflect how members vote?

Paper published at **XXII ENMC (2019)**: *Political grouping by ideological affinity: decision modeling of Federal Chamber deliberative sessions* (Salles, Almeida, Gualhano, Erthal Junior and da Hora, IFFluminense). This repository redoes the analysis from scratch with one command, using the 2016 roll-call votes.

**Question:** does the voting pattern of federal deputies match the party they belong to?

![Elbow and silhouette](data/cotovelo_silhueta.png)

## One-page answer

| What | Result |
|---|---|
| Data | 498 deputies, 25 parties, 195 votes in 2016 (yes = 1, no or absent = 0) |
| Number of groups by elbow and silhouette | 2 (silhouette 0.22, the best between k = 2 and k = 25) |
| Group sizes | G1 with 370 deputies (74.3%) and G2 with 128 (25.7%) |
| Parties entirely in one group | 10 of 25 |
| Deputies in their party's majority group | 93.2% |
| Decision tree (2 groups) | 99.8% correct (1 error), 11 leaves; top vote: V85 (PEC 241/2016, new fiscal regime) |
| Tree with 25 groups | 89.8% correct (51 errors) |

**Reading:** votes split into two blocs, not 25 parties. Party plurality does not show up as behavioral plurality on the floor.

## Comparison with the paper

The paper reports G1 with 367 and G2 with 131 deputies. Here k-means gave 370 and 128, and labels match the paper's for 99.4% of deputies (3 switched group). The paper used R and Weka (J48); this uses scikit-learn (k-means with 25 starts, CART tree on entropy), so small differences are expected. The paper reports 99.39% tree accuracy; this tree gets 99.8% on training data, but 10-fold cross-validation drops it to 96.4%. Within-cluster variance with 1 group (17,784) is identical to the paper's; with 2 groups it is 14,423.

## Caveats

- Absence counts as a "no" vote (0), as in the paper; this mixes voting against with not showing up.
- The tree is scored on its own training data; the cross-validation figure is the honest one.
- 2016 only (the paper excludes 2015 because of the impeachment). Nothing here infers ideology: it measures similarity of voting.
- The paper's original spreadsheets hold slightly different versions of the vote matrix. The one from the `Resultados` workbook was used, since its k = 2 is closest to the paper.

## How to run

```powershell
pip install -r requirements.txt
py src/rodar_tudo.py      # rebuilds tables, figure and data/resultados.json
py -m pytest -q           # checks every number in this README comes from the json
```

`src/preparar_dados.py` built `data/votacoes_2016.csv` from the original spreadsheet (deputy names removed; only id, party and votes remain).

## Layout

```
data/        votes, vote descriptions, tables and resultados.json
notebooks/   analise.ipynb (step by step with charts)
src/         analise.py (functions), rodar_tudo.py, preparar_dados.py
tests/       test_readme.py
```

Vote source: Câmara dos Deputados (public data). Paper: ENMC 2019.
