# Painel de gestão de estoque no varejo (Power BI) — desenho

Data: 2026-12-02. Amplia o painel de ruptura (`2026-12-02-ruptura-varejo-design.md`, que continua valendo onde este documento não muda nada). Projeto renomeado de `portfolio-ds/ruptura-varejo/` para `portfolio-ds/gestao-estoque-varejo/`. Marca: Vasco Mercados.

## 1. Intenção e porquê

O painel de ruptura ficou bom e o Sérgio quer que ele vire um **painel de gestão de estoque**, com a ruptura dentro. Ruptura responde "o que falta e de quem é a culpa"; gestão de estoque também responde "quanto isso custa", "onde tem estoque sobrando ou parado" e "o estoque está do tamanho certo para o que vendemos". É o que um analista de supply mostra para a diretoria, e é isso que o portfólio precisa mostrar.

## 2. Objetivos, não objetivos, antiobjetivos

**Objetivos**
- Tudo que o painel de ruptura já faz, com o fluxo de culpa ampliado para **entrega direta na loja**.
- **Perda de venda** em dinheiro: o que já se perdeu e o que ainda se vai perder até o produto voltar.
- **Ruptura de venda** (produto com estoque no sistema que não vende): indicador separado, com dono **Loja**.
- **Desbalanceamento**: lista de transferências sugeridas (de qual loja, para qual, quantas caixas), por região, com os casos mais graves no topo.
- **Gestão de estoque**: valor do estoque por curva comparado com a venda por curva; dias de venda (DDV) comparados com o prazo de pagamento do fornecedor; lojas com estoque abaixo ou acima do ideal.
- **Fornecedores e compradores**: curva ABC do fornecedor no grupo e a ruptura por fornecedor e por comprador.
- Continuar reproduzível: um script refaz tudo e um teste confere cada número do README.

**Não objetivos**
- Prever demanda ou otimizar compras e transferências. As sugestões de transferência são uma regra simples e explicável, não um otimizador.
- Dados reais de compradores, custos ou prazos de pagamento: tudo isso é simulado e documentado como premissa.

**Antiobjetivos**
- Misturar a ruptura de venda dentro da taxa de ruptura. Ela é separada (decisão do Sérgio).
- Número em dinheiro sem a premissa ao lado. Toda tela com valor diz de onde ele vem.
- Páginas que repetem a mesma informação com outro gráfico.

## 3. Restrições

- Base real continua sendo o **M5** (CC BY 4.0). Preços do M5 são em **dólar**; os valores do painel são mostrados em **US$** (não converter, para não inventar câmbio).
- "Hoje" continua 22/05/2016.
- Python 3.12, numpy, pytest, pillow. Power BI pelo fluxo da skill `powerbi-pbip`. Nada de commit sem pedido.
- A taxa de ruptura loja × produto deve continuar entre **2% e 6%** depois da recalibração.

## 4. Abordagens

| | Descrição | Prós | Contras |
|---|---|---|---|
| **A. Ampliar o projeto atual (escolhida)** | Mesma simulação e mesmo gerador de PBIP, com mais cadastro, mais estado e mais páginas | Um pipeline só, testes e README conferido continuam valendo | Os números atuais mudam (entrega direta muda a classificação) |
| B. Dois painéis | Ruptura fica como está; painel novo de estoque | Não mexe no que está pronto | O Sérgio quer a ruptura **dentro** da gestão de estoque; marca e navegação duplicadas |
| C. Contas em DAX | Perda, ruptura de venda e DDV calculados no Power BI | Mais DAX no portfólio | Difícil testar os números do README contra o script |

Escolha do Sérgio: A (2026-12-02). Dentro de A, o Python calcula o que é **de cada item** (dias zerado, data prevista de volta, venda média, sobra, transferências) e o DAX só soma e divide.

## 5. Cadastro novo (simulado)

- **Entrega direta na loja**: cerca de **20% dos produtos de FOODS** (escolhidos de forma fixa pelo código do item). Esses produtos nunca passam pelo CD: não têm estoque de CD nem pedido de reposição; a loja recebe direto do fornecedor, com pedido feito pelo comprador. No **estoque ideal** deles, o prazo de reposição é o prazo médio do fornecedor (não o prazo CD→loja), com o mesmo intervalo entre pedidos e o mesmo nível de serviço por curva. Os pedidos da loja seguem o mesmo ponto de pedido; o pedido é do comprador.
- **Compradores**: 4, por departamento (minha divisão): Comprador 1 = FOODS_3; Comprador 2 = FOODS_1 e FOODS_2; Comprador 3 = HOUSEHOLD_1 e HOUSEHOLD_2; Comprador 4 = HOBBIES_1 e HOBBIES_2. O fornecedor liga ao produto e o produto ao comprador (um fornecedor pode atender mais de um comprador).
- **Prazo de pagamento** por fornecedor: sorteado entre 28, 45, 60 e 90 dias.
- **Custo** = preço × (1 − margem), margem por categoria: FOODS 25%, HOUSEHOLD 35%, HOBBIES 40%.

## 6. Ruptura e causas

A definição de ruptura (produto ativo com estoque zero na loja) e o fluxo do CD não mudam. Para produtos de **entrega direta**, a ordem é:

| Situação | Causa |
|---|---|
| Pedido da loja ao fornecedor aberto há mais dias que o prazo médio do fornecedor | **Fornecedor**, *entrega atrasada* |
| Pedido aberto dentro do prazo | **Compras**, *pedido tardio* |
| Sem pedido e outra loja da região com 1 caixa ou mais acima do ideal | **Desbalanceamento** |
| Sem pedido | **Compras**, *sem pedido* |

O fluxograma da página Início ganha a primeira pergunta "O produto é entregue direto na loja?". A simulação injeta falhas também nesse fluxo (comprador que atrasa o pedido da loja, fornecedor que atrasa a entrega), e o teste de ouro (classificação bate com a causa injetada em pelo menos 90%) passa a cobrir os dois fluxos.

## 7. Perda de venda

Para cada produto × loja zerado hoje:
- **Venda média diária** = média da venda real dos 90 dias até hoje (a mesma usada no estoque ideal).
- **Dias zerado** = dias seguidos com estoque zero até hoje (a simulação guarda o dia em que zerou).
- **Perda até hoje** = dias zerado × venda média × preço de hoje.
- **Data prevista de volta** (regra do Sérgio, completada nos casos que ele não citou):

| Situação | Volta prevista |
|---|---|
| Em trânsito do CD para a loja | data de despacho + prazo CD→loja (se já passou, amanhã) |
| Pedido de reposição digitado, CD com estoque | hoje + 1 + prazo CD→loja |
| Sem pedido de reposição, CD com estoque | hoje + 1 (para pedir) + prazo CD→loja |
| CD zerado, pedido de compra aberto | data do pedido + prazo médio do fornecedor + prazo CD→loja (se já passou, hoje + 1 + prazo CD→loja) |
| CD zerado, sem pedido de compra | hoje + 1 + prazo médio do fornecedor + prazo CD→loja |
| Desbalanceamento | hoje + 1 (transferência feita hoje) |
| Entrega direta, pedido aberto | data do pedido + prazo médio do fornecedor (se já passou, amanhã) |
| Entrega direta, sem pedido | hoje + 1 + prazo médio do fornecedor |

- **Perda projetada** = (volta prevista − hoje) × venda média × preço.
- No gráfico, cada barra mostra a parte **já perdida** escura e, em seguida, a parte **ainda por perder** clara (barra empilhada: perdido + a perder).

## 8. Ruptura de venda

**Dias sem venda** = dias seguidos até hoje em que a loja tinha estoque e a venda foi zero (a simulação guarda o último dia com venda; dia sem estoque interrompe a contagem). Produto ativo, **com estoque** na loja, que não vende há mais de X dias seguidos **e** cuja venda esperada nesse período (venda média × dias sem venda) é de pelo menos 3 unidades. X por curva da loja: **A 3 dias, B 7, C 14**. Dono: **Loja** (exposição na gôndola). Fica fora da taxa de ruptura.
- Mostrado como: % das combinações com estoque, número de itens, venda perdida estimada (dias sem venda × venda média × preço) e lista por loja.
- Nota honesta para o README: no M5, sequências longas sem venda de produtos que costumam vender são, na vida real, falta de produto na gôndola ou no estoque do Walmart; por isso o indicador acha casos reais da base, não inventados pela simulação.

## 9. Desbalanceamento (sugestões de transferência)

- **Destinos**: (a) itens zerados com causa Desbalanceamento; (b) itens curva A abaixo do ideal (estoque entre zero e o ideal) em que o abastecimento normal não resolve a tempo (CD zerado, ou entrega direta sem pedido).
- **Origens**: lojas da mesma região com sobra = estoque acima do ideal, em caixas inteiras (pelo menos 1).
- **Quantidade** = menor entre a sobra da origem e a falta do destino (ideal − estoque, em caixas).
- **Prioridade**: zerados primeiro, ordenados pela perda projetada evitada; depois curva A abaixo do ideal, pela venda diária em US$. A sobra de uma origem é gasta pelos destinos na ordem de prioridade (regra gulosa simples).
- A página mostra a lista (região, produto, de, para, caixas, perda evitada), um resumo por par de lojas e o total de perda evitada se tudo for feito.

## 10. Gestão de estoque

- **Curva do grupo** (por produto, pela venda dos 90 dias no grupo todo, cortes 80/15/5) para comparar com o valor do estoque. A curva por loja continua sendo a do estoque ideal e da ruptura.
- **Valor do estoque** = (estoque das lojas + estoque do CD) × custo.
- **Curva × valor**: % da venda por curva ao lado da % do valor do estoque por curva.
- **DDV** = estoque total (unidades) ÷ venda média diária do grupo, por categoria, departamento e produto.
- **DDV × prazo de pagamento**: produto vende antes de pagar quando DDV < prazo de pagamento do fornecedor. Mostrar a % do valor do estoque que vende antes de pagar e a que paga antes de vender, por categoria.
- **Lojas desreguladas** (por loja, só itens ativos): **abaixo** = estoque entre zero e o ideal (zero já é ruptura e fica de fora); **ok**; **acima** = mais de 1,5× o ideal e pelo menos 1 caixa de sobra. Mostrar % de itens em cada faixa e o valor a custo do que está acima do ideal (dinheiro parado). Aparece aqui e em Lojas e regiões.

## 11. Fornecedores e compradores

- **Curva ABC do fornecedor**: pela venda dos produtos dele no grupo nos 90 dias, cortes 80/15/5.
- Fornecedor: curva, prazo médio de entrega, prazo de pagamento, pedidos abertos e atrasados, itens zerados, perda até hoje.
- Comprador: ruptura loja × produto dos departamentos dele, itens zerados por causa Compras, itens curva A zerados, perda até hoje.
- Cruzamento comprador × curva do fornecedor (ruptura e perda).

## 12. Páginas (ordem decidida por mim)

1. **Início** — título "Gestão de estoque", fluxograma de culpa com a pergunta da entrega direta, botões das páginas, faixa de números (ruptura, 4 áreas, ruptura de venda).
2. **Visão geral** — mantém a grade; troca o cartão "Itens ativos" por "Perda de venda até hoje (US$)".
3. **Ruptura por área** (atual Ações) — cascata, curva ABC, lista.
4. **Perda e ruptura de venda** — cartões (perda até hoje, projetada, ruptura de venda); barras perdido/a perder por área, loja e departamento; lista da ruptura de venda.
5. **Desbalanceamento** — transferências sugeridas, resumo por par de lojas, perda evitada.
6. **Gestão de estoque** — curva × valor, DDV × prazo de pagamento, lojas desreguladas.
7. **Lojas e regiões** — como hoje, mais a faixa abaixo/ok/acima por loja.
8. **Fornecedores e compradores** — seção 11.
9. **Detalhe produto × loja** — tabela atual mais dias zerado, volta prevista e perda; gráfico % da venda × % da ruptura por curva.

## 13. O que fica para o construtor

- Taxas de falha do fluxo de entrega direta e recalibração (alvo: ruptura loja × produto entre 2% e 6%; todas as causas com pelo menos 5% das rupturas; teste de ouro ≥ 90%).
- Layout fino de cada página, seguindo a grade e a marca (preto, vermelho #D62828 só no destaque, cinzas).
- Ícone da área Loja (Segoe Fluent, loja/sacola).
- Novos números no README com marcadores e teste, em PT e EN; prints novos.
