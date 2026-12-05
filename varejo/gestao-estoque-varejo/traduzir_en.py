"""Gera a versão em inglês do painel Power BI a partir do PBIP em português.

Copia powerbi/ para powerbi-en/, traduz os textos do relatório e do modelo (títulos, medidas, descrições) e os
valores de texto dos CSV (causas, áreas, regiões, subtipos...). A lógica (relações, DAX, colunas) não muda.
Não mexe no powerbi/ original. Uso: python traduzir_en.py   (com o Power BI fechado)
"""
import csv
import json
import re
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
ORIGEM = RAIZ / "powerbi"
DESTINO = RAIZ / "powerbi-en"
MODELO = "gestao-estoque-varejo.SemanticModel"
RELATORIO = "gestao-estoque-varejo.Report"

# ---------- valores de texto dos dados (CSV, literais DAX e filtros do relatório) ----------
DADOS = {
    "Compra": "Purchase", "Compras": "Purchasing", "Desbalanceamento": "Imbalance", "Fornecedor": "Supplier",
    "Logística": "Logistics", "Sem ruptura": "No stockout", "Supply": "Supply",
    "Califórnia": "California", "CD Califórnia": "California DC", "CD Texas": "Texas DC", "CD Wisconsin": "Wisconsin DC",
    "Entrega atrasada": "Late delivery", "Pedido tardio": "Late order", "Sem despacho": "Not dispatched",
    "Sem pedido": "No order", "Trânsito demorado": "Slow transit",
    "abaixo": "below", "acima": "above", "zerado": "out of stock", "curva A abaixo": "curve A below",
    "Domingo": "Sunday", "Segunda": "Monday", "Terça": "Tuesday", "Quarta": "Wednesday", "Quinta": "Thursday",
    "Sexta": "Friday", "Sábado": "Saturday",
}

# ---------- nomes das medidas (trocados em qualquer lugar do texto, do maior para o menor) ----------
MEDIDAS = {
    "% da venda do grupo": "% of group sales", "% da venda": "% of sales", "% do valor do estoque": "% of stock value",
    "% do valor em curva A": "% of value in curve A", "% dos zerados": "% of stockouts",
    "% vende antes de pagar": "% sells before payment", "Caixas a transferir": "Cases to transfer",
    "Cor da causa": "Cause color", "Cor da região": "Region color", "Curva A zerados": "Curve A stockouts",
    "DDV (dias)": "DOS (days)", "Estoque CD (caixas)": "DC stock (cases)",
    "Excedente transferível (caixas)": "Transferable surplus (cases)",
    "Itens abaixo %": "Items below %", "Itens abaixo": "Items below", "Itens acima %": "Items above %",
    "Itens acima": "Items above", "Itens ativos": "Active items", "Itens com estoque": "Items in stock",
    "Itens ok %": "Items OK %", "Itens ok": "Items OK", "Itens zerados": "Stockouts",
    "Pedidos atrasados": "Late orders", "Pedidos em aberto": "Open orders",
    "Perda até hoje": "Lost sales to date", "Perda evitada": "Avoided lost sales",
    "Perda projetada": "Projected lost sales", "Perda total": "Total lost sales",
    "Prazo de pagamento ponderado (dias)": "Weighted payment terms (days)",
    "Prazo de pagamento (dias)": "Payment terms (days)", "Prazo médio (dias)": "Average lead time (days)",
    "Produtos ativos": "Active products", "Produtos com ruptura": "Products with stockout",
    "Ruptura Compras": "Purchasing stockout", "Ruptura Fornecedor": "Supplier stockout",
    "Ruptura Logística": "Logistics stockout", "Ruptura Supply": "Supply stockout",
    "Ruptura da área (p.p.)": "Stockout by area (p.p.)", "Ruptura de venda %": "Sales gap %",
    "Ruptura de venda (itens)": "Sales gap (items)", "Ruptura diária %": "Daily stockout %",
    "Ruptura loja x produto %": "Store × product stockout %", "Ruptura total %": "Total stockout %",
    "Valor acima do ideal": "Value above ideal", "Valor do estoque (custo)": "Stock value (cost)",
    "Valor do estoque nas lojas": "Store stock value", "Valor que paga antes de vender": "Value paid before selling",
    "Valor que vende antes de pagar": "Value sold before payment", "Venda diária (US$)": "Daily sales (USD)",
    "Venda perdida (item)": "Lost sales (item)", "Venda perdida na gôndola": "Lost sales on shelf",
    "Zerados no dia": "Stockouts per day", "Zerados por Compras": "Stockouts by Purchasing",
    "Zerados por fornecedor": "Stockouts by supplier", "Transferências": "Transfers",
}

# ---------- textos inteiros do relatório (títulos, rótulos, notas) ----------
TEXTOS = {
    "1. Visão geral: quanto falta hoje": "1. Overview: how much is missing today",
    "2. Ruptura por área: o que cada área resolve": "2. Stockout by area: what each area solves",
    "3. Perda de venda e ruptura de venda": "3. Lost sales and sales gap",
    "4. Desbalanceamento: transferências entre lojas": "4. Imbalance: transfers between stores",
    "5. Gestão de estoque: curva, DDV e prazo": "5. Inventory management: curve, DOS and terms",
    "6. Lojas e regiões": "6. Stores and regions",
    "7. Fornecedores e compradores": "7. Suppliers and buyers",
    "8. Detalhe de cada produto e loja": "8. Detail of each product and store",
    "Categoria": "Category", "Causa": "Cause",
    "Como a ruptura de hoje se forma: pontos percentuais de cada área até o total":
        "How today's stockout builds up: percentage points from each area up to the total",
    "Como a ruptura se forma por departamento (pontos percentuais até o total)":
        "How the stockout builds up by department (percentage points up to the total)",
    "Comprador × curva do fornecedor: ruptura e perda até hoje": "Buyer × supplier curve: stockout and lost sales to date",
    "Compradores: ruptura dos departamentos de cada um": "Buyers: stockout of each one's departments",
    "Curva ABC da loja: parte da venda × parte da ruptura": "Store ABC curve: share of sales × share of stockouts",
    "Dias de venda em estoque × prazo de pagamento, por departamento": "Days of sales in stock × payment terms, by department",
    "Estoque de cada produto em cada loja": "Stock of each product in each store",
    "Fornecedores: curva no grupo, prazos, pedidos e impacto": "Suppliers: group curve, lead times, orders and impact",
    "Itens zerados hoje: lista de ação por área": "Stockouts today: action list by area",
    "Itens zerados por causa": "Stockouts by cause",
    "Itens zerados por curva ABC (A = maior faturamento)": "Stockouts by ABC curve (A = highest revenue)",
    "Loja": "Store",
    "Lojas desreguladas: itens com estoque abaixo, no ou acima do ideal": "Stores out of balance: items with stock below, at or above ideal",
    "Perda de venda até hoje por curva do fornecedor (US$)": "Lost sales to date by supplier curve (USD)",
    "Perda de venda por departamento (US$)": "Lost sales by department (USD)",
    "Perda de venda por loja (US$)": "Lost sales by store (USD)",
    "Perda de venda por área (US$)": "Lost sales by area (USD)",
    "Próximo: Detalhe →": "Next: Detail →", "Próximo: Estoque →": "Next: Inventory →",
    "Próximo: Fornecedores →": "Next: Suppliers →", "Próximo: Início →": "Next: Home →",
    "Próximo: Lojas →": "Next: Stores →", "Próximo: Perda de venda →": "Next: Lost sales →",
    "Próximo: Por área →": "Next: By area →", "Próximo: Transferências →": "Next: Transfers →",
    "Próximo: Visão geral →": "Next: Overview →",
    "Região (loja que recebe)": "Region (receiving store)", "Região": "Region",
    "Resumo por loja (abaixo/acima do ideal entre itens com estoque)": "Summary by store (below/above ideal among items in stock)",
    "Resumo por par de lojas": "Summary by store pair",
    "Ruptura de venda: produtos para a loja conferir na gôndola": "Sales gap: products for the store to check on the shelf",
    "Ruptura média por dia da semana": "Average stockout by day of the week",
    "Ruptura por dia, últimos 90 dias (loja × produto)": "Stockout per day, last 90 days (store × product)",
    "Ruptura por estado (um CD por estado)": "Stockout by state (one DC per state)",
    "Ruptura por estado": "Stockout by state", "Ruptura por loja": "Stockout by store",
    "Sem ruptura": "No stockout",
    "Transferências sugeridas, em ordem de prioridade": "Suggested transfers, in priority order",
    "Valor do estoque: vende antes ou paga antes? (US$ a custo)": "Stock value: sells before or pays before? (USD at cost)",
    "Área responsável": "Responsible area",
    # nomes de campo e cabeçalhos
    "A perder": "Still to lose", "Abaixo %": "Below %", "Abaixo do ideal": "Below ideal",
    "Acima %": "Above %", "Acima (mais de 1,5×)": "Above (over 1.5×)",
    "Ainda a perder até o produto voltar": "Still to lose until the product is back", "Atrasados": "Late",
    "Caixas": "Cases", "Comprador": "Buyer", "Curva": "Curve", "Curva da loja": "Store curve",
    "Curva do fornecedor": "Supplier curve", "Curva do grupo": "Group curve", "DDV produto": "Product DOS",
    "Departamento": "Department", "Departamentos": "Departments", "Detalhe": "Detail", "Dia": "Day",
    "Dia da semana": "Day of week", "Dias sem venda": "Days without sales", "Dias zerado": "Days out of stock",
    "Dinheiro parado acima do ideal nas lojas": "Idle money above ideal in stores",
    "Do valor do estoque em produtos curva A": "Of stock value in curve A products",
    "Do valor que vende antes de pagar o fornecedor": "Of the value that sells before paying the supplier",
    "Em trânsito": "In transit", "Entrega direta": "Direct delivery", "Estado": "State", "Estoque": "Inventory",
    "Estoque (cx)": "Stock (cs)", "Estoque (un)": "Stock (un)", "Fornecedores": "Suppliers",
    "Ideal (cx)": "Ideal (cs)", "Início": "Home", "Itens com ruptura de venda (dono: Loja)": "Items with sales gap (owner: Store)",
    "Itens zerados hoje": "Stockouts today", "Lojas": "Stores", "No ideal": "At ideal",
    "Paga antes de vender": "Pays before selling", "Para": "To", "Parado (US$)": "Idle (USD)",
    "Pedido de reposição": "Restock order", "Pedido reposição": "Restock order",
    "Pedidos abertos": "Open orders", "Perda (US$)": "Lost sales (USD)",
    "Perda de venda": "Lost sales", "Perda de venda até hoje": "Lost sales to date",
    "Perda evitada (US$)": "Avoided lost sales (USD)", "Perda evitada se fizer todas (US$)": "Avoided lost sales if all done (USD)",
    "Perdido": "Lost", "Por área": "By area", "Prazo entrega": "Lead time", "Prazo pagamento": "Payment terms",
    "Prioridade": "Priority", "Produto": "Product", "Ruptura": "Stockout", "Ruptura %": "Stockout %",
    "Ruptura (p.p.)": "Stockout (p.p.)", "Ruptura loja × produto": "Store × product stockout",
    "Ruptura média %": "Average stockout %", "Ruptura total": "Total stockout",
    "Ruptura total (alguma loja)": "Total stockout (any store)", "Situação no destino": "Status at destination",
    "Transferências sugeridas": "Suggested transfers", "Valor do estoque (real)": "Stock value (actual)",
    "Valor do estoque, lojas + CD (US$ a custo)": "Stock value, stores + DC (USD at cost)",
    "Venda (deveria ser)": "Sales (should be)", "Venda (à parte)": "Sales (separate)",
    "Venda média/dia": "Avg sales/day", "Venda perdida (US$)": "Lost sales (USD)",
    "Venda que não aconteceu na gôndola": "Sales that did not happen on the shelf",
    "Vende antes de pagar": "Sells before paying", "Visão geral": "Overview", "Volta prevista": "Expected return",
    "Zerados": "Stockouts", "Área": "Area",
    # caixas de texto
    "Empresa fictícia. Vendas e preços reais do M5 (Walmart, CC BY 4.0); estoque, CD, pedidos e fornecedores são simulados. Hoje = 22/05/2016.":
        "Fictional company. Real sales and prices from M5 (Walmart, CC BY 4.0); stock, DC, orders and suppliers are simulated. Today = 05/22/2016.",
    "Gestão de estoque: o que falta, quanto custa e onde o estoque está fora do lugar":
        "Inventory management: what is missing, what it costs and where stock is misplaced",
    "Cada produto ativo zerado numa loja recebe uma causa e uma área responsável, seguindo as perguntas abaixo. As outras páginas mostram a perda em dinheiro, o estoque parado e o que fazer.":
        "Each active product out of stock in a store gets a cause and a responsible area, following the questions below. The other pages show the money lost, the idle stock and what to do.",
    "Quem responde por um item zerado": "Who answers for an out-of-stock item",
    "Por onde começar": "Where to start",
    "Hoje: pontos de ruptura (loja × produto); ruptura de venda à parte": "Today: stockout points (store × product); sales gap shown separately",
    "Quanto está faltando hoje, quanto isso custa e de quem é a vez de agir?": "How much is missing today, what does it cost and whose turn is it to act?",
    "O que cada área precisa resolver hoje?": "What does each area need to solve today?",
    "Quanto a ruptura custa em venda, e onde o produto existe no sistema mas não vende?":
        "How much does the stockout cost in sales, and where does the product exist in the system but not sell?",
    "Como ler: perda = dias zerado × venda média diária dos últimos 90 dias × preço de hoje (US$, preço do M5); a perder = dias até a volta prevista. Ruptura de venda = tem estoque e não vende há mais de 3 (A), 7 (B) ou 14 (C) dias, com venda esperada de 3 unidades ou mais. Ela fica fora da taxa de ruptura.":
        "How to read: lost sales = days out of stock × average daily sales of the last 90 days × today's price (USD, M5 price); still to lose = days until the expected return. Sales gap = has stock and has not sold for more than 3 (A), 7 (B) or 14 (C) days, with expected sales of 3 units or more. It is left out of the stockout rate.",
    "Que transferências entre lojas resolvem a falta mais rápido?": "Which transfers between stores fix the shortage fastest?",
    "Como ler: primeiro os itens zerados por desbalanceamento, pela perda evitada (transferir amanhã em vez de esperar a compra do CD); depois itens curva A abaixo do ideal que o abastecimento normal não resolve. A origem é a loja da mesma região com mais caixas acima do ideal; uma sobra não é usada duas vezes.":
        "How to read: first the items out of stock due to imbalance, by avoided lost sales (transfer tomorrow instead of waiting for the DC purchase); then curve A items below ideal that normal replenishment does not fix. The source is the store in the same region with the most cases above ideal; a surplus is not used twice.",
    "O estoque está do tamanho certo para o que vendemos?": "Is the stock the right size for what we sell?",
    "Como ler: custo = preço × (1 − margem), com margem simulada de 25% (FOODS), 35% (HOUSEHOLD) e 40% (HOBBIES). Curva do grupo pela venda de 90 dias em todas as lojas (80/15/5). DDV = estoque ÷ venda média diária; vende antes de pagar quando o DDV é menor que o prazo de pagamento do fornecedor (simulado).":
        "How to read: cost = price × (1 − margin), with simulated margin of 25% (FOODS), 35% (HOUSEHOLD) and 40% (HOBBIES). Group curve from 90-day sales across all stores (80/15/5). DOS = stock ÷ average daily sales; sells before paying when DOS is lower than the supplier's payment terms (simulated).",
    "Curva do grupo: venda (anel de fora) × valor do estoque (anel de dentro)": "Group curve: sales (outer ring) × stock value (inner ring)",
    "Onde a ruptura está concentrada, e quais lojas estão com estoque desregulado?": "Where is the stockout concentrated, and which stores have unbalanced stock?",
    "Quais fornecedores e compradores pesam mais na ruptura e na perda de venda?": "Which suppliers and buyers weigh most on stockouts and lost sales?",
    "Por que este produto está zerado nesta loja, e quando ele volta?": "Why is this product out of stock in this store, and when is it back?",
}

# ---------- descrições das medidas e colunas no modelo (///) ----------
DESCRICOES = {
    "Caixas acima do estoque ideal, que poderiam ser transferidas entre lojas.": "Cases above the ideal stock, which could be transferred between stores.",
    "Caixas das transferências sugeridas.": "Cases in the suggested transfers.",
    "Caixas em estoque nos centros de distribuição.": "Cases in stock at the distribution centers.",
    "Combinações loja x produto ativas (situação de compra simulada).": "Active store × product combinations (simulated purchasing status).",
    "Combinações loja x produto ativas com estoque zero na loja hoje.": "Active store × product combinations with zero store stock today.",
    "Cor do mapa: vermelho acima de 5%, rosa de 4% a 5%, cinza escuro abaixo de 4%.": "Map color: red above 5%, pink from 4% to 5%, dark grey below 4%.",
    "Cor fixa de cada causa nos gráficos.": "Fixed color of each cause in the charts.",
    "Destaque: a causa com mais itens zerados em vermelho, as outras em cinza.": "Highlight: the cause with the most stockouts in red, the others in grey.",
    "Dias de venda: estoque (lojas + CD) ÷ venda média diária do grupo. Produtos sem venda ficam de fora.": "Days of sales (DOS): stock (stores + DC) ÷ average daily group sales. Products without sales are left out.",
    "Dinheiro parado: unidades acima do ideal, a custo, nos itens com mais de 1,5× o ideal e 1 caixa de sobra.": "Idle money: units above ideal, at cost, on items with more than 1.5× the ideal and 1 spare case.",
    "Estoque das lojas a custo.": "Store stock at cost.",
    "Estoque das lojas e dos CDs a custo (preço × (1 − margem da categoria)).": "Store and DC stock at cost (price × (1 − category margin)).",
    "Itens ativos com estoque na faixa 'abaixo' em relação ao estoque ideal.": "Active items with stock in the 'below' band relative to the ideal stock.",
    "Itens ativos com estoque na faixa 'acima' em relação ao estoque ideal.": "Active items with stock in the 'above' band relative to the ideal stock.",
    "Itens ativos com estoque na faixa 'ok' em relação ao estoque ideal.": "Active items with stock in the 'ok' band relative to the ideal stock.",
    "Itens ativos com estoque na loja.": "Active items with stock in the store.",
    "Itens com estoque no sistema e sem venda há mais de 3 (A), 7 (B) ou 14 (C) dias, com venda esperada de 3 unidades ou mais.": "Items with stock in the system and no sales for more than 3 (A), 7 (B) or 14 (C) days, with expected sales of 3 units or more.",
    "Itens com ruptura de venda sobre os itens ativos com estoque. Dono: Loja.": "Items with a sales gap over active items with stock. Owner: Store.",
    "Itens zerados cuja causa é atraso do fornecedor.": "Stockouts caused by supplier delay.",
    "Itens zerados cuja área responsável é Compras.": "Stockouts whose responsible area is Purchasing.",
    "Itens zerados dividido pelos itens ativos. Num produto: lojas zeradas / lojas onde ele está ativo.": "Stockouts divided by active items. For one product: stores out of stock / stores where it is active.",
    "Itens zerados que são curva A na loja.": "Stockouts that are curve A in the store.",
    "Itens zerados somados no período em contexto.": "Stockouts summed over the period in context.",
    "Média diária de itens zerados sobre itens ativos (loja x produto), últimos 90 dias.": "Daily average of stockouts over active items (store × product), last 90 days.",
    "Parte da ruptura loja x produto que vem de cada causa, área ou departamento; as partes somam a ruptura total.": "Share of the store × product stockout coming from each cause, area or department; the parts add up to the total stockout.",
    "Parte da venda diária de cada curva da loja.": "Share of daily sales of each store curve.",
    "Parte da venda dos últimos 90 dias de cada curva do grupo.": "Share of the last 90 days of sales of each group curve.",
    "Parte do valor do estoque de cada curva do grupo.": "Share of stock value of each group curve.",
    "Parte do valor do estoque que vende antes de o fornecedor ser pago.": "Share of stock value that sells before the supplier is paid.",
    "Parte do valor do estoque que é de produtos curva A do grupo.": "Share of stock value that belongs to group curve A products.",
    "Parte dos itens ativos com estoque que está abaixo do ideal (zerados ficam de fora: são ruptura).": "Share of active items with stock that are below ideal (stockouts are left out: they are stockouts).",
    "Parte dos itens ativos com estoque que está acima do ideal (zerados ficam de fora: são ruptura).": "Share of active items with stock that are above ideal (stockouts are left out: they are stockouts).",
    "Parte dos itens ativos com estoque que está ok do ideal (zerados ficam de fora: são ruptura).": "Share of active items with stock that are at the ideal (stockouts are left out: they are stockouts).",
    "Parte dos itens zerados de cada curva da loja.": "Share of stockouts of each store curve.",
    "Pedidos abertos há mais dias que o prazo médio do fornecedor.": "Orders open for more days than the supplier's average lead time.",
    "Pedidos ao fornecedor ainda não entregues (do CD e de entrega direta na loja).": "Supplier orders not yet delivered (to the DC and direct to the store).",
    "Perda até hoje mais a projetada.": "Lost sales to date plus the projected ones.",
    "Pontos de ruptura cuja área responsável é Compras.": "Stockout points whose responsible area is Purchasing.",
    "Pontos de ruptura cuja área responsável é Logística.": "Stockout points whose responsible area is Logistics.",
    "Pontos de ruptura cuja área responsável é Supply (inclui desbalanceamento).": "Stockout points whose responsible area is Supply (includes imbalance).",
    "Pontos de ruptura cuja área responsável é o fornecedor.": "Stockout points whose responsible area is the supplier.",
    "Prazo de pagamento do fornecedor (simulado: 28, 45, 60 ou 90 dias).": "Supplier payment terms (simulated: 28, 45, 60 or 90 days).",
    "Prazo de pagamento médio dos fornecedores, ponderado pelo valor do estoque.": "Average supplier payment terms, weighted by stock value.",
    "Prazo médio de entrega do fornecedor, calculado dos pedidos já entregues no histórico.": "Average supplier lead time, calculated from orders already delivered in the history.",
    "Produtos ativos em pelo menos uma loja.": "Products active in at least one store.",
    "Produtos zerados em alguma loja dividido pelos produtos ativos.": "Products out of stock in some store divided by active products.",
    "Produtos zerados em pelo menos uma loja.": "Products out of stock in at least one store.",
    "Transferências sugeridas entre lojas.": "Suggested transfers between stores.",
    "Valor do estoque de produtos com DDV maior ou igual ao prazo de pagamento, ou sem venda.": "Stock value of products with DOS greater than or equal to the payment terms, or with no sales.",
    "Valor do estoque de produtos com DDV menor que o prazo de pagamento.": "Stock value of products with DOS lower than the payment terms.",
    "Venda esperada e não feita no item com ruptura de venda: dias sem venda × venda média × preço.": "Expected and missed sales on the item with a sales gap: days without sales × average sales × price.",
    "Venda esperada e não feita nos itens com ruptura de venda: dias sem venda × venda média × preço.": "Expected and missed sales on the items with a sales gap: days without sales × average sales × price.",
    "Venda média diária dos últimos 90 dias a preço de hoje, só dos itens ativos.": "Average daily sales of the last 90 days at today's price, active items only.",
    "Venda perdida desde que o item zerou: dias zerado × venda média diária (90 dias) × preço de hoje.": "Sales lost since the item went out of stock: days out of stock × average daily sales (90 days) × today's price.",
    "Venda que ainda vai se perder até a volta prevista do produto: dias até voltar × venda média × preço.": "Sales that will still be lost until the product's expected return: days until back × average sales × price.",
    "Venda que deixa de se perder se o item zerado receber a transferência amanhã em vez de esperar o abastecimento normal (pedido de compra + prazo do fornecedor + prazo CD→loja).": "Sales not lost if the out-of-stock item receives the transfer tomorrow instead of waiting for normal replenishment (purchase order + supplier lead time + DC→store lead time).",
}

DIAS = {"Segunda": "Monday", "Terça": "Tuesday", "Quarta": "Wednesday", "Quinta": "Thursday", "Sexta": "Friday",
        "Sábado": "Saturday", "Domingo": "Sunday"}


def traduz_csv():
    """Troca os textos dos CSV copiados (mesmas colunas, mesmo número de linhas)."""
    pasta = DESTINO / "dados"
    alvos = {"dim_causa": ["causa", "dono"], "dim_loja": ["regiao_nome", "cd"],
             "fato_estoque_hoje": ["subtipo", "faixa_ideal"], "fato_transferencia": ["tipo"],
             "dim_data": ["dia_semana"], "dim_fornecedor": ["fornecedor"], "dim_comprador": ["comprador"]}
    for nome, colunas in alvos.items():
        f = pasta / f"{nome}.csv"
        with f.open(encoding="utf-8", newline="") as h:
            leitor = csv.DictReader(h)
            campos = leitor.fieldnames
            linhas = list(leitor)
        for l in linhas:
            for c in colunas:
                v = l[c]
                if v in DADOS:
                    l[c] = DADOS[v]
                elif v.startswith("Fornecedor "):
                    l[c] = "Supplier " + v[len("Fornecedor "):]
                elif v.startswith("Comprador "):
                    l[c] = "Buyer " + v[len("Comprador "):]
        with f.open("w", encoding="utf-8", newline="") as h:
            w = csv.DictWriter(h, fieldnames=campos, lineterminator="\r\n")
            w.writeheader()
            w.writerows(linhas)


COLUNAS = {"categoria": "Category", "causa": "Cause", "dono": "Owner", "loja": "Store", "regiao_nome": "Region",
           "De": "From", "% dos itens zerados": "% of stockouts", "CD": "DC"}


def troca_json(o, chave=None):
    if isinstance(o, dict):
        return {k: troca_json(v, k) for k, v in o.items()}
    if isinstance(o, list):
        return [troca_json(v, chave) for v in o]
    if isinstance(o, str):
        if chave in ("displayName", "nativeQueryRef") and o in COLUNAS:
            return COLUNAS[o]
        for d in (TEXTOS, DADOS):
            if o in d:
                return d[o]
            if len(o) > 2 and o[0] == o[-1] == "'" and o[1:-1] in d:
                return "'" + d[o[1:-1]] + "'"
        seta = "  →'" if o.endswith("  →'") else "  →" if o.endswith("  →") else ""
        if seta:   # links da Início: "1. Visão geral: ...  →"; traduz o texto e devolve a seta
            base = troca_json(o[:-len(seta)] + ("'" if seta.endswith("'") else ""), chave)
            return base.rstrip("'") + seta if seta.endswith("'") else base + seta
        return o
    return o


# O Power BI escreve "Mil" nos eixos em unidade automática quando o aplicativo está em português;
# nestes gráficos a unidade passa a ser "nenhuma" para o eixo e os rótulos saírem como $75,000.
SEM_MIL = {"p3perdav11par", "p3perdav12pde", "p3perdav13plo", "p7fornecedoresv07pcf"}
SEM_UNIDADE = {"expr": {"Literal": {"Value": "1D"}}}


def sem_mil(dado):
    obj = dado["visual"]["objects"]
    obj["valueAxis"] = [{"properties": {"labelDisplayUnits": SEM_UNIDADE}}]
    for item in obj.get("labels", []):
        if "show" in item["properties"]:
            item["properties"]["labelDisplayUnits"] = SEM_UNIDADE
    return dado


def medidas(txt):
    for pt in sorted(MEDIDAS, key=len, reverse=True):
        txt = txt.replace(pt, MEDIDAS[pt])
    return txt


def main():
    if DESTINO.exists():
        shutil.rmtree(DESTINO)
    shutil.copytree(ORIGEM, DESTINO, ignore=shutil.ignore_patterns(".pbi", "cache.abf"))
    traduz_csv()

    # relatório: JSON
    for f in (DESTINO / RELATORIO).rglob("*.json"):
        if "StaticResources" in f.parts:
            continue
        dado = json.loads(f.read_text(encoding="utf-8"))
        if f.parent.name in SEM_MIL:
            dado = sem_mil(dado)
        if f.name == "report.json":   # números e datas no formato dos EUA (ponto decimal), seja qual for o Windows
            dado["settings"]["locale"] = "en-US"
        txt = json.dumps(troca_json(dado), ensure_ascii=False, indent=2)
        txt = txt.replace('\\"US$ \\"', '\\"$\\"')
        f.write_text(medidas(txt), encoding="utf-8")

    # modelo: TMDL
    for f in (DESTINO / MODELO).rglob("*.tmdl"):
        linhas = f.read_text(encoding="utf-8").split("\n")
        saida = []
        for l in linhas:
            m = re.match(r"(\s*///\s)(.*)$", l)
            if m and m.group(2).rstrip() in DESCRICOES:
                l = m.group(1) + DESCRICOES[m.group(2).rstrip()]
            else:
                # literais de texto nas medidas DAX ("Compras", "abaixo"...)
                l = re.sub(r'"([^"\n]+)"', lambda g: '"' + DADOS.get(g.group(1), g.group(1)) + '"', l)
            saida.append(l)
        txt = "\n".join(saida)
        txt = txt.replace('"US$ "', '"$"').replace("dd/mm/yyyy", "mm/dd/yyyy")
        txt = txt.replace(r"\S\i\m;\S\i\m;\N\ã\o", r"\Y\e\s;\Y\e\s;\N\o")
        txt = txt.replace("culture: pt-BR", "culture: en-US").replace("sourceQueryCulture: pt-BR", "sourceQueryCulture: en-US")
        f.write_text(medidas(txt), encoding="utf-8")

    # caminho dos dados (genérico: ajuste na primeira abertura)
    exp = DESTINO / MODELO / "definition" / "expressions.tmdl"
    linhas = exp.read_text(encoding="utf-8").split("\n")
    linhas[0] = re.sub(r'= ".*"', lambda _: '= "' + str(DESTINO / "dados") + "\\" + '"', linhas[0], 1)
    exp.write_text("\n".join(linhas), encoding="utf-8")
    # fluxograma em inglês (gerado por gerar_icones.py)
    en = RAIZ / "assets" / "icones" / "fluxograma-en.png"
    shutil.copy(en, DESTINO / RELATORIO / "StaticResources" / "RegisteredResources" / "fluxograma.png")
    # banner da marca: "Vasco Markets" (gerado com auxiliar/marca-vasco/gerar_marca.py --ramo Markets --simbolo carrinho)
    shutil.copy(RAIZ / "assets" / "banner-vasco-markets.png",
                DESTINO / RELATORIO / "StaticResources" / "RegisteredResources" / "banner-vasco-mercados.png")
    print("ok:", DESTINO)


if __name__ == "__main__":
    main()
