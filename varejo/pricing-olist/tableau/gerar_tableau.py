"""Gera o painel Vasco Mercados no Tableau, com as mesmas 6 páginas do painel Power BI, em português e em inglês.

Passos:
  1. tabelas do painel em tableau/dados.xlsx (EN: dados-en.xlsx), a partir dos CSVs da Olist (data/raw) e das saídas
     do src/rodar_tudo.py
  2. fundo de cada página em tableau/fundos/ (EN: fundos-en/), desenhado em Pillow
  3. pasta de trabalho com gráficos, tabelas, números e filtros por cima dos fundos:
     tableau/vasco-mercados.twb (PT) e tableau/vasco-markets-pricing.twb (EN)

Uso: python tableau/gerar_tableau.py [pt|en]   (sem argumento: os dois)
Ao abrir no Tableau Public: "Gerar novamente a extração" em cada fonte. O .twb tem caminhos desta máquina e fica
fora do git; o script o refaz.
"""
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
PORTFOLIO = RAIZ.parents[1]
sys.path.insert(0, str(PORTFOLIO / "auxiliar" / "padrao-paineis" / "tableau"))
sys.path.insert(0, str(RAIZ / "src"))
import acao_categorias  # noqa: E402
import analise  # noqa: E402
import carga  # noqa: E402
import classificacao  # noqa: E402
from vasco_fundo import CINZA_MED, CINZA_TXT, Marca, Pagina, PRETO, VERMELHO, menu_caixas  # noqa: E402
from vasco_twb import (Calc, Col, Eixo, Filtro, Fonte, Painel, Planilha, Topo, CINZA_CLARO, gerar, kpi)  # noqa: E402

LOGO = PORTFOLIO / "auxiliar" / "marca-vasco" / "saida" / "mercados" / "logo-512.png"
GRUPO_CURTO = {"Vigiar concorrência": "Vigiar", "Promoção rende menos": "Promoção rende menos",
               "Sem evidência de sensibilidade": "Sem evidência"}
CINZA = "#8A8683"

# valores de texto que aparecem na tela (regiões, grupos, rótulos dos cartões)
DADOS_EN = {
    "Sudeste": "Southeast", "Sul e Centro-Oeste": "South and Center-West", "Norte e Nordeste": "North and Northeast",
    "Sem região": "No region", "Vigiar": "Watch competitors", "Promoção rende menos": "Promotions yield less",
    "Sem evidência": "No evidence", "Receita menor": "Smaller revenue", "Sim": "Yes", "Não": "No",
    "Pouco sensíveis": "Low sensitivity", "Sem conclusão": "Inconclusive", "Sensíveis": "Sensitive",
}


class Idioma:
    def __init__(self, cod):
        self.cod, self.en = cod, cod == "en"

    def tx(self, pt, en):
        return en if self.en else pt

    def dado(self, v):
        return DADOS_EN.get(v, v) if self.en else v

    def num(self, v, casas=2):
        s = f"{v:,.{casas}f}"
        return s if self.en else s.replace(",", "x").replace(".", ",").replace("x", ".")

    def pct(self, v, casas=1):
        return self.num(v * 100, casas) + "%"

    def e(self):
        return " and " if self.en else " e "


L = Idioma("pt")


def tx(pt, en):
    return L.tx(pt, en)


def menu():
    return [("inicio", tx("Início", "Home")), ("receita", tx("Receita", "Revenue")), ("preco", tx("Preço", "Price")),
            ("sensibilidade", tx("Sensibilidade", "Sensitivity")), ("produtos", tx("Produtos", "Products")),
            ("limites", tx("Limites", "Limits"))]


def marca():
    return Marca(tx("Vasco Mercados", "Vasco Markets"), LOGO,
                 tx("Empresa fictícia. Dados públicos da Olist, jan/2017 a ago/2018.",
                    "Fictional company. Public data from Olist, Jan 2017 to Aug 2018."), x_menu=520)


def xlsx():
    return AQUI / ("dados.xlsx" if not L.en else "dados-en.xlsx")


def fundos():
    return AQUI / ("fundos" if not L.en else "fundos-en")


# ---------------------------------------------------------------- 1. dados
def preparar():
    dfs = carga.carregar_tudo()
    it = classificacao.adicionar_regiao(analise.base_itens(dfs), dfs)
    it["regiao"] = it["regiao"].fillna("Sem região")
    it = it[["order_id", "mes", "regiao", "categoria", "receita", "frete"]]

    el = pd.read_csv(RAIZ / "data" / "elasticidades.csv")
    rec_cat = it.groupby("categoria")["receita"].sum()
    g = acao_categorias.grupo_de_acao(rec_cat, el).reset_index()
    g["grupo"] = g["grupo"].map(GRUPO_CURTO).fillna("Receita menor")
    g["significativa"] = g["significativa"].map({True: "Sim", False: "Não"})
    g["largura"] = g["ic_sup"] - g["ic_inf"]
    g["receita_mi"] = g["receita"] / 1e6
    g["receita_txt"] = g["receita"].map(lambda v: "R$ " + L.num(v, 0))
    g["el_txt"] = g["elasticidade"].map(L.num)
    g = g.sort_values("elasticidade").reset_index(drop=True)
    g["linha"] = [i % 4 for i in range(len(g))]   # faixas da tira de pontos da página Início
    g = g[["categoria", "elasticidade", "ic_inf", "ic_sup", "largura", "significativa", "grupo", "receita",
           "receita_mi", "receita_txt", "el_txt", "linha"]]

    cl = pd.read_csv(RAIZ / "data" / "classificacao_produtos.csv")
    partes = []
    for sens, lista in (("elástica", "Vigiar"), ("inelástica", "Promoção")):
        t = acao_categorias.top_produtos(cl, sens).copy()
        t["lista"] = lista
        partes.append(t)
    pr = pd.concat(partes, ignore_index=True)
    pr["produto"] = pr["product_id"].str[:8] + "…"
    pr["receita_txt"] = pr["receita"].map(lambda v: "R$ " + L.num(v))
    pr["pedidos_txt"] = pr["pedidos"].astype(int).astype(str)
    pr["meses_txt"] = pr["meses_venda"].astype(int).astype(str)
    pr["el_txt"] = pr["elasticidade"].map(L.num)
    pr = pr[["lista", "produto", "categoria", "receita", "receita_txt", "pedidos_txt", "meses_txt", "el_txt"]]

    # barras pequenas dos cartões de passo da página Início
    res = json.loads((RAIZ / "data" / "resultados.json").read_text(encoding="utf-8"))
    total = it["receita"].sum()
    mini = []
    reg = it.groupby("regiao")["receita"].sum().sort_values(ascending=False) / total
    for i, (r, v) in enumerate(reg.items()):
        mini.append(("p1", i, r, v, L.pct(v), "vermelho" if r == "Sudeste" else "cinza"))
    grp = g.groupby("grupo")["receita"].sum() / total
    for i, (nome, cor) in enumerate((("Promoção rende menos", "preto"), ("Vigiar", "vermelho"),
                                     ("Sem evidência", "cinza"))):
        v = grp[nome]
        mini.append(("p2", i, nome, v, L.pct(v), cor))
    sens = res["classificacao_geral"]["a_alta_por_sensibilidade"]
    for i, (k, nome, cor) in enumerate((("inelástica", "Pouco sensíveis", "preto"),
                                        ("indefinida", "Sem conclusão", "claro"), ("elástica", "Sensíveis", "cinza"))):
        mini.append(("p4", i, nome, sens[k], L.num(sens[k], 0), cor))
    mini = pd.DataFrame(mini, columns=["passo", "ordem", "rotulo", "valor", "valor_txt", "cor"])

    # valores de texto no idioma da tela
    it["regiao"] = it["regiao"].map(L.dado)
    for c in ("grupo", "significativa"):
        g[c] = g[c].map(L.dado)
    mini["rotulo"] = mini["rotulo"].map(L.dado)

    abas = {"itens": it, "categorias": g, "produtos": pr, "passos": mini}
    marca_ = hashlib.sha256("".join(df.to_csv(index=False) for df in abas.values()).encode()).hexdigest()
    selo = xlsx().with_suffix(".sha256")
    if not (xlsx().exists() and selo.exists() and selo.read_text() == marca_):
        with pd.ExcelWriter(xlsx()) as xl:
            for nome_aba, df in abas.items():
                df.to_excel(xl, sheet_name=nome_aba, index=False)
        selo.write_text(marca_)
    return it, g, pr, mini, res


# ---------------------------------------------------------------- 2. fontes
def fontes():
    R, I, S = "real", "integer", "string"
    X, pre = xlsx(), tx("mercados_", "markets_")
    it = Fonte("itens", X, [
        Col("order_id", S), Col("mes", S, legenda=tx("Mês", "Month")),
        Col("regiao", S, legenda=tx("Região do cliente", "Customer region")),
        Col("categoria", S, legenda=tx("Categoria", "Category")),
        Col("receita", R, "measure", tx("Receita", "Revenue"), "n#,##0"),
        Col("frete", R, "measure", tx("Frete", "Freight"), "n#,##0")],
        calcs=[Calc("calc_receita", tx("Receita total (R$)", "Total revenue (R$)"), "SUM([receita])", formato="n#,##0"),
               Calc("calc_pedidos", tx("Pedidos", "Orders"), "COUNTD([order_id])", "integer", formato="n#,##0"),
               Calc("calc_ticket", tx("Ticket médio", "Average ticket"), "SUM([receita]) / COUNTD([order_id])",
                    formato="n#,##0.00"),
               Calc("calc_frete", tx("Frete % do preço", "Freight % of price"), "SUM([frete]) / SUM([receita])",
                    formato="p0.0%"),
               Calc("calc_receita_mi", tx("Receita (R$ milhões)", "Revenue (R$ millions)"), "SUM([receita]) / 1000000",
                    formato="n#,##0.00")],
        prefixo=pre)
    cat = Fonte("categorias", X, [
        Col("categoria", S, legenda=tx("Categoria", "Category")),
        Col("elasticidade", R, "measure", tx("Elasticidade", "Elasticity"), "n#,##0.00"),
        Col("ic_inf", R, "measure", tx("IC 95% inferior", "95% CI lower"), "n#,##0.00"),
        Col("ic_sup", R, "measure", tx("IC 95% superior", "95% CI upper"), "n#,##0.00"),
        Col("largura", R, "measure", tx("Largura do intervalo", "Interval width"), "n#,##0.00"),
        Col("significativa", S, legenda=tx("Evidência", "Evidence")), Col("grupo", S, legenda=tx("Grupo", "Group")),
        Col("receita", R, "measure", tx("Receita da categoria", "Category revenue"), "n#,##0"),
        Col("receita_mi", R, "measure", tx("Receita (R$ mi)", "Revenue (R$ mi)"), "n#,##0.0"),
        Col("receita_txt", S, legenda=tx("Receita", "Revenue")), Col("el_txt", S, legenda="Elast."),
        Col("linha", I, "measure", tx("Faixa", "Band"), "n#,##0")],
        paletas={"significativa": {L.dado("Sim"): PRETO, L.dado("Não"): CINZA_CLARO},
                 "grupo": {L.dado("Vigiar"): VERMELHO, L.dado("Promoção rende menos"): PRETO,
                           L.dado("Sem evidência"): CINZA, L.dado("Receita menor"): CINZA_CLARO}},
        prefixo=pre)
    pro = Fonte("produtos", X, [
        Col("lista", S), Col("produto", S, legenda=tx("Produto", "Product")),
        Col("categoria", S, legenda=tx("Categoria", "Category")),
        Col("receita", R, "measure", tx("Receita do produto", "Product revenue"), "n#,##0.00"),
        Col("receita_txt", S, legenda=tx("Receita", "Revenue")), Col("pedidos_txt", S, legenda=tx("Pedidos", "Orders")),
        Col("meses_txt", S, legenda=tx("Meses c/ venda", "Months w/ sales")), Col("el_txt", S, legenda="Elast.")],
        prefixo=pre)
    pas = Fonte("passos", X, [
        Col("passo", S), Col("ordem", I, "measure"), Col("rotulo", S, legenda=tx("Rótulo", "Label")),
        Col("valor", R, "measure", tx("Valor", "Value"), "n#,##0.000"),
        Col("valor_txt", S, legenda=tx("Valor (texto)", "Value (text)")), Col("cor", S)],
        paletas={"cor": {"vermelho": VERMELHO, "preto": PRETO, "cinza": CINZA, "claro": CINZA_CLARO}},
        prefixo=pre)
    return it, cat, pro, pas, it.copia("rec_")   # cópia: o filtro de região da página Receita não mexe no Início


# ---------------------------------------------------------------- 3. páginas
def botoes_menu(pn, MENU, MARCA):
    for (c, _), (x0, y0, x1, y1) in zip(MENU, menu_caixas(MENU, MARCA.x_menu)):
        if c != pn.chave:
            pn.botao(c, (x0, y0, x1, y1))
    i = [c for c, _ in MENU].index(pn.chave)
    pn.botao(MENU[(i + 1) % len(MENU)][0], (1150, 762, 1390, 792))
    pn.botao("inicio", (0, 0, 300, 72))


def kpis_receita(pn, it, caixas, prefixo, filtros=lambda: []):
    for k_, calc in enumerate(["calc_receita", "calc_pedidos", "calc_ticket", "calc_frete"]):
        pn.planilha(kpi(f"{prefixo}: {calc}", it, it.calc(calc), filtros=filtros()), caixas[k_])


def paginas(it_df, g, res, F):
    it, cat, pro, pas, it_r = F
    MENU, MARCA, FUNDOS = menu(), marca(), fundos()
    nome = dict(MENU)
    out = []
    caixa = lambda r, topo=58: (r[0] + 10, r[1] + topo, r[2] - 10, r[3] - 10)
    base = res["base"]
    grupos = res["grupo_de_acao"]["grupos"]
    sens = res["classificacao_geral"]["a_alta_por_sensibilidade"]
    pct = L.pct
    num = L.num
    rotulos_kpi = [tx("Receita total (R$)", "Total revenue (R$)"), tx("Pedidos", "Orders"),
                   tx("Ticket médio (R$)", "Average ticket (R$)"), tx("Frete % do preço", "Freight % of price")]

    def nova(chave, titulo, sub, largura=1350):
        i = [c for c, _ in MENU].index(chave)
        prox = (tx("Voltar ao início »", "Back to home »") if i == len(MENU) - 1
                else f"{tx('Próximo', 'Next')}: {MENU[i + 1][1]} »")
        p = Pagina(chave, MARCA, MENU, proximo=prox)
        p.titulo(titulo, sub, largura)
        return p

    def fim(pn):
        botoes_menu(pn, MENU, MARCA)
        out.append(pn)

    # ---------- Início
    p = nova("inicio", tx("Onde está a receita da Vasco Mercados e o que fazer com o preço?",
                          "Where is Vasco Markets' revenue, and what should it do about price?"),
             tx("Quatro passos, do faturamento até os produtos que pedem atenção.",
                "Four steps, from revenue to the products that need attention."))
    kp = p.faixa_kpi(20, 150, 1380, 240, rotulos_kpi)
    vig = grupos["Vigiar concorrência"]["receita"]
    resto = 1 - res["grupo_de_acao"]["receita_relevantes"]
    n_vig = len(grupos["Vigiar concorrência"]["categorias"])
    n_resto = base["categorias"] - res["grupo_de_acao"]["categorias_relevantes"]
    est, sig = res["elasticidade"]["estimadas"], res["elasticidade"]["significativas"]
    passos = [
        ("receita", tx("Onde está a receita?", "Where is the revenue?"), pct(base["participacao_regiao"]["Sudeste"]),
         tx(f"no Sudeste; {res['abc']['categorias_a']} categorias fazem {pct(res['abc']['receita_categorias_a'])}.",
            f"in the Southeast; {res['abc']['categorias_a']} categories make {pct(res['abc']['receita_categorias_a'])}."),
         tx("Receita por região do cliente", "Revenue by customer region")),
        ("preco", tx("Onde o preço pesa?", "Where does price matter?"), pct(vig),
         tx(f"da receita em {n_vig} categorias para vigiar a concorrência.",
            f"of revenue in {n_vig} categories where competitors need watching."),
         tx(f"% da receita total; as outras {n_resto} categorias somam {pct(resto)}",
            f"% of total revenue; the other {n_resto} categories add up to {pct(resto)}")),
        ("sensibilidade", tx("Quão confiável?", "How reliable?"), str(sig),
         tx(f"de {est} categorias com evidência (preto); cinza = sem evidência.",
            f"of {est} categories with evidence (black); gray = no evidence."),
         tx(f"Elasticidade das {est} categorias com volume para estimar; tracejado em -1",
            f"Elasticity of the {est} categories with enough volume to estimate; dashed at -1")),
        ("produtos", tx("Quais produtos?", "Which products?"), num(sum(sens.values()), 0),
         tx(f"produtos A-alta, {pct(res['classificacao_geral']['receita_a_alta'])} da receita.",
            f"A-high products, {pct(res['classificacao_geral']['receita_a_alta'])} of revenue."),
         tx("Produtos A-alta pela sensibilidade da categoria", "A-high products by category price sensitivity")),
    ]
    larg = (1360 - 3 * 15) / 4
    cartoes = []
    for i, (dest, tit, numero, desc, leg) in enumerate(passos):
        x0 = 20 + i * (larg + 15)
        x1 = x0 + larg
        r = (x0, 255, x1, 750)
        p.cartao(*r)
        p.texto(x0 + 20, 272, f"{tx('PASSO', 'STEP')} {i + 1}", 11, "b", VERMELHO)
        p.texto(x0 + 20, 292, tit, 16, "g", PRETO)
        p.texto(x0 + 20, 322, numero, 34, "gb", PRETO)
        p.texto_quebrado(x0 + 20, 372, desc, larg - 40, 12.5, "r", CINZA_TXT, 1.3)
        p.texto_quebrado(x0 + 20, 640, leg, larg - 40, 11, "r", CINZA_TXT, 1.3)
        p.botao(x0 + 20, 694, x0 + 110, 728, tx("Ver »", "View »"))
        cartoes.append((dest, r))
    pn = Painel("inicio", nome["inicio"], p.salvar(FUNDOS))
    kpis_receita(pn, it, kp, "Início")
    for k_, (dest, r) in enumerate(cartoes):
        zona = (r[0] + 10, 420, r[2] - 10, 632)
        if dest == "sensibilidade":
            tira = Planilha("Início: passo 3", cat, linhas=[cat.soma("linha")], colunas=[cat.media("elasticidade")],
                            marca="Circle", cor_campo=cat.d("significativa"), detalhe=[cat.d("categoria")],
                            tamanho="1", eixos=[Eixo(cat.soma("linha"), "rows", mostrar=False, minimo=-1, maximo=4),
                                                  Eixo(cat.media("elasticidade"), "cols")],
                            linha_ref=(cat.media("elasticidade"), -1, ""))
            pn.planilha(tira, zona)
        else:
            pid = {"receita": "p1", "preco": "p2", "produtos": "p4"}[dest]
            b = Planilha(f"Início: passo {pid[1]}", pas, linhas=[pas.d("rotulo")], colunas=[pas.soma("valor")],
                         cor_campo=pas.d("cor"), texto=pas.d("valor_txt"), rotulos=True,
                         filtros=[Filtro(pas.d("passo"), [pid])], ordem=(pas.d("rotulo"), pas.soma("ordem"), "ASC"),
                         eixos=[Eixo(pas.soma("valor"), "cols", mostrar=False)], fonte_rot=11)
            pn.planilha(b, zona)
        pn.botao(dest, (r[0] + 20, 694, r[0] + 110, 728))
    fim(pn)

    # ---------- Receita
    sud = pct(base["participacao_regiao"]["Sudeste"], 0)
    top10 = pct(base["top10_categorias"], 0)
    p = nova("receita", tx("Onde e quando a Vasco Mercados faz receita?", "Where and when does Vasco Markets make revenue?"),
             tx(f"R$ {num(base['receita'] / 1e6, 1)} milhões em {num(base['pedidos'], 0)} pedidos, de jan/2017 a "
                f"ago/2018. O Sudeste responde por {sud} da receita e as 10 maiores categorias, por {top10}.",
                f"R$ {num(base['receita'] / 1e6, 1)} million in {num(base['pedidos'], 0)} orders, Jan 2017 to Aug 2018. "
                f"The Southeast accounts for {sud} of revenue and the 10 largest categories for {top10}."))
    kp = p.faixa_kpi(20, 150, 1040, 240, rotulos_kpi)
    rf = (1055, 150, 1380, 240)
    p.cartao(*rf, tx("Região do cliente", "Customer region"))
    rl, rb = (20, 255, 700, 750), (715, 255, 1380, 750)
    p.cartao(*rl, tx("Receita por mês", "Revenue by month"), tx("R$ milhões", "R$ millions"))
    p.cartao(*rb, tx("10 categorias com mais receita", "Top 10 categories by revenue"), tx("R$ milhões", "R$ millions"))
    pn = Painel("receita", nome["receita"], p.salvar(FUNDOS))
    fr = lambda: [Filtro(it_r.d("regiao"), None, contexto=True, todas=True)]
    kpis_receita(pn, it_r, kp, "Receita", fr)
    linha = Planilha("Receita: por mês", it_r, colunas=[it_r.d("mes", ordinal=True)], linhas=[it_r.calc("calc_receita_mi")],
                     marca="Line", cor=PRETO, filtros=fr(),
                     eixos=[Eixo(it_r.calc("calc_receita_mi"), "rows", minimo=0)])
    top = Planilha("Receita: 10 categorias", it_r, linhas=[it_r.d("categoria")], colunas=[it_r.calc("calc_receita_mi")],
                   cor=PRETO, texto=it_r.calc("calc_receita_mi"), rotulos=True,
                   filtros=fr() + [Topo(it_r.d("categoria"), 10, "SUM([receita])")],
                   ordem=(it_r.d("categoria"), it_r.soma("receita"), "DESC"),
                   eixos=[Eixo(it_r.calc("calc_receita_mi"), "cols", mostrar=False)], fonte_rot=10)
    pn.planilha(linha, caixa(rl, 64))
    pn.planilha(top, caixa(rb, 64))
    pn.filtro(linha, it_r.d("regiao"), (rf[0] + 16, rf[1] + 44, rf[2] - 16, rf[3] - 12), modo="checkdropdown")
    fim(pn)

    # ---------- Preço
    pr_ = grupos["Promoção rende menos"]
    n_rel = res["grupo_de_acao"]["categorias_relevantes"]
    p_rel = pct(res["grupo_de_acao"]["receita_relevantes"], 0)
    p = nova("preco", tx("Em quais categorias o preço pesa na venda?", "In which categories does price drive sales?"),
             tx(f"Das {n_rel} categorias que somam {p_rel} da receita, {n_vig} são sensíveis a preço ({pct(vig, 0)} da "
                f"receita): vigiar a concorrência. Outras {len(pr_['categorias'])} respondem pouco a preço "
                f"({pct(pr_['receita'], 0)}): promoção rende menos.",
                f"Of the {n_rel} categories that make up {p_rel} of revenue, {n_vig} are price-sensitive "
                f"({pct(vig, 0)} of revenue): watch competitors. Another {len(pr_['categorias'])} barely respond to "
                f"price ({pct(pr_['receita'], 0)}): promotions yield less."))
    rd, rt, rc = (20, 150, 720, 750), (735, 150, 1380, 480), (735, 495, 1380, 750)
    p.cartao(*rd, tx("Receita x elasticidade das 12 maiores categorias",
                     "Revenue x elasticity of the 12 largest categories"),
             tx("Vermelho: vigiar a concorrência. Preto: promoção rende menos. Cinza: sem evidência.",
                "Red: watch competitors. Black: promotions yield less. Gray: no evidence."))
    p.cartao(*rt, tx("As 12 maiores categorias, por receita", "The 12 largest categories, by revenue"))
    p.cartao(*rc, tx("Como ler", "How to read"))
    lista = lambda gr: ", ".join(grupos[gr]["categorias"][:-1]) + L.e() + grupos[gr]["categorias"][-1]
    y = 538
    for cor, txt in ((VERMELHO, tx(f"Vigiar a concorrência: {lista('Vigiar concorrência')}. Vendem muito e a "
                                   "quantidade cai mais que proporcionalmente quando o preço sobe. Acompanhe o preço "
                                   "dos concorrentes.",
                                   f"Watch competitors: {lista('Vigiar concorrência')}. They sell a lot, and quantity "
                                   "falls more than proportionally when price rises. Track competitors' prices.")),
                     (PRETO, tx(f"Promoção rende menos: {lista('Promoção rende menos')}. Vendem muito e a quantidade "
                                "reage pouco ao preço.",
                                f"Promotions yield less: {lista('Promoção rende menos')}. They sell a lot, and quantity "
                                "barely reacts to price.")),
                     (CINZA, tx(f"Sem evidência: {lista('Sem evidência de sensibilidade')}. A estimativa não é "
                                "conclusiva.",
                                f"No evidence: {lista('Sem evidência de sensibilidade')}. The estimate is "
                                "inconclusive."))):
        p.d.ellipse([int(v * 2) for v in (755, y + 4, 763, y + 12)], fill=cor)
        y = p.texto_quebrado(773, y, txt, 585, 11.5, "r", PRETO, 1.3) + 2
    p.texto_quebrado(755, y + 4, tx("Corte: categorias com 3% ou mais da receita. cool_stuff, garden_tools e "
                                    "health_beauty têm intervalo de confiança que inclui -1. Elasticidade observacional "
                                    "mostra associação, não causa.",
                                    "Cut-off: categories with 3% or more of revenue. cool_stuff, garden_tools and "
                                    "health_beauty have a confidence interval that includes -1. Observational "
                                    "elasticity shows association, not cause."), 605, 11, "r", CINZA_TXT, 1.3)
    pn = Painel("preco", nome["preco"], p.salvar(FUNDOS))
    grandes = lambda: Filtro(cat.d("grupo"), [L.dado("Vigiar"), L.dado("Promoção rende menos"), L.dado("Sem evidência")])
    disp = Planilha("Preço: receita x elasticidade", cat, linhas=[cat.media("elasticidade")],
                    colunas=[cat.soma("receita_mi")], marca="Circle", cor_campo=cat.d("grupo"),
                    detalhe=[cat.d("categoria")], texto=cat.d("categoria"), rotulos=True, filtros=[grandes()],
                    tamanho="0.6", fonte_rot=9, todos_rotulos=True,
                    eixos=[Eixo(cat.soma("receita_mi"), "cols", titulo=tx("Receita (R$ milhões)", "Revenue (R$ millions)"),
                                minimo=0),
                           Eixo(cat.media("elasticidade"), "rows", titulo=tx("Elasticidade-preço", "Price elasticity"))],
                    linha_ref=(cat.media("elasticidade"), -1, tx("-1: venda cai mais que o preço sobe",
                                                                 "-1: sales fall more than price rises")))
    tab = Planilha("Preço: 12 maiores", cat, linhas=[cat.d("categoria"), cat.d("grupo"), cat.d("receita_txt"),
                                                     cat.d("el_txt")],
                   marca="Text", texto=cat.soma("receita"), filtros=[grandes()], ajuste="fit-width",
                   tabela={"tam": 10, "larg": [200, 160, 130, 70], "ocultar_medida": True},
                   ordem=(cat.d("categoria"), cat.soma("receita"), "DESC"))
    pn.planilha(disp, caixa(rd, 64))
    pn.planilha(tab, caixa(rt, 44))
    fim(pn)

    # ---------- Sensibilidade
    p = nova("sensibilidade", tx("Quão confiável é a sensibilidade de cada categoria?",
                                 "How reliable is each category's price sensitivity?"),
             tx("Barra = elasticidade-preço da categoria; traço = intervalo de 95%. À esquerda da linha em -1, a "
                "quantidade cai mais que proporcionalmente quando o preço sobe. Cinza: intervalo inclui zero.",
                "Bar = category price elasticity; line = 95% interval. Left of the -1 line, quantity falls more than "
                "proportionally when price rises. Gray: the interval includes zero."))
    r = (20, 170, 1380, 750)
    p.cartao(*r, tx(f"Elasticidade por categoria ({est} categorias com volume suficiente)",
                    f"Elasticity by category ({est} categories with enough volume)"),
             tx("Preto: intervalo de 95% não inclui zero. Cinza: sem evidência. Tracejado vermelho em -1.",
                "Black: the 95% interval excludes zero. Gray: no evidence. Red dashed line at -1."))
    pn = Painel("sensibilidade", nome["sensibilidade"], p.salvar(FUNDOS))
    el = Planilha("Sensibilidade: elasticidades", cat, linhas=[cat.d("categoria")], colunas=[cat.media("elasticidade")],
                  cor_campo=cat.d("significativa"), texto=cat.media("elasticidade"), rotulos=True,
                  dica=[cat.media("ic_inf"), cat.media("ic_sup")],
                  ordem=(cat.d("categoria"), cat.media("elasticidade"), "ASC"),
                  eixos=[Eixo(cat.media("elasticidade"), "cols", minimo=-2.8, maximo=1.6)],
                  linha_ref=(cat.media("elasticidade"), -1, ""), fonte_rot=9,
                  camada2={"campo": cat.minimo("ic_inf"), "marca": "GanttBar", "tamanho": cat.soma("largura"),
                           "cor": "#4A4745", "espessura": "0.08"})
    pn.planilha(el, caixa(r, 64))
    fim(pn)

    # ---------- Produtos
    corte = int(res["classificacao_geral"]["corte_meses"])
    p = nova("produtos", tx("Quais produtos acompanhar de perto?", "Which products should be watched closely?"),
             tx("Os 10 produtos A-alta de maior receita, separados pela sensibilidade a preço da categoria. "
                "A-alta = classe A da curva ABC e venda frequente.",
                "The 10 highest-revenue A-high products, split by the price sensitivity of their category. "
                "A-high = class A in the ABC curve and frequent sales."))
    ra, rb_ = (20, 150, 692, 560), (708, 150, 1380, 560)
    p.cartao(*ra, tx("Vigiar a concorrência: categorias sensíveis a preço", "Watch competitors: price-sensitive categories"))
    p.cartao(*rb_, tx("Promoção rende menos: categorias pouco sensíveis",
                      "Promotions yield less: low-sensitivity categories"))
    p.cartao(20, 575, 1380, 750, tx("Como a lista é feita", "How the list is built"))
    p.texto_quebrado(40, 622, tx(
        f"Classe A: produtos que, somados do maior para o menor, chegam a 80% da receita. Frequência alta: vendeu em "
        f"{corte} meses ou mais (quartil superior entre os produtos com venda em 2 meses ou mais). Recorte geral, todas "
        "as regiões, jan/2017 a ago/2018.\n"
        "A sensibilidade é da categoria do produto, não do produto: elástica = elasticidade até -1 e significativa; "
        "pouco sensível = acima de -1 e significativa. Produtos de categorias sem estimativa conclusiva ficam fora das "
        "duas listas.",
        f"Class A: products that, added from largest to smallest, reach 80% of revenue. High frequency: sold in {corte} "
        "months or more (top quartile among products with sales in 2 months or more). Overall cut, all regions, "
        "Jan 2017 to Aug 2018.\n"
        "Sensitivity belongs to the product's category, not to the product: elastic = elasticity at or below -1 and "
        "significant; low sensitivity = above -1 and significant. Products in categories without a conclusive "
        "estimate are left out of both lists."), 1320, 12.5, "r", CINZA_TXT, 1.35)
    pn = Painel("produtos", nome["produtos"], p.salvar(FUNDOS))
    for lst, r_ in (("Vigiar", ra), ("Promoção", rb_)):
        t = Planilha(f"Produtos: {lst}", pro, linhas=[pro.d("produto"), pro.d("categoria"), pro.d("receita_txt"),
                                                     pro.d("pedidos_txt"), pro.d("meses_txt"), pro.d("el_txt")],
                     marca="Text", texto=pro.soma("receita"), filtros=[Filtro(pro.d("lista"), [lst])],
                     ajuste="fit-width", tabela={"tam": 10, "larg": [90, 185, 105, 65, 100, 55], "ocultar_medida": True},
                     ordem=(pro.d("produto"), pro.soma("receita"), "DESC"))
        pn.planilha(t, caixa(r_, 44))
    fim(pn)

    # ---------- Limites
    p = nova("limites", tx("O que este painel não mostra, e por quê", "What this dashboard does not show, and why"),
             tx("Os limites vêm dos dados disponíveis. Eles estão aqui para que ninguém tire do painel uma conclusão que "
                "os dados não sustentam.",
                "The limits come from the available data. They are here so that no one draws a conclusion from the "
                "dashboard that the data does not support."))
    p.cartao(20, 150, 850, 750, tx("Limites", "Limits"))
    um_pedido = pct(res["abc"]["produtos_um_pedido"], 0)
    limites = [
        (tx("Margem e lucro", "Margin and profit"),
         tx("O dataset não tem custo dos produtos. Por isso o painel usa receita, ticket e frete como % do preço, e "
            "nunca margem. O frete é pago pelo cliente.",
            "The dataset has no product cost. So the dashboard uses revenue, ticket and freight as % of price, and "
            "never margin. Freight is paid by the customer.")),
        (tx("Canais de venda", "Sales channels"),
         tx("Não existem no dataset: todo pedido passa pelo mesmo marketplace. Os recortes são por macro-região do "
            "cliente (Sudeste; Sul e Centro-Oeste; Norte e Nordeste).",
            "They do not exist in the dataset: every order goes through the same marketplace. Breakdowns are by the "
            "customer's macro-region (Southeast; South and Center-West; North and Northeast).")),
        (tx("Causa", "Cause"),
         tx("A elasticidade vem de dados observacionais (regressão log-log por categoria). Ela mostra associação entre "
            "preço e quantidade, não o efeito de mudar o preço.",
            "Elasticity comes from observational data (log-log regression per category). It shows an association "
            "between price and quantity, not the effect of changing the price.")),
        (tx("Previsão de demanda", "Demand forecast"),
         tx("Testamos previsão mensal nas maiores categorias. Nenhum modelo venceu de forma consistente a previsão "
            "ingênua (repetir o último mês), por isso o painel não traz previsão.",
            "We tested monthly forecasts for the largest categories. No model consistently beat the naive forecast "
            "(repeat last month), so the dashboard has no forecast.")),
        (tx("Concentração de produtos", "Product concentration"),
         tx(f"{um_pedido} dos produtos tiveram um pedido só. A maioria cai na classe C com frequência baixa: é uma "
            "característica do dataset, não do método.",
            f"{um_pedido} of products had a single order. Most fall in class C with low frequency: this is a feature "
            "of the dataset, not of the method.")),
    ]
    y = 196
    for tit, txt in limites:
        p.texto(40, y, tit, 14, "b", PRETO)
        y = p.texto_quebrado(40, y + 22, txt, 790, 12.5, "r", CINZA_TXT, 1.35) + 8
    p.cartao(865, 150, 1380, 750, tx("Sobre os dados", "About the data"))
    sobre = [
        (tx("Dados", "Data"),
         tx("Brazilian E-Commerce Public Dataset by Olist (Kaggle, licença CC BY-NC-SA 4.0).\n"
            f"Jan/2017 a ago/2018, sem pedidos cancelados ou indisponíveis: {num(base['itens'], 0)} itens e "
            f"{num(base['pedidos'], 0)} pedidos.",
            "Brazilian E-Commerce Public Dataset by Olist (Kaggle, CC BY-NC-SA 4.0 license).\n"
            f"Jan 2017 to Aug 2018, excluding canceled or unavailable orders: {num(base['itens'], 0)} items and "
            f"{num(base['pedidos'], 0)} orders.")),
        (tx("Como reproduzir", "How to reproduce"),
         tx("Todos os números deste painel são conferidos contra o código em Python do projeto (pasta src, testes com "
            "pytest).",
            "Every number in this dashboard is checked against the project's Python code (src folder, pytest tests).")),
        (tx("Empresa fictícia", "Fictional company"),
         tx("A Vasco Mercados não existe; os números são do dataset público da Olist (jan/2017 a ago/2018).",
            "Vasco Markets does not exist; the numbers come from Olist's public dataset (Jan 2017 to Aug 2018).")),
    ]
    y = 196
    for tit, txt in sobre:
        p.texto(885, y, tit, 14, "b", PRETO)
        y = p.texto_quebrado(885, y + 22, txt, 475, 12.5, "r", CINZA_TXT, 1.35) + 8
    p.botao(885, 690, 1065, 728, tx("Voltar ao início", "Back to home"))
    pn = Painel("limites", nome["limites"], p.salvar(FUNDOS))
    pn.botao("inicio", (885, 690, 1065, 728))
    fim(pn)
    return out


def main():
    global L
    for cod in (sys.argv[1:] or ["pt", "en"]):
        L = Idioma(cod)
        fundos().mkdir(exist_ok=True)
        it, g, pr, mini, res = preparar()
        F = fontes()
        pns = paginas(it, g, res, F)
        nome = "vasco-mercados.twb" if not L.en else "vasco-markets-pricing.twb"
        saida = gerar(AQUI / nome, list(F), pns, locale="en_US" if L.en else "pt_BR")
        print("gravado:", saida)


if __name__ == "__main__":
    main()
