"""Cartões da capa: cada gráfico é desenhado direto dos dados do projeto, em português e inglês, claro e escuro."""
import json
import math
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib import patheffects
from matplotlib.font_manager import FontProperties, fontManager
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle
from PIL import Image
from scipy import ndimage

RAIZ = Path(__file__).parent.parent
SAIDA = Path(__file__).parent / "cartoes"
plt.rcParams["svg.fonttype"] = "path"
plt.rcParams["svg.hashsalt"] = "capa"

TEMAS = {
    "claro": dict(fundo="#ffffff", borda="#d1d9e0", texto="#1a1a1a", fraco="#5c5852", neutro="#a8a196",
                  linha="#dedad3", destaque="#c62828", faixa="#111111"),
    "escuro": dict(fundo="#161b22", borda="#30363d", texto="#f0ede8", fraco="#b1aaa0", neutro="#5f6771",
                   linha="#30363d", destaque="#ff5a52", faixa="#f0ede8"),
}
for arq in ("georgia.ttf", "segoeui.ttf", "seguisb.ttf"):
    fontManager.addfont(f"C:/Windows/Fonts/{arq}")
SERIFA = FontProperties(fname="C:/Windows/Fonts/georgia.ttf")
TEXTO = FontProperties(fname="C:/Windows/Fonts/segoeui.ttf")
FORTE = FontProperties(fname="C:/Windows/Fonts/seguisb.ttf")


class Tela:
    """Folha em pixels, com a origem no canto de cima à esquerda."""

    def __init__(self, w, h, tema, idioma):
        self.w, self.h, self.c, self.en = w, h, TEMAS[tema], idioma == "en"
        self.fig = plt.figure(figsize=(w / 72, h / 72), dpi=72)
        self.ax = self.fig.add_axes((0, 0, 1, 1))
        self.ax.set(xlim=(0, w), ylim=(h, 0))
        self.ax.axis("off")
        self.moldura = FancyBboxPatch((1, 1), w - 2, h - 2, boxstyle="round,pad=0,rounding_size=14",
                                      fc=self.c["fundo"], ec=self.c["borda"], lw=1.5)
        self.ax.add_patch(self.moldura)

    def traco(self, x, y, e=1):
        """Trecho da faixa do cabeçalho embaixo do título: um pedaço escuro e um vermelho, inclinados."""
        for a, b, cor in ((0, 44, "faixa"), (52, 70, "destaque")):
            self.ax.add_patch(Polygon([(x + (a + 5) * e, y), (x + (b + 5) * e, y), (x + b * e, y + 7 * e), (x + a * e, y + 7 * e)],
                                      fc=self.c[cor], lw=0))

    def l(self, pt, en):
        return en if self.en else pt

    def num(self, v, casas=1):
        s = f"{v:,.{casas}f}"
        return s if self.en else s.replace(",", "_").replace(".", ",").replace("_", ".")

    def t(self, x, y, s, tam, cor="texto", fonte=TEXTO, ha="left", va="baseline", **k):
        return self.ax.text(x, y, s, fontproperties=fonte, fontsize=tam, color=self.c.get(cor, cor), ha=ha, va=va, **k)

    def larg(self, txt):
        cx = txt.get_window_extent(self.fig.canvas.get_renderer())
        return cx.width

    def barra(self, x, y, w, h, cor="neutro"):
        self.ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={min(4, w / 2)}", fc=self.c.get(cor, cor), lw=0))

    def reta(self, x0, y0, x1, y1, cor="linha", lw=2, **k):
        self.ax.plot([x0, x1], [y0, y1], color=self.c.get(cor, cor), lw=lw, solid_capstyle="round", **k)

    def ponto(self, x, y, r, cor, anel=True):
        if anel:
            self.ax.add_patch(Circle((x, y), r + 3, fc=self.c["fundo"], lw=0, zorder=4))
        self.ax.add_patch(Circle((x, y), r, fc=self.c.get(cor, cor), lw=0, zorder=5))

    def imagem(self, arq, corte, x, y, w):
        im = Image.open(RAIZ / arq).convert("RGB")
        W, H = im.size
        im = im.crop([int(a * b) for a, b in zip(corte, (W, H, W, H))])
        h = w * im.height / im.width
        obj = self.ax.imshow(im, extent=(x, x + w, y + h, y), aspect="auto", interpolation="lanczos", zorder=3)
        recorte = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=10", fc="none", lw=0)
        self.ax.add_patch(recorte)
        obj.set_clip_path(recorte)
        self.ax.set(xlim=(0, self.w), ylim=(self.h, 0))

    def bolhas(self, arq, caixa, x, y, w):
        """Passa as bolhas do Radar para o cartão sem o fundo escuro do site: círculo desenhado, texto da imagem."""
        a = np.asarray(Image.open(RAIZ / arq).convert("RGB").crop(caixa)).astype(int)
        e, (alt, larg) = w / a.shape[1], a.shape[:2]
        yy, xx = np.mgrid[:alt, :larg]
        dentro = np.zeros((alt, larg), bool)
        manchas, _ = ndimage.label(a.max(axis=2) > 150)
        achadas = 0
        for k, (fy, fx) in enumerate(ndimage.find_objects(manchas), 1):
            r = (fx.stop - fx.start) / 2
            if r < 40:
                continue
            cx, cy = (fx.start + fx.stop) / 2, (fy.start + fy.stop) / 2
            cor = np.median(a[manchas == k], axis=0) / 255
            self.ax.add_patch(Circle((x + cx * e, y + cy * e), r * e, fc=tuple(cor), lw=0, zorder=3))
            dentro |= (xx + .5 - cx) ** 2 + (yy + .5 - cy) ** 2 < (r - 4) ** 2
            achadas += 1
        assert achadas == 27, achadas  # o mapa do site traz os 27 assuntos mais fortes
        rgba = np.dstack([a, dentro * 255]).astype("uint8")
        self.ax.imshow(rgba, extent=(x, x + w, y + alt * e, y), aspect="auto", interpolation="antialiased", zorder=4)
        self.ax.set(xlim=(0, self.w), ylim=(self.h, 0))

    def salvar(self, nome):
        SAIDA.mkdir(exist_ok=True)
        self.fig.savefig(SAIDA / nome, transparent=True, metadata={"Date": None} if nome.endswith("svg") else None,
                         dpi=72 if nome.endswith("svg") else 144)
        plt.close(self.fig)


# ---------- esqueletos ----------
def destaque(t, titulo, numero, frase, fonte):
    """Cartão largo (880x440): texto à esquerda, gráfico à direita a partir de x=370."""
    t.t(36, 66, titulo, 34, fonte=SERIFA)
    t.traco(37, 86)
    t.t(34, 196, numero, 62, fonte=FORTE)
    for i, f in enumerate(frase):
        t.t(36, 240 + 33 * i, f, 25)
    for i, f in enumerate(fonte):
        t.t(36, 392 + 23 * i, f, 17, "fraco")


def par(t, titulo, numero, frase, fonte):
    """Cartão de meia largura (824x620, aparece com 412): texto em cima, gráfico de y=250 a 550."""
    t.t(40, 74, titulo, 40, fonte=SERIFA)
    t.traco(41, 94, 1.15)
    n = t.t(38, 184, numero, 66, fonte=FORTE)
    x = 38 + t.larg(n) + 22
    for i, f in enumerate(frase):
        t.t(x, 151 + 34 * i, f, 28)
    t.t(40, 592, fonte, 21, "fraco")


# ---------- destaques ----------
def g_6x1(t, x0, y0, passo, alt, w, f):
    d = pd.read_csv(RAIZ / "setor-publico/escala-5x2-folha/powerbi/dados-pt/setores.csv")
    d = d[(d.fase == "40h") & (d.forma == "Contratando") & (d.no_ranking == "sim")].set_index("setor").extra_bi
    nomes = {"Indústria": "Manufacturing", "Comércio": "Retail, wholesale",
             "Finanças, TI e serviços às empresas": ("Finanças, TI", "Finance, IT"), "Transporte": "Transport",
             "Educação e saúde": "Education, health", "Construção": "Construction"}
    top = d.sort_values(ascending=False)
    linhas = [(n, v) for n, v in top.items() if n in nomes]
    resto = top.sum() - sum(v for _, v in linhas)
    assert round(top.sum(), 1) == 13.3  # o número escrito no cartão
    esc = w / top.max()
    for i, (n, v) in enumerate(linhas + [(None, resto)]):
        rot = nomes.get(n)
        rot = t.l("Outros 4", "Other 4") if n is None else (rot[t.en] if isinstance(rot, tuple) else t.l(n, rot))
        y = y0 + passo * i
        t.t(x0 - 14, y + alt / 2 + 8 * f, rot, 21 * f, ha="right")
        t.barra(x0, y, v * esc, alt, "destaque" if i < 2 else "neutro")
        t.t(x0 + v * esc + 10, y + alt / 2 + 8 * f, t.num(v), 21 * f, fonte=FORTE)


def c_6x1(t):
    destaque(t, t.l("Fim da escala 6x1", "End of the 6-day week"), t.l("R$ 13,3 bi", "R$ 13.3 bn"),
             t.l(("a mais por mês na folha", "com a jornada de 40h"), ("more payroll per month", "with a 40-hour week")),
             t.l(("Dados públicos: RAIS, PNAD e CAGED",), ("Public data: RAIS, PNAD and CAGED",)))
    t.t(404, 62, t.l("Quem paga a conta, em R$ bi por mês", "Who pays, in R$ bn per month"), 20, "fraco")
    g_6x1(t, 590, 90, 47, 30, 210, 1)


def c_6x1_par(t):
    par(t, t.l("Fim da escala 6x1", "End of the 6-day week"), t.l("R$ 13,3 bi", "R$ 13.3 bn"),
        t.l(("a mais por mês na folha", "com a jornada de 40h"), ("more payroll per month", "with a 40-hour week")),
        t.l("R$ bi por mês. Dados públicos: RAIS, PNAD e CAGED", "R$ bn per month. Public data: RAIS, PNAD and CAGED"))
    g_6x1(t, 290, 232, 46, 32, 420, 1.2)


def g_otb(t, x0, y0, w, passo, alt, f):
    d = pd.read_csv(RAIZ / "varejo/open-to-buy/data/painel_categoria.csv")
    d = d.groupby("mes_chegada")[["comprado", "saldo"]].sum() / 1e6
    assert round(d.saldo.sum(), 2) == 4.92  # o número escrito no cartão
    esc = w / d.sum(axis=1).max()
    dentro = "#ffffff" if t.c["fundo"] == "#ffffff" else "#161b22"
    x = x0
    for cor, rot in (("neutro", t.l("comprado", "bought")), ("destaque", t.l("falta comprar", "still to buy"))):
        t.ponto(x + 9, y0 - 48, 8, cor, False)
        x += 26 + t.larg(t.t(x + 26, y0 - 40, rot, 21 * f)) + 34
    for i, ((_, r), nome) in enumerate(zip(d.iterrows(), t.l(("Jun", "Jul", "Ago"), ("Jun", "Jul", "Aug")))):
        y, a, b = y0 + passo * i, r.comprado * esc, r.saldo * esc
        t.t(x0 - 16, y + alt / 2 + 9 * f, nome, 24 * f, ha="right")
        t.ax.add_patch(Rectangle((x0, y), a - 1.5, alt, fc=t.c["neutro"], lw=0))
        t.ax.add_patch(Rectangle((x0 + a + 1.5, y), b, alt, fc=t.c["destaque"], lw=0))
        if b > 80:
            t.t(x0 + a + b / 2, y + alt / 2 + 9 * f, t.num(r.saldo, 2), 24 * f, dentro, FORTE, "center")
        else:
            t.t(x0 + a + b, y - 9, t.num(r.saldo, 2), 22 * f, "destaque", FORTE, "right")


def c_otb(t):
    destaque(t, "Open to buy", t.l("US$ 4,92 mi", "US$ 4.92 m"),
             t.l(("ainda por comprar", "nos próximos 3 meses"), ("still to be bought", "over the next 3 months")),
             t.l(("Vendas reais (M5, Walmart),", "estoque e pedidos simulados"), ("Real sales (M5, Walmart),", "simulated stock and orders")))
    g_otb(t, 482, 104, 362, 100, 62, 1)
    t.t(482, 415, t.l("US$ milhões, por mês de chegada", "US$ millions, by month of arrival"), 18, "fraco")


def c_otb_par(t):
    par(t, "Open to buy", t.l("US$ 4,92 mi", "US$ 4.92 m"),
        t.l(("ainda por comprar", "nos próximos 3 meses"), ("still to be bought", "over the next 3 months")),
        t.l("US$ milhões por mês. Vendas reais (M5), estoque simulado", "US$ millions a month. Real sales (M5), simulated stock"))
    g_otb(t, 112, 300, 670, 86, 60, 1.2)


POSICOES = {"Thiago Carleto": ("Carleto", .13, .10), "Thiago Heleno": ("T. Heleno", .13, .43), "Paulo André": ("P. André", .13, .76),
            "Lucas Marques": ("L. Marques", .37, .24), "Húdson": ("Húdson", .37, .64), "Hernanes": ("Hernanes", .63, .10),
            "Juan Cazares": ("Cazares", .63, .43), "Rómulo Otero": ("Otero", .63, .76), "Dudu": ("Dudu", .87, .24),
            "Túlio de Melo": ("Túlio", .87, .64)}


def g_futebol(t, X, Y, W, H, f):
    """Campo deitado, com o ataque para a direita."""
    ref = json.loads((RAIZ / "futebol-analytics/escalacao-e-contratacoes/tests/referencia.json").read_text(encoding="utf-8"))
    nomes = [n.split(" (")[0] for n in ref["times"]["livre"]["team"]]
    assert set(nomes) == set(POSICOES)
    listra = W / 8
    for i in range(0, 8, 2):
        t.ax.add_patch(Rectangle((X + i * listra, Y), listra, H, fc=t.c["linha"], alpha=.35, lw=0))
    t.ax.add_patch(Rectangle((X, Y), W, H, fc="none", ec=t.c["linha"], lw=2.5))
    t.reta(X + W / 2, Y, X + W / 2, Y + H, lw=2.5)
    t.ax.add_patch(Circle((X + W / 2, Y + H / 2), H * .15, fc="none", ec=t.c["linha"], lw=2.5))
    for lado in (X, X + W - W * .1):
        t.ax.add_patch(Rectangle((lado, Y + H * .26), W * .1, H * .48, fc="none", ec=t.c["linha"], lw=2.5))
    for n in nomes:
        curto, fx, fy = POSICOES[n]
        x, y = X + W * fx, Y + H * fy
        t.ponto(x, y, 10, "destaque")
        t.t(x, y + 14 + 18 * f, curto, 20 * f, ha="center", zorder=6,
            path_effects=[patheffects.withStroke(linewidth=5, foreground=t.c["fundo"])])


def c_futebol(t):
    destaque(t, t.l("Escalação no futebol", "Football lineup"), t.l("0,97", "0.97"),
             t.l(("é a nota do time que se", "completa. Os 10 mais fortes", "da liga juntos: 0,69"),
                 ("is the score of the team that", "fits together. The league's", "10 strongest: 0.69")),
             t.l(("Nota de 0 a 1. Brasileirão 2017,", "dados do WhoScored"), ("Score from 0 to 1. 2017 Brazilian", "league, WhoScored data")))
    g_futebol(t, 404, 40, 440, 360, 1)


def c_futebol_par(t):
    par(t, t.l("Escalação no futebol", "Football lineup"), t.l("0,97", "0.97"),
        t.l(("é a nota do time que se completa.", "Os 10 mais fortes da liga: 0,69"),
            ("is the score of the team that fits", "together. The 10 strongest: 0.69")),
        t.l("Nota de 0 a 1. Brasileirão 2017, dados do WhoScored", "Score from 0 to 1. 2017 Brazilian league, WhoScored data"))
    g_futebol(t, 40, 222, 744, 326, 1.2)


# ---------- mais projetos ----------
def c_preco(t):
    d = pd.read_csv(RAIZ / "varejo/pricing-olist/data/elasticidades.csv").set_index("categoria")
    # as 10 categorias com 3% ou mais da receita em que há evidência (README, "Resposta em uma página")
    nomes = [("watches_gifts", "Relógios", "Watches"), ("bed_bath_table", "Cama e mesa", "Bed and bath"), ("toys", "Brinquedos", "Toys"),
             ("cool_stuff", "Presentes", "Cool stuff"), ("garden_tools", "Jardim", "Garden"), ("health_beauty", "Beleza", "Beauty"),
             ("furniture_decor", "Decoração", "Decor"), ("computers_accessories", "Informática", "Computers"),
             ("housewares", "Utilidades", "Housewares"), ("baby", "Bebês", "Baby")]
    par(t, t.l("Preço no e-commerce", "E-commerce pricing"), t.num(-d.elasticidade["watches_gifts"], 2) + "%",
        t.l(("a menos de venda de relógios", "quando o preço sobe 1%"), ("fewer watches sold when", "the price rises 1%")),
        t.l("Dados reais (Olist). Ponto: estimativa; linha: intervalo de 95%", "Real data (Olist). Dot: estimate; line: 95% interval"))
    x0, x1 = 250, 790
    f = lambda v: x1 + v * (x1 - x0) / 1.9
    for v in (-1.5, -1, -.5, 0):
        t.reta(f(v), 226, f(v), 514, "linha", 2)
        t.t(f(v), 540, t.num(v, 1) if v else "0", 21, "fraco", ha="center")
    for i, (c, pt, en) in enumerate(nomes):
        r, y = d.loc[c], 244 + 28.5 * i
        cor = "destaque" if i < 3 else "neutro"
        t.t(x0 - 22, y + 8, t.l(pt, en), 23, ha="right")
        t.reta(f(r.ic_inf), y, f(r.ic_sup), y, cor, 4)
        t.ponto(f(r.elasticidade), y, 8, cor)


def c_ruptura(t):
    d = pd.read_csv(RAIZ / "varejo/gestao-estoque-varejo/powerbi/dados/fato_ruptura_diaria.csv")
    s = d[d.data == d.data.max()].groupby("causa_id").itens_zerados.sum()
    s = (s / s.sum() * 100).sort_values(ascending=False)
    nomes = {1: ("Compra", "Buying"), 2: ("Supply", "Supply"), 3: ("Logística", "Logistics"), 4: ("Fornecedor", "Supplier"),
             5: ("Desbalanceamento", "Imbalance")}
    par(t, t.l("Ruptura no varejo", "Retail stockouts"), t.num(s.iloc[0], 0) + "%",
        t.l(("dos itens zerados vêm de atraso", "do fornecedor, a maior causa"), ("of empty items come from the", "supplier, the largest cause")),
        t.l("Vendas reais (M5, Walmart), estoque simulado", "Real sales (M5, Walmart), simulated stock"))
    x0, esc = 300, 400 / s.max()
    for i, (c, v) in enumerate(s.items()):
        y = 252 + 58 * i
        t.t(x0 - 18, y + 30, nomes[c][t.en], 27, ha="right")
        t.barra(x0, y, v * esc, 40, "destaque" if i == 0 else "neutro")
        t.t(x0 + v * esc + 14, y + 30, t.num(v) + "%", 27, fonte=FORTE)


def c_clientes(t):
    d = pd.read_csv(RAIZ / "varejo/thelook-bigquery-ml/resultados/recompra_lift.csv")
    par(t, t.l("Clientes com BigQuery ML", "Customers with BigQuery ML"), t.num(d.lift[0], 2) + "×",
        t.l(("a recompra média, nos 10%", "que o modelo põe no topo"), ("the average repurchase, in the", "10% the model ranks highest")),
        t.l("Dados sintéticos (thelook, Google)", "Synthetic data (thelook, Google)"))
    base, esc, x0, passo = 484, 220 / d.lift.max(), 44, 74
    for i, v in enumerate(d.lift):
        x = x0 + passo * i
        t.ax.add_patch(Rectangle((x, base - v * esc), 58, v * esc, fc=t.c["destaque" if i == 0 else "neutro"], lw=0))
        if i in (0, 1, 2, 9):
            t.t(x + 29, base - v * esc - 10, t.num(v, 1 if i else 2), 24, fonte=FORTE, ha="center")
        t.t(x + 29, base + 30, str(i + 1), 21, "fraco", ha="center")
    t.reta(x0, base - esc, 784, base - esc, "texto", 2, ls=(0, (4, 4)), dash_capstyle="butt")
    t.t(784, base - esc - 12, t.l("média", "average"), 23, ha="right")
    t.t(x0, base + 58, t.l("Grupos de 10% dos clientes, do mais ao menos provável", "Groups of 10% of customers, most to least likely"), 21, "fraco")


def c_atendentes(t):
    html = (RAIZ / "operacoes/dimensionamento-equipe/site/index.html").read_text(encoding="utf-8")
    ini = html.index('"por_hora":{"80/20":[') + len('"por_hora":{"80/20":')
    v = json.loads(html[ini:html.index("]", ini) + 1])
    pico, vale = v.index(max(v)), v.index(min(v))
    par(t, t.l("Quantos atendentes", "Call center staffing"), t.l(f"{round(min(v))} a {round(max(v))}", f"{round(min(v))} to {round(max(v))}"),
        t.l(("atendentes, conforme a hora,", "para a mesma espera"), ("agents, depending on the hour,", "for the same waiting time")),
        t.l("Chamadas reais (NYC 311), equipe fictícia", "Real calls (NYC 311), fictional team"))
    base, esc, x0, passo = 484, 220 / max(v), 44, 31
    for h, p in enumerate(v):
        x = x0 + passo * h
        t.ax.add_patch(Rectangle((x, base - p * esc), 25, p * esc, fc=t.c["destaque" if h in (pico, vale) else "neutro"], lw=0))
        if h % 6 == 0:
            t.t(x + 12, base + 30, t.l(f"{h}h", ("12 am", "6 am", "12 pm", "6 pm")[h // 6]), 21, "fraco", ha="center" if h else "left")
        if h in (pico, vale):
            t.t(x + 12, base - p * esc - 12, t.l(f"{round(p)} às {h}h", f"{round(p)} at {h} am"), 25, fonte=FORTE, ha="center", zorder=6,
                path_effects=[patheffects.withStroke(linewidth=6, foreground=t.c["fundo"])])
    t.t(x0, base + 58, t.l("Pessoas por hora do dia, com 80% atendidas em 20 s", "People by hour of day, 80% answered within 20 s"), 21, "fraco")


def c_dea(t):
    d = pd.read_csv(RAIZ / "futebol-analytics/eficiencia-dea/powerbi/dados/jogadores.csv").set_index("jogador")
    nomes = ["Vinícius (Náutico)", "Gabriel Pires (Juventude)", "Alex Alves (São Bernardo)", "Crystopher (CRB)", "Wallace (Botafogo SP)",
             "César (Criciúma)"]
    v = d.loc[nomes]
    assert v.barato.all()
    par(t, t.l("Jogadores eficientes", "Efficient players"), f"{v.valor_pct_mediana.iloc[0]:.0f}%",
        t.l(("do preço típico da posição:", "rende muito e custa pouco"), ("of the usual price for the", "position: strong and cheap")),
        t.l("Seis exemplos entre 739 jogadores das Séries A e B de 2026", "Six examples out of 739 players, 2026 Series A and B"))
    x0, x1 = 268, 740
    f = lambda p: x0 + p / 100 * (x1 - x0)
    t.reta(x1, 236, x1, 528, "texto", 2, ls=(0, (4, 4)), dash_capstyle="butt")
    t.t(x1 + 8, 222, t.l("preço típico = 100%", "usual price = 100%"), 21, "fraco", ha="right")
    for i, (n, r) in enumerate(v.iterrows()):
        y = 246 + 49 * i
        t.t(x0 - 18, y + 26, n.split(" (")[0], 26, ha="right")
        t.barra(x0, y, x1 - x0 - 4, 34, "linha")
        t.barra(x0, y, f(r.valor_pct_mediana) - x0, 34, "destaque" if i == 0 else "neutro")
        t.t(f(r.valor_pct_mediana) + 12, y + 26, f"{r.valor_pct_mediana:.0f}%", 25, fonte=FORTE)


def c_camara(t):
    g = pd.read_csv(RAIZ / "setor-publico/votacao-camara-kmeans/data/grupos_k2.csv").grupo.value_counts()
    par(t, t.l("Como a Câmara vota", "How Congress votes"), t.l("2 blocos", "2 blocs"),
        t.l(("explicam o voto,", "não os 25 partidos"), ("explain the votes,", "not the 25 parties")),
        t.l("Votações reais de 2016. Cada ponto é um deputado, fora do assento", "Real 2016 votes. Each dot is a deputy, not a real seat"))
    n, cx, cy = int(g.sum()), 412, 520
    raios = [120 + 19 * i for i in range(9)]
    vagas = [int(n * r / sum(raios)) for r in raios]
    for i in range(n - sum(vagas)):
        vagas[-1 - i % 9] += 1
    pts = [(math.pi * k / (q - 1), r) for r, q in zip(raios, vagas) for k in range(q)]
    pts.sort(key=lambda p: (-p[0], p[1]))
    for ini, fim, cor in ((0, g["G2"], "destaque"), (g["G2"], n, "neutro")):
        t.ax.scatter([cx + r * math.cos(a) for a, r in pts[ini:fim]], [cy - r * math.sin(a) for a, r in pts[ini:fim]], s=13.5 ** 2, color=t.c[cor], lw=0)
    t.t(120, 330, str(g["G2"]), 44, "destaque", FORTE, "center")
    t.t(704, 330, str(g["G1"]), 44, "texto", FORTE, "center")
    t.t(412, 500, t.l("498 deputados", "498 deputies"), 22, "fraco", ha="center")
    t.t(20 + 20, 552, t.l("PT, PCdoB, PSOL, Rede e PDT", "PT, PCdoB, PSOL, Rede, PDT"), 21, "fraco")
    t.t(784, 552, t.l("PMDB, PSDB, PP e mais", "PMDB, PSDB, PP and more"), 21, "fraco", ha="right")


def c_radar(t):
    par(t, t.l("Radar de Tendências", "Trend Radar"), t.l("Todo dia", "Daily"),
        t.l(("o que o Brasil passou", "a procurar mais"), ("what Brazil started", "searching for more")),
        t.l("Google e Wikipédia. Foto de 23/12/2026", "Google and Wikipedia. Snapshot of 23 Dec 2026"))
    t.bolhas("marketing/radar-de-tendencias/docs/em_alta" + ("-en" if t.en else "") + ".png", (78, 292, 1362, 984), 92, 208, 640)


def c_estudos(t):
    t.t(40, 74, t.l("Jogo de estudos", "Study game"), 40, fonte=SERIFA)
    t.traco(41, 94, 1.15)
    t.t(38, 236, t.num(1556, 0), 84, fonte=FORTE)
    for i, f in enumerate(t.l(("questões comentadas,", "numa torre que se sobe", "estudando"), ("explained questions,", "in a tower you climb", "by studying"))):
        t.t(40, 292 + 38 * i, f, 31)
    for i, f in enumerate(t.l(("Jogo no ar, com conteúdo", "de um edital real"), ("Live game, with content", "from a real exam"))):
        t.t(40, 564 + 28 * i, f, 21, "fraco")
    t.imagem("educacao/plataforma-de-estudos/docs/torre-" + ("en" if t.en else "pt") + ".png", (.26, 0, .705, 1), 432, 34, 356)


CARTOES = {"6x1": (880, 440, c_6x1), "otb": (880, 440, c_otb), "futebol": (880, 440, c_futebol),
           "6x1-meio": (824, 620, c_6x1_par), "otb-meio": (824, 620, c_otb_par), "futebol-meio": (824, 620, c_futebol_par),
           "preco": (824, 620, c_preco), "ruptura": (824, 620, c_ruptura), "clientes": (824, 620, c_clientes),
           "atendentes": (824, 620, c_atendentes), "dea": (824, 620, c_dea), "camara": (824, 620, c_camara),
           "radar": (824, 620, c_radar), "estudos": (824, 620, c_estudos)}

if __name__ == "__main__":
    for nome, (w, h, desenha) in CARTOES.items():
        for idioma in ("pt", "en"):
            for tema in TEMAS:
                tela = Tela(w, h, tema, idioma)
                desenha(tela)
                tela.salvar(f"{nome}-{idioma}-{tema}.{'png' if nome in ('radar', 'estudos') else 'svg'}")
    print("ok")
