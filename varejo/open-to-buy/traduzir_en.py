"""Gera a versão em inglês do painel Power BI a partir do PBIP em português.

Lê powerbi/ e os painel_*.csv de data/ e grava powerbi-en/ (projeto e dados). A lógica (relações, DAX, colunas)
não muda: só os textos das páginas, os nomes e descrições das medidas e os valores de texto dos CSV.
Texto sem tradução interrompe o script, para nada ficar em português sem ninguém ver.

Uso: python traduzir_en.py             (depois de gerar_pbip.py, com o Power BI Desktop fechado)
     python traduzir_en.py --publicar  (grava um caminho genérico em PastaDados, para versionar)
"""
import csv
import json
import re
import shutil
import sys
from pathlib import Path

import gerar_pbip as g

RAIZ = Path(__file__).resolve().parent
ORIGEM = RAIZ / "powerbi"
DESTINO = RAIZ / "powerbi-en"

MESES = {"jan": "Jan", "fev": "Feb", "mar": "Mar", "abr": "Apr", "mai": "May", "jun": "Jun", "jul": "Jul", "ago": "Aug",
         "set": "Sep", "out": "Oct", "nov": "Nov", "dez": "Dec"}

# ---------- valores de texto dos dados (CSV, filtros dos botões e literais das medidas) ----------
DADOS = {
    **MESES,
    "janeiro": "January", "fevereiro": "February", "março": "March", "abril": "April", "maio": "May", "junho": "June",
    "julho": "July", "agosto": "August", "setembro": "September", "outubro": "October", "novembro": "November",
    "dezembro": "December",
    "Principal": "Main", "Robustez": "Robust", "Atual": "Current",
    "escolhido": "chosen", "estatistico": "statistical",
    "Nível x sazonal": "Level x seasonal", "ML: gradient boosting": "ML: gradient boosting",
    "ML: floresta aleatória": "ML: random forest", "Média de 3 meses": "3-month average",
    "Igual ao ano anterior": "Same as last year", "Ano anterior + crescimento": "Last year + growth",
    "Regressão": "Regression",
    "1 mês": "1 month", "2 meses": "2 months", "3 meses": "3 months",
}
# colunas de texto que não aparecem na tela e ficam como no código (README.en.md explica os nomes dos modelos)
COLUNAS_IDENTIFICADORAS = {"cat_id", "dept_id", "categoria", "modelo", "tipo", "mes_chegada", "mes"}

# ---------- nome da medida: (nome em inglês, descrição) ----------
MEDIDAS = {
    "Orçamento": ("Budget", "Purchase budget (open to buy) at cost, from the calculated plan."),
    "Valor comprado": ("Bought value", "Already bought, at cost. SIMULATED ORDERS: the dataset has no purchase orders."),
    "Saldo a comprar": ("Balance to buy", "How much is left to buy. Negative = over budget."),
    "Pct usado": ("Pct used", "Sum of bought ÷ sum of budget."),
    "Venda prevista": ("Forecast sales", "Forecast sales, in units, in the arrival month."),
    "Erro histórico": ("Historical error", "WAPE of the chosen model in the department, in the rolling-origin test."),
    "Comprado no orçamento": ("Bought within budget", "Black part of the bars: bought up to each department's budget."),
    "Falta comprar": ("Left to buy", "Grey part of the bars: what is left to buy in each department."),
    "Acima do orçamento": ("Over budget", "Red part of the bars: bought beyond the budget."),
    "Rótulo do saldo": ("Balance label", "Number column next to the bars: balance in thousand dollars."),
    "Rótulo do percentual": ("Pct label", "Number column next to the bars: % of the budget bought."),
    "Topo do mês": ("Month top label", "Label on top of the columns: % bought and budget in million dollars."),
    "Teto dos meses": ("Months axis end", "End of the axis: columns and line on the same scale, with room for the label."),
    "Cor do saldo": ("Balance color", "Red when over budget."),
    "Texto do percentual": ("Pct text", "Caption of the progress bar."),
    "Título da categoria": ("Category title", "Answer of the page, follows the filters."),
    "Título do resumo": ("Summary title", "Answer of the Summary page."),
    "Aviso de estouro": ("Over budget notice", "Who went over budget and by how much."),
    "Cor do aviso": ("Notice color", "Red only when someone is over budget."),
    "Venda real": ("Actual sales", "Units actually sold, in thousands."),
    "Previsão do modelo": ("Model forecast", "Forecast made 1 month ahead; the last 3 months are the forward forecast."),
    "Previsão à frente": ("Forward forecast", "Only the months without actual sales yet: used to show their labels."),
    "Teto da série": ("Series axis end", "End of the axis: bars and line on the same scale, with room for the label."),
    "Erro da previsão": ("Forecast error", "WAPE: sum of errors, without sign, divided by actual sales. Forecast made 1 month before."),
    "Previsões conferidas": ("Forecasts checked", "One per department and closed month."),
    "Alertas de erro": ("Error alerts", "Error above twice the department's usual error."),
    "Meses com alerta": ("Months with alert", "Months with at least one alert."),
    "Rótulo dos alertas": ("Alerts label", "Number column next to the bars."),
    "Cor do erro": ("Error color", "Red in the months with an alert."),
    "Título da confiança": ("Accuracy title", "Answer of the Accuracy page."),
    "Aviso da confiança": ("Accuracy notice", "Summary of the alerts."),
    "Venda do cenário": ("Scenario sales", "Forecast units at the simulated price."),
    "Receita do cenário": ("Scenario revenue", "Forecast sales x simulated price."),
    "Margem do cenário": ("Scenario margin", "Revenue minus cost. Each category's margin is an assumption."),
    "Compra do cenário": ("Scenario budget", "Purchase budget (open to buy) at cost, at the simulated price."),
    "Margem prevista": ("Forecast margin", "Margin at the current price."),
    "Mudança na margem": ("Margin change", "Against the current price, in thousand dollars."),
    "Mudança na compra": ("Budget change", "Against the current price, in thousand dollars."),
    "Fim da margem": ("Margin axis end", "End of the axis, with room for the label."),
    "Início da margem": ("Margin axis start", "Start of the axis, with room for the label."),
    "Fim da compra": ("Budget axis end", "End of the axis, with room for the label."),
    "Início da compra": ("Budget axis start", "Start of the axis, with room for the label."),
    "Mudança na venda": ("Sales change", "Change in units against the current price."),
    "Cor do preço": ("Price color", "Current price in black."),
    "Título dos cenários": ("Scenarios title", "Answer of the Scenarios page."),
    "Aviso dos cenários": ("Scenarios notice", "Effect on the budget and on sales."),
    "Erro do método": ("Method error", "WAPE over the whole test (1 to 3 months ahead)."),
    "Capital do método": ("Method capital", "Average capital in stock to serve 98% of demand. The asterisk marks methods that miss the target in some department."),
    "Cor do método": ("Method color", "Black for the chosen one, dark grey for ML."),
    "Título dos métodos": ("Methods title", "Answer of the Methods page."),
    "Aviso dos métodos": ("Methods notice", "Numbers behind the answer."),
    "Erro do escolhido": ("Chosen method error", "WAPE of the chosen method."),
    "Erro do melhor ML": ("Best ML error", "Lowest WAPE between the two ML models."),
    "Erro por antecedência": ("Error by lead", "WAPE of the chosen method, by months ahead."),
}
NOMES = {pt: en for pt, (en, _) in MEDIDAS.items()}

# ---------- pedaços de frase dentro das medidas ----------
FRASES_DAX = {
    "US$ ": "$", " mi": "M", " mil": "K", " mi un": "M units", " de ": " of ",
    " do orçamento já comprado": " of the budget already bought",
    "os 3 meses": "the 3 months", "Faltam ": "", " para fechar ": " left to buy for ", "Compra passou ": "Purchases are ",
    " do orçamento de ": " over the budget for ", " para comprar nos próximos 3 meses": " left to buy over the next 3 months",
    "A compra passou ": "Purchases are ", " do orçamento dos 3 meses": " over the 3-month budget",
    " em US$ ": " by $", " passou do orçamento de ": " went over budget in ", " passaram do orçamento": " went over budget",
    "Nenhum departamento passou do orçamento": "No department went over budget",
    "A previsão de 1 mês erra em média ": "The average error of the 1-month forecast is ",
    "Nenhum alerta": "No alerts", " alerta": " alert", " alertas": " alerts", " em ": " in ",
    " previsões (alerta = erro acima do dobro do normal)": " forecasts (alert = error above twice the usual)",
    "Preço ": "Price ", ": a margem ": ": margin ", "sobe ": "rises by ", "cai ": "falls by ",
    "O orçamento de compra ": "The purchase budget ", " e a venda ": " and sales volume ", " em unidades": "",
    "Testamos machine learning, e o método simples errou menos": "We tested machine learning, and the simple method was more accurate",
    "Machine learning errou menos que o método escolhido": "Machine learning was more accurate than the chosen method",
    "Os dois de machine learning erram ": "The two machine learning models miss by ", " e ": " and ", ", contra ": ", against ",
    " do escolhido, e prendem de ": " for the chosen one, and tie up ", " a ": " to ",
    " mais capital em estoque": " more capital in stock",
}
# literais que são código, não texto: ficam iguais
NAO_TRADUZ = {"ml", "nivel_x_sazonal"}

# ---------- textos inteiros das páginas ----------
TEXTOS = {
    "Resumo": "Summary", "Categoria": "Category", "Cenários": "Scenarios", "Confiança": "Accuracy", "Métodos": "Methods",
    "Vasco Mercados": "Vasco Markets",
    "Mês": "Month", "Departamento": "Department", "Preço": "Price", "Método": "Method", "Antecedência": "Lead",
    "Orçamento dos 3 meses": "3-month budget", "Comprado (fictício)": "Bought (simulated)", "Comprado": "Bought",
    "Real": "Actual", "Previsto": "Forecast",
    "Falta (US$ mil)": "Left to buy ($K)", "% comprado": "\u00a0\u00a0\u00a0\u00a0% bought",   # espaço: alinha com os números
    "Quanto já comprei e quanto falta, por categoria": "Bought and left to buy, by category",
    "Quanto já comprei e quanto falta, por departamento": "Bought and left to buy, by department",
    "Comprado por mês (US$ mi)": "Bought by month ($M)",
    "Onde falta comprar, por departamento": "Left to buy, by department",
    "Venda (mi de unidades)": "Sales (million units)", "Receita (US$ mi)": "Revenue ($M)", "Margem (US$ mi)": "Margin ($M)",
    "Orçamento de compra (US$ mi)": "Purchase budget ($M)",
    "O que muda em cada departamento com o preço": "What changes in each department with the price",
    "Robustez: elasticidade medida só nas semanas com 5 unidades ou mais.":
        "Robust: elasticity measured only in weeks with 5 units or more.",
    "Margem, contra o preço atual (US$ mil)": "Margin, against the current price ($K)",
    "Orçamento de compra, contra o preço atual (US$ mil)": "Purchase budget, against the current price ($K)",
    "Erro médio": "Average error", "Alertas de erro alto": "High-error alerts",
    "Previsão feita 1 mês antes, comparada com a venda dos últimos 12 meses.":
        "Forecast made 1 month before, compared with the sales of the last 12 months.",
    "Quanto a previsão erra em cada departamento": "How far off the forecast is in each department",
    "Alertas": "Alerts", "Erro por mês (vermelho: mês com alerta)": "Error by month (red: month with alert)",
    "Erro por antecedência": "Error by months ahead", "Premissas": "Assumptions",
    "Estoque e pedidos simulados.": "Stock and orders are simulated.",
    "Erro da previsão": "Forecast error", "Capital médio em estoque (US$ mil)": "Average capital in stock ($K)",
    "Escolhido": "Chosen", "Machine learning": "Machine learning", "Outros métodos estatísticos": "Other statistical methods",
    "* Não atende 98% da demanda em 1 departamento": "* Does not serve 98% of demand in 1 department",
    "Erro em cada departamento": "Error in each department", "Melhor ML": "Best ML",
    "Por que ficamos com o método simples": "Why we kept the simple method",
    "departamentos": "departments",
}
RODAPE = ("Empresa fictícia. Vendas e preços reais do M5 (Walmart, CC BY 4.0). Estoque, custo, margens e pedidos são simulados "
          "(pedidos fictícios).")
RODAPE_EN = ("Fictional company. Real sales and prices from M5 (Walmart, CC BY 4.0). Stock, cost, margins and orders are simulated "
             "(there are no real orders).")
TEXTOS[RODAPE] = RODAPE_EN
TEXTOS[RODAPE + " O cenário supõe que a concorrência não reage."] = RODAPE_EN + " The scenario assumes competitors do not react."

# textos com número dentro: o número vem do painel em português, só troca a vírgula decimal por ponto
N = r"(\d+(?:,\d+)?%?)"
PADROES = [
    (r"Venda de (\w{3})/(\d\d) a (\w{3})/(\d\d), em mil unidades", "Sales, {0} 20{1} to {2} 20{3} (thousand units)"),
    (rf"Margem: Foods {N}, Hobbies {N}, Household {N}\.", "Margin: Foods {0}, Hobbies {1}, Household {2}."),
    (rf"Atender {N} da demanda\.", "Serve {0} of demand."),
    (r"Entrega em 1 mês\.", "Delivery in 1 month."),
    (rf"A regra foi fixada antes do teste: machine learning só entraria se errasse pelo menos 1 ponto a menos\. Errou {N} e {N} ponto a mais\.",
     "The rule was set before the test: machine learning would only be adopted if its error were at least 1 point lower. It was {0} and {1} points higher."),
    (rf"Cada modelo de machine learning vence em {N} dos {N} departamentos, mas perde na soma\.",
     "Each machine learning model wins in {0} of the {1} departments, but loses overall."),
    (rf"Com mais histórico, a desvantagem caiu de {N} para {N} a {N} ponto\. Vale repetir o teste quando houver mais meses\.",
     "With more history, the gap fell from {0} to between {1} and {2} points. The test is worth repeating when there are more months."),
]


def texto(s: str) -> str:
    """Traduz um texto inteiro da tela. Espaços nas pontas são mantidos; sem tradução, para com erro."""
    nu = s.strip()
    if not re.search(r"[^\W\d_]", nu):   # só número, símbolo ou espaço
        return s
    if nu in TEXTOS:
        return s.replace(nu, TEXTOS[nu])
    if nu in NOMES:
        return s.replace(nu, NOMES[nu])
    for padrao, en in PADROES:
        m = re.fullmatch(padrao, nu)
        if m:
            return s.replace(nu, en.format(*(MESES.get(x, x.replace(",", ".")) for x in m.groups())))
    raise KeyError(f"texto da página sem tradução: {nu!r}")


def ref(s: str) -> str:
    """tabela.Medida → tabela.Measure (coluna fica igual)."""
    tabela, ponto, nome = s.partition(".")
    return tabela + ponto + NOMES.get(nome, nome) if tabela in g.TABELAS else s


def traduz_json(o, chave=None):
    if isinstance(o, list):
        return [traduz_json(v, chave) for v in o]
    if isinstance(o, dict):
        novo = {k: traduz_json(v, k) for k, v in o.items()}
        if "Property" in o:
            novo["Property"] = NOMES.get(o["Property"], o["Property"])
        if "nativeQueryRef" in o:
            novo["nativeQueryRef"] = novo["displayName"] if "displayName" in o else NOMES.get(o["nativeQueryRef"], o["nativeQueryRef"])
        return novo
    if not isinstance(o, str):
        return o
    if chave in ("value", "displayName"):
        return texto(o)
    if chave in ("queryRef", "metadata"):
        return ref(o)
    if chave == "Value" and o[:1] == "'" and o[1:-1] in DADOS:   # valor marcado num botão de filtro
        return f"'{DADOS[o[1:-1]]}'"
    return o


def literal(m: re.Match) -> str:
    s = m.group(1)
    if s in DADOS:
        return f'"{DADOS[s]}"'
    if s in FRASES_DAX:
        return f'"{FRASES_DAX[s]}"'
    if not re.search(r"[^\W\d_]{2}", s) or s.startswith("#") or s in NAO_TRADUZ:
        return m.group(0)
    raise KeyError(f"texto de medida sem tradução: {s!r}")


def traduz_dax(linha: str) -> str:
    linha = re.sub(r'"((?:[^"]|"")*)"', literal, linha)
    return re.sub(r"\[([^\]]+)\]", lambda m: f"[{NOMES.get(m.group(1), m.group(1))}]", linha)


def traduz_tabela(txt: str) -> str:
    """Linha a linha: descrição, nome e fórmula de cada medida; o resto (colunas, Power Query) fica igual."""
    saida, descricao = [], None
    for l in txt.split("\n"):
        if l.startswith("\t/// "):
            descricao = len(saida)
        elif l.startswith("\tmeasure "):
            m = re.match(r"\tmeasure (?:'([^']+)'|(\S+)) = (.*)$", l)
            en, desc = MEDIDAS[m.group(1) or m.group(2)]
            saida[descricao] = f"\t/// {desc}"
            l = f"\tmeasure '{en}' = {traduz_dax(m.group(3))}"
        elif l.startswith("\t\tformatStringDefinition"):
            l = traduz_dax(l)
        elif l.startswith("\t\tformatString:"):
            l = l.replace("US$ ", "$").replace("dd/mm/yyyy", "mm/dd/yyyy")
        saida.append(l)
    return "\n".join(saida)


def traduz_csv(origem: Path, destino: Path) -> None:
    with origem.open(encoding="utf-8", newline="") as h:
        leitor = csv.DictReader(h)
        campos, linhas = leitor.fieldnames, list(leitor)
    numericas = {c for t in g.TABELAS.values() if t["csv"] == origem.name for c, k in t["cols"] if k != g.T}
    for c in set(campos) - numericas - COLUNAS_IDENTIFICADORAS:
        for l in linhas:
            nu = l[c].strip(" \u00a0")   # o rótulo repetido do mês tem espaço fixo nas pontas
            if re.search(r"[^\W\d_]", nu) and nu != "ml":
                l[c] = l[c].replace(nu, DADOS[nu])
    with destino.open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=campos, lineterminator="\n")
        w.writeheader()
        w.writerows(linhas)


def main() -> None:
    if DESTINO.exists():
        shutil.rmtree(DESTINO)
    shutil.copytree(ORIGEM, DESTINO, ignore=shutil.ignore_patterns(".pbi", "backup"))
    (DESTINO / "dados").mkdir()
    for t in g.TABELAS.values():
        traduz_csv(RAIZ / "data" / t["csv"], DESTINO / "dados" / t["csv"])

    rel = DESTINO / f"{g.NOME}.Report" / "definition"
    for f in rel.rglob("*.json"):
        dado = json.loads(f.read_text(encoding="utf-8"))
        if f.name == "report.json":   # ponto decimal, seja qual for o Windows
            dado["settings"]["locale"] = "en-US"
        elif f.name in ("page.json", "visual.json"):
            dado = traduz_json(dado)
        g.escrever(f, json.dumps(dado, indent=2, ensure_ascii=False))

    mod = DESTINO / f"{g.NOME}.SemanticModel" / "definition"
    for f in (mod / "tables").glob("*.tmdl"):
        g.escrever(f, traduz_tabela(f.read_text(encoding="utf-8")))
    f = mod / "model.tmdl"
    g.escrever(f, f.read_text(encoding="utf-8").replace("pt-BR", "en-US"))
    pasta = (r"C:\path\to\open-to-buy\powerbi-en\dados" if "--publicar" in sys.argv else str(DESTINO / "dados")) + "\\"
    f = mod / "expressions.tmdl"
    txt = re.sub(r'= ".*"', lambda _: f'= "{pasta}"', f.read_text(encoding="utf-8"), count=1)
    g.escrever(f, txt.replace("Navegação", "Navigation"))
    print("PBIP em inglês gerado em", DESTINO)


if __name__ == "__main__":
    main()
