# Como a Câmara realmente vota

*Leia em: [English](README.en.md)*

**Pergunta:** em 2016 a Câmara tinha 25 partidos com deputados votando. Quantos blocos de voto existiam de fato, e o que os separava?

**Resposta:** dois, um com 374 e outro com 124 deputados. Uma votação sozinha, a do teto de gastos (PEC 241/2016), quase separa os dois: 88,8% de um bloco votou sim, contra 3,2% do outro.

[Abrir o painel](https://public.tableau.com/app/profile/sergio.salles/viz/VascoPoltica-BlocosdevotonaCmara/Incio) · [Resultados](#resposta-em-uma-página) · [Como rodar](#como-rodar)

![Parte de cada bloco que votou sim nas três votações que mais pesam: 88,8% contra 3,2% na PEC 241/2016](data/votos_que_separam.png)

**Ferramentas:** Python (k-means, árvore de decisão), Power BI e Tableau · **Dados:** votos de 498 deputados em 195 votações, da Câmara dos Deputados

> [!NOTE]
> Nasceu de um artigo meu, apresentado no XXII ENMC (2019): *Agremiação política por afinidade ideológica: modelagem decisória das sessões deliberativas da Câmara Federal* (Salles, Almeida, Gualhano, Erthal Junior e da Hora, IFFluminense). Aqui a análise foi refeita do zero, com mais detalhe, e dá para rodar com um comando.

## Como o trabalho foi feito

<details>
<summary>Ver o fluxo do trabalho</summary>

```mermaid
flowchart TD
    A["Câmara dos Deputados<br/>relatório de votações em plenário, 2016<br/>(dados públicos)"] --> B["Planilha deputado × votação<br/>sim = 1, não ou ausente = 0"]
    B --> C["Matriz 498 deputados × 195 votações<br/>(sem nomes: só id, partido e votos)"]
    C --> D["K-means com k de 1 a 25<br/>cotovelo + silhueta média"]
    D --> E["k = 2 grupos"]
    E --> F["Grupos × partidos<br/>quem fica onde"]
    E --> G["Árvore de decisão<br/>quais votações separam os grupos"]
    F --> H["data/resultados.json"]
    G --> H
    H --> I["Testes: todo número do README<br/>vem do json"]
```

</details>

**Coleta:** relatório de votações em plenário por deputado no site da Câmara, só o ano de 2016. O ano de 2015 ficou de fora por causa do impeachment, que poderia distorcer o comportamento. Cada deputado virou uma linha e cada votação uma coluna. Ausência conta como "não" (0).

## Resposta em uma página

| Pergunta | Resultado |
|---|---|
| Quantos blocos de voto existem? | 2, tanto pelo cotovelo quanto pela silhueta (0,20, a maior entre k = 2 e k = 25) |
| Tamanho dos blocos | G1 com 374 deputados (75,1%) e G2 com 124 (24,9%) |
| Os partidos se dividem entre os blocos? | Pouco: 11 dos 25 partidos ficam inteiros em um bloco e 94,0% dos deputados estão no bloco majoritário do seu partido |
| Que votação separa os blocos? | A segunda votação da PEC 241/2016 (novo regime fiscal): 88,8% do G1 votou sim, contra 3,2% do G2 |
| Quão bem a árvore reproduz os blocos? | 99,6% (2 erros em 498), com 11 folhas e 9 votações |

## O que os dados mostram

### 1. Dois blocos, não 25 partidos
A soma da variância interna cai de 16.373 (um grupo) para 13.393 (dois) e depois desacelera. A silhueta média é máxima em k = 2 (0,20) e cai para 0,13 em k = 3. Mesmo com 25 partidos, o padrão de voto só sustenta dois agrupamentos claros. Dentro do G1 a adesão média ao "sim" é de 38,1% e no G2 de 31,0%, em média de 36,3% no total.

![Duas medidas para escolher o número de grupos: as duas apontam para 2](data/cotovelo_silhueta.png)

### 2. Quem está em cada bloco
O G2 reúne PT (os 57 deputados), PCdoB, PSOL, REDE e quase todo o PDT: partidos que, em 2016, se opunham ao governo. O G1 concentra o resto, com PMDB (57 de 60), PP, PSDB, PR, PSD, DEM e outros. O partido mais dividido entre os de 5 ou mais deputados é o AVANTE, com 66,7% no bloco majoritário.

![Partidos por grupo](data/partidos_por_grupo.png)

Os partidos que se dividem são sobretudo os de centro, como PSB, PDT e PODE. A tabela completa está em `data/partidos_por_grupo.csv`.

### 3. O que separa os blocos
Das 195 votações, 56 têm diferença de mais de 50 pontos percentuais entre os blocos no percentual de "sim", e 76 têm menos de 10 pontos (muitas delas são requerimentos de procedimento, e 47 recebem menos de 10% de "sim" no total). A tabela ordenada está em `data/votacoes_que_separam.csv`.

### 4. Árvore de decisão
A árvore usa só 9 votações e acerta 99,6% dos deputados nos dados em que foi treinada. Em validação cruzada de 10 partes o acerto é de 94,2%, o número que mais vale. A votação da PEC 241 sozinha responde por 59,8% da importância, e a regra simples "votou sim na PEC 241 = G1, senão G2" acerta 90,8% dos deputados. Em seguida vêm a PEC 4/2015 (prorrogação da DRU) e a emenda aglutinativa do PL 4567/2016.

Com 25 grupos em vez de 2, a mesma árvore acerta só 89,2% (54 erros): separar mais grupos não é sustentado pelos votos. As regras em texto estão em `data/arvore_regras.txt` e as votações principais, com descrição, em `data/arvore_votacoes_principais.csv`.

## Painéis no Power BI e no Tableau

A análise também virou painel, com a marca fictícia Vasco Política: as mesmas seis páginas (início, blocos, partidos, votações, árvore, método e limites) e os mesmos números no Power BI e no Tableau, em português e em inglês.

- Tableau Public: [português](https://public.tableau.com/app/profile/sergio.salles/viz/VascoPoltica-BlocosdevotonaCmara/Incio) · [inglês](https://public.tableau.com/app/profile/sergio.salles/viz/VascoPolitics-VotingblocsinBrazilsChamber/Home)
- Power BI: `powerbi/vasco-politica.pbip` (português) e `powerbi-en/vasco-politica.pbip` (inglês)

![Página Partidos do painel no Power BI](docs/powerbi-partidos.jpg)

## Limitações

- Ausência vale "não" (0): a matriz não diferencia votar contra de faltar.
- O voto mede semelhança de comportamento, não ideologia. Que o G2 seja oposição ao governo é uma leitura minha, sustentada pelos partidos que o formam.
- Só 2016, uma legislatura. A árvore é avaliada nos mesmos dados em que foi treinada; o resultado da validação cruzada é o mais realista.
- Na planilha original, algumas células de votos repetidos estavam somadas (valores de 2 a 7). Aqui elas valem 1 (votou sim).

## Como rodar

```powershell
pip install -r requirements.txt
py src/rodar_tudo.py      # refaz tabelas, figuras e data/resultados.json
py -m pytest -q           # confere que todo número deste README vem do json
py powerbi/gerar_pbip.py     # painel Power BI em português (powerbi/)
py powerbi/traduzir_en.py    # versão em inglês (powerbi-en/)
py tableau/gerar_tableau.py  # painéis Tableau em português e em inglês (tableau/)
```

`src/preparar_dados.py` gerou `data/votacoes_2016.csv` a partir da planilha original. O notebook `notebooks/analise.ipynb` mostra o passo a passo com gráficos.

No Power BI, abra o `.pbip` e clique em **Atualizar** para carregar os CSV; a pasta dos dados é o parâmetro `PastaDados` (Transformar dados → Parâmetros), que os scripts gravam com o caminho da sua máquina. No Tableau Public, escolha "Gerar novamente a extração" em cada fonte.

## Estrutura

```
data/        votos, descrições das votações, tabelas, figuras e resultados.json
notebooks/   analise.ipynb
src/         analise.py (funções), rodar_tudo.py, preparar_dados.py
tests/       test_readme.py
powerbi/     gerar_pbip.py, traduzir_en.py, painel PT (.pbip) e dados/
powerbi-en/  painel EN (gerado por traduzir_en.py)
tableau/     gerar_tableau.py e fundos das páginas (o .twb é refeito pelo script)
docs/        telas dos painéis
```

Fonte dos votos: Câmara dos Deputados (dados públicos).
