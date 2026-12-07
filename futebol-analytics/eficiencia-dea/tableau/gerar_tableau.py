"""Gera o painel Vasco Scout no Tableau, com as mesmas 7 páginas do painel Power BI, em português e em inglês.

Passos:
  1. tabelas do painel em tableau/dados.xlsx (EN: dados-en.xlsx), a partir de powerbi/dados/*.csv
     (saída do 09_powerbi_dados.py)
  2. fundo de cada página em tableau/fundos/ (EN: fundos-en/), desenhado em Pillow
  3. pasta de trabalho com gráficos, tabelas, números e filtros por cima dos fundos:
     tableau/vasco-scout.twb (PT) e tableau/vasco-scout-en.twb (EN)

Uso: python tableau/gerar_tableau.py [pt|en]   (sem argumento: os dois)
Ao abrir no Tableau Public: "Gerar novamente a extração" em cada fonte. O .twb tem caminhos desta máquina e fica
fora do git; o script o refaz.
"""
import hashlib
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
PORTFOLIO = RAIZ.parents[1]
sys.path.insert(0, str(PORTFOLIO / "auxiliar" / "padrao-paineis" / "tableau"))
from vasco_fundo import CINZA_TXT, Marca, Pagina, PRETO, menu_caixas  # noqa: E402
from vasco_twb import (Calc, Col, Eixo, Filtro, Fonte, NaoNulo, Painel, Planilha, CINZA_CLARO, VERMELHO,  # noqa: E402
                       gerar, kpi)

DADOS = RAIZ / "powerbi" / "dados"
LOGO = PORTFOLIO / "auxiliar" / "marca-vasco" / "saida" / "scout" / "logo-512.png"
JOGADOR_INICIAL = "Ademir (Bahia)"

# valores de texto dos dados que aparecem na tela
DADOS_EN = {
    "Atacante": "Striker", "Goleiro": "Goalkeeper", "Lateral": "Full-back", "Meia atacante": "Attacking midfielder",
    "Ponta": "Winger", "Volante": "Defensive midfielder", "Zagueiro": "Center-back",
    "Lateral D": "Right-back", "Lateral E": "Left-back", "Ponta D": "Right winger", "Ponta E": "Left winger",
    "Zagueiro D": "Center-back (R)", "Zagueiro E": "Center-back (L)",
    "Gols": "Goals", "Defesa": "Defending", "Assistências": "Assists", "Defesas": "Saves",
    "Domínio da área": "Box command", "Passe": "Passing", "Erros": "Errors", "Apoio": "Support play",
    "Criação": "Chance creation", "Defesa no chão": "Ground defending", "Área": "Box presence",
    "Jogo aéreo": "Aerial play", "Saída de bola": "Build-up",
    "Eficiente e barato": "Efficient and cheap", "Eficiente": "Efficient", "Não eficiente": "Not efficient",
    "Série A": "Serie A", "Série B": "Serie B", "Sim": "Yes", "Não": "No",
    "Com pesos do AHP": "With AHP weights", "Sem pesos (como em 2018)": "Without weights (as in 2018)",
}


class Idioma:
    def __init__(self, cod):
        self.cod, self.en = cod, cod == "en"

    def tx(self, pt, en):
        return en if self.en else pt

    def dado(self, v):
        return DADOS_EN.get(v, v) if self.en and isinstance(v, str) else v

    def num(self, v, casas=2):
        s = f"{v:,.{casas}f}"
        return s if self.en else s.replace(",", "x").replace(".", ",").replace("x", ".")

    def ordinal(self, n):
        if not self.en:
            return f"{n}º"
        suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
        return f"{n}{suf}"


L = Idioma("pt")


def tx(pt, en):
    return L.tx(pt, en)


def br(v, casas=2):
    return L.num(v, casas)


def menu():
    return [("inicio", tx("Início", "Home")), ("fronteira", tx("Fronteira", "Frontier")),
            ("baratos", tx("Baratos", "Bargains")), ("jogador", tx("Jogador", "Player")),
            ("clubes", tx("Clubes", "Clubs")), ("clube_eficiente", tx("Clube eficiente", "Efficient club")),
            ("metodo", tx("Método e limites", "Method and limits"))]


def marca():
    return Marca("Vasco Scout", LOGO, tx(
        "Empresa fictícia. Dados públicos do FotMob, Séries A e B de 2026 e copas, jogadores coletados em "
        "22/11/2026 (temporada parcial); tabela dos clubes de 02/12/2026.",
        "Fictional company. Public FotMob data, Brazilian Serie A and B 2026 and cups, players collected on "
        "11/22/2026 (partial season); club table from 12/02/2026."), x_menu=400)


def xlsx():
    return AQUI / ("dados.xlsx" if not L.en else "dados-en.xlsx")


def fundos():
    return AQUI / ("fundos" if not L.en else "fundos-en")


# ---------------------------------------------------------------- 1. dados
def preparar():
    j = pd.read_csv(DADOS / "jogadores.csv")
    k = pd.read_csv(DADOS / "categorias.csv")
    c = pd.read_csv(DADOS / "clubes.csv")
    sim = lambda s: s.astype(str).str.lower().eq("true")
    j["ef"] = sim(j["eficiente"]).astype(int)
    j["ef_sem_pesos"] = sim(j["eficiente_sem_pesos"]).astype(int)
    j["barato_n"] = sim(j["barato"]).astype(int)
    j["eficiente"] = j["ef"].map({1: "Sim", 0: "Não"})
    j["barato"] = j["barato_n"].map({1: "Sim", 0: "Não"})
    j["pct_mediana_txt"] = j["valor_pct_mediana"].map(lambda v: "" if pd.isna(v) else f"{v:.0f}%")
    j["nota_txt"] = j["nota"].map(br)
    j["posicao_txt"] = [f"{L.ordinal(int(a))} {tx('de', 'of')} {b}" for a, b in zip(j["posicao_no_grupo"],
                                                                                    j["tamanho_grupo"])]
    j["valor_txt"] = j["valor_pct_mediana"].map(lambda v: tx("Sem valor na fonte", "No value in source") if pd.isna(v)
                                                else f"{v:.0f}% {tx('da mediana', 'of median')}")
    j["criterio_decisivo"] = j["criterio_decisivo"].fillna("")
    j["alem_txt"] = j["alem_da_fronteira"].map(lambda v: "" if pd.isna(v) else br(v))
    j["cruzada_txt"] = j["cruzada"].map(lambda v: "" if pd.isna(v) else br(v))

    # % de eficientes por posição, com e sem pesos (linhas longas para o gráfico de barras agrupadas)
    pos = []
    for (p, o), g in j.groupby(["posicao", "ordem_posicao"]):
        pos.append({"posicao": p, "ordem": o * 2, "medida": "Com pesos do AHP", "valor": g["ef"].mean()})
        pos.append({"posicao": p, "ordem": o * 2 + 1, "medida": "Sem pesos (como em 2018)",
                    "valor": g["ef_sem_pesos"].mean()})
    pos = pd.DataFrame(pos)

    jc = k.merge(j[["id", "jogador", "situacao", "nota_txt", "posicao_txt", "valor_txt"]], on="id")

    c["no_modelo"] = c["eficiencia_clube"].notna().map({True: "Sim", False: "Não"})
    c["na_fronteira"] = (c["eficiencia_clube"] >= 0.9999).astype(int)
    c["pct_txt"] = c["pct_eficientes"].map(lambda v: L.num(v * 100, 0) + "%")
    c["nota_txt"] = c["nota_media"].map(br)
    c["col_txt"] = c["colocacao"].astype(str)
    c["receita_txt"] = c["receita_2025_mi"].map(lambda v: "" if pd.isna(v) else L.num(v, 0))
    c["ppj_txt"] = c["pontos_por_jogo"].map(br)
    c["acima_txt"] = c["acima_esperado"].map(lambda v: "" if pd.isna(v) else ("+" if round(v, 2) >= 0 else "") + br(round(v, 2) + 0.0))
    c["efic_txt"] = c["eficiencia_clube"].map(lambda v: "" if pd.isna(v) else br(v))

    # valores de texto no idioma da tela
    for col in ("posicao", "grupo", "criterio_decisivo", "situacao", "eficiente", "barato", "serie"):
        j[col] = j[col].map(L.dado)
    pos["posicao"] = pos["posicao"].map(L.dado)
    pos["medida"] = pos["medida"].map(L.dado)
    for col in ("categoria", "situacao"):
        jc[col] = jc[col].map(L.dado)
    for col in ("serie", "no_modelo"):
        c[col] = c[col].map(L.dado)

    abas = {"jogadores": j, "posicoes": pos, "jogador_categorias": jc, "clubes": c}
    # só regrava a planilha se os dados mudaram (planilha nova obriga a recriar as extrações no Tableau)
    marca_ = hashlib.sha256("".join(df.to_csv(index=False) for df in abas.values()).encode()).hexdigest()
    selo = xlsx().with_suffix(".sha256")
    if not (xlsx().exists() and selo.exists() and selo.read_text() == marca_):
        with pd.ExcelWriter(xlsx()) as xl:
            for nome_aba, df in abas.items():
                df.to_excel(xl, sheet_name=nome_aba, index=False)
        selo.write_text(marca_)
    return j, c


# ---------------------------------------------------------------- 2. fontes
def fontes():
    R, I, S = "real", "integer", "string"
    X, pre = xlsx(), tx("scout_", "scouten_")
    d = L.dado
    jog = Fonte("jogadores", X, [
        Col("id", I), Col("jogador", S, legenda=tx("Jogador", "Player")), Col("posicao", S, legenda=tx("Posição", "Position")),
        Col("ordem_posicao", I, "measure"), Col("grupo", S, legenda=tx("Grupo", "Group")),
        Col("nota", R, "measure", tx("Nota", "Score"), "n#,##0.00"),
        Col("cruzada", R, "measure", tx("Eficiência cruzada", "Cross-efficiency"), "n#,##0.00"),
        Col("eficiente", S), Col("barato", S), Col("ef", I, "measure"), Col("ef_sem_pesos", I, "measure"),
        Col("barato_n", I, "measure"),
        Col("valor_pct_mediana", R, "measure", tx("Valor (% da mediana)", "Value (% of median)"), "n#,##0"),
        Col("alem_da_fronteira", R, "measure", tx("Além da fronteira", "Beyond the frontier"), "n#,##0.00"),
        Col("eixo_fronteira", R, "measure", tx("Nota (abaixo de 1) ou além da fronteira (acima)",
                                               "Score (below 1) or beyond the frontier (above)"), "n#,##0.00"),
        Col("criterio_decisivo", S, legenda=tx("Critério decisivo", "Deciding criterion")),
        Col("situacao", S, legenda=tx("Situação", "Status")),
        Col("pct_mediana_txt", S, legenda=tx("% da mediana", "% of median")),
        Col("alem_txt", S, legenda=tx("Além", "Beyond")), Col("cruzada_txt", S, legenda=tx("Cruzada", "Cross"))],
        calcs=[Calc("calc_jogadores", tx("Jogadores", "Players"), "COUNT([id])", "integer", formato="n#,##0"),
               Calc("calc_pct_ef", tx("% eficientes", "% efficient"), "SUM([ef]) / COUNT([id])", formato="p0.0%"),
               Calc("calc_pct_sem", tx("% eficientes sem pesos", "% efficient without weights"),
                    "SUM([ef_sem_pesos]) / COUNT([id])", formato="p0.0%"),
               Calc("calc_baratos", tx("Eficientes baratos", "Efficient and cheap"), "SUM([barato_n])", "integer",
                    formato="n#,##0")],
        paletas={"situacao": {d("Eficiente e barato"): VERMELHO, d("Eficiente"): PRETO, d("Não eficiente"): CINZA_CLARO}},
        prefixo=pre)
    pos = Fonte("posicoes", X, [
        Col("posicao", S, legenda=tx("Posição", "Position")), Col("ordem", I, "measure"),
        Col("medida", S, legenda=tx("Medida", "Measure")),
        Col("valor", R, "measure", tx("% eficientes", "% efficient"), "p0.0%")],
        paletas={"medida": {d("Com pesos do AHP"): PRETO, d("Sem pesos (como em 2018)"): CINZA_CLARO}}, prefixo=pre)
    jc = Fonte("jogador_categorias", X, [
        Col("id", I), Col("categoria", S, legenda=tx("Categoria", "Category")), Col("ordem", I, "measure"),
        Col("peso", R, "measure", tx("Peso no modelo", "Weight in the model"), "p0%"),
        Col("percentil", I, "measure", tx("Posição relativa", "Relative standing"), "n#,##0"),
        Col("jogador", S, legenda=tx("Jogador", "Player")), Col("situacao", S, legenda=tx("Situação", "Status")),
        Col("nota_txt", S, legenda=tx("Nota", "Score")),
        Col("posicao_txt", S, legenda=tx("Posição no grupo", "Rank in group")),
        Col("valor_txt", S, legenda=tx("Valor de mercado", "Market value"))],
        prefixo=pre)
    clu = Fonte("clubes", X, [
        Col("clube", S, legenda=tx("Clube", "Club")), Col("serie", S, legenda=tx("Série", "Division")),
        Col("colocacao", I, "measure"),
        Col("pontos_por_jogo", R, "measure", tx("Pontos por jogo", "Points per game"), "n#,##0.00"),
        Col("nota_media", R, "measure", tx("Nota média dos jogadores", "Players' average score"), "n#,##0.00"),
        Col("pct_eficientes", R, "measure", tx("Percentual de eficientes", "Share of efficient players"), "p0%"),
        Col("receita_2025_mi", R, "measure", tx("Receita de 2025 (R$ mi)", "2025 revenue (R$ mi)"), "n#,##0"),
        Col("eficiencia_clube", R, "measure", tx("Nota do clube", "Club score"), "n#,##0.00"),
        Col("acima_esperado", R, "measure", tx("Diferença para o esperado", "Difference from expected"),
            "n+#,##0.00;-#,##0.00"),
        Col("no_modelo", S), Col("na_fronteira", I, "measure"),
        Col("pct_txt", S, legenda=tx("% eficientes", "% efficient")),
        Col("nota_txt", S, legenda=tx("Nota média", "Avg. score")),
        Col("col_txt", S, legenda=tx("Col.", "Pos.")), Col("receita_txt", S, legenda=tx("Receita (R$ mi)", "Revenue (R$ mi)")),
        Col("efic_txt", S, legenda=tx("Nota", "Score")),
        Col("ppj_txt", S, legenda=tx("Pontos/jogo", "Points/game")),
        Col("acima_txt", S, legenda=tx("Acima do esperado", "Above expected"))],
        calcs=[Calc("calc_corr", tx("Correlação nota x pontos", "Score x points correlation"),
                    "CORR([nota_media], [pontos_por_jogo])", formato="n#,##0.00"),
               Calc("calc_no_modelo", tx("Clubes no modelo", "Clubs in the model"), "COUNT([eficiencia_clube])",
                    "integer", formato="n#,##0"),
               Calc("calc_fronteira", tx("Clubes na fronteira", "Clubs on the frontier"), "SUM([na_fronteira])",
                    "integer", formato="n#,##0")],
        paletas={"serie": {d("Série A"): PRETO, d("Série B"): VERMELHO}}, prefixo=pre)
    # uma cópia da fonte por página com filtro: o filtro da página (todas=True) não mexe nas outras páginas
    return jog, pos, jc, clu, jog.copia("fr_"), jog.copia("ba_"), clu.copia("cl_"), clu.copia("ce_")


# ---------------------------------------------------------------- 3. páginas
def paginas(j, c, F):
    jog, pos, jc, clu, jfr, jba, ccl, cce = F
    MENU, MARCA, FUNDOS = menu(), marca(), fundos()
    nome = dict(MENU)
    out = []
    caixa = lambda r, topo=58: (r[0] + 10, r[1] + topo, r[2] - 10, r[3] - 10)
    sim = L.dado("Sim")

    def nova(chave, titulo, sub):
        i = [c_ for c_, _ in MENU].index(chave)
        prox = (tx("Voltar ao início »", "Back to home »") if i == len(MENU) - 1
                else f"{tx('Próximo', 'Next')}: {MENU[i + 1][1]} »")
        p = Pagina(chave, MARCA, MENU, proximo=prox)
        p.titulo(titulo, sub)
        return p

    def fim(pn):
        for (c_, _), (x0, y0, x1, y1) in zip(MENU, menu_caixas(MENU, MARCA.x_menu)):
            if c_ != pn.chave:
                pn.botao(c_, (x0, y0, x1, y1))
        i = [c_ for c_, _ in MENU].index(pn.chave)
        pn.botao(MENU[(i + 1) % len(MENU)][0], (1150, 762, 1390, 792))
        pn.botao("inicio", (0, 0, 300, 72))
        out.append(pn)

    # ---------- Início
    ef, ef_sem, n_bar = j["ef"].mean(), j["ef_sem_pesos"].mean(), int(j["barato_n"].sum())
    p = nova("inicio", tx("Quem entrega mais do que os minutos e o tamanho do clube fariam esperar?",
                          "Who delivers more than their minutes and club size would lead you to expect?"),
             tx(f"Com pesos por posição, {br(ef * 100, 1)}% dos {len(j)} jogadores são eficientes; sem eles, seriam "
                f"{br(ef_sem * 100, 1)}%. Há {n_bar} eficientes que valem menos que a mediana da posição.",
                f"With weights by position, {br(ef * 100, 1)}% of the {len(j)} players are efficient; without them, "
                f"{br(ef_sem * 100, 1)}% would be. {n_bar} efficient players are worth less than their position's "
                f"median."))
    kp = p.faixa_kpi(20, 150, 1380, 240, [tx("Jogadores avaliados", "Players evaluated"),
                                         tx("Eficientes com os pesos", "Efficient with the weights"),
                                         tx("Seriam eficientes sem os pesos", "Would be efficient without weights"),
                                         tx("Eficientes abaixo da mediana de valor", "Efficient, below median value")])
    r = (20, 255, 900, 750)
    p.cartao(*r, tx("Percentual de eficientes por posição", "Share of efficient players by position"),
             tx("Preto: com os pesos do AHP. Cinza: sem pesos (como em 2018).",
                "Black: with the AHP weights. Gray: without weights (as in 2018)."))
    p.cartao(915, 255, 1380, 750, tx("Como ler", "How to read"))
    p.texto_quebrado(935, 292, tx(
        "DEA compara o que cada jogador produz com o que recebe (minutos e tamanho do clube; no ataque, também xG + xA), "
        "só entre quem joga na mesma posição. Nota 1 = eficiente.\n"
        "Sem pesos, cada jogador escolhe as estatísticas que mais o favorecem e metade do grupo vira eficiente. Os pesos "
        "do AHP fixam quanto gols, assistências, defesa e erros valem em cada posição.\n"
        "Nas próximas páginas: quanto cada eficiente passa da fronteira, os eficientes baratos, a ficha de cada jogador "
        "e a relação com os pontos dos clubes.",
        "DEA compares what each player produces with what he gets (minutes and club size; in attack, also xG + xA), "
        "only among players in the same position. Score 1 = efficient.\n"
        "Without weights, each player picks the stats that favor him most and half the group becomes efficient. The AHP "
        "weights fix how much goals, assists, defending and errors are worth in each position.\n"
        "Next pages: how far each efficient player goes beyond the frontier, the efficient bargains, each player's "
        "profile and the link with club points."), 420, 13, "r", CINZA_TXT)
    pn = Painel("inicio", nome["inicio"], p.salvar(FUNDOS))
    for k_, calc in enumerate(["calc_jogadores", "calc_pct_ef", "calc_pct_sem", "calc_baratos"]):
        pn.planilha(kpi(f"Início: {calc}", jog, jog.calc(calc)), kp[k_])
    barras = Planilha("Início: eficientes por posição", pos, linhas=[pos.d("posicao"), pos.d("medida")],
                      colunas=[pos.soma("valor")], cor_campo=pos.d("medida"), texto=pos.soma("valor"), rotulos=True,
                      ordem=(pos.d("posicao"), pos.soma("ordem"), "ASC"),
                      eixos=[Eixo(pos.soma("valor"), "cols")], fonte_rot=10)
    pn.planilha(barras, caixa(r))
    fim(pn)

    # ---------- Fronteira
    p = nova("fronteira", tx("Quem são os eficientes e quanto passam da fronteira?",
                             "Who are the efficient players, and how far beyond the frontier do they go?"),
             tx("1,00 é a fronteira formada pelos demais jogadores do grupo; 1,60 é ir 60% além dela. Escolha a posição.",
                "1.00 is the frontier formed by the other players in the group; 1.60 means going 60% beyond it. "
                "Pick a position."))
    r1, rf, r2 = (20, 150, 700, 750), (715, 150, 1380, 230), (715, 245, 1380, 750)
    p.cartao(*r1, tx("Eficientes, do que mais passa da fronteira ao que menos passa",
                     "Efficient players, from furthest beyond the frontier to closest"))
    p.cartao(*rf, tx("Posição", "Position"))
    p.cartao(*r2, tx("Critério decisivo de cada eficiente", "Deciding criterion for each efficient player"))
    pn = Painel("fronteira", nome["fronteira"], p.salvar(FUNDOS))
    so_ef = Filtro(jfr.d("eficiente"), [sim])
    f_pos = Filtro(jfr.d("posicao"), None, todas=True)
    b = Planilha("Fronteira: além da fronteira", jfr, linhas=[jfr.d("jogador")], colunas=[jfr.media("alem_da_fronteira")],
                 cor=PRETO, texto=jfr.media("alem_da_fronteira"), rotulos=True, filtros=[so_ef, f_pos],
                 ordem=(jfr.d("jogador"), jfr.media("alem_da_fronteira"), "DESC"),
                 eixos=[Eixo(jfr.media("alem_da_fronteira"), "cols", minimo=1,
                             maximo=round(j["alem_da_fronteira"].max() + 0.1, 1))], ajuste="fit-width")
    t = Planilha("Fronteira: critério decisivo", jfr, linhas=[jfr.d("jogador"), jfr.d("grupo"),
                                                               jfr.d("criterio_decisivo"), jfr.d("alem_txt")],
                 marca="Text", texto=jfr.media("alem_da_fronteira"), ajuste="fit-width",
                 tabela={"tam": 10, "larg": [220, 95, 250, 60], "ocultar_medida": True},
                 filtros=[Filtro(jfr.d("eficiente"), [sim]), Filtro(jfr.d("posicao"), None, todas=True)],
                 ordem=(jfr.d("jogador"), jfr.media("alem_da_fronteira"), "DESC"))
    pn.planilha(b, caixa(r1, 44))
    pn.planilha(t, caixa(r2, 44))
    pn.filtro(b, jfr.d("posicao"), (rf[0] + 120, rf[1] + 22, rf[2] - 16, rf[3] - 18))
    fim(pn)

    # ---------- Baratos
    sem_valor = int(j["valor_pct_mediana"].isna().sum())
    p = nova("baratos", tx("Quem é eficiente e vale menos que a mediana da posição?",
                           "Who is efficient and worth less than the position's median?"),
             tx(f"{n_bar} eficientes valem menos que a mediana do grupo. Em vermelho no gráfico; {sem_valor} jogadores "
                "sem valor de mercado na fonte ficam de fora.",
                f"{n_bar} efficient players are worth less than their group's median. In red on the chart; {sem_valor} "
                "players with no market value in the source are left out."))
    p.cartao(*r1, tx("Valor de mercado x eficiência", "Market value x efficiency"),
             tx("Vermelho: eficiente e barato. Preto: eficiente. Cinza: não eficiente. Valor em escala logarítmica.",
                "Red: efficient and cheap. Black: efficient. Gray: not efficient. Value on a log scale."))
    p.cartao(*rf, tx("Posição", "Position"))
    p.cartao(*r2, tx("Eficientes abaixo da mediana, pela eficiência cruzada",
                     "Efficient players below the median, by cross-efficiency"))
    pn = Painel("baratos", nome["baratos"], p.salvar(FUNDOS))
    d = Planilha("Baratos: valor x eficiência", jba, linhas=[jba.media("eixo_fronteira")],
                 colunas=[jba.media("valor_pct_mediana")], marca="Circle", cor_campo=jba.d("situacao"),
                 detalhe=[jba.d("jogador")], filtros=[Filtro(jba.d("posicao"), None, todas=True),
                                                         NaoNulo(jba.media("valor_pct_mediana"))], tamanho="0.6",
                 eixos=[Eixo(jba.media("valor_pct_mediana"), "cols",
                             titulo=tx("Valor (% da mediana do grupo)", "Value (% of the group median)"), log=True),
                        Eixo(jba.media("eixo_fronteira"), "rows",
                             titulo=tx("Nota (abaixo de 1) ou além da fronteira", "Score (below 1) or beyond the frontier"))],
                 linha_ref=(jba.media("eixo_fronteira"), 1, tx("Fronteira", "Frontier")))
    t = Planilha("Baratos: eficientes baratos", jba, linhas=[jba.d("jogador"), jba.d("grupo"), jba.d("pct_mediana_txt"),
                                                         jba.d("cruzada_txt")],
                 marca="Text", texto=jba.media("cruzada"), ajuste="fit-width",
                 tabela={"tam": 10, "larg": [240, 100, 95, 70], "ocultar_medida": True},
                 filtros=[Filtro(jba.d("barato"), [sim]), Filtro(jba.d("posicao"), None, todas=True)],
                 ordem=(jba.d("jogador"), jba.media("cruzada"), "DESC"))
    pn.planilha(d, caixa(r1, 64))
    pn.planilha(t, caixa(r2, 44))
    pn.filtro(d, jba.d("posicao"), (rf[0] + 120, rf[1] + 22, rf[2] - 16, rf[3] - 18))
    fim(pn)

    # ---------- Jogador
    p = nova("jogador", tx("Onde cada jogador se destaca no grupo?", "Where does each player stand out in his group?"),
             tx("Escolha um jogador. As barras mostram a posição relativa por 90 minutos, de 0 a 100, em cada categoria "
                "do modelo; 50 é o meio do grupo.",
                "Pick a player. The bars show his relative standing per 90 minutes, from 0 to 100, in each category of "
                "the model; 50 is the middle of the group."))
    rfj = (20, 150, 520, 240)
    p.cartao(*rfj, tx("Jogador", "Player"))
    kp = p.faixa_kpi(535, 150, 1380, 240, [tx("Situação", "Status"), tx("Nota", "Score"),
                                          tx("Posição no grupo", "Rank in group"), tx("Valor de mercado", "Market value")])
    rb, rl = (20, 255, 900, 750), (915, 255, 1380, 750)
    p.cartao(*rb, tx("Posição relativa no grupo, por categoria", "Relative standing in the group, by category"),
             tx("0 a 100 por 90 minutos; 50 é o meio do grupo.", "0 to 100 per 90 minutes; 50 is the middle of the group."))
    p.cartao(*rl, tx("Como ler", "How to read"))
    p.texto_quebrado(935, 292, tx(
        "O DEA não usa essas barras diretamente: ele trabalha com totais da temporada e considera minutos, valor do "
        "elenco e, no ataque, xG + xA. Por isso um jogador pode ser eficiente sem estar acima de 50 em tudo.\n"
        "Passe o mouse numa barra para ver o peso da categoria na nota.",
        "DEA does not use these bars directly: it works with season totals and accounts for minutes, squad value and, "
        "in attack, xG + xA. So a player can be efficient without being above 50 in everything.\n"
        "Hover over a bar to see the category's weight in the score."), 420, 13, "r", CINZA_TXT)
    pn = Painel("jogador", nome["jogador"], p.salvar(FUNDOS))
    fj = lambda: Filtro(jc.d("jogador"), [JOGADOR_INICIAL], todas=True)
    for k_, col in enumerate(["situacao", "nota_txt", "posicao_txt", "valor_txt"]):
        pn.planilha(kpi(f"Jogador: {col}", jc, jc.d(col), tam=17, filtros=[fj()]), kp[k_])
    bj = Planilha("Jogador: categorias", jc, linhas=[jc.d("categoria")], colunas=[jc.media("percentil")], cor=PRETO,
                  texto=jc.media("percentil"), rotulos=True, dica=[jc.media("peso")], filtros=[fj()],
                  ordem=(jc.d("categoria"), jc.minimo("ordem"), "ASC"),
                  eixos=[Eixo(jc.media("percentil"), "cols", minimo=0, maximo=100)],
                  linha_ref=(jc.media("percentil"), 50, tx("Meio do grupo", "Middle of the group")))
    pn.planilha(bj, caixa(rb, 64))
    pn.filtro(bj, jc.d("jogador"), (rfj[0] + 16, rfj[1] + 44, rfj[2] - 16, rfj[3] - 12))
    fim(pn)

    # ---------- Clubes
    p = nova("clubes", tx("Clubes que pontuam mais têm jogadores mais eficientes?",
                          "Do clubs that earn more points have more efficient players?"),
             tx("Sim, em parte: a correlação entre a nota média do clube e os pontos por jogo é de 0,46 "
                "(mais forte na Série A).",
                "Yes, in part: the correlation between a club's average score and its points per game is 0.46 "
                "(stronger in Serie A)."))
    kp = p.faixa_kpi(20, 150, 360, 240, [tx("Correlação nota x pontos", "Score x points correlation")])
    rs = (975, 150, 1380, 230)
    p.cartao(*rs, tx("Série", "Division"))
    rd, rt = (20, 255, 760, 750), (775, 255, 1380, 750)
    p.cartao(*rd, tx("Nota média x pontos por jogo", "Average score x points per game"),
             tx("Preto: Série A. Vermelho: Série B.", "Black: Serie A. Red: Serie B."))
    p.cartao(*rt, tx("Clubes pelo percentual de eficientes", "Clubs by share of efficient players"))
    pn = Painel("clubes", nome["clubes"], p.salvar(FUNDOS))
    fs = lambda: Filtro(ccl.d("serie"), None, todas=True)
    pn.planilha(kpi("Clubes: correlação", ccl, ccl.calc("calc_corr"), filtros=[fs()]), kp[0])
    dc = Planilha("Clubes: nota x pontos", ccl, linhas=[ccl.media("pontos_por_jogo")], colunas=[ccl.media("nota_media")],
                  marca="Circle", cor_campo=ccl.d("serie"), detalhe=[ccl.d("clube")], texto=ccl.d("clube"),
                  rotulos=True, filtros=[fs()], tamanho="0.5", fonte_rot=9,
                  eixos=[Eixo(ccl.media("nota_media"), "cols", titulo=tx("Nota média dos jogadores", "Players' average score"),
                                minimo=round(c["nota_media"].min() - 0.02, 2), maximo=round(c["nota_media"].max() + 0.02, 2)),
                         Eixo(ccl.media("pontos_por_jogo"), "rows", titulo=tx("Pontos por jogo", "Points per game"))])
    tc = Planilha("Clubes: percentual de eficientes", ccl, linhas=[ccl.d("clube"), ccl.d("serie"), ccl.d("pct_txt"),
                                                                   ccl.d("nota_txt"), ccl.d("ppj_txt")],
                  marca="Text", texto=ccl.media("pontos_por_jogo"), filtros=[fs()], ajuste="fit-width",
                  tabela={"tam": 10, "larg": [170, 70, 95, 90, 110], "ocultar_medida": True},
                  ordem=(ccl.d("clube"), ccl.media("pct_eficientes"), "DESC"))
    pn.planilha(dc, caixa(rd, 64))
    pn.planilha(tc, caixa(rt, 44))
    pn.filtro(dc, ccl.d("serie"), (rs[0] + 100, rs[1] + 22, rs[2] - 16, rs[3] - 18))
    fim(pn)

    # ---------- Clube eficiente
    p = nova("clube_eficiente", tx("Que clubes fazem mais com o dinheiro que têm?",
                                   "Which clubs do the most with the money they have?"),
             tx("Flamengo e Palmeiras lideram a Série A. O Botafogo, 3ª maior receita e 17º lugar, tem a 2ª menor nota "
                "(0,50). O modelo do artigo de 2016 deixava 14 de 20 na fronteira; o ajustado deixa 1 por série.",
                "Flamengo and Palmeiras lead Serie A. Botafogo, 3rd-largest revenue and 17th place, has the 2nd-lowest "
                "score (0.50). The 2016 paper's model put 14 of 20 on the frontier; the adjusted one leaves 1 per "
                "division."))
    kp = p.faixa_kpi(20, 150, 700, 240, [tx("Clubes no modelo", "Clubs in the model"),
                                        tx("Clubes na fronteira", "Clubs on the frontier")])
    p.cartao(*rs, tx("Série", "Division"))
    p.cartao(*rd, tx("Nota do clube (1 = na fronteira)", "Club score (1 = on the frontier)"),
             tx("Preto: Série A. Vermelho: Série B.", "Black: Serie A. Red: Serie B."))
    p.cartao(*rt, tx("Receita e eficiência por clube", "Revenue and efficiency by club"),
             tx("Acima do esperado: nota do clube menos a esperada pela receita.",
                "Above expected: club score minus the score expected from its revenue."))
    pn = Painel("clube_eficiente", nome["clube_eficiente"], p.salvar(FUNDOS))
    fs2 = lambda: Filtro(cce.d("serie"), None, todas=True)
    no_mod = lambda: Filtro(cce.d("no_modelo"), [sim])
    pn.planilha(kpi("Clube eficiente: no modelo", cce, cce.calc("calc_no_modelo"), filtros=[fs2()]), kp[0])
    pn.planilha(kpi("Clube eficiente: na fronteira", cce, cce.calc("calc_fronteira"), filtros=[fs2()]), kp[1])
    be = Planilha("Clube eficiente: nota", cce, linhas=[cce.d("clube")], colunas=[cce.media("eficiencia_clube")],
                  cor_campo=cce.d("serie"), texto=cce.media("eficiencia_clube"), rotulos=True,
                  filtros=[fs2(), no_mod()], ordem=(cce.d("clube"), cce.media("eficiencia_clube"), "DESC"),
                  eixos=[Eixo(cce.media("eficiencia_clube"), "cols", minimo=0.4, maximo=1.05)], fonte_rot=9)
    te = Planilha("Clube eficiente: receita", cce, linhas=[cce.d("clube"), cce.d("col_txt"), cce.d("receita_txt"),
                                                           cce.d("efic_txt"), cce.d("acima_txt")],
                  marca="Text", texto=cce.media("acima_esperado"), filtros=[fs2(), no_mod()], ajuste="fit-width",
                  tabela={"tam": 10, "larg": [170, 50, 110, 60, 130], "ocultar_medida": True},
                  ordem=(cce.d("clube"), cce.media("receita_2025_mi"), "DESC"))
    pn.planilha(be, caixa(rd, 64))
    pn.planilha(te, caixa(rt, 64))
    pn.filtro(be, cce.d("serie"), (rs[0] + 100, rs[1] + 22, rs[2] - 16, rs[3] - 18))
    fim(pn)

    # ---------- Método e limites
    p = nova("metodo", tx("Como foi feito e o que a análise não diz", "How it was done, and what the analysis does not say"),
             tx("Da pergunta do artigo de 2018 às análises, com o motivo de cada escolha.",
                "From the question in the 2018 paper to the analyses, with the reason for each choice."))
    p.cartao(20, 150, 690, 750, tx("Etapas", "Steps"))
    etapas = tx(
        ["Pergunta e método do artigo de 2018 (DEA em sete ligas europeias).",
         "Dados do FotMob por partida: Séries A e B, Copa do Brasil, Libertadores e Sul-Americana.",
         "Filtro: metade com mais minutos (a partir de 899), 739 de 1.477 jogadores.",
         "Dez grupos de posição, com lados separados.",
         "Entradas: minutos e valor do elenco (log); no ataque, xG + xA. Saídas por posição, sem as redundantes "
         "(|r| ≥ 0,60), com erros num índice.",
         "Pesos por categoria com AHP (julgamentos do autor).",
         "DEA CCR com restrição de pesos, comparado a CCR livre, BCC, supereficiência, cruzada e TOPSIS.",
         "Explicação (além da fronteira, critério decisivo) e testes (outros cortes de minutos, xG, valor, idade, "
         "clubes).",
         "Clubes: o DEA do artigo de 2016 refeito para 2026 com a receita de 2025 (Sports Value e balanços), "
         "ajustado (log, saídas por jogo, pesos 50/25/25) porque o original deixa quase todos na fronteira."],
        ["Question and method from the 2018 paper (DEA on seven European leagues).",
         "FotMob match data: Brazilian Serie A and B, Copa do Brasil, Libertadores and Sudamericana.",
         "Filter: the half with the most minutes (899 or more), 739 of 1,477 players.",
         "Ten position groups, with sides kept apart.",
         "Inputs: minutes and squad value (log); in attack, xG + xA. Outputs by position, without redundant ones "
         "(|r| ≥ 0.60), with errors combined in one index.",
         "Category weights with AHP (the author's judgments).",
         "CCR DEA with weight restrictions, compared with free CCR, BCC, super-efficiency, cross-efficiency and TOPSIS.",
         "Explanation (beyond the frontier, deciding criterion) and checks (other minute cut-offs, xG, value, age, "
         "clubs).",
         "Clubs: the DEA from the 2016 paper redone for 2026 with 2025 revenue (Sports Value and financial "
         "statements), adjusted (log, per-game outputs, 50/25/25 weights) because the original puts almost every "
         "club on the frontier."])
    y = 192
    for i, e in enumerate(etapas, 1):
        p.texto(40, y, f"{i:02d}", 15, "g", PRETO)
        y = p.texto_quebrado(78, y + 1, e, 590, 12.5, "r", CINZA_TXT, 1.3) + 4
    p.cartao(705, 150, 1380, 750, tx("Limites", "Limits"))
    limites = tx(
        ["Eficiente não é o mesmo que melhor: a nota compara cada um só com o próprio grupo, com as variáveis e os pesos "
         "escolhidos.",
         "Competições misturadas: gols na Série B ou nas fases iniciais das copas contam como os da Série A.",
         "Pesos de um único respondente, sem teste de consistência.",
         "Temporada parcial: Série A com 353 de 380 partidas; Série B sem os playoffs; copas sem as finais.",
         "72 jogadores sem valor de mercado na fonte; o valor do elenco soma só os que têm.",
         "Clubes: receita de 2025 contra campeonato de 2026; 6 clubes da Série B sem receita encontrada."],
        ["Efficient is not the same as best: the score compares each player only with his own group, using the chosen "
         "variables and weights.",
         "Mixed competitions: goals in Serie B or in early cup rounds count the same as those in Serie A.",
         "Weights from a single respondent, with no consistency test.",
         "Partial season: Serie A with 353 of 380 matches; Serie B without the playoffs; cups without the finals.",
         "72 players with no market value in the source; squad value only adds up those who have one.",
         "Clubs: 2025 revenue against the 2026 league; 6 Serie B clubs with no revenue found."])
    y = 192
    for li in limites:
        p.d.ellipse([int(v * 2) for v in (724, y + 6, 732, y + 14)], fill="#8A8683")
        y = p.texto_quebrado(744, y, li, 610, 13, "r", PRETO, 1.35) + 6
    p.texto(724, y + 16, tx("Projeto e artigo: github.com/safsalles/portfolio-ds",
                            "Project and paper: github.com/safsalles/portfolio-ds"), 13, "b", PRETO)
    pn = Painel("metodo", nome["metodo"], p.salvar(FUNDOS))
    fim(pn)
    return out


def main():
    global L
    for cod in (sys.argv[1:] or ["pt", "en"]):
        L = Idioma(cod)
        fundos().mkdir(exist_ok=True)
        j, c = preparar()
        F = fontes()
        pns = paginas(j, c, F)
        nome = "vasco-scout.twb" if not L.en else "vasco-scout-en.twb"
        saida = gerar(AQUI / nome, list(F), pns, locale="en_US" if L.en else "pt_BR")
        print("gravado:", saida)


if __name__ == "__main__":
    main()
