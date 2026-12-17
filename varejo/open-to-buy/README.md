# Open to buy: previsão de demanda e elasticidade

*Leia em: [English](README.en.md)*

![Painel: quanto falta comprar nos próximos 3 meses](docs/painel-1-resumo.jpg)

**Painel:** [abrir no Tableau Public](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMercados-Quantocompraropentobuy/Resumo) ([em inglês](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMarkets-Howmuchtobuyopentobuy/Summary)) · [o que cada página responde](#painel)

**A pergunta:** quanto comprar, por categoria e por mês, para cobrir a venda prevista sem encher o estoque? O open to buy (OTB) é o orçamento de compra que sobra depois de descontar o estoque que já existe e os pedidos que já estão a caminho. Ele só faz sentido se a previsão de demanda e a reação das vendas ao preço (elasticidade) vierem de dados reais.

**Em que pé está.** As 4 etapas estão prontas: **previsão de demanda**, **elasticidade-preço**, **open to buy** com cenários e **ciclo mensal**. Há também um painel de 5 páginas em Power BI e Tableau. Este README só tem o que o script refaz e o teste confere.

> **O que é real e o que é premissa.** Vendas diárias e preços são **reais** (base M5, Walmart, 10 lojas nos EUA). A M5 **não tem estoque, custo, pedidos nem prazo de entrega**. Na etapa 3 esses itens são premissas escritas aqui, com análise de sensibilidade. Nenhum número de estoque ou margem descreve uma operação de verdade.

## Base

M5 Forecasting (Walmart, CC BY 4.0): 7 departamentos, 63 meses completos (2011-02 a 2016-04), 65,8 milhões de unidades e US$ 188,2 milhões de receita (unidades × preço da semana, somando as 10 lojas). A base de receita usa só os meses inteiros; o primeiro e o último mês parciais ficam de fora.

## Etapa 1: previsão de demanda

Previsão mensal de unidades por departamento, 1, 2 e 3 meses à frente (o horizonte de um pedido de compra). A validação é de **origem móvel**: a cada mês, a partir de 36 meses de histórico, o modelo só enxerga o passado e prevê os 3 meses seguintes. São 525 previsões por modelo.

A métrica é o **WAPE** (erro absoluto somado ÷ venda somada). O **viés** é previsto menos real, sobre o real: positivo quer dizer que o modelo prevê a mais, ou seja, compraria a mais.

| Modelo | WAPE | Viés |
|---|---|---|
| `nivel_x_sazonal` | 5,4% | -1,7% |
| `media_3m` | 7,2% | -1,8% |
| `sazonal_ingenuo` | 9,7% | -3,8% |
| `sazonal_com_crescimento` | 9,8% | -0,8% |
| `regressao_log` | 14,1% | +10,7% |

O `nivel_x_sazonal` tira a sazonalidade dos últimos 3 meses (índice de cada mês do ano pela razão à média móvel de 12 meses), calcula o nível recente e põe de volta o índice do mês previsto.

**Regra de escolha, definida antes de rodar:** vale o modelo de menor WAPE, desde que ganhe do sazonal ingênuo (repetir o mesmo mês do ano anterior) por pelo menos 1 ponto percentual; senão fica o ingênuo. Resultado: `nivel_x_sazonal`, que ganha por 4,3 pontos percentuais.

**Transparência sobre a ordem.** Na primeira rodada eram 4 modelos e a média de 3 meses venceu (7,2%), sem nenhum modelo sazonal à frente. Como ela é plana e não antecipa picos, acrescentei o `nivel_x_sazonal` depois de ver esse resultado. Isso conta como um candidato a mais depois da primeira rodada; a regra de escolha não mudou.

Erro do `nivel_x_sazonal` por horizonte e por departamento:

| Horizonte (meses) | WAPE |
|---|---|
| 1 | 4,9% |
| 2 | 5,4% |
| 3 | 6,0% |

| Departamento | WAPE |
|---|---|
| `FOODS_1` | 5,5% |
| `FOODS_2` | 7,9% |
| `FOODS_3` | 4,7% |
| `HOBBIES_1` | 6,6% |
| `HOBBIES_2` | 12,9% |
| `HOUSEHOLD_1` | 5,1% |
| `HOUSEHOLD_2` | 4,1% |

**O que isso quer dizer, com as ressalvas:**
- Repetir o mesmo mês do ano anterior (9,7%) perde para a média simples de 3 meses (7,2%), e a junção dos dois (nível recente × índice sazonal) é a melhor (5,4%). A leitura é que a sazonalidade ajuda, mas só quando aplicada sobre o nível recente. É um resultado desta base, não uma conclusão sobre varejo em geral.
- O modelo que ajusta tendência e mês em toda a história (`regressao_log`) projeta a tendência passada para frente e prevê a mais (+10,7%): em um OTB, isso é compra em excesso.
- O modelo escolhido prevê a menos em média (viés de -1,7%): em um OTB, isso aponta para risco de ruptura, não de excesso.
- `HOBBIES_2` é um departamento pequeno (0,8% das unidades) e tem o maior erro: 12,9%.

## Etapa 1b: e o machine learning?

Existe muita vontade de usar machine learning para tudo, e às vezes há um caminho melhor. Em vez de supor, testei: com os dados que temos (7 séries de 63 meses), um modelo de ML prevê melhor que o `nivel_x_sazonal`?

**Protocolo, fixado antes de rodar.** Mesmo backtest de origem móvel, mesmas 525 previsões por modelo, mesma métrica. Dois modelos de ML (`gbm_global`, gradient boosting; `floresta_global`, floresta aleatória), cada um **global**, treinado com os 7 departamentos juntos (a chance mais justa que o ML tem com tão poucos pontos) e refeito a cada origem só com o passado. Atributos na escala do nível do departamento: vendas dos 3 últimos meses, vendas do mesmo mês do ano anterior e mês do ano. **Hiperparâmetros fixos**, sem ajuste nos dados de teste: ajustar com 63 pontos seria vazar o teste. Só valeria trocar se o ML batesse o melhor modelo estatístico por pelo menos 1 ponto percentual, a mesma regra de antes.

| Modelo | WAPE | Viés | Diferença para o `nivel_x_sazonal` |
|---|---|---|---|
| `nivel_x_sazonal` | 5,4% | -1,7% | referência |
| `gbm_global` | 6,3% | +0,6% | +0,9 pp |
| `floresta_global` | 6,4% | +0,6% | +1,0 pp |

**Resultado: o ML não vale a troca.** Os dois erram cerca de 1 ponto percentual a mais (0,9 e 1,0). O `gbm_global` só vence o `nivel_x_sazonal` em 2 dos 7 departamentos, e o erro é pior nos três horizontes (5,8%/6,5%/6,7% contra 4,9%/5,4%/6,0%).

**O que isso quer dizer, com as ressalvas:**
- O ML **não é um modelo ruim aqui**: ele bate o sazonal ingênuo por 3,4 pontos percentuais e a média de 3 meses. Só não bate um modelo estatístico simples, que já traz a sazonalidade e o nível recente embutidos como estrutura.
- Com 63 pontos por série, o ML precisa **aprender do zero** o que o modelo estatístico recebe pronto (que existe sazonalidade anual e que o nível recente importa). Esse é o motivo mais provável, mas não foi isolado por um experimento próprio.
- A diferença para o `nivel_x_sazonal` **diminuiu com mais histórico**: 1,2 pp na primeira metade das origens e 0,6 pp na segunda (`gbm_global`; 1,2 e 0,7 na floresta). Isso combina com a ideia de que o limite é o tamanho da base, mas **não prova** que o ML passaria o modelo estatístico com mais dados.
- O ML ganha em outro cenário: previsão por **item × loja × dia**, com dezenas de milhares de séries e atributos como preço e eventos, como na competição M5. Aqui a unidade de decisão do OTB é departamento por mês, e nela o modelo simples é melhor e mais fácil de explicar.
- Este teste cobre a **previsão**. Como o ML não passou na regra, não rodei os modelos de ML no backtest do OTB.

## Etapa 2: elasticidade-preço

**A pergunta:** se o preço de um grupo de produtos sobe 1%, quantos por cento a quantidade vendida muda? Um valor de -0,5 quer dizer que a quantidade cai cerca de 0,5% (demanda **inelástica**); abaixo de -1, a quantidade cai mais que o preço sobe (demanda **elástica**).

**Como foi estimada.** Regressão do log das unidades da semana sobre o log do preço da semana, em 5.089.796 observações (item × loja × semana) de 3.049 itens. Cada produto-loja é comparado com ele mesmo (efeito fixo da série), e um efeito de estado × semana absorve calendário, feriados e o SNAP, que muda de estado para estado. O erro-padrão é agrupado por item, porque as 10 lojas do mesmo item não são independentes.

**Regras definidas antes de rodar:**
- Especificação **principal**: semanas com pelo menos 1 unidade vendida (semana com venda zero não entra no log).
- **Robustez**: semanas com pelo menos 5 unidades. Em itens de pouco giro, descartar a semana zerada puxa a estimativa para zero; a robustez testa isso.
- **Classe:** elástica se o intervalo de confiança de 95% fica todo abaixo de -1; inelástica se fica todo entre -1 e 0; sem evidência nos demais casos.

Por departamento:

| Grupo | Principal | IC 95% | Robustez | Classe |
|---|---|---|---|---|
| `FOODS_1` | -0,85 | -1,16 a -0,55 | -1,14 | sem evidência |
| `FOODS_2` | -0,34 | -0,46 a -0,23 | -0,68 | inelástica |
| `FOODS_3` | -0,46 | -0,62 a -0,31 | -0,78 | inelástica |
| `HOBBIES_1` | -0,53 | -0,73 a -0,33 | -0,62 | inelástica |
| `HOBBIES_2` | -0,34 | -0,49 a -0,19 | -0,27 | inelástica |
| `HOUSEHOLD_1` | -0,31 | -0,48 a -0,13 | -0,42 | inelástica |
| `HOUSEHOLD_2` | -0,43 | -0,56 a -0,29 | -0,41 | inelástica |

Por categoria (soma dos departamentos):

| Grupo | Principal | IC 95% | Robustez | Classe |
|---|---|---|---|---|
| `FOODS` | -0,48 | -0,59 a -0,37 | -0,78 | inelástica |
| `HOBBIES` | -0,45 | -0,58 a -0,32 | -0,54 | inelástica |
| `HOUSEHOLD` | -0,36 | -0,47 a -0,24 | -0,40 | inelástica |

**O que isso quer dizer, com as ressalvas:**
- Só `FOODS_1` não é conclusivo: o intervalo cruza -1, então não dá para dizer se é elástico ou inelástico. Nos demais grupos o intervalo inteiro fica entre -1 e 0.
- A classe se mantém na robustez em 10 de 10 grupos, mas **o valor muda com o filtro** (por exemplo, `FOODS_2` vai de -0,34 para -0,68). Para o OTB, vale usar a faixa entre as duas colunas, não um valor só.
- Demanda inelástica quer dizer que uma promoção tende a trazer menos volume do que o desconto custa: o corte de preço tende a reduzir a receita do grupo.
- **O que a base não permite:** o M5 não diz quais semanas têm promoção, display ou folheto, então o efeito medido mistura preço com o que costuma andar junto dele. Não há instrumento nem experimento: é associação observada, não efeito causal provado. O preço é o da semana (não o de cada dia) e pode ter erro de medida, o que tende a puxar a estimativa para zero. O resultado é de curto prazo (semana) e não separa a compra antecipada do cliente.
- A estimativa é por grupo, não por item.

## Etapa 3: open to buy

**O que o OTB calcula.** Para cada departamento e mês, quanto comprar: vendas previstas do mês, mais o estoque que se quer ter no fim do mês (a **cobertura**, em meses de venda do mês seguinte), menos o estoque que se terá no início do mês (estoque de hoje mais os pedidos em aberto, menos as vendas previstas até lá).

> **Tudo o que não é demanda é premissa.** O M5 não tem estoque, custo, pedidos em aberto nem prazo de entrega. Os valores abaixo são simulados e valem só para esta análise; nenhum descreve uma operação de verdade.

| Premissa | Valor |
|---|---|
| Nível de serviço exigido | 98% da demanda atendida |
| Prazo entre decidir e receber | 1 mês |
| Margem bruta sobre o preço | `FOODS` 25%, `HOUSEHOLD` 30%, `HOBBIES` 35% |
| Estoque e pedidos em aberto no início | cobertura × média dos 3 últimos meses; reposição normal |
| Custo do produto | preço × (1 − margem) |

**A cobertura não é chutada.** Para cada previsão, o backtest procura a **menor cobertura que ainda atende 98% da demanda real**, mês a mês, desde o mês 36 da série, decidindo só com o passado. Previsão melhor precisa de menos cobertura, ou seja, de menos capital parado. O "oráculo" é uma previsão perfeita, que precisa de cobertura zero por construção; serve de piso.

| Previsão | Cobertura necessária (meses) | Ruptura | Capital médio parado (US$ mil) | Dept. sem atingir 98% |
|---|---|---|---|---|
| `nivel_x_sazonal` | 0,07 | 1,91% | 173 | 0 |
| `media_3m` | 0,11 | 1,91% | 259 | 1 |
| `sazonal_ingenuo` | 0,19 | 1,95% | 339 | 1 |
| `sazonal_com_crescimento` | 0,16 | 1,94% | 435 | 0 |
| `regressao_log` | 0,04 | 0,59% | 603 | 0 |
| `oraculo` | 0,00 | 0,00% | 0 | 0 |

**Resultado.** O modelo escolhido na etapa 1 (`nivel_x_sazonal`) é o que precisa de menos capital entre as previsões reais: 173 mil, contra 259 mil da média de 3 meses. Ele vence em 9 de 9 cenários de sensibilidade (prazo de 0, 1 e 2 meses × nível de serviço de 95%, 98% e 99%). Atenção ao `regressao_log`: ele precisa de pouca cobertura porque **prevê a mais** (viés de +10,7%), e por isso é o que mais prende capital. A cobertura sozinha engana; o capital parado é a medida que vale.

Onde o 98% não foi atingido (coluna da direita), a cobertura chegou a 1 mês e mesmo assim sobrou ruptura em um departamento: `HOBBIES_2`, com `media_3m` e `sazonal_ingenuo`.

Cobertura necessária do `nivel_x_sazonal` por departamento:

| Departamento | Cobertura (meses) |
|---|---|
| `FOODS_1` | 0,07 |
| `FOODS_2` | 0,19 |
| `FOODS_3` | 0,04 |
| `HOBBIES_1` | 0,05 |
| `HOBBIES_2` | 0,43 |
| `HOUSEHOLD_1` | 0,05 |
| `HOUSEHOLD_2` | 0,04 |

### Plano de compra dos próximos 3 meses

Com a previsão do `nivel_x_sazonal` até 2016-04 e a cobertura acima, o OTB dos pedidos que chegam em 2016-06, 2016-07, 2016-08 é, em US$ mil a custo:

| Departamento | 2016-06 | 2016-07 | 2016-08 |
|---|---|---|---|
| `FOODS_1` | 201 | 205 | 199 |
| `FOODS_2` | 438 | 469 | 480 |
| `FOODS_3` | 1.187 | 1.168 | 1.159 |
| `HOBBIES_1` | 344 | 328 | 315 |
| `HOBBIES_2` | 13 | 14 | 15 |
| `HOUSEHOLD_1` | 639 | 681 | 716 |
| `HOUSEHOLD_2` | 216 | 208 | 210 |
| **Total** | 3.038 | 3.072 | 3.094 |

Este plano é **ilustrativo**: ele trata a previsão como se fosse a realidade e as premissas como verdadeiras, e o período não tem dado real para conferir. O que foi validado é o backtest acima.

### Cenários de preço

A demanda de cada cenário é a previsão × (1 + variação de preço) elevado à elasticidade da etapa 2, com as duas estimativas (principal e robustez). Soma dos 7 departamentos nos 3 meses:

| Cenário | OTB a custo (US$ mi) | Receita (US$ mi) | Margem bruta (US$ mi) |
|---|---|---|---|
| Preço -10% (principal) | 9,71 | 11,97 | 2,36 |
| Preço -10% (robustez) | 9,97 | 12,25 | 2,41 |
| Preço atual | 9,20 | 12,70 | 3,52 |
| Preço +10% (principal) | 8,72 | 13,40 | 4,60 |
| Preço +10% (robustez) | 8,47 | 13,12 | 4,51 |

**O que isso mostra, com cuidado:**
- Com demanda inelástica, baixar o preço em 10% aumenta o volume e o OTB, mas derruba a receita e muito mais a margem. Subir 10% faz o contrário. Isso segue direto da elasticidade estimada e das margens assumidas.
- **Não é uma recomendação de subir preço.** Aplicar a elasticidade a uma variação de 10% extrapola o que a base mostrou, ignora concorrência e o efeito de médio prazo, e a elasticidade tem as ressalvas da etapa 2 (sem marcação de promoção, `FOODS_1` inconclusivo, valor que muda com o filtro).
- A margem e o custo vêm das margens simuladas: os valores em dólar dependem delas, não da base.

## Etapa 4: ciclo mensal (o modelo "recalcula a rota")

O modelo não guarda nada de um mês para o outro: a cada mês que chega, ele é refeito com todo o histórico. O `src/ciclo.py` organiza isso em 4 passos, com regras fixadas antes de rodar:

1. **Reajusta** os modelos com o histórico conhecido.
2. **Reescolhe** o modelo pela regra da etapa 1, usando só previsões cujo mês-alvo já é conhecido.
3. **Compara** a previsão de 1 mês feita no mês anterior com o realizado. **Alerta** se o erro de um departamento passa de 2,0 vezes o WAPE histórico dele (mesmo modelo, previsões de 1 mês). O alerta pede para olhar o departamento; não troca o modelo sozinho.
4. **Prevê** os próximos 3 meses com o modelo vigente (`data/ciclo_proximos_meses.csv`).

Reproduzi o ciclo mês a mês nos últimos 12 meses da base, como se cada dado tivesse acabado de chegar (84 previsões de 1 mês, cada uma feita sem ver o mês que chegava):

| Resultado do replay | Valor |
|---|---|
| WAPE da previsão de 1 mês | 4,9% |
| Alertas | 5 alertas em 4 meses |
| Trocas de modelo | 0 |
| Modelo vigente no fim | `nivel_x_sazonal` |

Alertas por departamento: `FOODS_1` 1, `FOODS_2` 1, `FOODS_3` 2, `HOUSEHOLD_1` 1.

**Como ler, com as ressalvas:**
- Com limite de 2,0 vezes o erro histórico, o alerta é raro e aponta meses fora do padrão; não diz a causa. Investigar é com quem conhece o negócio.
- O modelo vigente não mudou em nenhum dos 12 meses: a regra de escolha é estável nesta base.
- Esta etapa **não é aprendizado de máquina**: é reajuste periódico de modelos estatísticos com monitoramento (ver etapa 1b).
- A base é um recorte fechado da M5; o ciclo é reproduzido sobre ela. Para uso real falta a carga automática do mês novo (hoje o carregador só lê o formato da M5).
- A previsão de 2016-05 em diante é de produção do ciclo, mas ainda sem realizado para conferir.

## Painel

Feito para três leitores: o diretor comercial, o diretor financeiro e o gestor de categoria. São 5 páginas em **Power BI** e **Tableau**, em português e em inglês, com os mesmos números. A marca "Vasco Mercados" é fictícia.

- Tableau Public: [português](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMercados-Quantocompraropentobuy/Resumo) · [inglês](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMarkets-Howmuchtobuyopentobuy/Summary)
- Power BI: abra `powerbi/open-to-buy.pbip` (português) ou `powerbi-en/open-to-buy.pbip` (inglês)

| Página | Pergunta que responde | Resposta na base |
|---|---|---|
| Resumo | Quanto falta comprar? | US$ 4,92 mi de um orçamento de US$ 9,20 mi; 47% já foi comprado |
| Categoria | Onde falta, e quem passou do orçamento? | Em junho faltam US$ 289 mil, e `HOUSEHOLD_2` passou US$ 3 mil |
| Cenários | O que muda se o preço subir ou cair 10%? | Com +10%, a margem sobe US$ 1,07 mi e o orçamento de compra cai US$ 485 mil |
| Confiança | Dá para confiar na previsão? | Erro médio de 4,9% na previsão de 1 mês, com 5 alertas em 84 previsões |
| Métodos | E o machine learning? | Erra 6,3% e 6,4%, contra 5,4% do método escolhido, e prende de 17% a 27% mais capital |

| | |
|---|---|
| ![Categoria](docs/painel-2-categoria.jpg) | ![Cenários](docs/painel-3-cenarios.jpg) |
| ![Confiança](docs/painel-4-confianca.jpg) | ![Métodos](docs/painel-5-metodos.jpg) |

**Os pedidos são fictícios.** A M5 não tem pedidos de compra. O "comprado" é o orçamento do OTB vezes uma fração sorteada com semente fixa: de 60% a 110% no primeiro mês de chegada, de 25% a 55% no segundo e de 0% a 20% no terceiro (`src/pedidos.py`). Ele serve para mostrar como o painel funciona, não para descrever uma empresa.

**Como ler, com as ressalvas:**
- O cenário de preço tem as mesmas limitações da etapa 3 e não é recomendação de aumento.
- Na página Confiança, o gráfico "Erro por antecedência" vale para todas as categorias juntas: ele não muda com o filtro.
- No Power BI, a linha do previsto é suavizada; no Tableau, é reta. Os valores são os mesmos.

## Como rodar

```powershell
pip install -r requirements.txt
py src/baixar_m5.py          # só se o M5 ainda não estiver no disco (48 MB)
py src/rodar_tudo.py         # refaz tudo e grava data/
py -m pytest -q
py gerar_pbip.py             # refaz o painel Power BI em português
py traduzir_en.py            # refaz o painel Power BI em inglês
py tableau/gerar_tableau.py  # refaz os dois arquivos do Tableau (.twb)
```

Ao abrir o `.twb` no Tableau Public, escolha "Gerar novamente a extração" em cada fonte. No Power BI, ajuste o parâmetro `PastaDados` para a pasta `data/` (ou `powerbi-en/dados/`) do seu computador.

O script procura o M5 na variável `M5_RAW`, em `data/raw/` ou em `../gestao-estoque-varejo/data/raw/`.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `src/carga.py` | lê o M5 e soma por departamento × dia e × mês |
| `src/previsao.py` | modelos, validação de origem móvel, métricas e regra de escolha |
| `src/ml.py` | teste de ML (gradient boosting e floresta) no mesmo backtest, contra os modelos estatísticos |
| `src/ciclo.py` | ciclo mensal: reajuste, reescolha, comparação previsto × realizado e alerta |
| `src/elasticidade.py` | elasticidade-preço com efeitos fixos e erro agrupado por item |
| `src/otb.py` | fórmula do OTB, backtest contra a demanda real, sensibilidade e plano com cenários de preço |
| `src/pedidos.py` | pedidos de compra simulados, só para o painel |
| `src/tabelas_painel.py` | tabelas que alimentam o painel (`data/painel_*.csv`) |
| `src/rodar_tudo.py` | refaz tudo e grava `data/resultados.json` |
| `gerar_pbip.py`, `traduzir_en.py` | geram os projetos Power BI em `powerbi/` e `powerbi-en/` |
| `tableau/gerar_tableau.py` | gera o painel do Tableau nos dois idiomas |
| `tests/` | testes das funções e `test_readme.py`, que confere cada número deste texto |
| `data/` | tabelas geradas (o M5 bruto fica fora do git) |

Dados: M5 Forecasting Accuracy, Zenodo 12636070, licença CC BY 4.0.
