"""Gera o painel Vasco Mercados no Tableau (tableau/vasco-mercados.twb), com as mesmas 6 páginas do painel Power BI.

Passos:
  1. tabelas do painel em tableau/dados.xlsx, a partir dos CSVs da Olist (data/raw) e das saídas do src/rodar_tudo.py
  2. fundo de cada página em tableau/fundos/ (topo, pergunta, cartões, textos fixos), desenhado em Pillow
  3. pasta de trabalho com gráficos, tabelas, números e filtros por cima dos fundos

Uso: python tableau/gerar_tableau.py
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

XLSX = AQUI / "dados.xlsx"
FUNDOS = AQUI / "fundos"
MARCA = Marca("Vasco Mercados", PORTFOLIO / "auxiliar" / "marca-vasco" / "saida" / "mercados" / "logo-512.png",
              "Empresa fictícia. Dados públicos da Olist, jan/2017 a ago/2018.", x_menu=520)
MENU = [("inicio", "Início"), ("receita", "Receita"), ("preco", "Preço"), ("sensibilidade", "Sensibilidade"),
        ("produtos", "Produtos"), ("limites", "Limites")]
GRUPO_CURTO = {"Vigiar concorrência": "Vigiar", "Promoção rende menos": "Promoção rende menos",
               "Sem evidência de sensibilidade": "Sem evidência"}
CINZA = "#8A8683"


def br(v, casas=2):
    return f"{v:,.{casas}f}".replace(",", "x").replace(".", ",").replace("x", ".")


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
    g["receita_txt"] = g["receita"].map(lambda v: "R$ " + br(v, 0))
    g["el_txt"] = g["elasticidade"].map(br)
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
    pr["receita_txt"] = pr["receita"].map(lambda v: "R$ " + br(v))
    pr["pedidos_txt"] = pr["pedidos"].astype(int).astype(str)
    pr["meses_txt"] = pr["meses_venda"].astype(int).astype(str)
    pr["el_txt"] = pr["elasticidade"].map(br)
    pr = pr[["lista", "produto", "categoria", "receita", "receita_txt", "pedidos_txt", "meses_txt", "el_txt"]]

    # barras pequenas dos cartões de passo da página Início
    res = json.loads((RAIZ / "data" / "resultados.json").read_text(encoding="utf-8"))
    total = it["receita"].sum()
    mini = []
    reg = it.groupby("regiao")["receita"].sum().sort_values(ascending=False) / total
    for i, (r, v) in enumerate(reg.items()):
        mini.append(("p1", i, r, v, f"{v:.1%}".replace(".", ","), "vermelho" if r == "Sudeste" else "cinza"))
    grp = g.groupby("grupo")["receita"].sum() / total
    for i, (nome, cor) in enumerate((("Promoção rende menos", "preto"), ("Vigiar", "vermelho"),
                                     ("Sem evidência", "cinza"))):
        v = grp[nome]
        mini.append(("p2", i, nome, v, f"{v:.1%}".replace(".", ","), cor))
    sens = res["classificacao_geral"]["a_alta_por_sensibilidade"]
    for i, (k, nome, cor) in enumerate((("inelástica", "Pouco sensíveis", "preto"),
                                        ("indefinida", "Sem conclusão", "claro"), ("elástica", "Sensíveis", "cinza"))):
        mini.append(("p4", i, nome, sens[k], br(sens[k], 0), cor))
    mini = pd.DataFrame(mini, columns=["passo", "ordem", "rotulo", "valor", "valor_txt", "cor"])

    abas = {"itens": it, "categorias": g, "produtos": pr, "passos": mini}
    marca = hashlib.sha256("".join(df.to_csv(index=False) for df in abas.values()).encode()).hexdigest()
    selo = XLSX.with_suffix(".sha256")
    if not (XLSX.exists() and selo.exists() and selo.read_text() == marca):
        with pd.ExcelWriter(XLSX) as xl:
            for nome_aba, df in abas.items():
                df.to_excel(xl, sheet_name=nome_aba, index=False)
        selo.write_text(marca)
    return it, g, pr, mini, res


# ---------------------------------------------------------------- 2. fontes
def fontes():
    R, I, S = "real", "integer", "string"
    it = Fonte("itens", XLSX, [
        Col("order_id", S), Col("mes", S, legenda="Mês"), Col("regiao", S, legenda="Região do cliente"),
        Col("categoria", S, legenda="Categoria"), Col("receita", R, "measure", "Receita", "n#,##0"),
        Col("frete", R, "measure", "Frete", "n#,##0")],
        calcs=[Calc("calc_receita", "Receita total (R$)", "SUM([receita])", formato="n#,##0"),
               Calc("calc_pedidos", "Pedidos", "COUNTD([order_id])", "integer", formato="n#,##0"),
               Calc("calc_ticket", "Ticket médio", "SUM([receita]) / COUNTD([order_id])", formato="n#,##0.00"),
               Calc("calc_frete", "Frete % do preço", "SUM([frete]) / SUM([receita])", formato="p0.0%"),
               Calc("calc_receita_mi", "Receita (R$ milhões)", "SUM([receita]) / 1000000", formato="n#,##0.00")],
        prefixo="mercados_")
    cat = Fonte("categorias", XLSX, [
        Col("categoria", S, legenda="Categoria"), Col("elasticidade", R, "measure", "Elasticidade", "n#,##0.00"),
        Col("ic_inf", R, "measure", "IC 95% inferior", "n#,##0.00"),
        Col("ic_sup", R, "measure", "IC 95% superior", "n#,##0.00"),
        Col("largura", R, "measure", "Largura do intervalo", "n#,##0.00"),
        Col("significativa", S, legenda="Evidência"), Col("grupo", S, legenda="Grupo"),
        Col("receita", R, "measure", "Receita da categoria", "n#,##0"),
        Col("receita_mi", R, "measure", "Receita (R$ mi)", "n#,##0.0"),
        Col("receita_txt", S, legenda="Receita"), Col("el_txt", S, legenda="Elast."),
        Col("linha", I, "measure", "Faixa", "n#,##0")],
        paletas={"significativa": {"Sim": PRETO, "Não": CINZA_CLARO},
                 "grupo": {"Vigiar": VERMELHO, "Promoção rende menos": PRETO, "Sem evidência": CINZA,
                           "Receita menor": CINZA_CLARO}},
        prefixo="mercados_")
    pro = Fonte("produtos", XLSX, [
        Col("lista", S), Col("produto", S, legenda="Produto"), Col("categoria", S, legenda="Categoria"),
        Col("receita", R, "measure", "Receita do produto", "n#,##0.00"), Col("receita_txt", S, legenda="Receita"),
        Col("pedidos_txt", S, legenda="Pedidos"), Col("meses_txt", S, legenda="Meses c/ venda"),
        Col("el_txt", S, legenda="Elast.")], prefixo="mercados_")
    pas = Fonte("passos", XLSX, [
        Col("passo", S), Col("ordem", I, "measure"), Col("rotulo", S, legenda="Rótulo"),
        Col("valor", R, "measure", "Valor", "n#,##0.000"), Col("valor_txt", S, legenda="Valor (texto)"),
        Col("cor", S)],
        paletas={"cor": {"vermelho": VERMELHO, "preto": PRETO, "cinza": CINZA, "claro": CINZA_CLARO}},
        prefixo="mercados_")
    return it, cat, pro, pas, it.copia("rec_")   # cópia: o filtro de região da página Receita não mexe no Início


# ---------------------------------------------------------------- 3. páginas
def botoes_menu(pn):
    for (c, _), (x0, y0, x1, y1) in zip(MENU, menu_caixas(MENU, MARCA.x_menu)):
        if c != pn.chave:
            pn.botao(c, (x0, y0, x1, y1))
    i = [c for c, _ in MENU].index(pn.chave)
    pn.botao(MENU[(i + 1) % len(MENU)][0], (1150, 762, 1390, 792))
    pn.botao("inicio", (0, 0, 300, 72))


def nova(chave, titulo, sub, largura=1350):
    p = Pagina(chave, MARCA, MENU)
    p.titulo(titulo, sub, largura)
    return p


def kpis_receita(pn, it, caixas, prefixo, filtros=lambda: []):
    for k_, calc in enumerate(["calc_receita", "calc_pedidos", "calc_ticket", "calc_frete"]):
        pn.planilha(kpi(f"{prefixo}: {calc}", it, it.calc(calc), filtros=filtros()), caixas[k_])


def paginas(it_df, g, res, F):
    it, cat, pro, pas, it_r = F
    nome = dict(MENU)
    out = []
    caixa = lambda r, topo=58: (r[0] + 10, r[1] + topo, r[2] - 10, r[3] - 10)
    base = res["base"]
    grupos = res["grupo_de_acao"]["grupos"]
    sens = res["classificacao_geral"]["a_alta_por_sensibilidade"]
    pct = lambda v, casas=1: f"{v * 100:.{casas}f}%".replace(".", ",")
    rotulos_kpi = ["Receita total (R$)", "Pedidos", "Ticket médio (R$)", "Frete % do preço"]

    # ---------- Início
    p = nova("inicio", "Onde está a receita da Vasco Mercados e o que fazer com o preço?",
             "Quatro passos, do faturamento até os produtos que pedem atenção.")
    kp = p.faixa_kpi(20, 150, 1380, 240, rotulos_kpi)
    vig = grupos["Vigiar concorrência"]["receita"]
    resto = 1 - res["grupo_de_acao"]["receita_relevantes"]
    passos = [
        ("receita", "Onde está a receita?", pct(base["participacao_regiao"]["Sudeste"]),
         f"no Sudeste; {res['abc']['categorias_a']} categorias fazem {pct(res['abc']['receita_categorias_a'])}.",
         "Receita por região do cliente"),
        ("preco", "Onde o preço pesa?", pct(vig),
         f"da receita em {len(grupos['Vigiar concorrência']['categorias'])} categorias para vigiar a concorrência.",
         f"% da receita total; as outras {base['categorias'] - res['grupo_de_acao']['categorias_relevantes']} "
         f"categorias somam {pct(resto)}"),
        ("sensibilidade", "Quão confiável?", str(res["elasticidade"]["significativas"]),
         f"de {res['elasticidade']['estimadas']} categorias com evidência (preto); cinza = sem evidência.",
         f"Elasticidade das {res['elasticidade']['estimadas']} categorias com volume para estimar; tracejado em -1"),
        ("produtos", "Quais produtos?", br(sum(sens.values()), 0),
         f"produtos A-alta, {pct(res['classificacao_geral']['receita_a_alta'])} da receita.",
         "Produtos A-alta pela sensibilidade da categoria"),
    ]
    larg = (1360 - 3 * 15) / 4
    cartoes = []
    for i, (dest, tit, num, desc, leg) in enumerate(passos):
        x0 = 20 + i * (larg + 15)
        x1 = x0 + larg
        r = (x0, 255, x1, 750)
        p.cartao(*r)
        p.texto(x0 + 20, 272, f"PASSO {i + 1}", 11, "b", VERMELHO)
        p.texto(x0 + 20, 292, tit, 16, "g", PRETO)
        p.texto(x0 + 20, 322, num, 34, "gb", PRETO)
        p.texto_quebrado(x0 + 20, 372, desc, larg - 40, 12.5, "r", CINZA_TXT, 1.3)
        p.texto_quebrado(x0 + 20, 640, leg, larg - 40, 11, "r", CINZA_TXT, 1.3)
        p.botao(x0 + 20, 694, x0 + 110, 728, "Ver »")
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
    botoes_menu(pn)
    out.append(pn)

    # ---------- Receita
    p = nova("receita", "Onde e quando a Vasco Mercados faz receita?",
             f"R$ {br(base['receita'] / 1e6, 1)} milhões em {br(base['pedidos'], 0)} pedidos, de jan/2017 a ago/2018. "
             f"O Sudeste responde por {pct(base['participacao_regiao']['Sudeste'], 0)} da receita e as 10 maiores "
             f"categorias, por {pct(base['top10_categorias'], 0)}.")
    kp = p.faixa_kpi(20, 150, 1040, 240, rotulos_kpi)
    rf = (1055, 150, 1380, 240)
    p.cartao(*rf, "Região do cliente")
    rl, rb = (20, 255, 700, 750), (715, 255, 1380, 750)
    p.cartao(*rl, "Receita por mês", "R$ milhões")
    p.cartao(*rb, "10 categorias com mais receita", "R$ milhões")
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
    botoes_menu(pn)
    out.append(pn)

    # ---------- Preço
    pr_ = grupos["Promoção rende menos"]
    p = nova("preco", "Em quais categorias o preço pesa na venda?",
             f"Das {res['grupo_de_acao']['categorias_relevantes']} categorias que somam "
             f"{pct(res['grupo_de_acao']['receita_relevantes'], 0)} da receita, "
             f"{len(grupos['Vigiar concorrência']['categorias'])} são sensíveis a preço ({pct(vig, 0)} da receita): "
             f"vigiar a concorrência. Outras {len(pr_['categorias'])} respondem pouco a preço "
             f"({pct(pr_['receita'], 0)}): promoção rende menos.")
    rd, rt, rc = (20, 150, 720, 750), (735, 150, 1380, 480), (735, 495, 1380, 750)
    p.cartao(*rd, "Receita x elasticidade das 12 maiores categorias",
             "Vermelho: vigiar a concorrência. Preto: promoção rende menos. Cinza: sem evidência.")
    p.cartao(*rt, "As 12 maiores categorias, por receita")
    p.cartao(*rc, "Como ler")
    lista = lambda gr: ", ".join(grupos[gr]["categorias"][:-1]) + " e " + grupos[gr]["categorias"][-1]
    y = 538
    for cor, txt in ((VERMELHO, f"Vigiar a concorrência: {lista('Vigiar concorrência')}. Vendem muito e a quantidade "
                                "cai mais que proporcionalmente quando o preço sobe. Acompanhe o preço dos concorrentes."),
                     (PRETO, f"Promoção rende menos: {lista('Promoção rende menos')}. Vendem muito e a quantidade "
                             "reage pouco ao preço."),
                     (CINZA, f"Sem evidência: {lista('Sem evidência de sensibilidade')}. A estimativa não é "
                             "conclusiva.")):
        p.d.ellipse([int(v * 2) for v in (755, y + 4, 763, y + 12)], fill=cor)
        y = p.texto_quebrado(773, y, txt, 585, 11.5, "r", PRETO, 1.3) + 2
    p.texto_quebrado(755, y + 4, "Corte: categorias com 3% ou mais da receita. cool_stuff, garden_tools e health_beauty "
                                 "têm intervalo de confiança que inclui -1. Elasticidade observacional mostra "
                                 "associação, não causa.", 605, 11, "r", CINZA_TXT, 1.3)
    pn = Painel("preco", nome["preco"], p.salvar(FUNDOS))
    grandes = lambda: Filtro(cat.d("grupo"), ["Vigiar", "Promoção rende menos", "Sem evidência"])
    disp = Planilha("Preço: receita x elasticidade", cat, linhas=[cat.media("elasticidade")],
                    colunas=[cat.soma("receita_mi")], marca="Circle", cor_campo=cat.d("grupo"),
                    detalhe=[cat.d("categoria")], texto=cat.d("categoria"), rotulos=True, filtros=[grandes()],
                    tamanho="0.6", fonte_rot=9, todos_rotulos=True,
                    eixos=[Eixo(cat.soma("receita_mi"), "cols", titulo="Receita (R$ milhões)", minimo=0),
                           Eixo(cat.media("elasticidade"), "rows", titulo="Elasticidade-preço")],
                    linha_ref=(cat.media("elasticidade"), -1, "-1: venda cai mais que o preço sobe"))
    tab = Planilha("Preço: 12 maiores", cat, linhas=[cat.d("categoria"), cat.d("grupo"), cat.d("receita_txt"),
                                                     cat.d("el_txt")],
                   marca="Text", texto=cat.soma("receita"), filtros=[grandes()], ajuste="fit-width",
                   tabela={"tam": 10, "larg": [200, 160, 130, 70], "ocultar_medida": True},
                   ordem=(cat.d("categoria"), cat.soma("receita"), "DESC"))
    pn.planilha(disp, caixa(rd, 64))
    pn.planilha(tab, caixa(rt, 44))
    botoes_menu(pn)
    out.append(pn)

    # ---------- Sensibilidade
    p = nova("sensibilidade", "Quão confiável é a sensibilidade de cada categoria?",
             "Barra = elasticidade-preço da categoria; traço = intervalo de 95%. À esquerda da linha em -1, a quantidade "
             "cai mais que proporcionalmente quando o preço sobe. Cinza: intervalo inclui zero.")
    r = (20, 170, 1380, 750)
    p.cartao(*r, f"Elasticidade por categoria ({res['elasticidade']['estimadas']} categorias com volume suficiente)",
             "Preto: intervalo de 95% não inclui zero. Cinza: sem evidência. Tracejado vermelho em -1.")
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
    botoes_menu(pn)
    out.append(pn)

    # ---------- Produtos
    p = nova("produtos", "Quais produtos acompanhar de perto?",
             "Os 10 produtos A-alta de maior receita, separados pela sensibilidade a preço da categoria. "
             "A-alta = classe A da curva ABC e venda frequente.")
    ra, rb_ = (20, 150, 692, 560), (708, 150, 1380, 560)
    p.cartao(*ra, "Vigiar a concorrência: categorias sensíveis a preço")
    p.cartao(*rb_, "Promoção rende menos: categorias pouco sensíveis")
    p.cartao(20, 575, 1380, 750, "Como a lista é feita")
    p.texto_quebrado(40, 622,
                     f"Classe A: produtos que, somados do maior para o menor, chegam a 80% da receita. Frequência alta: "
                     f"vendeu em {int(res['classificacao_geral']['corte_meses'])} meses ou mais (quartil superior entre "
                     f"os produtos com venda em 2 meses ou mais). Recorte geral, todas as regiões, jan/2017 a ago/2018.\n"
                     "A sensibilidade é da categoria do produto, não do produto: elástica = elasticidade até -1 e "
                     "significativa; pouco sensível = acima de -1 e significativa. Produtos de categorias sem estimativa "
                     "conclusiva ficam fora das duas listas.", 1320, 12.5, "r", CINZA_TXT, 1.35)
    pn = Painel("produtos", nome["produtos"], p.salvar(FUNDOS))
    for lst, r_ in (("Vigiar", ra), ("Promoção", rb_)):
        t = Planilha(f"Produtos: {lst}", pro, linhas=[pro.d("produto"), pro.d("categoria"), pro.d("receita_txt"),
                                                     pro.d("pedidos_txt"), pro.d("meses_txt"), pro.d("el_txt")],
                     marca="Text", texto=pro.soma("receita"), filtros=[Filtro(pro.d("lista"), [lst])],
                     ajuste="fit-width", tabela={"tam": 10, "larg": [90, 185, 105, 65, 100, 55], "ocultar_medida": True},
                     ordem=(pro.d("produto"), pro.soma("receita"), "DESC"))
        pn.planilha(t, caixa(r_, 44))
    botoes_menu(pn)
    out.append(pn)

    # ---------- Limites
    p = nova("limites", "O que este painel não mostra, e por quê",
             "Os limites vêm dos dados disponíveis. Eles estão aqui para que ninguém tire do painel uma conclusão que os "
             "dados não sustentam.")
    p.cartao(20, 150, 850, 750, "Limites")
    limites = [
        ("Margem e lucro", "O dataset não tem custo dos produtos. Por isso o painel usa receita, ticket e frete como % "
                           "do preço, e nunca margem. O frete é pago pelo cliente."),
        ("Canais de venda", "Não existem no dataset: todo pedido passa pelo mesmo marketplace. Os recortes são por "
                            "macro-região do cliente (Sudeste; Sul e Centro-Oeste; Norte e Nordeste)."),
        ("Causa", "A elasticidade vem de dados observacionais (regressão log-log por categoria). Ela mostra associação "
                  "entre preço e quantidade, não o efeito de mudar o preço."),
        ("Previsão de demanda", "Testamos previsão mensal nas maiores categorias. Nenhum modelo venceu de forma "
                                "consistente a previsão ingênua (repetir o último mês), por isso o painel não traz "
                                "previsão."),
        ("Concentração de produtos", f"{pct(res['abc']['produtos_um_pedido'], 0)} dos produtos tiveram um pedido só. A "
                                     "maioria cai na classe C com frequência baixa: é uma característica do dataset, não "
                                     "do método."),
    ]
    y = 196
    for tit, txt in limites:
        p.texto(40, y, tit, 14, "b", PRETO)
        y = p.texto_quebrado(40, y + 22, txt, 790, 12.5, "r", CINZA_TXT, 1.35) + 8
    p.cartao(865, 150, 1380, 750, "Sobre os dados")
    sobre = [
        ("Dados", "Brazilian E-Commerce Public Dataset by Olist (Kaggle, licença CC BY-NC-SA 4.0).\n"
                  f"Jan/2017 a ago/2018, sem pedidos cancelados ou indisponíveis: {br(base['itens'], 0)} itens e "
                  f"{br(base['pedidos'], 0)} pedidos."),
        ("Como reproduzir", "Todos os números deste painel são conferidos contra o código em Python do projeto (pasta "
                            "src, testes com pytest)."),
        ("Empresa fictícia", "A Vasco Mercados não existe; os números são do dataset público da Olist (jan/2017 a "
                             "ago/2018)."),
    ]
    y = 196
    for tit, txt in sobre:
        p.texto(885, y, tit, 14, "b", PRETO)
        y = p.texto_quebrado(885, y + 22, txt, 475, 12.5, "r", CINZA_TXT, 1.35) + 8
    p.botao(885, 690, 1065, 728, "Voltar ao início")
    pn = Painel("limites", nome["limites"], p.salvar(FUNDOS))
    pn.botao("inicio", (885, 690, 1065, 728))
    botoes_menu(pn)
    out.append(pn)
    return out


def main():
    it, g, pr, mini, res = preparar()
    F = fontes()
    pns = paginas(it, g, res, F)
    saida = gerar(AQUI / "vasco-mercados.twb", list(F), pns)
    print("gravado:", saida)


if __name__ == "__main__":
    main()
