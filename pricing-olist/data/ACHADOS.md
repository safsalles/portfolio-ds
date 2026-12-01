# Achados da checagem de qualidade (2026-11-10)

Gerado por `py src/carga.py` e conferências avulsas. Valem como regras de limpeza para as próximas etapas.

- **Chaves:** sem duplicatas em orders, items, payments, reviews, customers, sellers, products e categorias.
- **Integridade:** todo item aponta para um pedido e um produto existentes.
- **Preços:** de 0,85 a 6.735,00; nenhum zero ou negativo; frete sem negativos.
- **Período:** 2016-09 a 2018-10, mas só **2017-01 a 2018-08** tem volume (centenas a milhares de pedidos por mês). 2016 e set/out de 2018 têm muito pouco; a análise por mês usa só a janela 2017-01 a 2018-08.
- **Status dos pedidos:** 96.478 entregues (97%), 625 cancelados, 609 indisponíveis, o resto em andamento. Receita e preço consideram apenas pedidos não cancelados/indisponíveis (regra a confirmar no README).
- **Produtos:** 610 sem categoria (1,9%); ficam como "sem categoria" ou saem da análise por categoria.
- **Tradução de categorias:** 2 categorias do cadastro não têm tradução (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`); traduzir à mão.
- **Geolocalização:** 261.831 linhas inteiras duplicadas; a tabela não é usada neste projeto.
- **Avaliações:** 99.224 avaliações reais (a contagem por linha dá mais por causa de quebras de linha nos comentários).

## Curva ABC e desvios (tarefa 5, 2026-11-10)

Base: itens de pedidos não cancelados/indisponíveis, 2017-01 a 2018-08. 111.752 itens, 97.905 pedidos, receita (preço, sem frete) de R$ 13.449.529,68.

- **ABC por categoria:** 18 de 74 categorias (24%) fazem 81% da receita (classe A); 16 em B (14%); 40 em C (5%). Líderes: health_beauty, watches_gifts, bed_bath_table, sports_leisure, computers_accessories.
- **ABC por produto:** 8.430 de 32.578 produtos (26%) fazem 80% da receita. Convenção: o item que atravessa o corte fica na classe anterior.
- **Desvios mensais:** receita do mês contra a média móvel anterior, só para categorias com média anterior de pelo menos R$ 5.000 e histórico com variação. Com janela de 3 meses e limite de 2 desvios, 25% das observações viram alerta, quase todos de alta, porque o negócio cresceu no período (tendência) e há sazonalidade (Black Friday em 2017-11). Janela de 6 e limite de 3 baixa para 10% (35 de 364, 34 de alta). A análise final deve usar janela 6 e limite 3 e dizer que alertas de alta refletem em parte o crescimento, não só anomalia.

## Elasticidade-preço (tarefa 6, 2026-11-10)

Método (`src/elasticidade.py`): regressão log-log da quantidade mensal sobre o preço médio mensal, por categoria, com efeito fixo de produto (compara o produto com ele mesmo) e de mês (tendência e sazonalidade), erro-padrão robusto por produto. Usa só produtos com 3 meses ou mais de venda; categoria precisa de 30 produtos e 150 observações. Testado com dados sintéticos de elasticidade conhecida (recupera -1,5, -0,4 e -1,0 com erro menor que 0,1). Resultados em `data/elasticidades.csv`.

- **28 categorias estimadas; 15 com intervalo de confiança que não inclui zero.** Mediana -0,66; 3 estimativas positivas, nenhuma significativa.
- **Mais sensíveis a preço (significativas):** luggage_accessories (-1,47), watches_gifts (-1,39), bed_bath_table (-1,35), office_furniture (-1,30), toys (-1,13).
- **Menos sensíveis (significativas):** fashion_bags_accessories (-0,42), telephony (-0,43), baby (-0,58), housewares (-0,66).
- **Limitações:** dado observacional; o vendedor pode subir preço quando a demanda já está alta, o que puxa a estimativa para zero; o preço mensal é média dos itens vendidos; categorias com poucos produtos têm intervalo largo. Resultado é associação, não efeito causal.

## Correção da spec: não existe proxy de margem

O valor pago pelo cliente é exatamente preço + frete (erro 0 nos 99 mil pedidos), então o frete é pago pelo cliente e **"preço menos frete" não é margem**. O dataset não tem custo. O projeto não vai falar em margem. O dashboard e o README usam receita, ticket, frete como % do preço (peso do frete na compra) e elasticidade.

## Canais e clusters de preço: procurados e não encontrados (2026-11-10)

Para a classificação por cluster, procuramos canais de venda e clusters de preço no dataset e **não existem**:
- **Canal:** todo pedido passa pelo mesmo marketplace; não há coluna de canal. Meio de pagamento (crédito 75%, boleto 20%, voucher 3%, débito 1,5%) e vendedor (3.029) não são canais.
- **Preço por região:** entre os 11.472 produtos vendidos em 2 estados ou mais, a diferença mediana de preço entre estados é 0% (25% têm mais de 10%). O preço é definido pelo vendedor.
- **O que existe:** a região do cliente (SP 42% dos itens, RJ 13%, MG 12%). Muda a demanda, não o preço.
- **Frequência de compra:** mediana de 1 pedido por produto; 59% dos 32.578 produtos têm um pedido só; 1.667 têm 10 ou mais e 146 têm 50 ou mais. Recompra do mesmo produto pela mesma pessoa: 0,41% dos pares cliente-produto (411), e só 3,1% dos clientes fizeram 2 pedidos ou mais.

**Decisão do Sérgio (2026-11-10):** usar as macro-regiões como cluster mesmo assim.

## Classificação de prioridade (tarefa 7b, 2026-11-10)

Método (`src/classificacao.py`): classe ABC (A até 80% da receita, B até 95%, C o resto) x frequência. **Frequência alta = quartil superior dos meses com venda, calculado entre os produtos que venderam em 2 meses ou mais, em cada recorte** (decisão do Sérgio: por quartil). Quartil sobre todos os produtos não funciona: 59% vendem em 1 mês só e empatam, e o Q3 daria 2 meses para 36% dos produtos. Quem vendeu em 1 mês é sempre frequência baixa. O corte é próprio de cada recorte: **4 meses no geral e no Sudeste, 3 meses no Sul e Centro-Oeste e no Norte e Nordeste**. Prioridade de 1 (A-alta) a 6 (C-baixa). Macro-regiões do cliente (Sudeste: 76.763 itens; Sul e Centro-Oeste: 22.600; Norte e Nordeste: 12.389); nas regiões, produto com menos de 2 pedidos na região fica "sem classificação". Cada categoria é cruzada com a elasticidade (elástica se <= -1 e significativa, inelástica se > -1 e significativa, senão indefinida). Tabela em `data/classificacao_produtos.csv`. 32 testes passando.

Geral (32.578 produtos): A-alta 2.821, A-baixa 5.609, B-alta 757, B-baixa 10.423, C-alta 92, C-baixa 12.876.

- **Receita por classe (geral):** A-alta 44,3%, A-baixa 35,7%, B-alta 1,2%, B-baixa 13,8%, C-alta 0,1%, C-baixa 4,9%. Os 2.821 A-alta (9% dos produtos) fazem 44% da receita; com A-baixa chega a 80%.
- **Cruzamento com elasticidade nos A-alta:** 1.269 em categoria inelástica, 716 em elástica, 836 indefinida; 75% da receita dos A-alta tem sensibilidade definida.
- **Por região, muito produto fica sem classificação:** Sudeste 16.116, Sul e Centro-Oeste 7.975, Norte e Nordeste 5.111 (a maioria vendeu 1 pedido só na região).
- **C-alta e B-alta ficam pequenas (92 e 757 produtos):** o quartil superior é mais exigente que o corte fixo de 3 meses testado antes (que dava 392 e 1.701).

## Previsão de demanda (tarefa 7, 2026-11-10)

Método (`src/previsao.py`): receita mensal das 18 categorias classe A (2017-01 a 2018-08, 20 meses). Quatro modelos: ingênuo (repete o último mês), média móvel de 3 meses, suavização exponencial simples e Holt com tendência amortecida (parâmetros escolhidos no histórico de cada origem). Validação em origem móvel, com no mínimo 9 meses de treino e previsão de 1 a 3 meses à frente: 2.160 previsões, alvos de 2017-10 a 2018-08. Teste de que mudar o futuro não altera a previsão já feita. Erro medido por WAPE (erro absoluto total sobre receita real total). Detalhe em `data/previsao_avaliacao.csv`. 40 testes passando.

WAPE por horizonte (1, 2, 3 meses): ingênuo 24,3%, 27,8%, 34,2%; suavização simples 23,6%, 28,5%, 33,6%; média móvel 3: 25,7%, 30,7%, 32,9%; Holt amortecido 24,9%, 31,4%, 37,0%.

- **Nenhum modelo vence o ingênuo de forma consistente.** O melhor ganho é de 2,9% a 1 mês (suavização simples), que vira -2,5% a 2 meses. A diferença é pequena demais para chamar de ganho com 20 meses de dados.
- **Decisão:** o plano dizia que o modelo só seria recomendado se vencesse o baseline; ele não venceu, então **nenhum modelo é recomendado**. A previsão a usar é o baseline (receita do último mês, ou a suavização simples), com erro esperado de cerca de 24% a 1 mês e 34% a 3 meses.
- Melhor modelo por categoria a 1 mês: suavização simples em 7, ingênuo em 5, média móvel em 3, Holt em 3. Ou seja, depende da categoria e de ruído.
- Tirar nov/dez de 2017 (Black Friday) melhora todos, mas não muda a ordem.
- **Limitação:** 20 meses não permitem estimar sazonalidade anual, que é o que mais ajudaria; a Black Friday de 2017 aparece uma vez só e não dá para o modelo aprendê-la.

**Nota do Sérgio (2026-11-10), para o README:** previsão de demanda com modelos genéricos e curtos é complicada; o resultado negativo (nenhum modelo vence o baseline) é importante e deve aparecer no texto, não ficar escondido.

## Conferência do Power Query (2026-11-10)

O Sérgio montou as consultas no Power BI Desktop (`powerbi/pricing-olist.pbix`, fora do git) e conferiu contra o Python: receita total R$ 13.449.529,68, 111.752 itens, 97.905 pedidos, e itens por região (Sudeste 76.763; Sul e Centro-Oeste 22.600; Norte e Nordeste 12.389). **Tudo bateu.** Durante a montagem, a medida `Receita` deu conflito com a coluna `receita`; renomeada para `Receita total` (e `Elasticidade` para `Elasticidade média`) em `powerquery/medidas.dax`. Relacionamentos criados: fato_itens[mes] -> dim_mes[mes] e fato_itens[categoria] -> elasticidades[categoria]; `classificacao` sem relacionamento.

## Grupo de ação por categoria e produtos prioritários (painel, 2026-11-10)

Método (`src/acao_categorias.py`, 42 testes): receita da categoria como % da receita total (itens não cancelados, 2017-01 a 2018-08) cruzada com a elasticidade. Corte de relevância: categoria com 3% ou mais da receita (12 categorias, 69% da receita). Entre elas: **Vigiar concorrência** = elasticidade significativa e <= -1; **Promoção rende menos** = significativa e > -1; **Sem evidência** = intervalo de confiança inclui zero. Mesma regra da coluna `Grupo de ação` (tabela `elasticidades`) no Power BI.

- **Vigiar concorrência (3):** watches_gifts (-1,39), bed_bath_table (-1,35), toys (-1,13).
- **Promoção rende menos (7):** health_beauty (-0,89), computers_accessories (-0,75), furniture_decor (-0,76), housewares (-0,66), cool_stuff (-0,99), garden_tools (-0,90), baby (-0,58).
- **Sem evidência (2):** sports_leisure (-0,29), auto (-0,41).
- **Cuidado:** cool_stuff, garden_tools e health_beauty têm estimativa perto de -1 e o intervalo inclui -1; "promoção rende menos" é cautela, não prova. A elasticidade é da categoria, não do produto, e é associação (dado observacional).
- **Produtos:** top 10 por receita entre os A-alta (recorte Geral) em categorias elásticas (bed_bath_table e watches_gifts) e em categorias inelásticas (health_beauty, computers_accessories, baby, cool_stuff, furniture_decor, garden_tools). Listas no painel (página 4), reproduzidas por `py src/acao_categorias.py`.
- Computers e 45 outras categorias não têm elasticidade estimada (volume mínimo): ficam fora do grupo de ação.
