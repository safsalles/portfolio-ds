"""Gera o painel de open to buy no Tableau, em português e em inglês: as mesmas cinco páginas e números do Power BI.

Passos por idioma: dados (.xlsx) a partir de data/painel_*.csv, fundos das páginas em Pillow e o .twb.
Filtros (categoria, mês, preço e estimativa) são parâmetros: valem para o painel todo, e os títulos acompanham.
Uso: python src/rodar_tudo.py  e depois  python tableau/gerar_tableau.py [pt] [en]   (com o Tableau fechado)
"""
import hashlib
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
PORTFOLIO = RAIZ.parents[1]
sys.path.insert(0, str(PORTFOLIO / "auxiliar" / "padrao-paineis" / "tableau"))
sys.path.insert(0, str(RAIZ))
import gerar_pbip as pbi  # noqa: E402
import traduzir_en as traducao  # noqa: E402
from vasco_fundo import CINZA_TXT, PRETO, Marca, Pagina, menu_caixas  # noqa: E402
from vasco_twb import (CINZA_CLARO, CINZA_MED, VERMELHO, Calc, Col, Eixo, Filtro, Fonte, Painel, Parametro,  # noqa: E402
                       Planilha, gerar, kpi)

LOGO = pbi.MARCA
S_, R, I = "string", "real", "integer"
CINZA = CINZA_CLARO
COMPRADO, FALTA, ACIMA = "Comprado", "Falta comprar", "Acima do orçamento"


class Idioma:
    def __init__(self, cod):
        self.cod, self.en = cod, cod == "en"
        self.xlsx = AQUI / f"dados-{cod}.xlsx"
        self.fundos = AQUI / f"fundos-{cod}"
        self.twb = AQUI / ("vasco-markets-open-to-buy.twb" if self.en else "vasco-mercados-open-to-buy.twb")
        self.prefixo = "otb_en_" if self.en else "otb_"
        self.sep = "." if self.en else ","
        self.todas, self.tres = self.t("Todas", "All"), self.t("Os 3 meses", "All 3 months")

    def t(self, pt, en):
        return en if self.en else pt

    def x(self, s):
        """Texto de tela que já existe no painel Power BI: em inglês usa a mesma tradução dele."""
        return traducao.texto(s).strip("\u00a0") if self.en else s

    def dado(self, s):
        return traducao.DADOS.get(s, s) if self.en else s

    def num(self, v, casas=1):
        s = f"{v:,.{casas}f}"
        return s if self.en else s.replace(",", "x").replace(".", ",").replace("x", ".")

    def pct(self, v, casas=1):
        return self.num(v * 100, casas) + "%"


# ---------------------------------------------------------------- dados
def tabela(nome):
    return pd.read_csv(RAIZ / "data" / f"painel_{nome}.csv")


def preparar(L):
    """As quatro abas do .xlsx. O cálculo já vem pronto dos CSV; aqui só muda o formato."""
    cat = tabela("dim_departamento").set_index("dept_id")["categoria"]

    c = tabela("categoria").merge(tabela("dim_mes"), on="mes_chegada")
    c["ordem_mes"] = c["mes_chegada"].rank(method="dense").astype(int)
    usado = c[["comprado", "orcamento"]].min(axis=1)
    partes = {COMPRADO: usado, FALTA: (c["orcamento"] - c["comprado"]).clip(lower=0),
              ACIMA: (c["comprado"] - c["orcamento"]).clip(lower=0)}
    blocos = []
    for k, (parte, valor) in enumerate(partes.items(), 1):
        b = pd.DataFrame({"categoria": c["dept_id"].map(cat), "departamento": c["dept_id"], "mes": c["rotulo"].map(L.dado),
                          "mes_nome": c["nome"].map(L.dado), "ordem_mes": c["ordem_mes"], "parte": L.x(parte),
                          "ordem_parte": k, "valor": valor})
        for col in ("orcamento", "comprado", "vendas_previstas"):   # só na 1ª parte, para a soma não triplicar
            b[col] = c[col] if k == 1 else 0.0
        blocos.append(b if k == 1 else b[valor > 0])   # linha zerada desenharia um fio colorido na barra
    compra = pd.concat(blocos, ignore_index=True)

    s = tabela("serie")
    per = pd.to_datetime(s["mes"])
    s["rot"] = [f"{L.dado(r.strip(chr(160)))}{L.t('/', ' ')}{m:%y}" for r, m in zip(s["rotulo"], per)]
    serie = pd.DataFrame({"categoria": s["dept_id"].map(cat), "departamento": s["dept_id"], "mes": s["rot"],
                          "ordem": s["mes"].rank(method="dense").astype(int), "real": s["real"], "previsto": s["previsto"],
                          "erro_abs": (s["real"] - s["previsto"]).abs(), "conferida": s["real"].notna().astype(int),
                          "alerta": s["alerta"]})

    v = tabela("cenarios")
    medidas = ["vendas_previstas", "receita", "margem", "orcamento"]
    v = v.groupby(["dept_id", "estimativa", "preco", "ordem"], as_index=False)[medidas].sum()
    v.insert(0, "categoria", v["dept_id"].map(cat))
    v["estimativa"], v["preco"] = v["estimativa"].map(L.dado), v["preco"].map(L.dado)
    cenarios = v.rename(columns={"dept_id": "departamento"})

    d, m, h = tabela("dim_metodo"), tabela("metodos"), tabela("horizonte")
    fixos = []
    for i, r in enumerate(d.itertuples(), 1):
        nome = L.dado(r.nome)
        fixos.append(("erro", nome, i, r.grupo, r.erro, L.pct(r.erro)))
        fixos.append(("capital", nome, i, r.grupo, r.capital / 1000, L.num(r.capital / 1000, 0) + (" *" if r.sem_atingir else "")))
    for i, (dep, b) in enumerate(m.groupby("dept_id"), 1):
        pares = (("Escolhido", b.loc[b["modelo"] == pbi.ESCOLHIDO, "wape"].min()), ("Melhor ML", b.loc[b["tipo"] == "ml", "wape"].min()))
        for nome, w in pares:
            fixos.append(("departamento", dep, i, L.x(nome), w, L.pct(w)))
    for r in h[h["modelo"] == pbi.ESCOLHIDO].itertuples():
        fixos.append(("antecedencia", L.dado(r.rotulo), r.h, "", r.wape, L.pct(r.wape)))
    fixos = pd.DataFrame(fixos, columns=["bloco", "item", "ordem", "serie", "valor", "rotulo"])
    fixos["serie"] = fixos["serie"].replace("", "-")
    fixos["ordem_serie"] = (fixos["serie"] == L.x("Melhor ML")).astype(int)   # escolhido antes do ML, nos dois idiomas
    return {"compra": compra, "serie": serie, "cenarios": cenarios, "fixos": fixos}


def preparar_meses(L):
    """Rótulos da série, em ordem: "mai/15" ou "May 15"."""
    return list(preparar(L)["serie"].sort_values("ordem")["mes"].unique())


def gravar_xlsx(caminho, abas):
    """Só regrava se o conteúdo mudou, para o Tableau reaproveitar a extração."""
    marca_ = hashlib.sha256("".join(df.to_csv(index=False) for df in abas.values()).encode()).hexdigest()
    selo = caminho.with_suffix(".sha256")
    if not (caminho.exists() and selo.exists() and selo.read_text() == marca_):
        with pd.ExcelWriter(caminho) as xl:
            for nome, df in abas.items():
                df.to_excel(xl, sheet_name=nome, index=False)
        selo.write_text(marca_)


# ---------------------------------------------------------------- texto dentro das fórmulas do Tableau
def decimal(e, casas, sep):
    """Número sem sinal com casas fixas, como texto: 4,92. O STR do Tableau corta o zero final e não troca o ponto."""
    n = f"INT(ROUND(ABS({e}) * {10 ** casas}))"
    if not casas:
        return f"STR({n})"
    p = 10 ** casas
    return f'STR(INT({n} / {p})) + "{sep}" + RIGHT("00" + STR({n} - INT({n} / {p}) * {p}), {casas})'


class Formulas:
    def __init__(self, L):
        self.L = L

    def mi(self, e):
        return f'("{self.L.t("US$ ", "$")}" + {decimal(f"({e}) / 1000000", 2, self.L.sep)} + "{self.L.t(" mi", "M")}")'

    def mil(self, e):
        return f'("{self.L.t("US$ ", "$")}" + {decimal(f"({e}) / 1000", 0, self.L.sep)} + "{self.L.t(" mil", "K")}")'

    def dinheiro(self, e):
        """Milhões acima de 1 milhão, milhares abaixo, sem sinal (a frase diz se sobe ou cai)."""
        return f"(IF ABS({e}) >= 1000000 THEN {self.mi(e)} ELSE {self.mil(e)} END)"

    def pct(self, e, casas=0):
        return f'({decimal(f"({e}) * 100", casas, self.L.sep)} + "%")'


# ---------------------------------------------------------------- parâmetros e fontes
def parametros(L):
    cats = list(dict.fromkeys(tabela("dim_departamento")["categoria"]))
    meses = [L.dado(m) for m in tabela("dim_mes")["rotulo"]]
    est = [L.dado("Principal"), L.dado("Robustez")]
    return {"cat": Parametro(L.x("Categoria"), [L.todas] + cats, L.todas, 1),
            "mes": Parametro(L.t("Mês de chegada", "Arrival month"), meses + [L.tres], meses[0], 2),
            "est": Parametro(L.t("Elasticidade", "Elasticity"), est, est[0], 3),
            "preco": Parametro(L.t("Preço simulado", "Simulated price"), ["+10%", "-10%"], "+10%", 4)}


def texto_calc(nome, legenda, formula):
    return Calc(nome, legenda, formula, S_, "measure")


def fontes(L, P):
    t, F, X = L.t, Formulas(L), L.xlsx
    cat, mes, est, preco = (P[k].ref for k in ("cat", "mes", "est", "preco"))
    ok_cat = f'({cat} = "{L.todas}" OR [categoria] = {cat})'
    ver = Calc("ver", t("Na categoria", "In category"), f'IIF({ok_cat}, "sim", "nao")', S_, "dimension")
    dims = [Col("categoria", S_, legenda=L.x("Categoria")), Col("departamento", S_, legenda=L.x("Departamento"))]
    med = lambda nome, leg, fmt="n#,##0": Col(nome, R, "measure", leg, fmt)
    ordem = lambda nome="ordem": Col(nome, I, "measure")
    out = {}

    # ---------- compra: orçamento, comprado e o que falta
    ok_mes = f'({mes} = "{L.tres}" OR [mes] = {mes})'
    acima = L.x(ACIMA)
    saldo = "(SUM([orcamento]) - SUM([comprado]))"
    pct = "(SUM([comprado]) / SUM([orcamento]))"
    sem_acima = lambda cond: f'{{FIXED : SUM(IIF({cond} AND [parte] <> "{acima}", [valor], 0))}}'
    n = f'COUNTD(IIF([parte] = "{acima}" AND [valor] > 0, [departamento] + [mes], NULL))'
    quem = (f'MAX(IIF([parte] = "{acima}" AND [valor] > 0, [departamento] + "{t(" passou do orçamento de ", " went over budget in ")}" '
            f'+ [mes_nome], NULL))')
    quanto = F.mil(f'SUM(IIF([parte] = "{acima}", [valor], 0))')
    em, varios = t(" em ", " by "), t(" departamentos passaram do orçamento em ", " departments went over budget by ")
    quando = f'IIF({mes} = "{L.tres}", "{t("os 3 meses", "the 3 months")}", MAX([mes_nome]))'
    out["compra"] = Fonte("compra", X, dims + [
        Col("mes", S_, legenda=L.x("Mês")), Col("mes_nome", S_), ordem("ordem_mes"), Col("parte", S_, legenda=t("Situação", "Status")),
        ordem("ordem_parte"), med("valor", t("Valor (US$)", "Amount ($)")), med("orcamento", t("Orçamento (US$)", "Budget ($)")),
        med("comprado", t("Comprado, fictício (US$)", "Bought, simulated ($)")), med("vendas_previstas", t("Venda prevista (un)", "Forecast sales (units)"))],
        calcs=[ver, Calc("ver_mes", t("No mês", "In month"), f'IIF({ok_mes}, "sim", "nao")', S_, "dimension"),
               texto_calc("t_saldo", L.x("Falta comprar"), f'IIF({saldo} < 0, "-", "") + {F.dinheiro(saldo)}'),
               texto_calc("t_orc", t("Orçamento", "Budget"), F.mi("SUM([orcamento])")),
               texto_calc("t_comp", L.x("Comprado (fictício)"), F.mi("SUM([comprado])")),
               texto_calc("t_venda", L.x("Venda prevista"), f'{decimal("SUM([vendas_previstas]) / 1000000", 2, L.sep)} + "{t(" mi un", "M units")}"'),
               texto_calc("t_pct", t("Parte do orçamento", "Share of budget"), f'{F.pct(pct)} + "{t(" do orçamento já comprado", " of the budget already bought")}"'),
               texto_calc("t_topo", t("% do orçamento do mês", "% of the month's budget"),
                          f'{F.pct(pct)} + "{t(" de ", " of ")}" + {decimal("SUM([orcamento]) / 1000000", 2, L.sep)}'),
               texto_calc("t_falta", t("Falta (US$ mi)", "Left ($M)"), F.mi("SUM([valor])")),
               Calc("falta_mil", L.x("Falta (US$ mil)"), f"{saldo} / 1000", formato="n#,##0"),
               Calc("pct_usado", L.x("% comprado"), pct, formato="p0%"),
               texto_calc("sinal", t("Dentro do orçamento", "Within budget"), f'IIF({saldo} < 0, "nao", "sim")'),
               texto_calc("estouro", t("Houve estouro", "Over budget"), f'IIF({n} > 0, "sim", "nao")'),
               Calc("fatia_mes", t("Parte do orçamento do mês", "Share of the month's budget"),
                    f"SUM([valor]) / MIN({sem_acima(ok_cat + ' AND ' + ok_mes)})", formato="p0%"),
               Calc("fatia_tudo", t("Parte do orçamento dos 3 meses", "Share of the 3-month budget"), f"SUM([valor]) / MIN({sem_acima(ok_cat)})", formato="p0%"),
               texto_calc("titulo_resumo", t("Título do resumo", "Summary title"), t(
                   f'IF {saldo} >= 0 THEN "Faltam " + {F.dinheiro(saldo)} + " para comprar nos próximos 3 meses" '
                   f'ELSE "A compra passou " + {F.dinheiro(saldo)} + " do orçamento dos 3 meses" END',
                   f'IF {saldo} >= 0 THEN {F.dinheiro(saldo)} + " left to buy over the next 3 months" '
                   f'ELSE "Purchases are " + {F.dinheiro(saldo)} + " over the 3-month budget" END')),
               texto_calc("titulo_categoria", t("Título da categoria", "Category title"), t(
                   f'IF {saldo} >= 0 THEN "Faltam " + {F.dinheiro(saldo)} + " para fechar " + {quando} '
                   f'ELSE "A compra passou " + {F.dinheiro(saldo)} + " do orçamento (" + {quando} + ")" END',
                   f'IF {saldo} >= 0 THEN {F.dinheiro(saldo)} + " left to buy for " + {quando} '
                   f'ELSE "Purchases are " + {F.dinheiro(saldo)} + " over budget (" + {quando} + ")" END')),
               texto_calc("aviso", t("Aviso de estouro", "Over budget notice"),
                          f'IF {n} = 0 THEN "{t("Nenhum departamento passou do orçamento", "No department went over budget")}" '
                          f'ELSEIF {n} = 1 THEN {quem} + "{em}" + {quanto} ELSE STR({n}) + "{varios}" + {quanto} END')],
        paletas={"parte": {L.x(COMPRADO): PRETO, L.x(FALTA): CINZA, acima: VERMELHO},
                 "sinal": {"sim": PRETO, "nao": VERMELHO}, "estouro": {"sim": VERMELHO, "nao": CINZA_TXT}}, prefixo=L.prefixo)

    # ---------- série: real x previsto e o erro
    erro = "(SUM([erro_abs]) / SUM([real]))"
    alertas = "SUM([alerta])"
    out["serie"] = Fonte("serie", X, dims + [
        Col("mes", S_, legenda=L.x("Mês")), ordem(), med("real", t("Venda real", "Actual sales")), med("previsto", L.x("Previsto")),
        med("erro_abs", t("Erro em unidades", "Error in units")), med("conferida", L.x("Previsões conferidas")), med("alerta", L.x("Alertas"))],
        calcs=[ver, Calc("real_mil", L.x("Real"), "SUM([real]) / 1000", formato="n#,##0"),
               Calc("real_barra", t("Venda real (0 à frente)", "Actual sales (0 ahead)"), "ZN(SUM([real]))", formato="n#,##0"),
               Calc("prev_frente", t("Previsão à frente", "Forward forecast"), "IIF(ISNULL(SUM([real])), SUM([previsto]) / 1000, NULL)", formato="n#,##0"),
               Calc("erro", L.x("Erro da previsão"), erro, formato="p0.0%"),
               texto_calc("com_alerta", t("Mês com alerta", "Month with alert"), f'IIF({alertas} > 0, "sim", "nao")'),
               Calc("meses_alerta", L.x("Meses com alerta"), "COUNTD(IIF([alerta] > 0, [mes], NULL))", formato="n#,##0"),
               texto_calc("titulo", t("Título da confiança", "Accuracy title"),
                          f'"{t("A previsão de 1 mês erra em média ", "The average error of the 1-month forecast is ")}" + {F.pct(erro, 1)}'),
               texto_calc("aviso", t("Aviso da confiança", "Accuracy notice"),
                          f'(IF {alertas} = 0 THEN "{t("Nenhum alerta", "No alerts")}" ELSE STR({alertas}) + IIF({alertas} = 1, '
                          f'"{t(" alerta", " alert")}", "{t(" alertas", " alerts")}") END) + "{t(" em ", " in ")}" + STR(SUM([conferida])) + '
                          f'"{t(" previsões (alerta = erro acima do dobro do normal)", " forecasts (alert = error above twice the usual)")}"')],
        paletas={"com_alerta": {"sim": VERMELHO, "nao": CINZA}}, prefixo=L.prefixo)

    # ---------- cenários de preço
    atual = L.dado("Atual")
    principal = L.dado("Principal")
    no_preco = lambda c, p: f"SUM(IIF([preco] = {p}, [{c}], 0))"
    muda = lambda c: f'({no_preco(c, preco)} - {no_preco(c, chr(34) + atual + chr(34))})'
    var_venda = f'({no_preco("vendas_previstas", preco)} / {no_preco("vendas_previstas", chr(34) + atual + chr(34))} - 1)'
    base = lambda c: f'MIN({{FIXED : SUM(IIF({ok_cat} AND [estimativa] = {est} AND [preco] = "{atual}", [{c}], 0))}})'

    def rotulo(c):
        r = f"(SUM([{c}]) / {base(c)} - 1)"
        return (f'{decimal(f"SUM([{c}]) / 1000000", 2, L.sep)} + IIF(MIN([preco]) = "{atual}", "", " (" + IIF({r} < 0, "-", "+") '
                f'+ {F.pct(r)} + ")")')

    vai = lambda e: f'IIF({e} >= 0, "{t("sobe ", "rises by ")}", "{t("cai ", "falls by ")}")'
    out["cenarios"] = Fonte("cenarios", X, dims + [
        Col("estimativa", S_, legenda=t("Elasticidade", "Elasticity")), Col("preco", S_, legenda=L.x("Preço")), ordem(),
        med("vendas_previstas", t("Venda (un)", "Sales (units)")), med("receita", t("Receita (US$)", "Revenue ($)")),
        med("margem", t("Margem (US$)", "Margin ($)")), med("orcamento", t("Orçamento de compra (US$)", "Purchase budget ($)"))],
        calcs=[ver, Calc("ver_est", t("Na estimativa", "In estimate"), f'IIF([estimativa] = {est}, "sim", "nao")', S_, "dimension"),
               texto_calc("r_vendas", t("Venda e variação", "Sales and change"), rotulo("vendas_previstas")),
               texto_calc("r_receita", t("Receita e variação", "Revenue and change"), rotulo("receita")),
               texto_calc("r_margem", t("Margem e variação", "Margin and change"), rotulo("margem")),
               texto_calc("r_orcamento", t("Orçamento e variação", "Budget and change"), rotulo("orcamento")),
               Calc("muda_margem", t("Mudança na margem (US$ mil)", "Margin change ($K)"), f"{muda('margem')} / 1000", formato="n+#,##0;-#,##0"),
               Calc("muda_compra", t("Mudança no orçamento (US$ mil)", "Budget change ($K)"), f"{muda('orcamento')} / 1000", formato="n+#,##0;-#,##0"),
               texto_calc("t_margem", L.x("Margem prevista"), F.mi(f'SUM(IIF([estimativa] = "{principal}" AND [preco] = "{atual}", [margem], 0))')),
               texto_calc("titulo", t("Título dos cenários", "Scenarios title"),
                          f'"{t("Preço ", "Price ")}" + {preco} + "{t(": a margem ", ": margin ")}" + {vai(muda("margem"))} + {F.dinheiro(muda("margem"))}'),
               texto_calc("aviso", t("Aviso dos cenários", "Scenarios notice"),
                          f'"{t("O orçamento de compra ", "The purchase budget ")}" + {vai(muda("orcamento"))} + {F.dinheiro(muda("orcamento"))} + '
                          f'"{t(" e a venda ", " and sales volume ")}" + {vai(var_venda)} + {F.pct(var_venda, 1)} + "{t(" em unidades", "")}"')],
        paletas={"preco": {atual: PRETO, "-10%": CINZA, "+10%": CINZA}}, prefixo=L.prefixo)

    out["fixos"] = Fonte("fixos", X, [
        Col("bloco", S_), Col("item", S_, legenda=t("Item", "Item")), ordem(), ordem("ordem_serie"), Col("serie", S_, legenda=t("Grupo", "Group")),
        Col("valor", R, "measure", t("Valor", "Value"), "n#,##0.000"), Col("rotulo", S_, legenda=t("Valor exibido", "Label"))],
        paletas={"serie": {"escolhido": PRETO, "ml": CINZA_MED, "estatistico": CINZA, L.x("Escolhido"): PRETO, L.x("Melhor ML"): CINZA_MED}},
        prefixo=L.prefixo)
    return out


# ---------------------------------------------------------------- desenho das páginas
class Folha(Pagina):
    """Página do padrão com as letras no tamanho aprovado no Power BI."""

    def cartao(self, x0, y0, x1, y1, titulo=None, sub=None, cor="white"):
        super().cartao(x0, y0, x1, y1, cor=cor)
        if titulo:
            self.texto(x0 + 16, y0 + 12, titulo, 19, "g")

    def legenda(self, x, y, itens, tam=14.5):
        """Quadradinho e nome, da esquerda para a direita."""
        for cor, nome in itens:
            self.d.rectangle([int(v * 2) for v in (x, y + 4, x + 9, y + 13)], fill=cor)
            self.texto(x + 15, y, nome, tam, "r", CINZA_TXT)
            x += 15 + self.largura(nome, tam) + 22

    def coluna(self, destaque, rotulos):
        """Cartão branco do número principal e cartão preto com os outros três."""
        self.cartao(24, 160, 312, 340)
        self.texto(44, 178, destaque, 17, "r", CINZA_TXT)
        self.cartao(24, 356, 312, 740, cor=PRETO)
        for k, r in enumerate(rotulos):
            self.texto(44, 378 + 126 * k, r, 17, "r", CINZA)
            if k:
                self.linha(44, 362 + 126 * k, 292, CINZA_TXT)


def texto_do_pbi(pagina, nome):
    """Parágrafos de uma caixa de texto do Power BI, para os dois painéis dizerem o mesmo."""
    v = next(v for v in pagina.visuais if v["name"].endswith(nome) and v["visual"]["visualType"] == "textbox"
             and "general" in v["visual"]["objects"] and len(v["visual"]["objects"]["general"][0]["properties"]["paragraphs"]) > 1)
    ps = ["".join(r["value"] for r in q["textRuns"]).strip() for q in v["visual"]["objects"]["general"][0]["properties"]["paragraphs"]]
    return [q for q in ps if q]


def paginas(L, F, P):
    t, x = L.t, L.x
    MENU = [(k, x(nome)) for k, nome in (("resumo", "Resumo"), ("categoria", "Categoria"), ("cenarios", "Cenários"),
                                         ("confianca", "Confiança"), ("metodos", "Métodos"))]
    nomes, out = dict(MENU), []
    c, s, v, f = F["compra"], F["serie"], F["cenarios"], F["fixos"]
    ver = lambda fonte: Filtro(fonte.d("ver"), ["sim"])
    no_mes = Filtro(c.d("ver_mes"), ["sim"])
    TOPO_TIT, TOPO_AV = (18, 80, 1060, 120), (18, 120, 1060, 150)

    def nova(chave, nota=""):
        i = [k for k, _ in MENU].index(chave)
        prox = t("Voltar ao resumo", "Back to summary") if i == len(MENU) - 1 else f"{t('Próximo', 'Next')}: {MENU[i + 1][1]}"
        marca = Marca(x("Vasco Mercados"), LOGO, x(traducao.RODAPE + nota), x_menu=700, tam_menu=16, tam_rodape=12)
        return Folha(chave, marca, MENU, proximo=prox + " »")

    rot_mes = preparar_meses(L)

    def meses_no_fundo(p, x0, x1, y, nomes, tam):
        """Nomes sob as colunas, na horizontal: o Tableau deitaria 15 meses neste espaço."""
        for k, nome in enumerate(nomes):
            if k and nome[-2:] == nomes[k - 1][-2:]:   # o ano só no primeiro mês e na virada
                nome = nome[:-3]
            p.texto(x0 + (x1 - x0) * (k + 0.5) / len(nomes), y, nome, tam, "r", CINZA_TXT, "mm")

    def painel(p):
        return Painel(p.chave, nomes[p.chave], p.salvar(L.fundos))

    def fim(pn):
        for (k, _), ret in zip(MENU, menu_caixas(MENU, 700)):
            if k != pn.chave:
                pn.botao(k, ret)
        i = [k for k, _ in MENU].index(pn.chave)
        pn.botao(MENU[(i + 1) % len(MENU)][0], (1190, 762, 1390, 792))
        out.append(pn)

    def frase(pn, nome, campo, ret, tam, filtros, cor=PRETO, fundo="#e3dfdb", cor_campo=None, letra="Trebuchet MS"):
        pn.planilha(kpi(f"{pn.titulo}: {nome}", campo.fonte, campo, tam, cor, fundo, filtros, letra, alinha="left", cor_campo=cor_campo), ret)

    def topo(pn, titulo, aviso, filtros, cor_campo=None):
        frase(pn, t("título", "title"), titulo, TOPO_TIT, 21, filtros, letra="Georgia")
        frase(pn, t("aviso", "notice"), aviso, TOPO_AV, 13, filtros, cor=CINZA_TXT, cor_campo=cor_campo)

    def numeros(pn, destaque, outros, filtros, texto=None, barra=None):
        """Números da coluna da esquerda. outros: [(campo, filtros)]."""
        frase(pn, t("número 0", "number 0"), destaque, (38, 200, 304, 256), 32, filtros, fundo="#ffffff")
        if barra:
            pn.planilha(Planilha(f"{pn.titulo}: {t('progresso', 'progress')}", c, colunas=[barra], cor_campo=c.d("parte"),
                                 filtros=filtros + [Filtro(c.d("parte"), [x(COMPRADO), x(FALTA)])], ordem=(c.d("parte"), c.minimo("ordem_parte"), "DESC"),
                                 eixos=[Eixo(barra, "cols", mostrar=False, minimo=0, maximo=1)]), (40, 262, 298, 296))
            frase(pn, t("parte comprada", "share bought"), texto, (38, 302, 304, 332), 12, filtros, cor=CINZA_TXT, fundo="#ffffff")
        for k, (campo, fl) in enumerate(outros):
            frase(pn, f"{t('número', 'number')} {k + 1}", campo, (38, 400 + 126 * k, 304, 450 + 126 * k), 25, fl, cor="#ffffff", fundo=PRETO)

    def barras(nome, fonte, linha, medida, cor=CINZA, texto=None, cor_campo=None, filtros=(), ordem=None, larg=100, minimo=0, **kw):
        return Planilha(nome, fonte, linhas=[linha], colunas=[medida], cor=None if cor_campo else cor, cor_campo=cor_campo,
                        texto=texto, rotulos=texto is not None, todos_rotulos=True, filtros=list(filtros), ordem=ordem,
                        eixos=[Eixo(medida, "cols", mostrar=False, minimo=minimo)], larg_cab=[larg], fonte_rot=12, fonte_cab=12, **kw)

    def colunas(nome, fonte, dim, medida, ordem, cor=CINZA, texto=None, cor_campo=None, filtros=(), tam=11, **kw):
        return Planilha(nome, fonte, linhas=[medida], colunas=[dim], cor=None if cor_campo else cor, cor_campo=cor_campo,
                        texto=texto, rotulos=texto is not None, todos_rotulos=True, filtros=list(filtros), ordem=ordem,
                        eixos=[Eixo(medida, "rows", mostrar=False, minimo=0)], fonte_rot=tam, fonte_cab=tam, **kw)

    def numeros_ao_lado(nome, fonte, linha, campo, ordem, filtros, cor_campo=None):
        return Planilha(nome, fonte, linhas=[linha], marca="Text", texto=campo, cor_campo=cor_campo, cor_rot=None if cor_campo else PRETO,
                        filtros=list(filtros), ordem=ordem, fonte_rot=12, cabecalho=False, alinha="right")

    PARTES = [(PRETO, x(COMPRADO)), (CINZA, x(FALTA)), (VERMELHO, x(ACIMA))]

    def comprado_e_falta(p, pn, dim, y1, filtros, so_desenho):
        """Barras comprado x falta x acima, com o saldo e o % em colunas ao lado."""
        if so_desenho:
            p.cartao(328, 160, 1380, y1, x("Quanto já comprei e quanto falta, por " + ("categoria" if dim == "categoria" else "departamento")))
            p.legenda(880, 174, PARTES)
            p.texto(1238, 206, x("Falta (US$ mil)"), 14, "r", CINZA_TXT, "ra")
            p.texto(1360, 206, x("% comprado"), 14, "r", CINZA_TXT, "ra")
            return
        ordem, d = (c.d(dim), c.soma("orcamento"), "DESC"), c.d(dim)
        ret = lambda a, b: (a, 226, b, y1 - 8)
        pn.planilha(barras(f"{pn.titulo}: {t('comprado e falta', 'bought and left')}", c, d, c.soma("valor"), cor_campo=c.d("parte"), filtros=filtros,
                           ordem=[ordem, (c.d("parte"), c.minimo("ordem_parte"), "DESC")], larg=110), ret(338, 1120))
        pn.planilha(numeros_ao_lado(f"{pn.titulo}: {t('falta', 'left')}", c, d, c.calc("falta_mil"), ordem, filtros, c.texto("sinal")), ret(1120, 1245))
        pn.planilha(numeros_ao_lado(f"{pn.titulo}: {t('percentual', 'share')}", c, d, c.calc("pct_usado"), ordem, filtros, c.texto("sinal")), ret(1245, 1367))

    def por_mes(p, pn, caixa, so_desenho):
        """Uma coluna por mês, com a frase "90% de 3,04" em cima. Não obedece ao filtro de mês."""
        x0, y0, x1, y1 = caixa
        if so_desenho:
            p.cartao(*caixa, x("Comprado por mês (US$ mi)"))
            return
        ordem, m = (c.d("mes"), c.minimo("ordem_mes"), "ASC"), c.d("mes")
        pn.planilha(Planilha(f"{pn.titulo}: {t('topo dos meses', 'month labels')}", c, colunas=[m], marca="Text", texto=c.texto("t_topo"), filtros=[ver(c)],
                             ordem=ordem, fonte_rot=11, cabecalho=False), (x0 + 12, y0 + 42, x1 - 12, y0 + 68))
        pn.planilha(colunas(f"{pn.titulo}: {t('meses', 'months')}", c, m, c.soma("valor"), [ordem, (c.d("parte"), c.minimo("ordem_parte"), "DESC")],
                            cor_campo=c.d("parte"), filtros=[ver(c)], tam=12), (x0 + 12, y0 + 68, x1 - 12, y1 - 6))

    # ---------- 1. Resumo
    p = nova("resumo")
    p.coluna(x("Falta comprar"), [x("Orçamento dos 3 meses"), x("Comprado (fictício)"), x("Margem prevista")])
    comprado_e_falta(p, None, "categoria", 394, None, True)
    por_mes(p, None, (328, 410, 770, 740), True)
    p.cartao(786, 410, 1380, 740, x("Onde falta comprar, por departamento"))
    pn = painel(p)
    topo(pn, c.texto("titulo_resumo"), c.texto("aviso"), [ver(c)], c.texto("estouro"))
    numeros(pn, c.texto("t_saldo"), [(c.texto("t_orc"), [ver(c)]), (c.texto("t_comp"), [ver(c)]), (v.texto("t_margem"), [ver(v)])], [ver(c)],
            c.texto("t_pct"), c.calc("fatia_tudo"))
    comprado_e_falta(p, pn, "categoria", 394, [ver(c)], False)
    por_mes(p, pn, (328, 410, 770, 740), False)
    dep = c.d("departamento")
    pn.planilha(barras(f"{pn.titulo}: {t('onde falta', 'where')}", c, dep, c.soma("valor"), texto=c.texto("t_falta"),
                       filtros=[ver(c), Filtro(c.d("parte"), [x(FALTA)])], ordem=(dep, c.soma("valor"), "DESC"), larg=110), (798, 456, 1368, 734))
    pn.parametro(P["cat"], (1210, 88, 1380, 138))
    fim(pn)

    # ---------- 2. Categoria
    p = nova("categoria")
    p.coluna(x("Falta comprar"), [t("Orçamento", "Budget"), x("Comprado (fictício)"), x("Venda prevista")])
    comprado_e_falta(p, None, "departamento", 452, None, True)
    ini, ult = pbi.periodo_da_serie()
    p.cartao(328, 468, 1010, 740, x(f"Venda de {ini} a {ult}, em mil unidades"))
    p.legenda(830, 482, [(CINZA, x("Real")), (PRETO, x("Previsto"))])
    meses_no_fundo(p, 338, 1000, 724, rot_mes, 14)
    por_mes(p, None, (1026, 468, 1380, 740), True)
    pn = painel(p)
    fl = [ver(c), no_mes]
    topo(pn, c.texto("titulo_categoria"), c.texto("aviso"), fl, c.texto("estouro"))
    numeros(pn, c.texto("t_saldo"), [(c.texto("t_orc"), fl), (c.texto("t_comp"), fl), (c.texto("t_venda"), fl)], fl, c.texto("t_pct"), c.calc("fatia_mes"))
    comprado_e_falta(p, pn, "departamento", 452, fl, False)
    m, ordem = s.d("mes"), (s.d("mes"), s.minimo("ordem"), "ASC")
    combo = colunas(f"{pn.titulo}: {t('real e previsto', 'actual and forecast')}", s, m, s.calc("real_barra"), ordem, filtros=[ver(s)], tam=10, cabecalho=False,
                    camada2={"campo": s.soma("previsto"), "marca": "Line", "cor": PRETO, "espessura": "1.4", "escopo": "rows",
                             "texto": s.calc("prev_frente")})
    pn.planilha(combo, (338, 516, 1000, 690))
    pn.planilha(Planilha(f"{pn.titulo}: {t('venda real', 'actual sales')}", s, colunas=[m], marca="Text", texto=s.calc("real_mil"), filtros=[ver(s)],
                         ordem=ordem, fonte_rot=10, cabecalho=False, cor_rot=CINZA_TXT), (338, 690, 1000, 714))
    por_mes(p, pn, (1026, 468, 1380, 740), False)
    pn.parametro(P["cat"], (1080, 88, 1225, 138))
    pn.parametro(P["mes"], (1235, 88, 1380, 138))
    fim(pn)

    # ---------- 3. Cenários
    p = nova("cenarios", " O cenário supõe que a concorrência não reage.")
    altos = (("vendas_previstas", "r_vendas", "Venda (mi de unidades)"), ("receita", "r_receita", "Receita (US$ mi)"),
             ("margem", "r_margem", "Margem (US$ mi)"), ("orcamento", "r_orcamento", "Orçamento de compra (US$ mi)"))
    for k, (_, _, tit) in enumerate(altos):
        p.cartao(24 + 343 * k, 160, 351 + 343 * k, 426, x(tit))
    p.texto(24, 446, x("O que muda em cada departamento com o preço"), 19, "g")
    p.texto(1380, 450, x("Robustez: elasticidade medida só nas semanas com 5 unidades ou mais."), 13.5, "r", CINZA_TXT, "ra")
    baixos = (("muda_margem", "Margem, contra o preço atual (US$ mil)"), ("muda_compra", "Orçamento de compra, contra o preço atual (US$ mil)"))
    for k, (_, tit) in enumerate(baixos):
        p.cartao(24 + 686 * k, 486, 694 + 686 * k, 740, x(tit))
    pn = painel(p)
    fl = [ver(v), Filtro(v.d("ver_est"), ["sim"])]
    topo(pn, v.texto("titulo"), v.texto("aviso"), fl)
    for k, (med, rot, _) in enumerate(altos):
        pn.planilha(colunas(f"{pn.titulo}: {t('alto', 'top')} {k + 1}", v, v.d("preco"), v.soma(med), (v.d("preco"), v.minimo("ordem"), "ASC"),
                            texto=v.texto(rot), cor_campo=v.d("preco"), filtros=fl), (34 + 343 * k, 204, 341 + 343 * k, 420))
    for k, (med, _) in enumerate(baixos):
        pn.planilha(barras(f"{pn.titulo}: {t('baixo', 'bottom')} {k + 1}", v, v.d("departamento"), v.calc(med), PRETO, texto=v.calc(med),
                           filtros=fl, larg=110, minimo=None), (34 + 686 * k, 526, 684 + 686 * k, 734))
    pn.parametro(P["cat"], (1080, 88, 1225, 138))
    pn.parametro(P["est"], (1235, 88, 1380, 138))
    pn.parametro(P["preco"], (520, 432, 660, 480))
    fim(pn)

    # ---------- 4. Confiança
    p = nova("confianca")
    p.coluna(x("Erro médio"), [x("Previsões conferidas"), x("Alertas de erro alto"), x("Meses com alerta")])
    p.texto_quebrado(44, 268, x("Previsão feita 1 mês antes, comparada com a venda dos últimos 12 meses."), 250, 14, "r", CINZA_TXT, 1.3)
    p.cartao(328, 160, 1380, 452, x("Quanto a previsão erra em cada departamento"))
    p.texto(1360, 206, x("Alertas"), 14, "r", CINZA_TXT, "ra")
    p.cartao(328, 468, 800, 740, x("Erro por mês (vermelho: mês com alerta)"))
    meses_no_fundo(p, 338, 790, 724, rot_mes[:12], 13)
    p.cartao(816, 468, 1096, 740, x("Erro por antecedência"))
    p.cartao(1112, 468, 1380, 740, x("Premissas"))
    p.texto_quebrado(1128, 510, "\n".join(x(q) for q in texto_do_pbi(pbi.pagina_confianca(), "prem")), 240, 14, "r", PRETO, 1.3)
    pn = painel(p)
    fl = [ver(s)]
    topo(pn, s.texto("titulo"), s.texto("aviso"), fl)
    numeros(pn, s.calc("erro"), [(s.soma("conferida"), fl), (s.soma("alerta"), fl), (s.calc("meses_alerta"), fl)], fl)
    dep = s.d("departamento")
    ordem = (dep, s.calc("erro"), "DESC")
    pn.planilha(barras(f"{pn.titulo}: {t('departamentos', 'departments')}", s, dep, s.calc("erro"), PRETO, texto=s.calc("erro"), filtros=fl, ordem=ordem,
                       larg=110), (338, 226, 1245, 444))
    pn.planilha(numeros_ao_lado(f"{pn.titulo}: {t('alertas', 'alerts')}", s, dep, s.soma("alerta"), ordem, fl), (1245, 226, 1367, 444))
    com_real = Filtro(s.d("conferida", True), [1])
    pn.planilha(colunas(f"{pn.titulo}: {t('erro por mês', 'error by month')}", s, s.d("mes"), s.calc("erro"), (s.d("mes"), s.minimo("ordem"), "ASC"),
                        texto=s.calc("erro"), cor_campo=s.texto("com_alerta"), filtros=fl + [com_real], tam=9, cabecalho=False), (338, 512, 790, 714))
    pn.planilha(colunas(f"{pn.titulo}: {t('antecedência', 'lead')}", f, f.d("item"), f.soma("valor"), (f.d("item"), f.minimo("ordem"), "ASC"), PRETO,
                        texto=f.d("rotulo"), filtros=[Filtro(f.d("bloco"), ["antecedencia"])]), (826, 512, 1086, 734))
    pn.parametro(P["cat"], (1210, 88, 1380, 138))
    fim(pn)

    # ---------- 5. Métodos (sem filtro: título e nomes vão no fundo)
    d = tabela("dim_metodo").set_index("modelo")
    ml, esc = d[d["grupo"] == "ml"], d.loc[pbi.ESCOLHIDO]
    assert ml["erro"].min() > esc["erro"], "o ML passou a errar menos: rever o título da página Métodos"
    mais = sorted(ml["capital"] / esc["capital"] - 1)
    p = nova("metodos")
    p.texto(24, 84, t("Testamos machine learning, e o método simples errou menos", "We tested machine learning, and the simple method was more accurate"), 28, "g")
    p.texto(24, 124, t(
        f"Os dois de machine learning erram {L.pct(ml['erro'].min())} e {L.pct(ml['erro'].max())}, contra {L.pct(esc['erro'])} do escolhido, e prendem de "
        f"{L.pct(mais[0], 0)} a {L.pct(mais[-1], 0)} mais capital em estoque",
        f"The two machine learning models miss by {L.pct(ml['erro'].min())} and {L.pct(ml['erro'].max())}, against {L.pct(esc['erro'])} for the chosen one, "
        f"and tie up {L.pct(mais[0], 0)} to {L.pct(mais[-1], 0)} more capital in stock"), 17.5, "r", CINZA_TXT)
    p.cartao(24, 160, 694, 470, x("Erro da previsão"))
    p.legenda(40, 202, [(PRETO, x("Escolhido")), (CINZA_MED, "Machine learning"), (CINZA, x("Outros métodos estatísticos"))])
    p.cartao(710, 160, 1380, 470, x("Capital médio em estoque (US$ mil)"))
    p.texto(726, 202, x("* Não atende 98% da demanda em 1 departamento"), 14.5, "r", CINZA_TXT)
    p.cartao(24, 486, 830, 740, x("Erro em cada departamento"))
    p.legenda(590, 500, [(PRETO, x("Escolhido")), (CINZA_MED, x("Melhor ML"))])
    deps = sorted(tabela("metodos")["dept_id"].unique())
    for k, nome in enumerate(deps):
        p.texto(34 + (820 - 34) * (k + 0.5) / len(deps), 724, nome, 14, "r", CINZA_TXT, "mm")
    p.cartao(846, 486, 1380, 740, x("Por que ficamos com o método simples"))
    p.texto_quebrado(862, 528, "\n".join(x(q) for q in texto_do_pbi(pbi.pagina_metodos(), "pq")), 500, 14.5, "r", PRETO, 1.3)
    pn = painel(p)
    bl = lambda b: [Filtro(f.d("bloco"), [b])]
    item, ordem = f.d("item"), (f.d("item"), f.minimo("ordem"), "ASC")
    for k, b in enumerate(("erro", "capital")):
        pn.planilha(barras(f"{pn.titulo}: {t('gráfico', 'chart')} {k + 1}", f, item, f.soma("valor"), texto=f.d("rotulo"), cor_campo=f.d("serie"), filtros=bl(b),
                           ordem=ordem, larg=200), (34 + 686 * k, 230, 684 + 686 * k, 464))
    g = Planilha(f"{pn.titulo}: {t('departamentos', 'departments')}", f, linhas=[f.soma("valor")], colunas=[item, f.d("serie")], cor_campo=f.d("serie"),
                 texto=f.d("rotulo"), rotulos=True, todos_rotulos=True, filtros=bl("departamento"), ordem=[ordem, (f.d("serie"), f.minimo("ordem_serie"), "ASC")], cabecalho=False, fonte_rot=10,
                 eixos=[Eixo(f.soma("valor"), "rows", mostrar=False, minimo=0)])
    pn.planilha(g, (34, 528, 820, 712))
    fim(pn)
    return out


def sem_caminho_pessoal(twb):
    """Para versionar: planilha e fundos com caminho relativo ao .twb; extração num caminho genérico, que o Tableau
    recria ao abrir (pergunta uma vez por fonte)."""
    from vasco_twb import EXTRACOES
    texto = twb.read_text(encoding="utf-8")
    texto = texto.replace(twb.parent.resolve().as_posix() + "/", "")
    texto = texto.replace(EXTRACOES.as_posix() + "/", "C:/extracao-a-recriar/")
    assert Path.home().as_posix() not in texto, "sobrou caminho pessoal no .twb"
    twb.write_text(texto, encoding="utf-8")


def montar(L):
    gravar_xlsx(L.xlsx, preparar(L))
    P = parametros(L)
    F = fontes(L, P)
    return gerar(L.twb, list(F.values()), paginas(L, F, P), locale="en_US" if L.en else "pt_BR", parametro=list(P.values()))


def main():
    for cod in [a for a in sys.argv[1:] if not a.startswith("--")] or ["pt", "en"]:
        L = Idioma(cod)
        print("gravado:", montar(L))
        if "--publicar" in sys.argv:
            sem_caminho_pessoal(L.twb)


if __name__ == "__main__":
    main()
