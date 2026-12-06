"""Gera o painel Vasco Scout no Tableau (tableau/vasco-scout.twb), com as mesmas 7 páginas do painel Power BI.

Passos:
  1. tabelas do painel em tableau/dados.xlsx, a partir de powerbi/dados/*.csv (saída do 09_powerbi_dados.py)
  2. fundo de cada página em tableau/fundos/ (topo, pergunta, cartões, rótulos fixos), desenhado em Pillow
  3. pasta de trabalho com gráficos, tabelas, números e filtros por cima dos fundos

Uso: python tableau/gerar_tableau.py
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
XLSX = AQUI / "dados.xlsx"
FUNDOS = AQUI / "fundos"
MARCA = Marca("Vasco Scout", PORTFOLIO / "auxiliar" / "marca-vasco" / "saida" / "scout" / "logo-512.png",
              "Empresa fictícia. Dados públicos do FotMob, Séries A e B de 2026 e copas, jogadores coletados em "
              "22/11/2026 (temporada parcial); tabela dos clubes de 02/12/2026.", x_menu=400)
MENU = [("inicio", "Início"), ("fronteira", "Fronteira"), ("baratos", "Baratos"), ("jogador", "Jogador"),
        ("clubes", "Clubes"), ("clube_eficiente", "Clube eficiente"), ("metodo", "Método e limites")]
JOGADOR_INICIAL = "Ademir (Bahia)"


def br(v, casas=2):
    return f"{v:.{casas}f}".replace(".", ",")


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
    j["posicao_txt"] = j["posicao_no_grupo"].astype(str) + "º de " + j["tamanho_grupo"].astype(str)
    j["valor_txt"] = j["valor_pct_mediana"].map(lambda v: "Sem valor na fonte" if pd.isna(v) else f"{v:.0f}% da mediana")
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
    c["pct_txt"] = c["pct_eficientes"].map(lambda v: f"{v:.0%}")
    c["nota_txt"] = c["nota_media"].map(br)
    c["col_txt"] = c["colocacao"].astype(str)
    c["receita_txt"] = c["receita_2025_mi"].map(lambda v: "" if pd.isna(v) else f"{v:,.0f}".replace(",", "."))
    c["ppj_txt"] = c["pontos_por_jogo"].map(br)
    c["acima_txt"] = c["acima_esperado"].map(lambda v: "" if pd.isna(v) else ("+" if round(v, 2) >= 0 else "") + br(round(v, 2) + 0.0))
    c["efic_txt"] = c["eficiencia_clube"].map(lambda v: "" if pd.isna(v) else br(v))

    abas = {"jogadores": j, "posicoes": pos, "jogador_categorias": jc, "clubes": c}
    # só regrava a planilha se os dados mudaram (planilha nova obriga a recriar as extrações no Tableau)
    marca = hashlib.sha256("".join(df.to_csv(index=False) for df in abas.values()).encode()).hexdigest()
    selo = XLSX.with_suffix(".sha256")
    if not (XLSX.exists() and selo.exists() and selo.read_text() == marca):
        with pd.ExcelWriter(XLSX) as xl:
            for nome_aba, df in abas.items():
                df.to_excel(xl, sheet_name=nome_aba, index=False)
        selo.write_text(marca)
    return j, c


# ---------------------------------------------------------------- 2. fontes
def fontes():
    R, I, S = "real", "integer", "string"
    jog = Fonte("jogadores", XLSX, [
        Col("id", I), Col("jogador", S, legenda="Jogador"), Col("posicao", S, legenda="Posição"),
        Col("ordem_posicao", I, "measure"), Col("grupo", S, legenda="Grupo"),
        Col("nota", R, "measure", "Nota", "n#,##0.00"), Col("cruzada", R, "measure", "Eficiência cruzada", "n#,##0.00"),
        Col("eficiente", S), Col("barato", S), Col("ef", I, "measure"), Col("ef_sem_pesos", I, "measure"),
        Col("barato_n", I, "measure"),
        Col("valor_pct_mediana", R, "measure", "Valor (% da mediana)", "n#,##0"),
        Col("alem_da_fronteira", R, "measure", "Além da fronteira", "n#,##0.00"),
        Col("eixo_fronteira", R, "measure", "Nota (abaixo de 1) ou além da fronteira (acima)", "n#,##0.00"),
        Col("criterio_decisivo", S, legenda="Critério decisivo"), Col("situacao", S, legenda="Situação"),
        Col("pct_mediana_txt", S, legenda="% da mediana"),
        Col("alem_txt", S, legenda="Além"), Col("cruzada_txt", S, legenda="Cruzada")],
        calcs=[Calc("calc_jogadores", "Jogadores", "COUNT([id])", "integer", formato="n#,##0"),
               Calc("calc_pct_ef", "% eficientes", "SUM([ef]) / COUNT([id])", formato="p0.0%"),
               Calc("calc_pct_sem", "% eficientes sem pesos", "SUM([ef_sem_pesos]) / COUNT([id])", formato="p0.0%"),
               Calc("calc_baratos", "Eficientes baratos", "SUM([barato_n])", "integer", formato="n#,##0")],
        paletas={"situacao": {"Eficiente e barato": VERMELHO, "Eficiente": PRETO, "Não eficiente": CINZA_CLARO}},
        prefixo="scout_")
    pos = Fonte("posicoes", XLSX, [
        Col("posicao", S, legenda="Posição"), Col("ordem", I, "measure"), Col("medida", S, legenda="Medida"),
        Col("valor", R, "measure", "% eficientes", "p0.0%")],
        paletas={"medida": {"Com pesos do AHP": PRETO, "Sem pesos (como em 2018)": CINZA_CLARO}}, prefixo="scout_")
    jc = Fonte("jogador_categorias", XLSX, [
        Col("id", I), Col("categoria", S, legenda="Categoria"), Col("ordem", I, "measure"),
        Col("peso", R, "measure", "Peso no modelo", "p0%"), Col("percentil", I, "measure", "Posição relativa", "n#,##0"),
        Col("jogador", S, legenda="Jogador"), Col("situacao", S, legenda="Situação"), Col("nota_txt", S, legenda="Nota"),
        Col("posicao_txt", S, legenda="Posição no grupo"), Col("valor_txt", S, legenda="Valor de mercado")],
        prefixo="scout_")
    clu = Fonte("clubes", XLSX, [
        Col("clube", S, legenda="Clube"), Col("serie", S, legenda="Série"), Col("colocacao", I, "measure"),
        Col("pontos_por_jogo", R, "measure", "Pontos por jogo", "n#,##0.00"),
        Col("nota_media", R, "measure", "Nota média dos jogadores", "n#,##0.00"),
        Col("pct_eficientes", R, "measure", "Percentual de eficientes", "p0%"),
        Col("receita_2025_mi", R, "measure", "Receita de 2025 (R$ mi)", "n#,##0"),
        Col("eficiencia_clube", R, "measure", "Nota do clube", "n#,##0.00"),
        Col("acima_esperado", R, "measure", "Diferença para o esperado", "n+#,##0.00;-#,##0.00"),
        Col("no_modelo", S), Col("na_fronteira", I, "measure"),
        Col("pct_txt", S, legenda="% eficientes"), Col("nota_txt", S, legenda="Nota média"),
        Col("col_txt", S, legenda="Col."), Col("receita_txt", S, legenda="Receita (R$ mi)"),
        Col("efic_txt", S, legenda="Nota"),
        Col("ppj_txt", S, legenda="Pontos/jogo"), Col("acima_txt", S, legenda="Acima do esperado")],
        calcs=[Calc("calc_corr", "Correlação nota x pontos", "CORR([nota_media], [pontos_por_jogo])",
                    formato="n#,##0.00"),
               Calc("calc_no_modelo", "Clubes no modelo", "COUNT([eficiencia_clube])", "integer", formato="n#,##0"),
               Calc("calc_fronteira", "Clubes na fronteira", "SUM([na_fronteira])", "integer", formato="n#,##0")],
        paletas={"serie": {"Série A": PRETO, "Série B": VERMELHO}}, prefixo="scout_")
    # uma cópia da fonte por página com filtro: o filtro da página (todas=True) não mexe nas outras páginas
    return jog, pos, jc, clu, jog.copia("fr_"), jog.copia("ba_"), clu.copia("cl_"), clu.copia("ce_")


# ---------------------------------------------------------------- 3. páginas
def botoes_menu(pn):
    for (c, _), (x0, y0, x1, y1) in zip(MENU, menu_caixas(MENU, MARCA.x_menu)):
        if c != pn.chave:
            pn.botao(c, (x0, y0, x1, y1))
    i = [c for c, _ in MENU].index(pn.chave)
    pn.botao(MENU[(i + 1) % len(MENU)][0], (1150, 762, 1390, 792))
    pn.botao("inicio", (0, 0, 300, 72))


def nova(chave, titulo, sub):
    p = Pagina(chave, MARCA, MENU)
    p.titulo(titulo, sub)
    return p


def paginas(j, c, F):
    jog, pos, jc, clu, jfr, jba, ccl, cce = F
    nome = dict(MENU)
    out = []
    caixa = lambda r, topo=58: (r[0] + 10, r[1] + topo, r[2] - 10, r[3] - 10)
    sem_eixo = lambda campo, esc: Eixo(campo, esc, mostrar=False)

    # ---------- Início
    ef = j["ef"].mean()
    p = nova("inicio", "Quem entrega mais do que os minutos e o tamanho do clube fariam esperar?",
             f"Com pesos por posição, {br(ef * 100, 1)}% dos {len(j)} jogadores são eficientes; sem eles, seriam "
             f"{br(j['ef_sem_pesos'].mean() * 100, 1)}%. Há {j['barato_n'].sum()} eficientes que valem menos que a "
             f"mediana da posição.")
    kp = p.faixa_kpi(20, 150, 1380, 240, ["Jogadores avaliados", "Eficientes com os pesos",
                                         "Seriam eficientes sem os pesos", "Eficientes abaixo da mediana de valor"])
    r = (20, 255, 900, 750)
    p.cartao(*r, "Percentual de eficientes por posição", "Preto: com os pesos do AHP. Cinza: sem pesos (como em 2018).")
    p.cartao(915, 255, 1380, 750, "Como ler")
    p.texto_quebrado(935, 292,
                     "DEA compara o que cada jogador produz com o que recebe (minutos e tamanho do clube; no ataque, "
                     "também xG + xA), só entre quem joga na mesma posição. Nota 1 = eficiente.\n"
                     "Sem pesos, cada jogador escolhe as estatísticas que mais o favorecem e metade do grupo vira "
                     "eficiente. Os pesos do AHP fixam quanto gols, assistências, defesa e erros valem em cada posição.\n"
                     "Nas próximas páginas: quanto cada eficiente passa da fronteira, os eficientes baratos, a ficha de "
                     "cada jogador e a relação com os pontos dos clubes.", 420, 13, "r", CINZA_TXT)
    pn = Painel("inicio", nome["inicio"], p.salvar(FUNDOS))
    for k_, calc in enumerate(["calc_jogadores", "calc_pct_ef", "calc_pct_sem", "calc_baratos"]):
        pn.planilha(kpi(f"Início: {calc}", jog, jog.calc(calc)), kp[k_])
    barras = Planilha("Início: eficientes por posição", pos, linhas=[pos.d("posicao"), pos.d("medida")],
                      colunas=[pos.soma("valor")], cor_campo=pos.d("medida"), texto=pos.soma("valor"), rotulos=True,
                      ordem=(pos.d("posicao"), pos.soma("ordem"), "ASC"),
                      eixos=[Eixo(pos.soma("valor"), "cols")], fonte_rot=10)
    pn.planilha(barras, caixa(r))
    botoes_menu(pn)
    out.append(pn)

    # ---------- Fronteira
    p = nova("fronteira", "Quem são os eficientes e quanto passam da fronteira?",
             "1,00 é a fronteira formada pelos demais jogadores do grupo; 1,60 é ir 60% além dela. Escolha a posição.")
    r1, rf, r2 = (20, 150, 700, 750), (715, 150, 1380, 230), (715, 245, 1380, 750)
    p.cartao(*r1, "Eficientes, do que mais passa da fronteira ao que menos passa")
    p.cartao(*rf, "Posição")
    p.cartao(*r2, "Critério decisivo de cada eficiente")
    pn = Painel("fronteira", nome["fronteira"], p.salvar(FUNDOS))
    so_ef = Filtro(jfr.d("eficiente"), ["Sim"])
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
                 filtros=[Filtro(jfr.d("eficiente"), ["Sim"]), Filtro(jfr.d("posicao"), None, todas=True)],
                 ordem=(jfr.d("jogador"), jfr.media("alem_da_fronteira"), "DESC"))
    pn.planilha(b, caixa(r1, 44))
    pn.planilha(t, caixa(r2, 44))
    pn.filtro(b, jfr.d("posicao"), (rf[0] + 120, rf[1] + 22, rf[2] - 16, rf[3] - 18))
    botoes_menu(pn)
    out.append(pn)

    # ---------- Baratos
    n_bar = int(j["barato_n"].sum())
    p = nova("baratos", "Quem é eficiente e vale menos que a mediana da posição?",
             f"{n_bar} eficientes valem menos que a mediana do grupo. Em vermelho no gráfico; "
             f"{int(j['valor_pct_mediana'].isna().sum())} jogadores sem valor de mercado na fonte ficam de fora.")
    p.cartao(*r1, "Valor de mercado x eficiência",
             "Vermelho: eficiente e barato. Preto: eficiente. Cinza: não eficiente. Valor em escala logarítmica.")
    p.cartao(*rf, "Posição")
    p.cartao(*r2, "Eficientes abaixo da mediana, pela eficiência cruzada")
    pn = Painel("baratos", nome["baratos"], p.salvar(FUNDOS))
    d = Planilha("Baratos: valor x eficiência", jba, linhas=[jba.media("eixo_fronteira")],
                 colunas=[jba.media("valor_pct_mediana")], marca="Circle", cor_campo=jba.d("situacao"),
                 detalhe=[jba.d("jogador")], filtros=[Filtro(jba.d("posicao"), None, todas=True),
                                                         NaoNulo(jba.media("valor_pct_mediana"))], tamanho="0.6",
                 eixos=[Eixo(jba.media("valor_pct_mediana"), "cols", titulo="Valor (% da mediana do grupo)", log=True),
                        Eixo(jba.media("eixo_fronteira"), "rows", titulo="Nota (abaixo de 1) ou além da fronteira")],
                 linha_ref=(jba.media("eixo_fronteira"), 1, "Fronteira"))
    t = Planilha("Baratos: eficientes baratos", jba, linhas=[jba.d("jogador"), jba.d("grupo"), jba.d("pct_mediana_txt"),
                                                         jba.d("cruzada_txt")],
                 marca="Text", texto=jba.media("cruzada"), ajuste="fit-width",
                 tabela={"tam": 10, "larg": [240, 100, 95, 70], "ocultar_medida": True},
                 filtros=[Filtro(jba.d("barato"), ["Sim"]), Filtro(jba.d("posicao"), None, todas=True)],
                 ordem=(jba.d("jogador"), jba.media("cruzada"), "DESC"))
    pn.planilha(d, caixa(r1, 64))
    pn.planilha(t, caixa(r2, 44))
    pn.filtro(d, jba.d("posicao"), (rf[0] + 120, rf[1] + 22, rf[2] - 16, rf[3] - 18))
    botoes_menu(pn)
    out.append(pn)

    # ---------- Jogador
    p = nova("jogador", "Onde cada jogador se destaca no grupo?",
             "Escolha um jogador. As barras mostram a posição relativa por 90 minutos, de 0 a 100, em cada categoria "
             "do modelo; 50 é o meio do grupo.")
    rfj = (20, 150, 520, 240)
    p.cartao(*rfj, "Jogador")
    kp = p.faixa_kpi(535, 150, 1380, 240, ["Situação", "Nota", "Posição no grupo", "Valor de mercado"])
    rb, rl = (20, 255, 900, 750), (915, 255, 1380, 750)
    p.cartao(*rb, "Posição relativa no grupo, por categoria", "0 a 100 por 90 minutos; 50 é o meio do grupo.")
    p.cartao(*rl, "Como ler")
    p.texto_quebrado(935, 292,
                     "O DEA não usa essas barras diretamente: ele trabalha com totais da temporada e considera minutos, "
                     "valor do elenco e, no ataque, xG + xA. Por isso um jogador pode ser eficiente sem estar acima de "
                     "50 em tudo.\nPasse o mouse numa barra para ver o peso da categoria na nota.",
                     420, 13, "r", CINZA_TXT)
    pn = Painel("jogador", nome["jogador"], p.salvar(FUNDOS))
    fj = lambda: Filtro(jc.d("jogador"), [JOGADOR_INICIAL], todas=True)
    for k_, col in enumerate(["situacao", "nota_txt", "posicao_txt", "valor_txt"]):
        pn.planilha(kpi(f"Jogador: {col}", jc, jc.d(col), tam=17, filtros=[fj()]), kp[k_])
    bj = Planilha("Jogador: categorias", jc, linhas=[jc.d("categoria")], colunas=[jc.media("percentil")], cor=PRETO,
                  texto=jc.media("percentil"), rotulos=True, dica=[jc.media("peso")], filtros=[fj()],
                  ordem=(jc.d("categoria"), jc.minimo("ordem"), "ASC"),
                  eixos=[Eixo(jc.media("percentil"), "cols", minimo=0, maximo=100)],
                  linha_ref=(jc.media("percentil"), 50, "Meio do grupo"))
    pn.planilha(bj, caixa(rb, 64))
    pn.filtro(bj, jc.d("jogador"), (rfj[0] + 16, rfj[1] + 44, rfj[2] - 16, rfj[3] - 12))
    botoes_menu(pn)
    out.append(pn)

    # ---------- Clubes
    p = nova("clubes", "Clubes que pontuam mais têm jogadores mais eficientes?",
             "Sim, em parte: a correlação entre a nota média do clube e os pontos por jogo é de 0,46 "
             "(mais forte na Série A).")
    kp = p.faixa_kpi(20, 150, 360, 240, ["Correlação nota x pontos"])
    rs = (975, 150, 1380, 230)
    p.cartao(*rs, "Série")
    rd, rt = (20, 255, 760, 750), (775, 255, 1380, 750)
    p.cartao(*rd, "Nota média x pontos por jogo", "Preto: Série A. Vermelho: Série B.")
    p.cartao(*rt, "Clubes pelo percentual de eficientes")
    pn = Painel("clubes", nome["clubes"], p.salvar(FUNDOS))
    fs = lambda: Filtro(ccl.d("serie"), None, todas=True)
    pn.planilha(kpi("Clubes: correlação", ccl, ccl.calc("calc_corr"), filtros=[fs()]), kp[0])
    dc = Planilha("Clubes: nota x pontos", ccl, linhas=[ccl.media("pontos_por_jogo")], colunas=[ccl.media("nota_media")],
                  marca="Circle", cor_campo=ccl.d("serie"), detalhe=[ccl.d("clube")], texto=ccl.d("clube"),
                  rotulos=True, filtros=[fs()], tamanho="0.5", fonte_rot=9,
                  eixos=[Eixo(ccl.media("nota_media"), "cols", titulo="Nota média dos jogadores",
                                minimo=round(c["nota_media"].min() - 0.02, 2), maximo=round(c["nota_media"].max() + 0.02, 2)),
                         Eixo(ccl.media("pontos_por_jogo"), "rows", titulo="Pontos por jogo")])
    tc = Planilha("Clubes: percentual de eficientes", ccl, linhas=[ccl.d("clube"), ccl.d("serie"), ccl.d("pct_txt"),
                                                                   ccl.d("nota_txt"), ccl.d("ppj_txt")],
                  marca="Text", texto=ccl.media("pontos_por_jogo"), filtros=[fs()], ajuste="fit-width",
                  tabela={"tam": 10, "larg": [170, 70, 95, 90, 110], "ocultar_medida": True},
                  ordem=(ccl.d("clube"), ccl.media("pct_eficientes"), "DESC"))
    pn.planilha(dc, caixa(rd, 64))
    pn.planilha(tc, caixa(rt, 44))
    pn.filtro(dc, ccl.d("serie"), (rs[0] + 100, rs[1] + 22, rs[2] - 16, rs[3] - 18))
    botoes_menu(pn)
    out.append(pn)

    # ---------- Clube eficiente
    p = nova("clube_eficiente", "Que clubes fazem mais com o dinheiro que têm?",
             "Flamengo e Palmeiras lideram a Série A. O Botafogo, 3ª maior receita e 17º lugar, tem a 2ª menor nota "
             "(0,50). O modelo do artigo de 2016 deixava 14 de 20 na fronteira; o ajustado deixa 1 por série.")
    kp = p.faixa_kpi(20, 150, 700, 240, ["Clubes no modelo", "Clubes na fronteira"])
    p.cartao(*rs, "Série")
    p.cartao(*rd, "Nota do clube (1 = na fronteira)", "Preto: Série A. Vermelho: Série B.")
    p.cartao(*rt, "Receita e eficiência por clube", "Acima do esperado: nota do clube menos a esperada pela receita.")
    pn = Painel("clube_eficiente", nome["clube_eficiente"], p.salvar(FUNDOS))
    fs2 = lambda: Filtro(cce.d("serie"), None, todas=True)
    no_mod = lambda: Filtro(cce.d("no_modelo"), ["Sim"])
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
    botoes_menu(pn)
    out.append(pn)

    # ---------- Método e limites
    p = nova("metodo", "Como foi feito e o que a análise não diz",
             "Da pergunta do artigo de 2018 às análises, com o motivo de cada escolha.")
    p.cartao(20, 150, 690, 750, "Etapas")
    etapas = ["Pergunta e método do artigo de 2018 (DEA em sete ligas europeias).",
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
              "ajustado (log, saídas por jogo, pesos 50/25/25) porque o original deixa quase todos na fronteira."]
    y = 192
    for i, e in enumerate(etapas, 1):
        p.texto(40, y, f"{i:02d}", 15, "g", PRETO)
        y = p.texto_quebrado(78, y + 1, e, 590, 12.5, "r", CINZA_TXT, 1.3) + 4
    p.cartao(705, 150, 1380, 750, "Limites")
    limites = ["Eficiente não é o mesmo que melhor: a nota compara cada um só com o próprio grupo, com as variáveis e "
               "os pesos escolhidos.",
               "Competições misturadas: gols na Série B ou nas fases iniciais das copas contam como os da Série A.",
               "Pesos de um único respondente, sem teste de consistência.",
               "Temporada parcial: Série A com 353 de 380 partidas; Série B sem os playoffs; copas sem as finais.",
               "72 jogadores sem valor de mercado na fonte; o valor do elenco soma só os que têm.",
               "Clubes: receita de 2025 contra campeonato de 2026; 6 clubes da Série B sem receita encontrada."]
    y = 192
    for li in limites:
        p.d.ellipse([int(v * 2) for v in (724, y + 6, 732, y + 14)], fill="#8A8683")
        y = p.texto_quebrado(744, y, li, 610, 13, "r", PRETO, 1.35) + 6
    p.texto(724, y + 16, "Projeto e artigo: github.com/safsalles/portfolio-ds", 13, "b", PRETO)
    pn = Painel("metodo", nome["metodo"], p.salvar(FUNDOS))
    botoes_menu(pn)
    out.append(pn)
    return out


def main():
    j, c = preparar()
    F = fontes()
    pns = paginas(j, c, F)
    saida = gerar(AQUI / "vasco-scout.twb", list(F), pns)
    print("gravado:", saida)


if __name__ == "__main__":
    main()
