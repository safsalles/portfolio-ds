# Ruptura e venda perdida no varejo

*Leia em: [English](README.en.md)*

**Pergunta:** o que falta nas lojas hoje, quanto isso custa e quem resolve?

**Resposta:** 4,45% <!-- n:rupt_ls --> dos produtos ativos estão zerados na loja, e isso já custou US$ 90,4 <!-- n:perda_mil --> mil em venda. O fornecedor é a causa mais comum, com 30,3% <!-- n:causa_FORNECEDOR --> dos casos.

[Abrir o painel](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMercados-Gestodeestoqueeruptura/Incio) · [Resultado](#resultado-em-22052016-último-dia-da-base) · [As causas](#as-causas)

![Visão geral](docs/telas/painel-1-visao-geral.jpg)

Cada produto zerado numa loja vira uma causa com uma área responsável (Compras, Supply, Logística, Fornecedor). O painel mostra ainda os produtos que têm estoque mas não vendem (ruptura de venda), as transferências entre lojas que resolvem a falta, o valor do estoque por curva e prazo de pagamento, e o peso de cada fornecedor e comprador.

> [!NOTE]
> Vendas diárias, preços, lojas e produtos são **reais** (base M5, Walmart). Estoque da loja, estoque do centro de distribuição, pedidos, trânsito, fornecedores, compradores, entrega direta, margem e prazo de pagamento são **simulados** por regras documentadas aqui. Nenhum desses números descreve uma operação de verdade. A empresa, "Vasco Mercados", é fictícia.

![Início do painel](docs/telas/painel-0-inicio.jpg)

## Resultado em 22/05/2016 (último dia da base)

| Medida | Valor |
|---|---|
| Combinações loja × produto ativas | 29522 <!-- n:series_ativas --> |
| Zeradas hoje | 1315 <!-- n:series_zeradas --> |
| Ruptura loja × produto (zeradas ÷ ativas) | 4,45% <!-- n:rupt_ls --> |
| Ruptura total (produtos zerados em alguma loja ÷ produtos ativos) | 24,01% <!-- n:rupt_total --> |
| Venda perdida até hoje nos itens zerados | US$ 90,4 <!-- n:perda_mil --> mil |
| Venda que ainda vai se perder até o produto voltar | US$ 31,3 <!-- n:projetada_mil --> mil |
| Itens com ruptura de venda (têm estoque e não vendem) | 986 <!-- n:rv_itens --> (3,5% <!-- n:rv_pct --> dos itens com estoque) |
| Transferências sugeridas entre lojas | 360 <!-- n:transf -->, 464 <!-- n:caixas --> caixas, US$ 3,8 <!-- n:evitada_mil --> mil de perda evitada |
| Valor do estoque, lojas + CD, a custo | US$ 4,41 <!-- n:valor_mi --> milhões |
| Dinheiro parado acima do ideal nas lojas | US$ 495,3 <!-- n:parado_mil --> mil |

Por causa, sobre as 1315 rupturas:

| Causa | Parte das rupturas | Área |
|---|---|---|
| Compra | 17,6% <!-- n:causa_COMPRA --> | Compras |
| Supply | 16,6% <!-- n:causa_SUPPLY --> | Supply |
| Logística | 24,0% <!-- n:causa_LOGISTICA --> | Logística |
| Fornecedor | 30,3% <!-- n:causa_FORNECEDOR --> | Fornecedor |
| Desbalanceamento | 11,5% <!-- n:causa_DESBALANCEAMENTO --> | Supply |

Ruptura loja × produto por região (cada região tem um CD): CA 5,06% <!-- n:reg_CA -->, TX 3,95% <!-- n:reg_TX -->, WI 4,15% <!-- n:reg_WI -->.
Prazo médio de entrega dos 24 fornecedores, calculado do histórico de pedidos entregues: de 6,5 <!-- n:prazo_min --> a 26,4 <!-- n:prazo_max --> dias.

## Como a ruptura é contada

- **Produto ativo** é situação de compra, não de venda. A base não traz cadastro de sortimento, então ele é simulado a partir do histórico: quem vendeu nos últimos 12 meses é candidato; parte dos que não vendem há 90 dias continua ativa.
- **Ruptura** = produto ativo com estoque zero na loja. Num produto, é lojas zeradas ÷ lojas onde ele está ativo (2 de 10 lojas = 20%).
- **Ruptura total** = produtos zerados em pelo menos uma loja ÷ produtos ativos. Com 10 lojas ela é bem maior que a taxa por loja × produto; as duas aparecem no painel.

## As causas

Para cada par produto × loja zerado, as regras abaixo leem só o estado (estoque, pedidos, trânsito), nesta ordem. A primeira pergunta é se o produto vem do CD ou é **entregue direto na loja** pelo fornecedor.

**Produtos que passam pelo CD:**

| Situação | Causa |
|---|---|
| Mercadoria em trânsito e o pedido tem mais dias que o nível de serviço da logística (o prazo CD→loja) | **Logística**, *trânsito demorado* |
| Mercadoria em trânsito dentro do prazo (o pedido foi digitado tarde) | **Supply**, *pedido tardio* |
| CD com estoque, pedido de reposição digitado, sem trânsito | **Logística**, *sem despacho* |
| CD com estoque e nenhum pedido de reposição digitado | **Supply**, *sem pedido* |
| CD zerado e outra loja da mesma região com 1 caixa ou mais acima do estoque ideal | **Desbalanceamento** (transferir resolve) |
| CD zerado e pedido de compra aberto há mais dias que o prazo médio do fornecedor | **Fornecedor**, *entrega atrasada* |
| CD zerado, sem pedido de compra ou com pedido ainda dentro do prazo | **Compra** (*sem pedido* ou *pedido tardio*) |

Um pedido dentro do prazo é do comprador: ele pediu tarde, e o CD zerou antes de o pedido ter tempo de chegar.

## Entrega direta na loja

Cerca de 20% dos produtos de FOODS (20,5% <!-- n:dsd_pct --> aqui, escolhidos de forma fixa pelo código do item) são entregues pelo fornecedor direto na loja. Eles não têm estoque no CD nem pedido de reposição: o comprador faz o pedido da loja ao fornecedor quando o estoque cai abaixo do ponto de pedido. No estoque ideal deles, o prazo de reposição é o prazo médio do fornecedor. A causa segue outra ordem:

| Situação | Causa |
|---|---|
| Pedido da loja ao fornecedor aberto há mais dias que o prazo médio do fornecedor | **Fornecedor**, *entrega atrasada* |
| Pedido aberto dentro do prazo | **Compras**, *pedido tardio* |
| Sem pedido e outra loja da região com 1 caixa ou mais acima do ideal | **Desbalanceamento** |
| Sem pedido | **Compras**, *sem pedido* |

## Perda de venda

Para cada produto × loja zerado hoje:

- **Venda média diária** = média da venda real dos 90 dias até hoje.
- **Perda até hoje** = dias seguidos zerado × venda média × preço de hoje (preço real do M5). O dia em que o produto zerou conta como dia inteiro, então a perda é um teto.
- Item zerado por desbalanceamento só volta "amanhã" se houver transferência sugerida para ele; se a sobra da região já foi usada por itens mais urgentes, ele volta pelo abastecimento normal.
- **Perda a perder** = dias até a volta prevista × venda média × preço.

| Situação | Volta prevista |
|---|---|
| Em trânsito do CD para a loja | data de despacho + prazo CD→loja (se já passou, amanhã) |
| Pedido de reposição digitado, CD com estoque | hoje + 1 + prazo CD→loja |
| Sem pedido de reposição, CD com estoque | hoje + 1 (para pedir) + prazo CD→loja |
| CD zerado, pedido de compra aberto | data do pedido + prazo médio do fornecedor + prazo CD→loja (se já passou, hoje + 1 + prazo CD→loja) |
| CD zerado, sem pedido de compra | hoje + 1 + prazo médio do fornecedor + prazo CD→loja |
| Desbalanceamento | amanhã (transferência feita hoje) |
| Entrega direta, pedido aberto | data do pedido + prazo médio do fornecedor (se já passou, amanhã) |
| Entrega direta, sem pedido | hoje + 1 + prazo médio do fornecedor |

No painel, cada barra mostra a parte já perdida (preta) e a parte ainda por perder (cinza).

## Ruptura de venda

O produto está ativo, **tem estoque** na loja e não vende há mais de 3 dias (curva A), 7 (B) ou 14 (C) seguidos, com venda esperada nesse período de pelo menos 3 unidades. O sistema diz que tem, a gôndola diz que não: o dono é a **Loja** (exposição, produto no depósito, estoque errado). Esse indicador fica fora da taxa de ruptura.

Uma nota honesta: no M5, sequências longas sem venda de produtos que costumam vender são, na vida real, falta de produto na gôndola ou no estoque do Walmart. Então o indicador encontra casos reais da base, não casos inventados pela simulação. O que é simulado é o estoque que diz "tem".

## Desbalanceamento: transferências entre lojas

- **Destinos**: itens zerados com causa Desbalanceamento; depois itens curva A abaixo do ideal que o abastecimento normal não resolve a tempo (CD zerado e nada a caminho da loja, ou entrega direta sem pedido).
- **Origens**: lojas da mesma região com sobra (estoque acima do ideal, em caixas inteiras).
- **Quantidade** = menor entre a sobra da origem e a falta do destino.
- **Prioridade**: zerados primeiro, pela perda evitada (transferir amanhã em vez de esperar a compra); depois curva A, pela venda diária em US$. Uma sobra não é usada duas vezes.

## Gestão de estoque

- **Curva do grupo**: por produto, pela venda de 90 dias em todas as lojas (cortes 80/15/5). Os produtos A fazem 80,0% <!-- n:venda_A --> da venda e só 48,7% <!-- n:valor_A --> do valor do estoque.
- **DDV** (dias de venda em estoque) = estoque total ÷ venda média diária, por departamento no gráfico e por produto na página Detalhe. O produto **vende antes de pagar** quando o DDV é menor que o prazo de pagamento do fornecedor: 33,0% <!-- n:antes_pagar --> do valor do estoque está nessa situação.
- **Lojas desreguladas**, entre os itens ativos com estoque: 28,8% <!-- n:abaixo --> abaixo do ideal e 19,0% <!-- n:acima --> acima (mais de 1,5× o ideal e pelo menos 1 caixa de sobra). Zerado é ruptura e fica de fora dessa conta.

## Fornecedores e compradores

- **Curva do fornecedor**, pela venda dos produtos dele no grupo em 90 dias. Para cada fornecedor: curva, prazo médio de entrega, prazo de pagamento, pedidos abertos e atrasados, itens zerados e perda até hoje.
- **4 compradores**, por departamento: Comprador 1 = FOODS_3; 2 = FOODS_1 e FOODS_2; 3 = HOUSEHOLD_1 e HOUSEHOLD_2; 4 = HOBBIES_1 e HOBBIES_2. Para cada um: ruptura dos departamentos, itens zerados por Compras, itens curva A zerados e perda até hoje, com o cruzamento comprador × curva do fornecedor.

## Estoque ideal

Por loja × produto, em caixas:

- Curva ABC **por loja**, pelo faturamento dos últimos 90 dias (unidades × preço), com corte acumulado em 80% / 15% / 5%.
- Nível de serviço: A 98% (Z 2,05), B 95% (Z 1,65), C 90% (Z 1,28).
- Estoque de segurança = Z × desvio padrão da venda diária × √(prazo de reposição + intervalo entre pedidos). O prazo é o CD→loja, ou o prazo médio do fornecedor (do histórico de entregas) na entrega direta.
- Ideal = venda média × (prazo + intervalo) + estoque de segurança, arredondado para cima em caixas, com **mínimo de 1 caixa** (exposição).

## Como a simulação funciona

O gerador roda 150 dias até 22/05/2016, usando a venda real de cada dia. As lojas repõem quando o estoque cai abaixo do ponto de pedido; o CD despacha de segunda a sábado e compra dos fornecedores em dias úteis; na entrega direta, o comprador pede à loja em dias úteis. Para que cada causa exista de verdade, a simulação injeta falhas com taxas fixas (em `ruptura/config.py`): supply que esquece de digitar o pedido, despacho travado, trânsito lento, comprador que atrasa (no CD e na entrega direta), fornecedor que entrega depois do prazo, e pedidos de reposição com caixas a mais (que geram o excedente do desbalanceamento). O planejamento (ponto de pedido do CD e estoque ideal da entrega direta) usa o prazo médio do histórico de entregas; cada entrega real é sorteada em volta do prazo verdadeiro do fornecedor. A causa injetada fica guardada só para teste: um teste confere que a classificação por regras bate com ela em pelo menos 90% dos casos, separadamente no fluxo do CD e no da entrega direta.

## Telas

| | |
|---|---|
| ![Por área](docs/telas/painel-2-por-area.jpg) | ![Perda de venda](docs/telas/painel-3-perda-de-venda.jpg) |
| ![Transferências](docs/telas/painel-4-transferencias.jpg) | ![Estoque](docs/telas/painel-5-estoque.jpg) |
| ![Lojas e regiões](docs/telas/painel-6-lojas.jpg) | ![Fornecedores e compradores](docs/telas/painel-7-fornecedores.jpg) |
| ![Detalhe produto × loja](docs/telas/painel-8-detalhe.jpg) | |

## Também em Tableau

O mesmo painel foi refeito no Tableau, com as mesmas nove páginas, os mesmos filtros e os mesmos números (14 deles são conferidos contra o Power BI pelo próprio gerador). [Abrir no Tableau Public](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMercados-Gestodeestoqueeruptura/Incio); versão em inglês: [abrir no Tableau Public](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMarkets-Inventorymanagementandstockouts/Home).

Telas: [início](docs/tableau/tableau-0-inicio.jpg), [visão geral](docs/tableau/tableau-1-visao-geral.jpg), [por área](docs/tableau/tableau-2-por-area.jpg), [perda de venda](docs/tableau/tableau-3-perda-de-venda.jpg), [transferências](docs/tableau/tableau-4-transferencias.jpg), [estoque](docs/tableau/tableau-5-estoque.jpg), [lojas](docs/tableau/tableau-6-lojas.jpg), [fornecedores](docs/tableau/tableau-7-fornecedores.jpg), [detalhe](docs/tableau/tableau-8-detalhe.jpg).

Onde o Tableau não tem o mesmo gráfico, usei o mais próximo:

| Power BI | Tableau |
|---|---|
| Cascata (como a ruptura se forma por área e por departamento) | Barras de Gantt flutuantes com o total em preto |
| Rosca (parte da venda e do estoque por curva, vende antes de pagar) | Barra 100% empilhada |
| Mapa das lojas por estado | Barras por estado com as cores do mapa |
| Gráfico agrupado da curva ABC na página Detalhe | Dois gráficos lado a lado |
| Matriz comprador × curva do fornecedor | Tabela larga, uma coluna por curva e medida |

## Limites que você precisa saber

- Tudo que não é venda e preço é **simulado**. As taxas de falha são premissas minhas, ajustadas para que cada causa apareça; não medem nenhum varejista real.
- **Custo, margem e prazo de pagamento são premissas**: custo = preço × (1 − margem), com margem de 25% em FOODS, 35% em HOUSEHOLD e 40% em HOBBIES; prazo de pagamento sorteado entre 28, 45, 60 e 90 dias por fornecedor. O valor do estoque, o DDV × prazo e o dinheiro parado dependem delas.
- A perda de venda supõe que o cliente não compra outro produto no lugar e usa o preço de hoje; é uma estimativa de ordem de grandeza.
- Só há **10 lojas em 3 regiões** (CA 4, TX 3, WI 3). O desbalanceamento só vale dentro da região, então ele depende de poucas lojas e da premissa de pedidos com caixas a mais.
- O padrão por dia da semana (mais ruptura na segunda) vem de duas premissas do modelo: pedidos só em dias úteis e despacho de segunda a sábado. **Não é um achado** sobre varejo.
- O histórico de ruptura (90 dias) é por loja × produto. A ruptura total (produto em alguma loja) é calculada só para o dia de hoje.
- O nível de serviço da logística é o prazo CD→loja da loja (1 a 3 dias), contado a partir do pedido digitado; despachar um dia depois já conta como logística.

## Como reproduzir

Requisitos: Python 3.12 e Power BI Desktop.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python baixar_m5.py      # baixa o M5 (48 MB) em data/raw/
.venv\Scripts\python refazer.py        # simula, classifica e grava os CSV em powerbi/dados/
.venv\Scripts\python gerar_pbip.py     # gera o projeto do Power BI com o caminho desta máquina
.venv\Scripts\python -m pytest         # testes (inclui a conferência dos números deste README)
```

Abra `powerbi/gestao-estoque-varejo.pbip` no Power BI Desktop e clique em **Atualizar** para carregar os CSV. O caminho da pasta de dados é o parâmetro `PastaDados` (Transformar dados → Parâmetros); `gerar_pbip.py` já o grava com o caminho desta máquina.

Tableau: `.venv\Scripts\python tableau\gerar_tableau.py` (depois do `refazer.py`) grava `tableau/vasco-mercados-estoque.twb` (PT) e `tableau/vasco-markets-inventory.twb` (EN), com a planilha de dados e os fundos das páginas. Ao abrir no Tableau Public, escolha "Gerar novamente a extração" em cada fonte.

## Fonte e licença

Vendas e preços: [M5 Forecasting Accuracy](https://zenodo.org/records/12636070) (Walmart), licença CC BY 4.0. Estoque, CD, pedidos, trânsito, fornecedores, compradores, margem e prazo de pagamento: simulados neste projeto. Empresa fictícia "Vasco Mercados".
