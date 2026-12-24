# Clientes e demanda de um e-commerce no BigQuery (SQL + machine learning)

*Leia em: [English](README.en.md)*

**Pergunta:** dá para, só com SQL no BigQuery, (1) separar os clientes de uma loja online em grupos úteis, (2) apontar quem tem mais chance de comprar de novo nos próximos 90 dias e (3) prever a receita das próximas semanas por categoria?

Tudo roda dentro do BigQuery (SQL e BigQuery ML), sem tirar os dados de lá. O Python só dispara os arquivos SQL e exporta os resultados. O painel é do Tableau Public, com a marca fictícia Vasco Moda: **[abrir o painel interativo](https://public.tableau.com/app/profile/sergio.salles/viz/VascoModa-Clientesrecompraedemanda/Incio)** (versão em inglês: [abrir](https://public.tableau.com/app/profile/sergio.salles/viz/VascoFashion-Customersrepurchaseanddemand/Home)).

![Página de recompra do painel no Tableau](imagens/painel-recompra.png)

Outras páginas do painel: [Início](imagens/painel-inicio.png) · [Clientes](imagens/painel-clientes.png) · [Demanda](imagens/painel-demanda.png) · [Método e limites](imagens/painel-metodo.png)

O mesmo painel também existe no **Power BI** (pasta `powerbi/`), com as mesmas cinco páginas e os mesmos números: [Início](imagens/powerbi-inicio.jpg) · [Clientes](imagens/powerbi-clientes.jpg) · [Recompra](imagens/powerbi-recompra.jpg) · [Demanda](imagens/powerbi-demanda.jpg) · [Método e limites](imagens/powerbi-metodo.jpg)

## Base

`bigquery-public-data.thelook_ecommerce`, uma loja de roupas **sintética** do Google. Fiz uma foto da base no meu próprio dataset (`thelook_ml`) com corte em 2026-12-01, porque a base pública é regerada todo dia e os números mudariam. A foto tem **175.474** itens vendidos, **121.421** pedidos e **77.895** clientes, de 2019-01-11 a 2026-11-30. Dos itens, **15,0%** foram cancelados e **10,0%** devolvidos.

> Aviso: a base é sintética. Os padrões (sazonalidade, comportamento de compra) foram gerados por um simulador, então os resultados mostram o método, não o comportamento de clientes reais.

## Resultados

### 1. Segmentação RFM (k-means)

Recência, frequência e valor gasto de **64.502** clientes (itens não cancelados, com valor positivo), agrupados em 4 segmentos:

| Segmento | Clientes | Recência média (dias) | Pedidos por cliente | Gasto médio | Parte da receita |
|---|---|---|---|---|---|
| Fiéis de alto valor | 10.932 | 365 | 2,83 | US$ 298,43 | 41,5% |
| Recentes de 1 compra | 28.174 | 209 | 1,32 | US$ 87,66 | 31,4% |
| Em risco | 16.694 | 873 | 1,16 | US$ 78,47 | 16,7% |
| Perdidos | 8.702 | 1.810 | 1,13 | US$ 94,32 | 10,4% |

Os fiéis são 17% dos clientes e geram 41,5% da receita. O grupo "Em risco" (última compra há cerca de 2 anos) é o mais barato de reativar antes de virar "Perdidos".

**Escolha do k:** treinei de 3 a 7 grupos e comparei o índice Davies-Bouldin (menor é melhor): 1,27 / 1,13 / 1,10 / 1,18 / 1,11. A diferença entre 4 e 5 grupos é pequena, então fiquei com **4** pela leitura de negócio, e não por ser o melhor índice. O BigQuery ML não tem semente aleatória no k-means; usei sementes iniciais fixas para o resultado ser idêntico a cada execução.

### 2. Quem vai comprar de novo em 90 dias

Cada linha é um cliente em uma data de corte trimestral; as variáveis usam só o passado e o rótulo é "comprou nos 90 dias seguintes". Treino: **327.656** linhas (cortes até 2025-10-01), taxa de recompra de **4,1%**. Teste: **159.385** linhas (cortes de 2026), taxa de **5,8%**. O teste é sempre posterior ao treino.

| Modelo | AUC no teste |
|---|---|
| Regressão logística (base de comparação) | 0,673 |
| Árvores com boosting | 0,679 |

O ganho das árvores é pequeno. O resultado útil é o **lift**: os 10% de clientes com maior probabilidade recompram **2,74** vezes mais que a média e concentram **27,4%** de todas as recompras; os 30% de cima concentram **57,8%**. Os 10% de baixo ficam com lift **0,34**. Como a recompra é rara, o corte padrão de 0,5 não separa classes nas árvores (precisão e recall zero), por isso avalio por AUC e lift, não por acurácia.

Variáveis mais importantes: `dias_desde_cadastro`, `recencia_dias` e `frequencia`. A lista de **70.192** clientes pontuados hoje está em `resultados/recompra_scores.csv`; **1.394** têm probabilidade de recompra acima de 15%.

### 3. Previsão semanal de receita (ARIMA_PLUS)

Séries semanais de receita líquida das 8 maiores categorias e do total. Treinei até 2026-08-24 e previ as 13 semanas seguintes, sem o modelo ter visto esse período. Comparei com um modelo ingênuo (média das últimas 4 semanas).

Erro (WAPE) no total: **22,1%** para o ARIMA_PLUS contra **23,1%** para o ingênuo. Por categoria, o ARIMA_PLUS foi melhor em **5 de 9** séries e pior em Jeans, Sweaters, Sleep & Lounge e Shorts. Ou seja, o modelo ganha pouco do ingênuo aqui; vale como ponto de partida, não como previsão a se confiar sozinha.

## Como funciona

```mermaid
flowchart LR
  A[thelook_ecommerce<br/>base pública] --> B[01 foto no meu dataset]
  B --> C[02 exploração]
  B --> D[03 RFM + k-means]
  B --> E[04 base de recompra] --> F[05 logística x boosting]
  B --> G[06 ARIMA_PLUS]
  C & D & F & G --> H[CSVs em resultados/ para o Tableau]
```

## Limitações

- A base não guarda a data do cancelamento. "Compra" é todo item que **não está cancelado hoje**; um pedido cancelado depois do corte some do histórico daquele corte.
- Receita líquida = itens não cancelados nem devolvidos. Semanas recentes ainda não tiveram tempo de ter devoluções, então a receita delas é um pouco otimista.
- As árvores rodam sem sorteio de linhas (sem `subsample`) e o k-means com sementes fixas, para que duas execuções deem o mesmo resultado; a regressão logística varia na sexta casa decimal do AUC.
- Dados sintéticos: não generalizam para um negócio real.
- O sandbox gratuito do BigQuery não aceita `INSERT` e apaga tabelas e modelos após 60 dias; por isso tudo é refeito pelo script.

## Como rodar

1. Instale o Google Cloud SDK, rode `gcloud auth application-default login` e tenha um projeto do Google Cloud (o modo sandbox basta).
2. `pip install -r requirements.txt`
3. `set BQ_PROJECT=<id-do-seu-projeto>` (PowerShell: `$env:BQ_PROJECT="<id>"`)
4. `python scripts/rodar_tudo.py` (refaz tudo; os modelos levam cerca de 10 minutos e processam ~35 GB, dentro do 1 TB gratuito por mês)
5. `python -m pytest -q` confere cada número deste README contra `resultados/resultados.json`.

### Painel no Tableau

O Tableau Public não conecta no BigQuery, então o painel lê `resultados/tableau.xlsx` (gravado no passo 4).

1. `python tableau/desenhar_paginas.py` desenha o fundo de cada página (cabeçalho, indicadores, textos e tabelas fixas) em `tableau/fundos/`.
2. `python tableau/gerar_twb.py` monta `tableau/vasco-moda.twb`: seis gráficos e cinco páginas de 1400×800, com os gráficos, o filtro de categoria e os botões de navegação na posição de cada cartão.
3. Abra o arquivo no Tableau Public. Na primeira vez ele avisa que a extração não existe: escolha **Gerar novamente a extração** para cada fonte.

O `.twb` guarda caminhos desta máquina e por isso fica fora do git; os scripts o refazem em qualquer computador.

### Painel no Power BI

1. `python powerbi/gerar_pbip.py` prepara as tabelas em `powerbi/dados/` (a partir de `resultados/`) e gera o projeto `powerbi/vasco-moda.pbip` (modelo e cinco páginas).
2. Abra o `.pbip` no Power BI Desktop, troque o parâmetro `PastaDados` (Transformar dados > Gerenciar parâmetros) para o caminho da pasta `powerbi/dados/` na sua máquina e clique em Atualizar.

## Estrutura

```
sql/          01 foto · 02 exploração · 03 RFM · 04 base de recompra · 05 modelos · 06 previsão
scripts/      rodar.py (executa os SQL) · exportar.py (CSV) · rodar_tudo.py (tudo + json)
resultados/   CSVs, tableau.xlsx e resultados.json
tableau/      desenhar_paginas.py (fundos) · gerar_twb.py (pasta de trabalho) · assets/ (logo)
powerbi/      gerar_pbip.py (gera o painel) · dados/ (tabelas do painel) · vasco-moda.pbip
imagens/      prints das cinco páginas do painel (Tableau e Power BI)
tests/        test_readme.py
```

Dados: base pública `thelook_ecommerce` do Google, usada conforme os termos do conjunto de dados público no Google Cloud.
