# Preço e receita no e-commerce

*Leia em: [English](README.en.md)*

**A pergunta:** em um e-commerce, quais categorias são mais e menos sensíveis a preço, onde está a receita e o que isso sugere para a política de preços de cada grupo?

**O que o projeto demonstra:** Power Query (código M), modelagem e DAX no Power BI, painel com respostas de negócio, estatística aplicada em Python (curva ABC, elasticidade-preço com efeitos fixos, validação temporal de previsão), testes automatizados e storytelling com as limitações explícitas.

![Painel: página inicial](docs/painel-0-inicio.jpg)

> **Sem margem, de propósito.** O dataset não tem o custo dos produtos, e o frete é pago pelo cliente (o valor pago é exatamente preço + frete). Por isso o projeto usa receita, ticket, frete como % do preço e elasticidade, e não fala em margem.

## Resposta em uma página

Entre as **12 categorias que têm 3% ou mais da receita** (juntas, 69,0% do total):

| Grupo | Categorias | Receita | O que fazer |
| --- | --- | ---: | --- |
| **Vigiar a concorrência** | watches_gifts (-1,39), bed_bath_table (-1,35), toys (-1,13) | 20,1% | A quantidade cai mais que proporcionalmente quando o preço sobe. Acompanhar o preço dos concorrentes de perto. |
| **Promoção rende menos** | health_beauty (-0,89), computers_accessories (-0,75), furniture_decor (-0,76), housewares (-0,66), cool_stuff (-0,99), garden_tools (-0,90), baby (-0,58) | 37,2% | A quantidade reage pouco ao preço. Desconto tende a trazer pouco volume extra. |
| **Sem evidência** | sports_leisure (-0,29), auto (-0,41) | 11,6% | A estimativa não permite concluir. Não basear decisão de preço nela. |

O número entre parênteses é a elasticidade-preço da categoria: -1,39 quer dizer que 1% a mais no preço vem junto com cerca de 1,39% a menos de quantidade. Cuidado com cool_stuff, garden_tools e health_beauty: a estimativa fica perto de -1 e o intervalo de 95% inclui -1, então "promoção rende menos" ali é cautela, não prova.

Dentro dessas categorias, o painel lista os **10 produtos de maior receita da classe A-alta** (curva A e venda frequente) em cada lado: os que pedem vigilância de preço e os que dispensam promoção.

## Principais resultados

**Base.** Itens de pedidos não cancelados nem indisponíveis, de jan/2017 a ago/2018 (20 meses, o único período com volume): 111.752 itens, 97.905 pedidos, receita de R$ 13.449.529,68, ticket médio de R$ 137,37 e frete equivalente a 16,6% do preço.

**Onde está a receita.**
- Sudeste 65,4%, Sul e Centro-Oeste 20,7%, Norte e Nordeste 13,9% (região do cliente).
- 18 das 74 categorias fazem 81,3% da receita (classe A da curva ABC); as 10 maiores, 62,4%.
- 8.430 dos 32.578 produtos fazem 80% da receita. E 59,3% dos produtos tiveram um pedido só: é um catálogo de cauda longa.

**Sensibilidade a preço.** 28 categorias têm volume para estimar a elasticidade; em 15 delas o intervalo de 95% não inclui zero. A mediana é -0,66.

![Sensibilidade por categoria](docs/painel-3-sensibilidade-por-categoria.jpg)

**Prioridade dos produtos.** Cada produto recebe uma de seis classes: curva ABC (A, B, C) cruzada com a frequência de venda (alta = vendeu em 4 meses ou mais, o quartil superior entre os produtos com venda em 2 meses ou mais). Os 2.821 produtos A-alta fazem 44,3% da receita. Deles, 716 estão em categorias sensíveis a preço, 1.269 em categorias pouco sensíveis e 836 em categorias sem estimativa conclusiva.

**Previsão de demanda: resultado negativo.** Testamos quatro métodos na receita mensal das 18 categorias classe A, com validação em origem móvel (cada previsão só usa meses anteriores; 2.160 previsões). A regra, definida antes de rodar, era só recomendar um modelo que vencesse o ingênuo (repetir o último mês).

| WAPE | 1 mês | 2 meses | 3 meses |
| --- | ---: | ---: | ---: |
| Ingênuo (referência) | 24,3% | 27,8% | 34,2% |
| Suavização exponencial simples | 23,6% | 28,5% | 33,6% |
| Média móvel de 3 meses | 25,7% | 30,7% | 32,9% |
| Holt com tendência amortecida | 24,9% | 31,4% | 37,0% |

A suavização simples ganha por pouco a 1 mês (+2,9%) e a 3 meses (+1,8%), mas perde a 2 meses (-2,5%); a média móvel só ganha a 3 meses; o Holt perde em todos. **Nenhum modelo vence de forma consistente, então nenhum é recomendado.** Com 20 meses não dá para estimar sazonalidade anual, e a Black Friday de 2017 aparece uma vez só.

## O painel (Power BI)

Seis páginas, cada uma com a pergunta de negócio no topo e a resposta em uma linha. Um menu no banner liga todas as páginas, o logo volta para a Início e cada página termina com um botão para o próximo passo:

| Página | Pergunta |
| --- | --- |
| Início | Onde está a receita da Vasco Mercados e o que fazer com o preço? (os quatro passos abaixo, com um número e um mini gráfico cada) |
| Receita | Onde e quando a Vasco Mercados faz receita? |
| Preço | Em quais categorias o preço pesa na venda? |
| Sensibilidade | Quão confiável é a sensibilidade de cada categoria? |
| Produtos | Quais produtos acompanhar de perto? |
| Limites | O que o painel não mostra, e por quê? |

| | |
| --- | --- |
| ![Receita](docs/painel-1-visao-geral.jpg) | ![Preço](docs/painel-2-vigiar-ou-promover-menos.jpg) |
| ![Produtos](docs/painel-4-produtos-prioritarios.jpg) | ![Limites](docs/painel-5-limites-da-analise.jpg) |

**A Vasco Mercados é fictícia** (ver a [marca Vasco](../../auxiliar/marca-vasco/)): o painel usa uma empresa inventada para mostrar o desenho completo, com banner, menu e tema próprios. Os dados são todos da Olist.

**Como foi feito.**
- **Power Query:** onze consultas em M (`powerquery/`) leem os CSVs, filtram status e período, juntam itens, pedidos, produtos, categorias e clientes e criam a macro-região. Os totais do Power BI bateram com o Python: receita, itens, pedidos e itens por região.
- **Modelo:** tabela fato de itens, dimensão de meses, tabela de elasticidades (ligada por categoria) e tabela de classificação de produtos, usada sem relacionamento porque cada produto aparece em até quatro recortes.
- **DAX:** medidas de receita, pedidos, ticket, frete como % do preço, mês anterior, participação por classe e a coluna do grupo de ação (`powerquery/medidas.dax`).
- **Projeto em texto (PBIP):** o painel também está salvo como projeto do Power BI (`powerbi/pbip/`), com o modelo em TMDL e as páginas em PBIR. Formatos, descrições e colunas auxiliares foram ajustados pelo servidor MCP de modelagem do Power BI; o tema e o layout, editando os arquivos do projeto.

**Também em Tableau** ([abrir no Tableau Public](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMercados-Preoereceitanoe-commerce/Incio); versão em inglês: [abrir](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMarkets-Pricingandrevenueine-commerce/Home)), com as mesmas seis páginas e os mesmos números ([início](docs/tableau-0-inicio.jpg), [receita](docs/tableau-1-receita.jpg), [preço](docs/tableau-2-preco.jpg), [sensibilidade](docs/tableau-3-sensibilidade.jpg), [produtos](docs/tableau-4-produtos.jpg), [limites](docs/tableau-5-limites.jpg)). O filtro de região da página Receita muda os números, a linha e as 10 maiores categorias juntos. Na Sensibilidade, barra e intervalo de 95% dividem o mesmo eixo (eixo duplo), como no Power BI.

## Etapas e métodos

```mermaid
flowchart LR
    classDef fonte fill:#1f3a5f,stroke:#7aa2d6,color:#ffffff
    classDef etapa fill:#2f2f2f,stroke:#9a9a9a,color:#ffffff

    RAW["CSVs da Olist<br/>pedidos, itens, produtos,<br/>categorias, clientes"]:::fonte
    PQ["Power Query<br/>limpeza e junções"]:::etapa
    PY["Python<br/>mesma base, conferida"]:::etapa
    ABC["Curva ABC<br/>e desvios mensais"]:::etapa
    EL["Elasticidade<br/>log-log por categoria"]:::etapa
    CL["Classificação<br/>ABC x frequência"]:::etapa
    PR["Previsão<br/>origem móvel"]:::etapa
    PBI["Painel Power BI"]:::etapa

    RAW --> PQ --> PBI
    RAW --> PY --> ABC --> CL
    PY --> EL --> CL
    PY --> PR
    EL --> PBI
    CL --> PBI
```

- **Curva ABC:** classe A até 80% da receita acumulada, B até 95%, C o resto; o item que atravessa o corte fica na classe anterior.
- **Desvios mensais:** receita do mês contra a média dos 6 meses anteriores, alerta acima de 3 desvios-padrão. Alertas de alta refletem em parte o crescimento do negócio no período.
- **Elasticidade:** regressão log-log da quantidade mensal de cada produto sobre o seu preço médio mensal, com efeito fixo de produto (compara o produto com ele mesmo) e de mês (tendência e sazonalidade) e erro-padrão robusto por produto. Só entram categorias com 30 produtos e 150 observações. O método foi testado com dados sintéticos de elasticidade conhecida.
- **Classificação:** seis classes por produto, uma geral e uma por macro-região do cliente.
- **Previsão:** ingênuo, média móvel, suavização simples e Holt amortecido, com no mínimo 9 meses de treino e erro medido por WAPE.

O passo a passo com gráficos está no [notebook](notebooks/analise.ipynb).

## Limitações

- **Sem custo, sem margem.** O dataset não traz custo; "preço menos frete" não é margem, porque o frete é pago pelo cliente.
- **Sem canais de venda.** Todo pedido passa pelo mesmo marketplace. Os recortes são por macro-região do cliente.
- **Elasticidade é associação, não causa.** É dado observacional: o vendedor pode subir o preço quando a demanda já está alta, o que puxa a estimativa para zero. A estimativa é da categoria, não de cada produto, e 46 das 74 categorias não têm volume para estimar.
- **Cauda longa.** Como a maior parte dos produtos teve um pedido só, a maioria cai na classe C com frequência baixa. É uma característica do dataset, não do método.
- **Previsão.** 20 meses são pouco para sazonalidade anual; por isso o resultado negativo.

## Como rodar

1. Baixe o [dataset no Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) e extraia os 9 CSVs em `data/raw/`.
2. Instale as dependências e rode, na pasta do projeto:

```
pip install -r requirements.txt
py src/rodar_tudo.py
py -m pytest -q
```

`rodar_tudo.py` refaz toda a análise a partir dos CSVs brutos e grava em `data/` as tabelas usadas pelo Power BI e o `resultados.json`. Um teste confere que os números deste README e do README em inglês saem desse arquivo.

3. Power BI: siga o roteiro de `powerquery/README.md` (ajuste o caminho em `00_PastaDados.m`) ou abra o projeto `powerbi/pbip/pricing-olist.pbip` e troque o caminho da consulta `PastaDados` (Transformar dados) pela pasta `data\` no seu computador antes de atualizar.

4. Tableau: `py tableau/gerar_tableau.py` refaz a pasta de trabalho `tableau/vasco-mercados.twb` (planilha de dados, fundos das páginas e painéis) a partir dos CSVs brutos e de `data/`. Ao abrir no Tableau Public, escolha "Gerar novamente a extração" em cada fonte.

## Estrutura

```
src/            carga, base, curva ABC, elasticidade, classificação, previsão, grupo de ação, rodar_tudo
tests/          testes com dados construídos à mão e sintéticos
notebooks/      análise passo a passo
powerquery/     consultas M, medidas DAX e roteiro do Power BI
powerbi/pbip/   projeto do Power BI em formato texto (modelo TMDL e páginas PBIR)
tableau/        gerador da versão Tableau do painel (a pasta de trabalho é refeita pelo script)
data/           tabelas de saída, resultados.json e ACHADOS.md (os CSVs brutos ficam fora do git)
docs/           capturas do painel
```

Dados: Brazilian E-Commerce Public Dataset by Olist, [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), licença CC BY-NC-SA 4.0.
