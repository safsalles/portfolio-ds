# Painel de ruptura no varejo (Power BI) — desenho

Data: 2026-12-02. Projeto: `portfolio-ds/ruptura-varejo/`. Marca: Vasco Mercados (já existente em `marca-vasco`).

## 1. Intenção e porquê

Mostrar no portfólio um painel de **ruptura de abastecimento** parecido com o que o Sérgio construiu no trabalho (25 lojas, citado no currículo): não só dizer *quanto* falta, mas **por que** falta e **quem** pode resolver. Cada ruptura cai numa causa com dono (Compras, Supply, Logística, Fornecedor, Desbalanceamento), e o painel vira uma lista de ações por área.

Não existe base pública com estoque de loja, estoque de CD e pedidos com fornecedor. Por isso o projeto é **híbrido**: vendas, preços, lojas e produtos reais; tudo o mais simulado, com regras documentadas.

## 2. Objetivos, não objetivos, antiobjetivos

**Objetivos**
- Medir a ruptura do dia (total, por produto, por loja, por região) e atribuí-la a uma causa com dono.
- Mostrar a evolução diária da ruptura (90 dias) e o efeito do dia da semana.
- Mostrar o prazo médio de entrega de cada fornecedor e os pedidos atrasados.
- Ser reproduzível: um script refaz tudo do zero e um teste confere cada número do README.
- Poder ser publicado (dados com licença que permite redistribuição).

**Não objetivos**
- Prever demanda ou otimizar compras. O painel diagnostica, não recomenda quantidades de compra.
- Simular a operação real de uma rede específica. A rede é fictícia.
- Dar estoque "verdadeiro": estoque, CD, pedidos e fornecedores são **simulados** e o README diz isso na primeira tela.

**Antiobjetivos** (falha mesmo que funcione)
- Um painel em que a simulação pareça dado real, sem aviso.
- Causas que ninguém possa tratar (categoria "sem dono").
- Números do README que o script não reproduz.

## 3. Restrições

- **Base real: M5 (Walmart)**, [Zenodo](https://zenodo.org/records/12636070), CC BY 4.0. Citar a fonte no README e no painel. Arquivo local: `m5-forecasting-accuracy.zip` (48 MB).
  - 10 lojas (CA_1..4, TX_1..3, WI_1..3), 3.049 produtos (Foods, Household, Hobbies), 30.490 séries loja×produto, 1.941 dias (29/01/2011 a 22/05/2016), preço de venda semanal por loja.
  - **"Hoje" do painel = 22/05/2016.**
- Por que não o Favorita: as regras da competição proíbem redistribuir os dados, o que impediria publicar o `.pbix`.
- O painel mostra **a foto do dia** para estoque e pedidos. Só a ruptura tem histórico diário agregado.
- Python 3.12 na máquina, sem `pandas` instalado (instalar no projeto).
- Painel feito pelo fluxo da skill `powerbi-pbip` (MCP de modelagem + arquivos PBIR). Nada de commit sem pedido.

## 4. Abordagens consideradas

| | Descrição | Prós | Contras |
|---|---|---|---|
| A. Tudo sintético | Demanda e estoque gerados | Rápido, sem licença | Sem demanda real, fraco como portfólio |
| B. Favorita + simulação | 54 lojas reais | Mais lojas | Licença proíbe redistribuir; `.pbix` não publicável |
| **C. M5 + simulação (escolhida)** | Vendas e preços reais, resto simulado | Licença livre, preço permite curva ABC por faturamento, base pequena | Só 10 lojas, 3 regiões |

Escolha do Sérgio: C (2026-12-02).

## 5. Definições (decididas pelo Sérgio)

**Produto ativo na loja** = situação de compra, não de venda. A base não tem cadastro de sortimento, então é simulado, ancorado no histórico real: candidato a ativo quem vendeu nos últimos 12 meses; parte dos que não vendem há 90 dias continua ativo; parte dos que venderam é marcada inativa ou descontinuada.

**Ruptura**: produto ativo com estoque zero na loja.
- Ruptura do produto = lojas zeradas ÷ lojas onde ele está ativo (2 de 10 = 20%).
- Ruptura total = produtos com ao menos uma loja zerada ÷ produtos ativos.
- A causa é avaliada por par produto × loja zerada.

**Região = estado. Um CD por região** (CA, TX, WI). Um CD só abastece lojas da própria região, e o desbalanceamento só vale dentro da região.

**Causas**, avaliadas nesta ordem para cada par zerado:

| # | Condição | Causa | Dono |
|---|---|---|---|
| 0 | Mercadoria já em trânsito para a loja (do CD ou de outra loja) e o pedido tem **mais** dias que o nível de serviço da logística | **Logística**, subtipo *Trânsito demorado* | Logística |
| 0 | Mercadoria já em trânsito e o pedido tem **até** o nível de serviço da logística | **Supply**, subtipo *Pedido tardio* (não antecipou o pedido) | Supply |
| 1 | CD tem estoque, há pedido de reposição no sistema, sem trânsito para a loja | **Logística**, subtipo *Sem despacho* | Logística |
| 2 | CD tem estoque, sem pedido de reposição digitado | **Supply**, subtipo *Sem pedido* | Supply |
| 3 | CD zerado, sem trânsito, e outra loja da região com excedente ≥ 1 caixa acima do estoque ideal | **Desbalanceamento** | Supply |
| 4 | CD zerado, pedido de compra aberto há mais que o prazo médio do fornecedor | **Fornecedor** | Compras (cobrança) |
| 5 | CD zerado e (sem pedido de compra **ou** pedido dentro do prazo) | **Compra**, subtipo *Sem pedido* ou *Pedido tardio* | Compras |

Pedido dentro do prazo é do comprador porque ele pediu tarde: o CD zerou antes de o pedido ter tempo de chegar.

**Prazo do fornecedor** = prazo médio de entrega dele, calculado dos pedidos já entregues no histórico simulado (não é um número fixo de 15 dias). Pedido aberto vira Fornecedor quando sua idade passa desse prazo.

**Estoque ideal** (por loja × produto, em caixas):
- Curva ABC **por loja**, por faturamento dos últimos 90 dias (unidades × preço), corte acumulado 80% / 15% / 5%. Sem faturamento = C.
- Nível de serviço: A 98% (Z 2,05), B 95% (Z 1,65), C 90% (Z 1,28).
- Estoque de segurança = Z × σ da venda diária (90 dias) × √(LT + R).
- Ideal = μ × (LT + R) + estoque de segurança, convertido em caixas e arredondado para cima, com **mínimo de 1 caixa** (exposição).
- μ e σ: média e desvio padrão da venda diária real em unidades nos últimos 90 dias. LT: prazo CD→loja da loja. R: intervalo entre pedidos.
- Excedente da loja = estoque − ideal. Só a parte acima do ideal pode ser doada.

## 6. Decisões minhas (podem ser corrigidas)

- **Mercadoria já em trânsito** (regra do Sérgio, 2026-12-02): não existe causa "sem dono". Se a idade do pedido passou do **nível de serviço da logística**, a culpa é da Logística (*Trânsito demorado*); se não passou, é do Supply, que não antecipou o pedido (*Pedido tardio*). Vale para trânsito vindo do CD e para transferência entre lojas. Esta avaliação (linhas 0) vem antes das demais.
- **Nível de serviço da logística** = prazo planejado CD→loja daquela loja (1 a 3 dias, o mesmo LT da fórmula do estoque ideal), guardado na configuração e na `dim_loja`. Para transferência entre lojas da mesma região vale o mesmo prazo da loja que recebe. Minha suposição: o Sérgio pode trocar por um valor único (por exemplo, 2 dias).
- Desbalanceamento é avaliado antes de Fornecedor e Compra, porque uma transferência resolve na hora.
- Caixa: unidades por caixa sorteadas por departamento (6, 12, 24...), com semente fixa. A base não traz isso.
- LT por loja de 1 a 3 dias; R de 2 dias. Valores simulados.
- Fornecedores: cerca de 24, ligados aos departamentos, cada um com prazo verdadeiro e variação próprios (entre 5 e 25 dias), com atrasos eventuais.
- "CD tem estoque" = pelo menos 1 caixa disponível.
- Sem tolerância sobre o prazo médio: passou do prazo, é Fornecedor.

## 7. Simulação

Roda 150 dias terminando em 22/05/2016 (60 de aquecimento, 90 mostrados), com a venda real como demanda realizada. Estoques iniciais = ideal. Todo dia, por região:

1. Lojas recebem o que chegou, vendem `min(demanda real, estoque)`.
2. Se a posição (estoque + trânsito) cai abaixo do gatilho, o supply digita um pedido de reposição, **só em dias úteis**; com probabilidade `p_esquece` não digita (e tenta de novo outro dia).
3. O CD despacha pedidos abertos com probabilidade diária `p_despacho`; uma fração pequena fica travada (despacho lento). Despacho aos sábados, não aos domingos. Uma fração dos trânsitos demora mais que o prazo planejado (*Trânsito demorado*), e o pedido digitado tarde, depois que a loja já zerou, gera *Pedido tardio*.
4. O CD pede ao fornecedor quando sua posição cai abaixo do gatilho; o comprador atrasa ou esquece com probabilidade `p_compra`. Entrega com o prazo do fornecedor, com atraso eventual.
5. O estado final do dia é gravado; a **causa injetada** de cada ruptura é guardada à parte, só para teste.

As taxas iniciais ficam em um arquivo de configuração. Meta de calibração (a ajustar na execução): ruptura total entre 4% e 8%, e cada causa com pelo menos 5% das rupturas. O padrão de dia da semana vem de dois efeitos modelados (venda real e pedidos só em dias úteis); o README deve dizer que é premissa do modelo, não achado.

**Teste de ouro**: a classificação por regras (que só lê estoque, pedidos e trânsito) deve bater com a causa injetada. Um desvio mostra bug na regra ou na simulação.

## 8. Modelo de dados (estrela, no Power BI)

- `dim_data`, `dim_loja` (loja, estado/região, CD, prazo CD→loja = nível de serviço da logística), `dim_produto` (item, departamento, categoria, fornecedor, un/caixa), `dim_fornecedor` (prazo médio calculado), `dim_causa` (causa, subtipo, dono).
- `fato_estoque_hoje` (loja × produto): situação, curva, estoque da loja, ideal, excedente, em trânsito (origem, data do pedido, idade), pedido de reposição aberto, ruptura, causa, subtipo.
- `fato_estoque_cd` (CD × produto).
- `fato_pedido_compra_aberto` (pedido, produto, CD, fornecedor, data, idade, caixas).
- `fato_ruptura_diaria` (data, loja, categoria, causa, itens ativos, itens zerados): 90 dias, agregado.
- O prazo médio do fornecedor sai do histórico de pedidos entregues, e o CSV desse histórico vai junto.

## 9. Telas do painel

1. **Visão geral**: ruptura total, por causa, evolução diária e por dia da semana.
2. **Ações por área**: uma lista por dono (Compras, Supply, Logística, Fornecedor), com produto, loja e há quantos dias.
3. **Lojas e regiões**: ruptura por loja/estado, CD x lojas.
4. **Fornecedores**: prazo médio, pedidos em aberto, atrasados.
5. **Detalhe produto × loja**: estoque, ideal, CD, pedidos e causa.

Identidade: Vasco Mercados, preto e branco com detalhes em vermelho `#D62828`. Crédito ao M5 e aviso "dados simulados" visíveis.

## 10. Reprodutibilidade

Skill `projeto-dados-reproduzivel`: README com os resultados, um script `refazer` que baixa o M5, roda a simulação (semente fixa) e gera os arquivos do painel, testes que conferem cada número do README e o teste de ouro da seção 7. O `.pbix`/PBIP e os dados podem ser publicados (CC BY 4.0, com atribuição).

## 11. O que fica para quem constrói

Calibrar as taxas de falha, escolher o formato dos arquivos (CSV ou Parquet), nomes das medidas DAX, detalhes visuais e layout exato, desde que respeitem as seções 5 a 9.
