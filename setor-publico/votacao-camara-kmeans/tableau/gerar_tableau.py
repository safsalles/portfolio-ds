"""Gera o painel Vasco Política no Tableau, em português e em inglês, com as mesmas 6 páginas e os mesmos números do
painel Power BI.

Passos (para cada idioma):
  1. tabelas do painel em tableau/dados.xlsx (PT) ou dados-en.xlsx (EN), a partir de powerbi/dados/*.csv
  2. fundo de cada página em tableau/fundos/ ou fundos-en/, desenhado em Pillow (padrão visual A)
  3. pasta de trabalho: tableau/vasco-politica.twb (PT) e vasco-politics.twb (EN)
Os textos em inglês vêm dos dicionários de powerbi/traduzir_en.py (os mesmos do Power BI EN).

Uso: py powerbi/gerar_pbip.py  e depois  py tableau/gerar_tableau.py [pt] [en]   (sem argumento: os dois)
Ao abrir no Tableau Public: "Gerar novamente a extração" em cada fonte. O .twb tem caminhos desta máquina e fica
fora do git; o script o refaz.
"""
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd
from PIL import Image

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
PORTFOLIO = RAIZ.parents[1]
sys.path.insert(0, str(PORTFOLIO / "auxiliar" / "padrao-paineis" / "tableau"))
sys.path.insert(0, str(RAIZ / "powerbi"))
from traduzir_en import DADOS as DADOS_EN, MEDIDAS as MEDIDAS_EN, TEXTOS as TEXTOS_EN, tema_en  # noqa: E402
from vasco_fundo import CINZA_TXT, S, Marca, Pagina, PRETO, menu_caixas, z  # noqa: E402
from vasco_twb import (Col, Eixo, Filtro, Fonte, NaoNulo, Painel, Planilha, CINZA_CLARO, CINZA_MED,  # noqa: E402
                       VERMELHO, gerar, kpi)

DADOS = RAIZ / "powerbi" / "dados"
LOGO = PORTFOLIO / "auxiliar" / "marca-vasco" / "saida" / "politica" / "logo-512.png"
MENU_PT = [("inicio", "Início"), ("blocos", "Blocos"), ("partidos", "Partidos"), ("votacoes", "Votações"),
           ("arvore", "Árvore"), ("metodo", "Método e limites")]
RODAPE = ("Empresa fictícia. Dados públicos da Câmara dos Deputados, votações em plenário de 2016. Análise refeita do "
          "artigo do XXII ENMC (2019).")
# rótulos de colunas do Tableau que não aparecem no Power BI
EXTRA_EN = {"G1": "G1", "G2": "G2"}


def br(v, casas=1, pct=True):
    """Número no formato brasileiro (as frases em português são a chave da tradução)."""
    s = f"{v * 100 if pct else v:,.{casas}f}".replace(",", "x").replace(".", ",").replace("x", ".")
    return s + ("%" if pct else "")


class Idioma:
    def __init__(self, cod):
        self.cod, self.en = cod, cod == "en"
        self.faltas = set()
        self.xlsx = AQUI / ("dados-en.xlsx" if self.en else "dados.xlsx")
        self.fundos = AQUI / ("fundos-en" if self.en else "fundos")
        self.twb = AQUI / ("vasco-politics.twb" if self.en else "vasco-politica.twb")
        self.prefixo = "politics_" if self.en else "politica_"
        self.menu = [(c, self.t(n)) for c, n in MENU_PT]
        self.marca = Marca(self.t("Vasco Política"), LOGO, self.t(RODAPE), x_menu=420)

    def t(self, s):
        """Texto da tela no idioma (o português é a chave)."""
        if not self.en:
            return s
        for d in (EXTRA_EN, TEXTOS_EN, MEDIDAS_EN):
            if s in d:
                return d[s]
        self.faltas.add(s)
        return s

    def dado(self, v):
        return DADOS_EN.get(v, v) if self.en else v

    def num(self, v, casas=1, pct=True):
        """Número que aparece sozinho na tela, no formato do idioma."""
        s = br(v, casas, pct)
        return s.replace(",", "x").replace(".", ",").replace("x", ".") if self.en else s


# ---------------------------------------------------------------- 1. dados
def preparar(L):
    de = " of " if L.en else " de "
    r = pd.read_csv(DADOS / "resumo.csv").iloc[0].to_dict()
    r["pt_txt"] = f"{int(r['pt_g2'])}{de}{int(r['pt_total'])}"
    r["top12_txt"] = f"{int(r['top12_pec241'])}{de}12"
    gk = pd.read_csv(DADOS / "grupos_k.csv")
    gk["k_txt"] = gk["k"].astype(str)
    gk["destaque"] = gk["k"].map(lambda k: "k = 2" if k == 2 else "outros")
    pp = pd.read_csv(DADOS / "partidos.csv")
    pp["dividido"] = pp["dividido"].map(L.dado)
    pp["pct_txt"] = pp["pct_maioria"].map(L.num)
    pp["g1_txt"], pp["g2_txt"] = pp["G1"].astype(str), pp["G2"].astype(str)
    pb = pd.read_csv(DADOS / "partidos_bloco.csv")
    pb["ordem_bloco"] = pb["bloco"].map({"G1": 1, "G2": 2})
    pr = pd.read_csv(DADOS / "proposicoes.csv")
    if L.en:
        pr["rotulo"] = pr["rotulo"].map(tema_en)
    pr["destaque"] = pr["ordem"].map(lambda o: "maior" if o == 1 else "outras")
    fx = pd.read_csv(DADOS / "faixas.csv")
    vt = pd.read_csv(DADOS / "votacoes.csv")
    vt["g1_txt"] = vt["pct_sim_G1"].map(lambda v: L.num(v, 0))
    vt["g2_txt"] = vt["pct_sim_G2"].map(lambda v: L.num(v, 0))
    av = pd.read_csv(DADOS / "arvore.csv")
    av["destaque"] = av["ordem"].map(lambda o: "principal" if o == 1 else "outras")
    abas = {"resumo": pd.DataFrame([r]), "grupos_k": gk, "partidos": pp, "partidos_bloco": pb, "proposicoes": pr,
            "faixas": fx, "votacoes": vt, "arvore": av}
    # só regrava a planilha se os dados mudaram (planilha nova obriga a recriar as extrações no Tableau)
    marca_ = hashlib.sha256("".join(df.to_csv(index=False) for df in abas.values()).encode()).hexdigest()
    selo = L.xlsx.with_suffix(".sha256")
    if not (L.xlsx.exists() and selo.exists() and selo.read_text() == marca_):
        with pd.ExcelWriter(L.xlsx) as xl:
            for nome, df in abas.items():
                df.to_excel(xl, sheet_name=nome, index=False)
        selo.write_text(marca_)
    return r


# ---------------------------------------------------------------- 2. fontes
def fontes(L):
    t, X = L.t, L.xlsx
    R, I, S_ = "real", "integer", "string"
    pre = L.prefixo
    P1, INT, D2 = "p0.0%", "n#,##0", "n#,##0.00"
    res = Fonte("resumo", X, [
        Col("n_deputados", R, "measure", t("Deputados"), INT), Col("n_votacoes", R, "measure", t("Votações"), INT),
        Col("n_partidos", R, "measure", t("Partidos"), INT), Col("blocos", R, "measure", t("Blocos de voto"), INT),
        Col("silhueta_k2", R, "measure", t("Silhueta com 2 blocos"), D2),
        Col("g1", R, "measure", t("Deputados no G1"), INT), Col("g2", R, "measure", t("Deputados no G2"), INT),
        Col("pct_sim_g1", R, "measure", t("Sim no G1"), P1),
        Col("partidos_em_um_so_grupo", R, "measure", t("Partidos inteiros em um bloco"), INT),
        Col("pct_deputados_no_grupo_majoritario_do_partido", R, "measure", t("No bloco do partido"), P1),
        Col("partido_mais_dividido_pct", R, "measure", t("Partido mais dividido"), P1),
        Col("votacoes_diferenca_maior_50pp", R, "measure", t("Diferença acima de 50 pontos"), INT),
        Col("votacoes_diferenca_menor_10pp", R, "measure", t("Diferença abaixo de 10 pontos"), INT),
        Col("votacoes_sim_menor_10pct", R, "measure", t("Menos de 10% de sim"), INT),
        Col("arvore_acuracia", R, "measure", t("Acerto no treino"), P1),
        Col("arvore_acuracia_cv10", R, "measure", t("Acerto na validação"), P1),
        Col("pct_segue_regra_principal", R, "measure", t("Acerto só com a PEC 241"), P1),
        Col("arvore25_acuracia", R, "measure", t("Acerto com 25 grupos"), P1),
        Col("v_principal_sim_g1", R, "measure", t("PEC 241 sim no G1"), P1),
        Col("pt_txt", S_, legenda=t("PT no G2")), Col("top12_txt", S_, legenda=t("Top 12 da PEC 241"))], prefixo=pre)
    gk = Fonte("grupos_k", X, [
        Col("k", I, "measure"), Col("k_txt", S_, legenda=t("Número de grupos (k)")),
        Col("soma_variancia", R, "measure", t("Soma da variância"), INT),
        Col("silhueta", R, "measure", t("Silhueta média"), D2), Col("destaque", S_)],
        paletas={"destaque": {"k = 2": VERMELHO, "outros": CINZA_CLARO}}, prefixo=pre)
    pp = Fonte("partidos", X, [
        Col("partido", S_, legenda=t("Partido")), Col("ordem", I, "measure"), Col("dividido", S_),
        Col("pct_maioria", R, "measure", t("No bloco maior"), P1),
        Col("g1_txt", S_, legenda="G1"), Col("g2_txt", S_, legenda="G2"),
        Col("pct_txt", S_, legenda=t("% no bloco maior"))], prefixo=pre)
    pb = Fonte("partidos_bloco", X, [
        Col("partido", S_, legenda=t("Partido")), Col("ordem", I, "measure"), Col("bloco", S_, legenda=t("Bloco")),
        Col("deputados", I, "measure", t("Deputados"), INT), Col("ordem_bloco", I, "measure")],
        paletas={"bloco": {"G1": CINZA_CLARO, "G2": VERMELHO}}, prefixo=pre)
    pr = Fonte("proposicoes", X, [
        Col("rotulo", S_, legenda=t("Proposição")), Col("ordem", I, "measure"),
        Col("diferenca", R, "measure", t("Diferença média"), P1), Col("destaque", S_)],
        paletas={"destaque": {"maior": VERMELHO, "outras": CINZA_MED}}, prefixo=pre)
    fx = Fonte("faixas", X, [
        Col("ordem", I, "measure"), Col("faixa", S_, legenda=t("Diferença (pontos)")),
        Col("votacoes", I, "measure", t("Votações"), INT)], prefixo=pre)
    vt = Fonte("votacoes", X, [
        Col("ordem", I, "measure"), Col("votacao", S_, legenda=t("Votação")),
        Col("descricao", S_, legenda=t("Descrição")),
        Col("g1_txt", S_, legenda=t("Sim no G1")), Col("g2_txt", S_, legenda=t("Sim no G2"))], prefixo=pre)
    av = Fonte("arvore", X, [
        Col("ordem", I, "measure"), Col("rotulo", S_, legenda=t("Votação")),
        Col("importancia_arvore", R, "measure", t("Importância"), P1), Col("destaque", S_)],
        paletas={"destaque": {"principal": VERMELHO, "outras": CINZA_MED}}, prefixo=pre)
    return res, gk, pp, pb, pr, fx, vt, av


# ---------------------------------------------------------------- 3. páginas
def paginas(L, r, F):
    t = L.t
    res, gk, pp, pb, pr, fx, vt, av = F
    MENU = L.menu
    nome = dict(MENU)
    out = []
    caixa = lambda rr, topo=50: (rr[0] + 10, rr[1] + topo, rr[2] - 10, rr[3] - 10)

    def nova(chave, titulo, sub):
        i = [c for c, _ in MENU_PT].index(chave)
        prox = "Voltar ao início »" if i == len(MENU_PT) - 1 else f"Próximo: {MENU_PT[i + 1][1]} »"
        p = Pagina(chave, L.marca, MENU, proximo=t(prox))
        p.titulo(t(titulo), t(sub))
        return p

    def fim(pn):
        for (c_, _), ret in zip(MENU, menu_caixas(MENU, L.marca.x_menu)):
            if c_ != pn.chave:
                pn.botao(c_, ret)
        i = [c_ for c_, _ in MENU].index(pn.chave)
        pn.botao(MENU[(i + 1) % len(MENU)][0], (1150, 762, 1390, 792))
        pn.botao("inicio", (0, 0, 300, 72))
        out.append(pn)

    def kpis(pn, caixas, campos, prefixo):
        for k, c in enumerate(campos):
            pn.planilha(kpi(f"{prefixo}: número {k + 1}", res, c), caixas[k])

    def faixa(p, rotulos):
        return p.faixa_kpi(20, 150, 1380, 240, [t(x) for x in rotulos])

    def cartao(p, ret, titulo=None, sub=None):
        p.cartao(*ret, *(t(x) for x in (titulo, sub) if x))

    # ---------- Início
    p = nova("inicio", "Os 25 partidos votam como 25 grupos?",
             f"Não. Os votos de {int(r['n_deputados'])} deputados em {int(r['n_votacoes'])} votações de 2016 formam "
             f"{int(r['blocos'])} blocos, separados sobretudo pela PEC 241 (teto de gastos).")
    kp = faixa(p, ["Deputados", "Votações em plenário", "Partidos", "Blocos de voto"])
    rg = (20, 255, 900, 750)
    cartao(p, rg, "Silhueta média do k-means por número de grupos (maior é melhor)", "O pico está em 2 blocos.")
    cartao(p, (915, 255, 1380, 500), "Por onde começar")
    itens = ["1. Blocos: quantos grupos o voto sustenta", "2. Partidos: quem fica em cada bloco",
             "3. Votações: o que separa os blocos", "4. Árvore: as votações-chave", "5. Método e limites"]
    ret_itens = []
    for k, it in enumerate(itens):
        y = 300 + k * 39
        p.texto(935, y + 8, f"{t(it)}  »", 13, "r", PRETO)
        ret_itens.append((925, y, 1370, y + 34))
        if k < len(itens) - 1:
            p.linha(935, y + 36, 1360)
    p.texto(925, 512, t("Em uma linha"), 15, "g", PRETO)
    frases = [(r["pct_deputados_no_grupo_majoritario_do_partido"],
               "dos deputados estão no bloco da maioria do seu partido"),
              (r["v_principal_sim_g1"], f"do G1 votou sim na PEC 241, contra {br(r['v_principal_sim_g2'])} do G2"),
              (r["arvore_acuracia_cv10"], "de acerto da árvore de decisão em validação cruzada")]
    for k, (v, txt) in enumerate(frases):
        y = 542 + k * 70
        p.cartao(915, y, 1380, y + 60)
        p.texto(935, y + 30, L.num(v), 20, "r", PRETO, "lm")
        p.texto_quebrado(1040, y + 12, t(txt), 320, 11.5, "r", CINZA_TXT, 1.3)
    pn = Painel("inicio", nome["inicio"], p.salvar(L.fundos))
    kpis(pn, kp, [res.soma("n_deputados"), res.soma("n_votacoes"), res.soma("n_partidos"), res.soma("blocos")],
         "Início")
    sil = Planilha("Início: silhueta por k", gk, colunas=[gk.d("k_txt")], linhas=[gk.soma("silhueta")],
                   cor_campo=gk.d("destaque"), texto=gk.soma("silhueta"), rotulos=True,
                   filtros=[NaoNulo(gk.soma("silhueta"))], ordem=(gk.d("k_txt"), gk.minimo("k"), "ASC"),
                   eixos=[Eixo(gk.soma("silhueta"), "rows", mostrar=False)], fonte_rot=9)
    pn.planilha(sil, caixa(rg, 64))
    for k, ret in enumerate(ret_itens):
        pn.botao(MENU[k + 1][0], ret)
    fim(pn)

    # ---------- Blocos
    p = nova("blocos", "Quantos blocos de voto existem?",
             f"Dois. A silhueta média é máxima com 2 grupos ({br(r['silhueta_k2'], 2, False)}) e cai para "
             f"{br(r['silhueta_k3'], 2, False)} com 3; a soma da variância também para de cair rápido depois de 2.")
    kp = faixa(p, [f"Silhueta com 2 blocos (com 3: {br(r['silhueta_k3'], 2, False)})",
                   f"Deputados no G1 ({br(r['pct_g1'])})", f"Deputados no G2 ({br(r['pct_g2'])})",
                   f"Votos sim no G1 (G2: {br(r['pct_sim_g2'])})"])
    rc, rs, rl = (20, 255, 690, 750), (705, 255, 1380, 540), (705, 555, 1380, 750)
    cartao(p, rc, "Cotovelo: soma da variância dentro dos grupos, de 1 a 25 grupos")
    cartao(p, rs, "Silhueta média por número de grupos")
    cartao(p, rl, "Como ler")
    p.texto_quebrado(725, 590, t("Cada deputado é uma linha com 195 votos (sim = 1; não ou ausente = 0). O k-means "
                                 "junta quem vota parecido. No cotovelo, a curva despenca de 1 para 2 grupos e depois "
                                 "desce devagar: grupos extras quase não explicam nada. Na silhueta, perto de 1 é grupo "
                                 "bem separado; o maior valor aparece com 2."), 640, 12, "r", CINZA_TXT, 1.35)
    pn = Painel("blocos", nome["blocos"], p.salvar(L.fundos))
    kpis(pn, kp, [res.soma("silhueta_k2"), res.soma("g1"), res.soma("g2"), res.soma("pct_sim_g1")], "Blocos")
    cot = Planilha("Blocos: cotovelo", gk, colunas=[gk.d("k_txt")], linhas=[gk.soma("soma_variancia")], marca="Line",
                   cor=PRETO, ordem=(gk.d("k_txt"), gk.minimo("k"), "ASC"),
                   eixos=[Eixo(gk.soma("soma_variancia"), "rows", minimo=9000)])
    s2 = Planilha("Blocos: silhueta", gk, colunas=[gk.d("k_txt")], linhas=[gk.soma("silhueta")], marca="Line",
                  cor=PRETO, filtros=[NaoNulo(gk.soma("silhueta"))], ordem=(gk.d("k_txt"), gk.minimo("k"), "ASC"),
                  eixos=[Eixo(gk.soma("silhueta"), "rows")])
    pn.planilha(cot, caixa(rc))
    pn.planilha(s2, caixa(rs))
    fim(pn)

    # ---------- Partidos
    p = nova("partidos", "Os partidos se dividem entre os blocos?",
             f"Pouco. {int(r['partidos_em_um_so_grupo'])} dos {int(r['n_partidos'])} partidos ficam inteiros em um "
             "bloco. O G2 reúne PT, PCdoB, PSOL, REDE e quase todo o PDT; o G1 reúne o resto.")
    kp = faixa(p, ["Partidos inteiros em um bloco", "Deputados no bloco da maioria do partido",
                   "Deputados do PT no G2", "AVANTE no seu bloco maior (o mais dividido)"])
    re_, rt = (20, 255, 900, 750), (915, 255, 1380, 750)
    cartao(p, re_, "Deputados de cada partido por bloco", "Cinza: G1. Vermelho: G2.")
    cartao(p, rt, "Partidos que se dividem entre os blocos")
    pn = Painel("partidos", nome["partidos"], p.salvar(L.fundos))
    kpis(pn, kp, [res.soma("partidos_em_um_so_grupo"), res.soma("pct_deputados_no_grupo_majoritario_do_partido"),
                  res.d("pt_txt"), res.soma("partido_mais_dividido_pct")], "Partidos")
    emp = Planilha("Partidos: deputados por bloco", pb, linhas=[pb.d("partido")], colunas=[pb.soma("deputados")],
                   cor_campo=pb.d("bloco"), texto=pb.soma("deputados"), rotulos=True, ordem=[(pb.d("partido"), pb.minimo("ordem"), "ASC"),
                                                   (pb.d("bloco"), pb.minimo("ordem_bloco"), "DESC")],
                   eixos=[Eixo(pb.soma("deputados"), "cols")], fonte_rot=9)
    tab = Planilha("Partidos: divididos", pp, linhas=[pp.d("partido"), pp.d("g1_txt"), pp.d("g2_txt"), pp.d("pct_txt")],
                   marca="Text", texto=pp.minimo("ordem"), ajuste="fit-width",
                   tabela={"tam": 11, "larg": [120, 70, 70, 140], "ocultar_medida": True},
                   filtros=[Filtro(pp.d("dividido"), [L.dado("Sim")])],
                   ordem=(pp.d("partido"), pp.minimo("ordem"), "ASC"))
    pn.planilha(emp, caixa(re_, 64))
    pn.planilha(tab, caixa(rt, 44))
    fim(pn)

    # ---------- Votações
    p = nova("votacoes", "Que votações separam os blocos?",
             f"As do ajuste fiscal de 2016: as {int(r['top12_pec241'])} votações que mais separam os blocos são da "
             f"PEC 241. Em {int(r['votacoes_diferenca_menor_10pp'])} das {int(r['n_votacoes'])}, porém, os blocos "
             "votam parecido.")
    kp = faixa(p, ["Das 12 que mais separam são da PEC 241", "Votações com mais de 50 pontos de diferença",
                   "Votações com menos de 10 pontos de diferença", "Votações com menos de 10% de sim"])
    rp, rf, rt = (20, 255, 690, 545), (20, 560, 690, 750), (705, 255, 1380, 750)
    cartao(p, rp, "Proposições que mais separam", "Diferença média no % de sim entre G1 e G2.")
    cartao(p, rf, "Votações por diferença entre os blocos (pontos percentuais)")
    cartao(p, rt, "As 10 votações que mais separam os blocos")
    pn = Painel("votacoes", nome["votacoes"], p.salvar(L.fundos))
    kpis(pn, kp, [res.d("top12_txt"), res.soma("votacoes_diferenca_maior_50pp"),
                  res.soma("votacoes_diferenca_menor_10pp"), res.soma("votacoes_sim_menor_10pct")], "Votações")
    bp = Planilha("Votações: proposições", pr, linhas=[pr.d("rotulo")], colunas=[pr.soma("diferenca")],
                  cor_campo=pr.d("destaque"), texto=pr.soma("diferenca"), rotulos=True,
                  ordem=(pr.d("rotulo"), pr.minimo("ordem"), "ASC"),
                  eixos=[Eixo(pr.soma("diferenca"), "cols", mostrar=False)], fonte_rot=9, larg_cab=[235])
    bf = Planilha("Votações: faixas", fx, colunas=[fx.d("faixa")], linhas=[fx.soma("votacoes")], cor=CINZA_MED,
                  texto=fx.soma("votacoes"), rotulos=True, ordem=(fx.d("faixa"), fx.minimo("ordem"), "ASC"),
                  eixos=[Eixo(fx.soma("votacoes"), "rows", mostrar=False)], fonte_rot=9, todos_rotulos=True)
    tv = Planilha("Votações: as 10 que mais separam", vt,
                  linhas=[vt.d("votacao"), vt.d("descricao"), vt.d("g1_txt"), vt.d("g2_txt")], marca="Text",
                  texto=vt.minimo("ordem"), ajuste="fit-width",
                  tabela={"tam": 10, "larg": [60, 400, 75, 75], "ocultar_medida": True},
                  ordem=(vt.d("votacao"), vt.minimo("ordem"), "ASC"))
    pn.planilha(bp, caixa(rp, 64))
    pn.planilha(bf, caixa(rf, 44))
    pn.planilha(tv, caixa(rt, 44))
    fim(pn)

    # ---------- Árvore
    p = nova("arvore", "Quais votações bastam para dizer o bloco de um deputado?",
             f"Uma só já acerta {br(r['pct_segue_regra_principal'])}: quem votou sim na PEC 241 está no G1. "
             f"A árvore completa usa {int(r['arvore_n_votacoes_usadas'])} votações e acerta "
             f"{br(r['arvore_acuracia_cv10'])} em validação cruzada.")
    kp = faixa(p, ["Acerto só com a PEC 241", f"Acerto da árvore no treino ({int(r['arvore_erros'])} erros)",
                   "Acerto em validação cruzada (10 partes)", f"Acerto com 25 grupos ({int(r['arvore25_erros'])} erros)"])
    ra, ri, rl = (20, 255, 900, 750), (915, 255, 1380, 545), (915, 560, 1380, 750)
    cartao(p, ra, "Árvore de decisão: cada pergunta é um voto sim ou não")
    img = Image.open(RAIZ / "powerbi" / "arvore-en.png" if L.en else DADOS / "arvore.png").convert("RGB")
    larg, alt = 860, int(860 * img.height / img.width)
    if alt > 440:
        alt, larg = 440, int(440 * img.width / img.height)
    img = img.resize((larg * S, alt * S), Image.LANCZOS)
    x0 = 20 + (880 - larg) // 2
    p.img.paste(img, tuple(z(x0, 296)))
    cartao(p, ri, "Peso de cada votação na árvore")
    cartao(p, rl, "Como ler")
    p.texto_quebrado(935, 595, t("Caixas com borda perguntam se o deputado votou sim. Pretas terminam no G2; cinza, "
                                 "no G1. V85 é o 2º turno da PEC 241, V100 o da PEC 4/2015 (DRU), V105 e V107 o PL do "
                                 "pré-sal."), 425, 12, "r", CINZA_TXT, 1.35)
    pn = Painel("arvore", nome["arvore"], p.salvar(L.fundos))
    kpis(pn, kp, [res.soma("pct_segue_regra_principal"), res.soma("arvore_acuracia"), res.soma("arvore_acuracia_cv10"),
                  res.soma("arvore25_acuracia")], "Árvore")
    bi = Planilha("Árvore: peso das votações", av, linhas=[av.d("rotulo")], colunas=[av.soma("importancia_arvore")],
                  cor_campo=av.d("destaque"), texto=av.soma("importancia_arvore"), rotulos=True,
                  ordem=(av.d("rotulo"), av.minimo("ordem"), "ASC"),
                  eixos=[Eixo(av.soma("importancia_arvore"), "cols", mostrar=False)], fonte_rot=9)
    pn.planilha(bi, caixa(ri, 44))
    fim(pn)

    # ---------- Método e limites
    p = nova("metodo", "Como o projeto foi feito e o que ele não permite dizer",
             "Análise refeita do zero a partir do artigo do XXII ENMC (2019); um script refaz tudo e um teste confere "
             "cada número do README.")
    cartao(p, (20, 150, 690, 750), "Do dado bruto ao painel")
    passos = [("01", "Coleta", "Relatório de votações em plenário por deputado, site da Câmara, só 2016 (2015 fica de "
                               "fora por causa do impeachment)."),
              ("02", "Matriz de votos", f"{int(r['n_deputados'])} deputados × {int(r['n_votacoes'])} votações; sim = 1, "
                                        "não ou ausente = 0; sem nomes, só id e partido."),
              ("03", "Quantos grupos", "K-means de 1 a 25 grupos; cotovelo e silhueta média escolhem k = 2."),
              ("04", "Blocos × partidos", "Quantos deputados de cada partido caem em cada bloco."),
              ("05", "Árvore de decisão", "Quais votações separam os blocos; acerto medido também em validação "
                                         "cruzada."),
              ("06", "Conferência", "Um script refaz tabelas e figuras; um teste confere cada número do README.")]
    for i, (n, tt, d) in enumerate(passos):
        y = 196 + i * 92
        p.texto(40, y + 4, n, 20, "g", PRETO)
        p.texto(100, y, t(tt), 13.5, "g", PRETO)
        p.texto_quebrado(100, y + 24, t(d), 560, 11.5, "r", CINZA_TXT, 1.3)
        if i < len(passos) - 1:
            p.linha(40, y + 80, 670)
    cartao(p, (705, 150, 1380, 455), "Limites")
    limites = ["Ausência vale \"não\": a matriz não separa votar contra de faltar.",
               "O voto mede semelhança de comportamento, não ideologia. Ler o G2 como oposição ao governo é "
               "interpretação, apoiada nos partidos que o formam.",
               "Só 2016, uma legislatura.",
               "A árvore acerta mais no treino do que em validação cruzada; vale o segundo número.",
               "Votos repetidos somados na planilha original foram contados como 1 (sim)."]
    y = 192
    for li in limites:
        p.d.ellipse(z(724, y + 6, 731, y + 13), fill="#8A8683")
        y = p.texto_quebrado(742, y, t(li), 610, 12, "r", PRETO, 1.35) + 8
    cartao(p, (705, 470, 1380, 750), "Como reproduzir")
    cmds = ["pip install -r requirements.txt", "py src/rodar_tudo.py", "py -m pytest -q", "py powerbi/gerar_pbip.py",
            "py powerbi/traduzir_en.py", "py tableau/gerar_tableau.py"]
    for k, c in enumerate(cmds):
        p.texto(725, 512 + k * 24, c, 12, "r", PRETO)
    p.texto_quebrado(1010, 512, t("Código no GitHub: pasta setor-publico/votacao-camara-kmeans do portfolio-ds. Há uma "
                                  "versão igual deste painel no Power BI.\nArtigo: Salles, Almeida, Gualhano, Erthal "
                                  "Junior e da Hora, XXII ENMC (2019)."), 350, 11, "r", CINZA_TXT, 1.35)
    pn = Painel("metodo", nome["metodo"], p.salvar(L.fundos))
    fim(pn)
    return out


def main():
    resultados = json.loads((RAIZ / "data" / "resultados.json").read_text(encoding="utf-8"))
    for cod in sys.argv[1:] or ["pt", "en"]:
        L = Idioma(cod)
        L.fundos.mkdir(exist_ok=True)
        r = preparar(L)
        r.update({k: v for k, v in resultados.items() if k not in r})
        F = fontes(L)
        pns = paginas(L, r, F)
        if L.faltas:
            print("SEM TRADUÇÃO:", *sorted(L.faltas), sep="\n  ")
            sys.exit(1)
        print("gravado:", gerar(L.twb, list(F), pns, locale="en_US" if L.en else "pt_BR"))


if __name__ == "__main__":
    main()
