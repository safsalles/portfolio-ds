# Jogadores eficientes e baratos

*Leia em: [English](README.en.md)*

**Pergunta:** quem entrega mais do que os minutos em campo e o tamanho do clube fariam esperar?

**Resposta:** 102 de 739 jogadores das Séries A e B de 2026\*, ou 13,8%. A nota compara cada um só com quem joga na mesma posição, com Análise Envoltória de Dados (DEA).

[Abrir o painel interativo](https://safsalles.github.io/portfolio-ds/futebol-analytics/eficiencia-dea/painel/) · [Eficientes e baratos](#eficientes-e-baratos) · [Clubes](#eficiência-dos-clubes-o-artigo-de-2016-em-2026)

![Eficientes por posição](figuras/eficientes_por_posicao.png)

**Ferramentas:** Python (DEA, AHP), Power BI e Tableau · **Dados:** FotMob, partida a partida

<sub>\* Dados coletados em 22/11/2026, antes do fim da temporada. Série A: rodadas 1 a 35 completas e 3 dos 10 jogos da 36ª (353 de 380 partidas). Série B: as 38 rodadas da fase regular, sem os playoffs de acesso. Copa do Brasil e Libertadores ainda sem a final.</sub>

<details>
<summary>Painel em Power BI e em Tableau</summary>

Também em **Power BI** (`powerbi/eficiencia-dea.pbip`, 7 páginas, ex.: [início](docs/painel-1-inicio.jpg), [baratos](docs/painel-3-baratos.jpg), [clubes](docs/painel-5-clubes.jpg), [clube eficiente](docs/painel-6-clube-eficiente.jpg)). Para atualizar, troque o parâmetro `PastaDados` em Transformar dados pelo caminho da pasta `powerbi/dados/` na sua máquina.

E em **Tableau** ([abrir no Tableau Public](https://public.tableau.com/app/profile/sergio.salles/viz/VascoScout-EficinciadejogadoreseclubesDEA/Incio); versão em inglês: [abrir](https://public.tableau.com/app/profile/sergio.salles/viz/VascoScout-PlayerandclubefficiencyDEA/Home)), com as mesmas 7 páginas e os mesmos números (ex.: [início](docs/tableau-1-inicio.jpg), [fronteira](docs/tableau-2-fronteira.jpg), [baratos](docs/tableau-3-baratos.jpg), [jogador](docs/tableau-4-jogador.jpg), [clube eficiente](docs/tableau-6-clube-eficiente.jpg)). `python tableau/gerar_tableau.py` refaz a pasta de trabalho `tableau/vasco-scout.twb` a partir de `powerbi/dados/`; ao abrir no Tableau Public, escolha "Gerar novamente a extração" em cada fonte.

</details>

## Objetivo e artigo de origem

O objetivo desta análise vem de um artigo que publiquei em 2018 com três coautores:

> SALLES, S. A. F.; ALMEIDA, L. C.; HORA, H. R. M.; ERTHAL JÚNIOR, M. **Análise da eficiência de jogadores dos principais campeonatos europeus de futebol através de DEA**. Pesquisa Operacional para o Desenvolvimento, v. 10, n. 1, p. 9-26, 2018. [Ler o artigo](https://doi.org/10.4322/PODes.2018.002).

O artigo mediu, por posição, a eficiência de jogadores de sete campeonatos europeus na temporada 2015/2016 e testou duas hipóteses: quanto maior o valor de mercado, mais eficiente o jogador (H1); e jogadores são mais eficientes na fase intermediária da carreira (H2).

Aqui a pergunta é levada ao futebol brasileiro e ampliada:

| | Artigo de 2018 | Este projeto |
| --- | --- | --- |
| Campeonatos | sete europeus, 2015/2016 | Séries A e B de 2026, com as copas |
| Jogadores avaliados | 1.799 | 739 |
| Métodos | DEA CCR | CCR com pesos por AHP, comparado a cinco outros |
| Eficientes | 49% | 13,8% (52,5% sem os pesos) |
| H1 e H2 | sem relação relevante | sem relação relevante |
| Uso prático | classificação por posição, liga e clube | também jogadores eficientes e baratos, e o que torna cada um eficiente |

Os percentuais de eficientes não são diretamente comparáveis, porque mudam a amostra, as variáveis e o modelo.

Um segundo artigo, sobre a eficiência dos **clubes** no Brasileirão de 2016, também foi refeito com os dados de 2026: veja [Eficiência dos clubes](#eficiência-dos-clubes-o-artigo-de-2016-em-2026).

## Etapas e metodologia

<details>
<summary>Ver o fluxo do trabalho</summary>

```mermaid
flowchart LR
    classDef fonte fill:#1f3a5f,stroke:#7aa2d6,color:#ffffff
    classDef etapa fill:#2f2f2f,stroke:#9a9a9a,color:#ffffff
    classDef extra fill:#3d3d3d,stroke:#9a9a9a,stroke-dasharray:4 3,color:#e6e6e6

    ART["Artigo de 2018<br/>Dá: pergunta, método,<br/>filtro e hipóteses"]:::fonte
    PART["FotMob, por partida*<br/>Dá: estatísticas e escalações<br/>5 competições, 40 clubes"]:::fonte
    PERF["FotMob, perfil<br/>Dá: posição, pé, idade<br/>e valor de mercado"]:::fonte
    AHP["Meus julgamentos (AHP)<br/>Dá: peso de cada categoria<br/>Por isso entra: sem pesos,<br/>52,5% seriam eficientes"]:::fonte
    TAB["Tabelas das ligas*<br/>Dá: pontos por jogo"]:::fonte

    BASE["Uma linha por jogador<br/>10 grupos de posição<br/>para comparar funções parecidas"]:::etapa
    FIL["Filtro de minutos<br/>739 de 1.477 jogadores<br/>regra do artigo"]:::etapa
    OUT["Saídas por posição<br/>sem variáveis redundantes<br/>erros em um índice"]:::etapa
    IN["Entradas<br/>minutos e valor do elenco<br/>em logaritmo"]:::etapa
    XG["Só no ataque<br/>xG + xA como entrada"]:::extra
    DEA["DEA principal<br/>CCR com restrição de pesos<br/>13,8% eficientes"]:::etapa

    COMP["Cinco outros métodos<br/>quanto o resultado<br/>depende da escolha"]:::etapa
    SOXG["Só xG, sem DEA<br/>uma medida basta?"]:::extra
    MIN["Cortes de 600, 1.200 e 1.500<br/>as conclusões se mantêm"]:::extra
    EXP["Por que é eficiente<br/>além da fronteira e<br/>critério decisivo"]:::etapa
    ARV["Árvores de decisão<br/>resumo aproximado"]:::extra
    BAR["Eficientes e baratos<br/>uso prático"]:::etapa
    HIP["Hipóteses do artigo<br/>valor de mercado e idade"]:::etapa
    CLU["Clubes<br/>eficiência x pontos"]:::etapa

    PART --> BASE
    PERF --> BASE
    BASE --> FIL
    ART -.-> FIL
    FIL --> OUT --> DEA
    FIL --> IN --> DEA
    FIL -. "ataque" .-> XG -.-> DEA
    AHP --> DEA
    FIL -. "testa o corte" .-> MIN
    MIN -. "confere" .-> DEA
    DEA --> COMP
    COMP -. "compara" .-> SOXG
    DEA --> EXP --> ARV
    DEA --> BAR
    PERF -- "valor" --> BAR
    DEA --> HIP
    ART -. "H1 e H2" .-> HIP
    DEA --> CLU
    TAB --> CLU
```

</details>

Caixas azuis são fontes; tracejadas, caminhos paralelos ou de verificação.

| Etapa | Escolha | Por quê |
| --- | --- | --- |
| Pergunta | Eficiência por posição | Vem do artigo de 2018; aqui vai para o futebol brasileiro, com foco em uso prático |
| Dados | Por partida, só jogadores dos 40 clubes | Mostra onde cada um jogou nas escalações; as copas aumentam os minutos observados |
| Filtro | Metade com mais minutos | Regra do artigo; evita julgar quem quase não jogou, e outros cortes mantêm as conclusões |
| Posições | Dez grupos, com lados separados | Cada jogador só é comparado com quem faz função parecida |
| Variáveis | Valor do elenco em logaritmo, xG + xA somados, erros em um índice, corte com \|r\| ≥ 0,60 | O valor bruto invertia a comparação entre as séries; entradas e saídas repetidas fazem gente demais parecer eficiente |
| Pesos | Fatia fixa por categoria, definida por AHP | Sem restrição, 52,5% seriam eficientes; o AHP dá um procedimento reconhecido, com julgamentos de uma só pessoa |
| Modelo | CCR com restrição de pesos | Junta várias medidas sem deixar cada jogador escolher os próprios pesos; a comparação mostra o quanto o método pesa |
| Explicação | Além da fronteira, critério decisivo e árvores | A nota para em 1 e não diz quem se destaca mais nem por quê |
| Testes | Cortes de minutos, xG sem DEA, valor, idade e clubes | Verificar se as conclusões se sustentam e repetir as hipóteses do artigo |

## Principais resultados

Resultados da temporada parcial\* descrita no início.

- **13,8% dos jogadores são eficientes** (102 de 739) no modelo principal. Sem restrição de pesos, como em 2018, seriam 52,5% (no artigo, 49%).
- **Clubes que pontuam mais têm jogadores com notas maiores.** A correlação entre a nota média do clube e os pontos por jogo é de 0,46 (0,64 na Série A e 0,35 na B). Em 2018, o número de eficientes por clube não tinha relação com a pontuação (-0,06); aqui a relação é de 0,32.
- **Valor de mercado quase não indica eficiência** (r = 0,08), como em 2018.
- **Idade também não** (r = 0,06), como em 2018.

## Quem é eficiente, por posição

A nota do DEA para em 1. Para mostrar quanto cada eficiente vai além dos demais, a fronteira é recalculada sem ele: 1,60 quer dizer alcançar 60% além da fronteira formada pelo resto do grupo. Cada linha mostra também o critério decisivo, explicado na seção seguinte. Clique na posição para abrir o gráfico.

<details>
<summary><b>Atacante</b>: 4 eficientes, à frente Martin Braithwaite (Grêmio), 1,60</summary>

![Atacante](figuras/fronteira_atacante.png)

</details>

<details>
<summary><b>Ponta</b>: 11 eficientes, à frente Adson (Vasco da Gama), 1,44</summary>

![Ponta](figuras/fronteira_ponta.png)

</details>

<details>
<summary><b>Meia atacante</b>: 12 eficientes, à frente Juninho (Novorizontino), 1,57</summary>

![Meia atacante](figuras/fronteira_meia_atacante.png)

</details>

<details>
<summary><b>Volante</b>: 12 eficientes, à frente Zé Vitor (Vitória), 1,45</summary>

![Volante](figuras/fronteira_volante.png)

</details>

<details>
<summary><b>Lateral</b>: 27 eficientes, à frente José Rodríguez (Vasco da Gama), 1,41</summary>

![Lateral](figuras/fronteira_lateral.png)

</details>

<details>
<summary><b>Zagueiro</b>: 24 eficientes, à frente João Victor (Mirassol), 1,24</summary>

![Zagueiro](figuras/fronteira_zagueiro.png)

</details>

<details>
<summary><b>Goleiro</b>: 12 eficientes, à frente Pedro Morisco (Coritiba), 1,20</summary>

![Goleiro](figuras/fronteira_goleiro.png)

</details>

## O que torna cada um eficiente

### Critério decisivo

O modelo é refeito sem uma categoria por vez; a que mais derruba a nota do jogador é a decisiva. 22 dos 102 eficientes continuam eficientes sem qualquer uma das categorias.

| Posição | Eficientes | Critério decisivo mais frequente | Deixam de ser eficientes sem ele |
| --- | --- | --- | --- |
| Atacante | 4 | gols (2) | 1 |
| Ponta | 11 | gols (5) | 4 |
| Meia atacante | 12 | criação (5) | 5 |
| Volante | 12 | defesa (6) | 7 |
| Lateral | 27 | defesa (14) | 16 |
| Zagueiro | 24 | defesa no chão (11) | 16 |
| Goleiro | 12 | defesas (8) | 6 |

### Árvores de decisão

As árvores **não** são o modelo. Elas resumem quais estatísticas separam os eficientes dos demais. “Descreve” é a parcela dos jogadores que a árvore mostrada classifica corretamente; “não vistos” é medido deixando um jogador de fora por vez. Como eficientes são raros, responder “ninguém é eficiente” já acertaria muito (última coluna), e em jogadores não vistos nenhuma árvore passa disso. Leia como descrição desta amostra, não como regra de previsão.

| Posição | Descreve | Eficientes incluídos | Não vistos: acerto | Não vistos: eficientes achados | “Ninguém” |
| --- | --- | --- | --- | --- | --- |
| Atacante | 89% | 4 de 4 | 82% | 2 de 4 | 94% |
| Ponta | 87% | 11 de 11 | 80% | 5 de 11 | 91% |
| Meia atacante | 85% | 12 de 12 | 69% | 9 de 12 | 81% |
| Volante | 86% | 12 de 12 | 74% | 4 de 12 | 92% |
| Lateral | 90% | 24 de 27 | 69% | 10 de 27 | 80% |
| Zagueiro | 83% | 24 de 24 | 74% | 16 de 24 | 84% |
| Goleiro | 85% | 12 de 12 | 78% | 8 de 12 | 78% |

<details>
<summary><b>Atacante</b>: descreve 89% dos casos</summary>

![Atacante](figuras/arvore_atacante.png)

</details>

<details>
<summary><b>Ponta</b>: descreve 87% dos casos</summary>

![Ponta](figuras/arvore_ponta.png)

</details>

<details>
<summary><b>Meia atacante</b>: descreve 85% dos casos</summary>

![Meia atacante](figuras/arvore_meia_atacante.png)

</details>

<details>
<summary><b>Volante</b>: descreve 86% dos casos</summary>

![Volante](figuras/arvore_volante.png)

</details>

<details>
<summary><b>Lateral</b>: descreve 90% dos casos</summary>

![Lateral](figuras/arvore_lateral.png)

</details>

<details>
<summary><b>Zagueiro</b>: descreve 83% dos casos</summary>

![Zagueiro](figuras/arvore_zagueiro.png)

</details>

<details>
<summary><b>Goleiro</b>: descreve 85% dos casos</summary>

![Goleiro](figuras/arvore_goleiro.png)

</details>

## Clubes

![Clubes](figuras/clubes_nota_pontos.png)

### Eficiência dos clubes: o artigo de 2016 em 2026

Antes do artigo de jogadores, escrevi com os mesmos coautores um artigo sobre os **clubes** do Brasileirão de 2016 (*Mensuração da eficiência de clubes de futebol através do DEA: estudo de caso com o Campeonato Brasileiro de 2016*). O desenho era: DEA CCR orientado a output, com **jogos, valor do elenco e orçamento** como entradas e **vitórias, gols pró, gols sofridos (invertidos) e pontos** como saídas, os critérios de classificação do próprio campeonato.

O [10_clubes_dea.py](10_clubes_dea.py) primeiro reproduz a tabela do artigo com o [dea.py](dea.py) deste projeto (as 20 notas batem até a segunda casa, e a correlação orçamento × pontos dá os mesmos 0,61) e depois aplica o modelo a 2026, uma fronteira por série. Duas fontes novas:

- **Tabela final do campeonato** ([clubes/tabela_final_2026.csv](clubes/tabela_final_2026.csv)): o Brasileirão terminou em 2 de dezembro, depois da coleta dos jogadores. A tabela das 38 rodadas vem da Wikipédia; os 20 clubes da Série B batem exatamente com as partidas que eu tinha coletado (jogos, vitórias, gols e pontos), e a Série A é coerente com os dados parciais. Vale conferir a Série A com a CBF antes de citar.
- **Receita de 2025** no lugar do orçamento ([clubes/receitas_2025.csv](clubes/receitas_2025.csv), com a fonte de cada número): relatório da Sports Value de maio de 2026 para 28 clubes e balanços dos próprios clubes para mais 6. Não achei a receita de 6 clubes da Série B (Cuiabá, Ponte Preta, São Bernardo, Londrina, Operário-PR e Vila Nova); eles ficam fora desse modelo.

**O modelo do artigo não separa os clubes em 2026**: 14 dos 20 da Série A e 7 dos 14 da Série B ficam na fronteira. Há três motivos. (1) "Jogos" é igual para todos, então vira uma entrada sem poder de discriminação. (2) O CCR com entradas lineares supõe que os pontos crescem na proporção do dinheiro, e um clube 25 vezes mais rico não faz 25 vezes mais pontos; qualquer clube barato vira referência. (3) As quatro saídas se repetem (pontos já contam vitórias). Os mesmos ajustes que melhoraram o modelo de jogadores resolvem isso:

| | Modelo do artigo | Modelo ajustado |
| --- | --- | --- |
| Entradas | jogos, elenco e receita, lineares | elenco e receita, em log |
| Saídas | vitórias, gols pró, gols sofridos (invertidos), pontos | pontos, gols pró e gols sofridos (invertidos), por jogo |
| Pesos | livres | 50% pontos, 25% ataque, 25% defesa |
| Eficientes na Série A / Série B | 14 de 20 / 7 de 14 | 1 de 20 / 1 de 14 |

Os pesos 50/25/25 são uma escolha minha (pontos é o critério de classificação do campeonato) e não passaram por AHP. Sem a restrição, ficam 4 eficientes na Série A e 3 na B.

**Mas a nota ajustada ainda é, em boa parte, a tabela**: a correlação de Spearman entre a nota e a colocação é −0,88 na Série A e −0,92 na Série B. Quem soubesse a classificação preveria a nota sem método nenhum. Por isso entra uma segunda medida, mais simples, que responde direto à pergunta "quanto o clube fez além do que o dinheiro prevê": os **pontos por jogo acima do esperado**. É o resíduo de uma regressão dos pontos por jogo no log do valor do elenco e da receita, uma por série. Ela quase não depende de quanto o clube arrecada (correlação com a receita de 0,03 na Série A e 0,13 na B) e na Série A se descola da tabela (correlação com a colocação de −0,54).

| | Artigo de 2016 | Série A 2026 | Série B 2026 |
| --- | --- | --- | --- |
| Clubes no modelo | 20 | 20 | 14 de 20 |
| Correlação receita × pontos por jogo | 0,61 | 0,69 | 0,16 |
| Quanto o dinheiro explica dos pontos (R²) | — | 0,67 | 0,18 |
| Correlação (Spearman) nota ajustada × colocação | — | −0,88 | −0,92 |
| Correlação (Spearman) acima do esperado × colocação | — | −0,54 | −0,81 |

![Pontos por jogo acima ou abaixo do que elenco e receita preveem, por clube da Série A](figuras/clubes_acima_do_esperado.png)

- **Quem faz mais que o dinheiro prevê**: Flamengo (+0,44 ponto por jogo), Mirassol (15º, +0,25) e Palmeiras (+0,21) na Série A; Novorizontino (+0,44), Juventude (+0,39) e Atlético-GO (6º, +0,20) na Série B. O Mirassol, 15º, é o caso que a tabela sozinha esconde.
- **Quem faz menos**: Botafogo, terceira maior receita do país (R$ 1,39 bilhão) e 17º lugar, é o pior da Série A nas duas medidas (nota 0,50; −0,43 ponto por jogo), o papel que o Flamengo teve em 2016. Corinthians (−0,33) e Vasco (−0,24) vêm atrás. Na Série B, América-MG (−0,62) e Athletic-MG e Ceará (−0,29 e −0,28).
- **O dinheiro pesa mais na Série A do que em 2016** e quase nada na Série B (R² de 0,18), o que explica por que a nota da Série B quase repete a tabela.
- **Clube eficiente não é clube de jogadores eficientes**: a correlação de Spearman entre a nota ajustada e a nota média dos jogadores do clube é 0,53 na Série A e 0,12 na Série B (0,42 e 0,08 para os pontos acima do esperado). O clube converte dinheiro em pontos; o jogador converte minutos em produção.

<details>
<summary>Todos os clubes (receita em R$ milhões; acima do esperado em pontos por jogo)</summary>

Colocação final de 2026. "Artigo": modelo do artigo. Sem receita encontrada para os 6 clubes da Série B marcados n/d; os pontos acima do esperado deles, calculados só com o valor do elenco, estão em [resultados_clubes_2026.csv](clubes/resultados_clubes_2026.csv).

**Série A**

| Colocação | Clube | Receita 2025 | Pontos | Nota ajustada | Artigo | Acima do esperado |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1º | Flamengo | 2.090 | 82 | 1,00 | 1,00 | +0,44 |
| 2º | Palmeiras | 1.696 | 75 | 0,97 | 1,00 | +0,21 |
| 3º | Cruzeiro | 677 | 72 | 0,91 | 1,00 | +0,19 |
| 4º | Fluminense | 1.022 | 63 | 0,83 | 1,00 | +0,16 |
| 5º | Bahia | 562 | 60 | 0,85 | 1,00 | −0,00 |
| 6º | Athletico Paranaense | 436 | 58 | 0,85 | 1,00 | +0,08 |
| 7º | Santos | 678 | 56 | 0,77 | 1,00 | +0,05 |
| 8º | RB Bragantino | 637 | 53 | 0,80 | 1,00 | −0,05 |
| 9º | Vasco da Gama | 570 | 53 | 0,76 | 0,89 | −0,24 |
| 10º | Atlético-MG | 670 | 52 | 0,76 | 0,94 | −0,12 |
| 11º | São Paulo | 1.085 | 49 | 0,70 | 1,00 | −0,02 |
| 12º | Corinthians | 971 | 47 | 0,70 | 0,87 | −0,33 |
| 13º | Coritiba | 139 | 47 | 0,85 | 1,00 | +0,11 |
| 14º | Vitória | 200 | 44 | 0,71 | 1,00 | +0,11 |
| 15º | Mirassol | 180 | 44 | 0,82 | 1,00 | +0,25 |
| 16º | Grêmio | 737 | 44 | 0,64 | 0,86 | −0,10 |
| 17º | Botafogo | 1.388 | 43 | 0,50 | 0,74 | −0,43 |
| 18º | Internacional | 656 | 41 | 0,62 | 0,87 | −0,21 |
| 19º | Remo | 83 | 32 | 0,64 | 1,00 | +0,04 |
| 20º | Chapecoense | 33 | 25 | 0,58 | 1,00 | −0,13 |

**Série B**

| Colocação | Clube | Receita 2025 | Pontos | Nota ajustada | Artigo | Acima do esperado |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1º | Novorizontino | 70 | 73 | 1,00 | 1,00 | +0,44 |
| 2º | Juventude | 119 | 71 | 0,95 | 1,00 | +0,39 |
| 3º | Vila Nova | n/d | 66 | — | — | — |
| 4º | Fortaleza | 304 | 65 | 0,82 | 0,91 | +0,12 |
| 5º | Criciúma | 56 | 62 | 0,85 | 1,00 | +0,09 |
| 6º | Atlético-GO | 77 | 61 | 0,83 | 1,00 | +0,20 |
| 7º | CRB | 47 | 59 | 0,85 | 1,00 | +0,08 |
| 8º | Goiás | 48 | 58 | 0,80 | 1,00 | +0,10 |
| 9º | Sport Recife | 183 | 58 | 0,77 | 0,80 | −0,11 |
| 10º | Operário-PR | n/d | 57 | — | — | — |
| 11º | São Bernardo | n/d | 53 | — | — | — |
| 12º | Botafogo SP | 44 | 51 | 0,81 | 1,00 | +0,03 |
| 13º | Athletic Club MG | 43 | 48 | 0,77 | 0,96 | −0,29 |
| 14º | Cuiabá | n/d | 47 | — | — | — |
| 15º | Náutico | 31 | 46 | 0,77 | 1,00 | +0,12 |
| 16º | Ceará | 255 | 44 | 0,61 | 0,64 | −0,28 |
| 17º | Avaí | 42 | 43 | 0,69 | 0,88 | −0,28 |
| 18º | Londrina | n/d | 35 | — | — | — |
| 19º | América-MG | 72 | 29 | 0,43 | 0,54 | −0,62 |
| 20º | Ponte Preta | n/d | 15 | — | — | — |

</details>

Limites próprios desta parte: a receita é de 2025 e o campeonato é de 2026; as fontes medem receita de jeitos um pouco diferentes (com ou sem venda de jogadores, bruta ou líquida); o valor do elenco soma só os jogadores com valor na fonte; 20 clubes por série são poucos para o DEA e para a regressão; e a análise dos jogadores continua com os dados coletados até 22/11/2026 (fotografia parcial do campeonato).

## Eficientes e baratos

Eficientes com valor de mercado **abaixo da mediana do próprio grupo**, até três por grupo, em ordem de eficiência cruzada. “Barato”, portanto, é relativo: o mesmo valor pode ser barato num grupo e não em outro, e uns estão muito abaixo da mediana enquanto outros ficam perto dela. Os valores de mercado são estimativas publicadas pela fonte.

| Posição | Jogador (clube) | Idade | Valor de mercado (€ milhões) | Mediana do grupo | % da mediana |
| --- | --- | --- | --- | --- | --- |
| Goleiro | Jandrei (Juventude) | 33 | 0,33 | 0,57 | 58% |
| Goleiro | Alex Alves (São Bernardo) | 40 | 0,15 | 0,57 | 26% |
| Goleiro | Paulo Vítor (Atlético-GO) | 37 | 0,27 | 0,57 | 48% |
| Lateral D | Tinga (Coritiba) | 33 | 0,29 | 0,76 | 38% |
| Lateral D | Warley (Atlético-GO) | 27 | 0,35 | 0,76 | 46% |
| Lateral D | Fágner (Cruzeiro) | 37 | 0,37 | 0,76 | 48% |
| Lateral E | Gabriel Feliciano (Operário-PR) | 25 | 0,52 | 0,80 | 65% |
| Lateral E | Jamerson (Vitória) | 28 | 0,43 | 0,80 | 54% |
| Lateral E | Reinaldo (Mirassol) | 37 | 0,56 | 0,80 | 71% |
| Zagueiro D | César (Criciúma) | 33 | 0,19 | 0,58 | 34% |
| Zagueiro D | Junior Barreto (Atlético-GO) | 28 | 0,35 | 0,58 | 60% |
| Zagueiro D | Rodrigo (Criciúma) | 39 | 0,27 | 0,58 | 48% |
| Zagueiro E | Lyncon (CRB) | 21 | 0,55 | 0,65 | 84% |
| Zagueiro E | Luizão (Ceará) | 34 | 0,30 | 0,65 | 46% |
| Zagueiro E | Wallace (Botafogo SP) | 32 | 0,21 | 0,65 | 32% |
| Volante | Gabriel Pires (Juventude) | 33 | 0,21 | 0,90 | 24% |
| Volante | Éverton Ribeiro (Bahia) | 37 | 0,67 | 0,90 | 75% |
| Volante | Biel (Sport Recife) | 24 | 0,54 | 0,90 | 60% |
| Meia atacante | Crystopher (CRB) | 28 | 0,27 | 0,94 | 29% |
| Meia atacante | Marrony (Atlético-GO) | 27 | 0,33 | 0,94 | 35% |
| Meia atacante | Everton Morelli (Botafogo SP) | 29 | 0,91 | 0,94 | 96% |
| Ponta D | Vinícius (Náutico) | 33 | 0,20 | 1,74 | 12% |
| Ponta E | Bernard (Atlético-MG) | 34 | 0,66 | 0,77 | 86% |
| Atacante | Martin Braithwaite (Grêmio) | 35 | 0,78 | 1,01 | 77% |

![Valor e eficiência](figuras/valor_vs_eficiencia.png)

72 dos 739 jogadores não têm valor de mercado na fonte e ficam fora desse gráfico e da lista.

## DEA contra uma medida só

![DEA e xG](figuras/dea_vs_xg.png)

Em atacantes e pontas, a nota acompanha de perto o saldo de gols menos xG (Spearman de 0,76 a 0,86). Isso é, em boa parte, consequência do desenho: gols pesam mais de 60% e o xG é uma entrada. No meia atacante, em que assistências pesam tanto quanto gols, a relação cai para 0,37.

## Dados

Estatísticas do [FotMob](https://www.fotmob.com/), por partida, de cinco competições de 2026: Série A, Série B, Copa do Brasil, Libertadores e Sul-Americana. Entram só jogadores dos 40 clubes das Séries A e B.

- **Amostra:** como no artigo, a metade com mais minutos (a partir de 899). São 739 de 1.477 jogadores.
- **Dez grupos:** goleiro, zagueiro, lateral, volante, meia atacante, ponta e atacante, com zagueiro, lateral e ponta separados em direita e esquerda. O lado do zagueiro vem da posição nas escalações; em caso de empate, do pé preferido.
- **Os dados não estão no repositório.** Os [termos de uso do FotMob](https://www.fotmob.com/tos.txt) vedam coleta automatizada e redistribuição sem consentimento escrito, por isso nem os dados nem os scripts de coleta são publicados.

32 partidas (31 da Copa do Brasil e 1 da Libertadores) não têm estatísticas por jogador na fonte.

## Modelo

**Entradas (menos é melhor):** minutos jogados e valor de mercado do elenco do clube, em logaritmo. Atacantes, pontas e meias atacantes têm uma terceira: xG + xA, a qualidade das chances de finalizar e de dar assistência.

**Saídas (mais é melhor):** escolhidas por posição, em totais da temporada. Em cada posição, saíram as variáveis muito correlacionadas com outras (|r| ≥ 0,60), preservando gols, assistências e grandes chances criadas. As ações negativas (faltas, perdas de posse, dribles sofridos etc.) formam um único índice de erros. As listas estão em [criterios.py](criterios.py) e os cortes em [cortes.json](cortes.json).

**Pesos.** No DEA clássico, cada jogador escolhe os pesos que mais o favorecem, e basta ser o melhor em uma variável para parecer eficiente. Por isso o modelo principal é um CCR com restrição de pesos virtuais ([Wong e Beasley, 1990](https://doi.org/10.1057/jors.1990.120)): cada categoria responde por uma fatia fixa da nota, e o modelo escolhe como dividir dentro dela. As fatias vêm de um AHP com comparações incompletas ([Harker, 1987](https://doi.org/10.1016/0270-0255(87)90503-3)), respondido por mim:

| Posição | Pesos das categorias |
| --- | --- |
| Atacante | gols 64%, assistências 13%, criação 9%, defesa 7%, erros 7% |
| Ponta | gols 60%, assistências 12%, criação 12%, defesa 9%, erros 7% |
| Meia atacante | gols 36%, assistências 36%, criação 18%, defesa 7%, erros 4% |
| Volante | defesa 35%, erros 35%, passe 18%, assistências 12% |
| Lateral | defesa 30%, apoio 30%, erros 30%, assistências 10% |
| Zagueiro | defesa no chão 24%, área 24%, jogo aéreo 24%, erros 24%, saída de bola 6% |
| Goleiro | defesas 82%, domínio da área 9%, passe 9% |

São os meus julgamentos, de um único respondente, e como cada posição usa uma resposta por categoria não há teste de consistência. Vi os primeiros resultados antes de fechar os pesos e ajustei dois pontos depois: o peso das assistências em volante e lateral e a inclusão do jogo aéreo do volante dentro da defesa.

**Comparação de métodos:** CCR livre, BCC, supereficiência ([Andersen e Petersen, 1993](https://doi.org/10.1287/mnsc.39.10.1261)), eficiência cruzada e TOPSIS. Correlação de Spearman média entre os rankings:

| | principal | CCR | BCC | super | cruzada | TOPSIS |
| --- | --- | --- | --- | --- | --- | --- |
| principal | 1 | 0,61 | 0,39 | 0,70 | 0,72 | 0,59 |
| CCR | | 1 | 0,61 | 0,86 | 0,68 | 0,58 |
| BCC | | | 1 | 0,57 | 0,45 | 0,41 |
| supereficiência | | | | 1 | 0,77 | 0,68 |
| cruzada | | | | | 1 | 0,69 |
| TOPSIS | | | | | | 1 |

## Quanto as escolhas mudam o resultado

Percentual de eficientes:

| Valor do clube como entrada | Pesos exatos | Pelo menos metade do peso | CCR livre | Série A / B (pesos exatos) |
| --- | --- | --- | --- | --- |
| **Logaritmo (principal)** | **13,8%** | 37,9% | 52,5% | 15% / 12% |
| Valor bruto | 15,7% | 43,8% | 56,0% | 11% / 21% |
| Sem o valor do clube | 7,2% | 27,2% | 41,7% | 9% / 6% |

A comparação entre as divisões se inverte conforme essa escolha. Com o valor bruto, que vai de 3 a 225 milhões de euros, o modelo espera muito pouco dos clubes baratos e favorece a Série B.

## Corte de minutos

O artigo usa a metade com mais minutos. Repetindo o modelo principal com outros mínimos:

| Mínimo de minutos | 600 | **899 (principal)** | 1.200 | 1.500 |
| --- | --- | --- | --- | --- |
| Jogadores | 892 | **739** | 599 | 485 |
| Eficientes | 13,1% | **13,8%** | 15,5% | 18,4% |
| Série A / B eficientes | 15% / 11% | **15% / 12%** | 18% / 13% | 21% / 15% |
| Nota do clube x pontos por jogo | 0,56 | **0,46** | 0,46 | 0,45 |
| Valor de mercado x nota | 0,10 | **0,08** | 0,05 | 0,04 |
| Idade x nota | 0,03 | **0,06** | 0,06 | 0,10 |
| Ordem dos jogadores (Spearman com o principal) | 0,99 | **1** | 0,99 | 0,98 |
| Eficientes do principal que continuam | 101 de 102 | **—** | 87 de 89 | 79 de 82 |

As conclusões se mantêm. O percentual de eficientes sobe com cortes mais altos porque os grupos ficam menores (o menor passa de 55 para 31 jogadores em 1.500 minutos). Da lista de oportunidades, só Jandrei e Wallace deixam de ser eficientes, a partir de 1.200 minutos. Com esses cortes mais altos, os pontas ficam abaixo do tamanho mínimo usual para o DEA (três jogadores por variável): a ponta esquerda em 1.200 minutos e as duas em 1.500.

## Limitações

- **Eficiente não é o mesmo que melhor.** A nota compara a produção com minutos, clube e, no ataque, qualidade das chances, só entre jogadores do mesmo grupo.
- **Competições misturadas.** Gols na Série B ou nas fases iniciais das copas contam como os da Série A.
- **Valores extremos pesam.** Um jogador muito acima dos demais em uma variável vira referência de quase todo o grupo.
- **Grupos de tamanhos diferentes** (55 a 147) não têm percentuais diretamente comparáveis.

## Como rodar

```bash
pip install -r requirements.txt
```

Os scripts rodam nesta pasta e esperam uma base em `../../../dados-fotmob`, que não é distribuída. Sem ela, o código serve como documentação do método.

| Script | O que faz |
| --- | --- |
| `01_base_analise.py` | Uma linha por jogador, com posição, lado e estatísticas somadas |
| `02_correlacao.py` | Cortes de variáveis redundantes por posição |
| `03_rodar_dea.py` | Os seis métodos; aceita as variantes `log`, `valor` e `sem` |
| `04_analises.py` | Métodos, xG, hipóteses, clubes e oportunidades |
| `05_graficos.py` | Gráficos deste README (`--en` gera os da versão em inglês) |
| `06_sensibilidade_minutos.py` | Repete o modelo com outros cortes de minutos |
| `07_explicacao.py` | Quanto cada um passa da fronteira, critério decisivo e árvores de decisão (`--en` gera os gráficos em inglês) |
| `08_painel.py` | Gera o painel interativo a partir de `painel/modelo.html` |
| `09_powerbi_dados.py` | Gera os CSVs do painel Power BI (`powerbi/dados/`) a partir do painel HTML |
| `10_clubes_dea.py` | Eficiência dos clubes no desenho do artigo de 2016 (receitas em `clubes/`) |
| `11_grafico_clubes.py` | Gráfico dos pontos acima do esperado por clube, em português e inglês |
| `powerbi/construir_pbip.py` | Monta o projeto Power BI (modelo TMDL e relatório PBIR) |
| `tableau/gerar_tableau.py` | Monta a pasta de trabalho do Tableau (dados, fundos das páginas e painéis) |

Os modelos estão em [dea.py](dea.py) e os pesos em [ahp.py](ahp.py) e [ahp_respostas.json](ahp_respostas.json).
