"""Desenha as páginas do painel Vasco Moda no padrão visual dos outros painéis do portfólio, em português e em inglês.

Gera, para cada página:
  tableau/fundos/<pagina>.png   fundo para o Tableau (cabeçalho, títulos, cartões e números fixos); EN: fundos-en/
  tableau/previas/<pagina>.png  prévia com os gráficos desenhados, para aprovação; EN: previas-en/

Os números vêm de resultados/resultados.json e dos CSVs em resultados/.
O layout (posição de cada cartão) fica em LAYOUT, para posicionar as planilhas no Tableau.

Uso:  python tableau/desenhar_paginas.py [pt|en]   (sem argumento: os dois)
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter, PercentFormatter  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
RES = RAIZ / "resultados"
LOGO = RAIZ / "tableau" / "assets" / "logo-vasco-moda.png"

W, H, S = 1400, 800, 2  # tamanho do painel no Tableau e fator de nitidez da imagem
PRETO, VERMELHO, VERMELHO_ESC = "#111111", "#D62828", "#9E1C1C"
CINZA_FUNDO, CINZA_BORDA, CINZA_TXT, CINZA_MED, CINZA_CLARO = "#E3DFDB", "#E3DFDB", "#4A4745", "#8A8683", "#C9C5C1"
FONTE = "C:/Windows/Fonts/trebuc.ttf"          # Trebuchet MS no corpo, Georgia nos títulos (padrão dos painéis)
FONTE_B = "C:/Windows/Fonts/trebucbd.ttf"
FONTE_SB = "C:/Windows/Fonts/trebucbd.ttf"
FONTE_G = "C:/Windows/Fonts/georgia.ttf"
RAIO = 20

PAGINAS = ["inicio", "clientes", "recompra", "demanda", "metodo"]

# Cartões de gráfico de cada página: (x0, y0, x1, y1) em pixels do painel 1400x800.
LAYOUT = {
    "inicio": {"receita_mensal": (20, 255, 920, 750)},
    "clientes": {"clientes_vs_receita": (20, 255, 690, 500), "escolha_k": (20, 515, 690, 750),
                 "perfil_segmentos": (705, 255, 1380, 750)},
    "recompra": {"lift": (20, 255, 900, 750), "importancia": (915, 255, 1380, 520)},
    "demanda": {"previsao": (20, 255, 920, 750), "erro_series": (935, 255, 1380, 750),
                "filtro_categoria": (1000, 150, 1380, 240)},
    "metodo": {},
}

SEGMENTOS = ["Fiéis de alto valor", "Recentes de 1 compra", "Em risco", "Perdidos"]
COR_SEG = {"Fiéis de alto valor": VERMELHO, "Recentes de 1 compra": PRETO, "Em risco": CINZA_MED,
           "Perdidos": CINZA_CLARO}
ACAO = {"Fiéis de alto valor": "Fidelidade e lançamentos antecipados",
        "Recentes de 1 compra": "Incentivar a 2ª compra em 90 dias",
        "Em risco": "Reativação com cupom",
        "Perdidos": "Contato de baixo custo; não priorizar"}
NOME_VAR = {"dias_desde_cadastro": "Dias desde o cadastro", "recencia_dias": "Dias desde a última compra",
            "frequencia": "Pedidos anteriores", "pedidos_ult_90d": "Pedidos nos últimos 90 dias",
            "genero": "Gênero", "categorias_distintas": "Categorias compradas", "idade": "Idade",
            "monetario": "Valor gasto", "ticket_medio": "Ticket médio", "pais": "País",
            "origem_trafego": "Origem do tráfego", "itens_por_pedido": "Itens por pedido",
            "taxa_devolucao": "Taxa de devolução"}

# textos dos dados em inglês (também usados pelo gerar_twb.py na planilha tableau-en.xlsx)
DADOS_EN = {
    "Fiéis de alto valor": "Loyal high-value", "Recentes de 1 compra": "Recent one-time buyers",
    "Em risco": "At risk", "Perdidos": "Lost",
    "Fidelidade e lançamentos antecipados": "Loyalty perks and early access to launches",
    "Incentivar a 2ª compra em 90 dias": "Encourage a 2nd purchase within 90 days",
    "Reativação com cupom": "Win-back coupon", "Contato de baixo custo; não priorizar": "Low-cost contact; not a priority",
    "Dias desde o cadastro": "Days since sign-up", "Dias desde a última compra": "Days since last purchase",
    "Pedidos anteriores": "Previous orders", "Pedidos nos últimos 90 dias": "Orders in the last 90 days",
    "Gênero": "Gender", "Categorias compradas": "Categories bought", "Idade": "Age", "Valor gasto": "Amount spent",
    "Ticket médio": "Average ticket", "País": "Country", "Origem do tráfego": "Traffic source",
    "Itens por pedido": "Items per order", "Taxa de devolução": "Return rate",
    "% dos clientes": "% of customers", "% da receita": "% of revenue",
    "3 primeiros decis": "Top 3 deciles", "demais": "others",
    "Total da loja": "Store total", "Real": "Actual", "Previsto": "Forecast", "Faixa de 90%": "90% band",
    "Real receita": "Actual revenue", "Previsto receita": "Forecast revenue",
    "Faixa de 90% limite_inf": "90% band lower", "Faixa de 90% limite_sup": "90% band upper",
}


class Idioma:
    def __init__(self, cod):
        self.cod, self.en = cod, cod == "en"

    def tx(self, pt, en):
        return en if self.en else pt

    def dado(self, v):
        return DADOS_EN.get(v, v) if self.en and isinstance(v, str) else v

    def pasta(self, nome):
        return RAIZ / "tableau" / (nome if not self.en else f"{nome}-en")


L = Idioma("pt")


def tx(pt, en):
    return L.tx(pt, en)


# ---------- formatação no idioma ----------
def _troca(s):
    return s if L.en else s.replace(",", "X").replace(".", ",").replace("X", ".")


def f_int(v):
    return _troca(f"{int(round(v)):,}")


def f_pct(v, casas=1):
    return _troca(f"{v:.{casas}%}")


def f_dec(v, casas=2):
    return _troca(f"{v:.{casas}f}")


def f_usd(v):
    return ("$" if L.en else "US$ ") + _troca(f"{v:,.2f}")


def f_usd_mi(v):
    return f"${v / 1e6:.2f}M" if L.en else "US$ " + _troca(f"{v / 1e6:.2f}") + " mi"


def f_mil(v):
    return f_int(v / 1000) + ("k" if L.en else " mil")


def f_data(d):
    return pd.Timestamp(d).strftime("%m/%d/%Y" if L.en else "%d/%m/%Y")


def nomes_nav():
    return {"inicio": tx("Início", "Home"), "clientes": tx("Clientes", "Customers"),
            "recompra": tx("Recompra", "Repurchase"), "demanda": tx("Demanda", "Demand"),
            "metodo": tx("Método e limites", "Method and limits")}


# ---------- desenho do fundo ----------
def fonte(tam, peso="r"):
    caminho = {"r": FONTE, "b": FONTE_B, "sb": FONTE_SB, "g": FONTE_G}[peso]
    return ImageFont.truetype(caminho, int(tam * S))


def z(*v):
    return [int(round(x * S)) for x in v]


class Pagina:
    def __init__(self, nome):
        self.nome = nome
        self.img = Image.new("RGB", (W * S, H * S), CINZA_FUNDO)
        self.d = ImageDraw.Draw(self.img)
        self._cabecalho()
        self._rodape()

    def texto(self, x, y, txt, tam=13, peso="r", cor=PRETO, ancora="la"):
        self.d.text(z(x, y), txt, font=fonte(tam, peso), fill=cor, anchor=ancora)

    def texto_quebrado(self, x, y, txt, largura, tam=13, peso="r", cor=PRETO, entre=1.45):
        f = fonte(tam, peso)
        for par in txt.split("\n"):
            linha = ""
            for palavra in par.split(" "):
                teste = (linha + " " + palavra).strip()
                if self.d.textlength(teste, font=f) / S > largura and linha:
                    self.texto(x, y, linha, tam, peso, cor)
                    y += tam * entre
                    linha = palavra
                else:
                    linha = teste
            self.texto(x, y, linha, tam, peso, cor)
            y += tam * entre + (tam * 0.6 if par else 0)
        return y

    def _cabecalho(self):
        self.d.rectangle(z(0, 0, W, 72), fill=PRETO)
        logo = Image.open(LOGO).convert("RGB").resize((52 * S, 52 * S))
        self.img.paste(logo, z(22, 10)[0:2])
        self.texto(86, 9, "VASCO", 24, "g", "white")
        self.texto(88, 44, tx("M   O   D   A", "F  A  S  H  I  O  N"), 11, "r", "#BBBBBB")
        x0, larg = 560, 164
        nav = nomes_nav()
        for i, p in enumerate(PAGINAS):
            cx = x0 + larg * i + larg / 2
            ativo = p == self.nome
            self.texto(cx, 36, nav[p], 13, "b" if ativo else "r", "white" if ativo else CINZA_CLARO, "mm")
            if ativo:
                self.d.rectangle(z(cx - 60, 68, cx + 60, 72), fill=VERMELHO)

    def _rodape(self):
        self.texto(24, 776, tx("Empresa fictícia. Dados sintéticos do thelook_ecommerce (Google, BigQuery), foto de "
                               "01/12/2026. SQL e modelos no BigQuery ML.",
                               "Fictional company. Synthetic data from thelook_ecommerce (Google, BigQuery), snapshot "
                               "of 12/01/2026. SQL and models in BigQuery ML."), 10.5, "r", CINZA_TXT, "lm")
        nav = nomes_nav()
        i = PAGINAS.index(self.nome)
        seta = (tx("Voltar ao início", "Back to home") if self.nome == "metodo"
                else f"{tx('Próximo', 'Next')}: {nav[PAGINAS[i + 1]]} »")
        self.texto(1380, 776, seta, 13, "r", PRETO, "rm")

    def titulo(self, titulo, subtitulo):
        self.texto(24, 86, titulo, 22, "g")
        self.texto(24, 122, subtitulo, 13.5, "r", CINZA_TXT)

    def cartao(self, x0, y0, x1, y1, titulo=None, sub=None):
        self.d.rounded_rectangle(z(x0, y0, x1, y1), radius=RAIO * S, fill="white")
        if titulo:
            self.texto(x0 + 20, y0 + 14, titulo, 15, "g")
        if sub:
            self.texto(x0 + 20, y0 + 38, sub, 11.5, "r", CINZA_TXT)

    def faixa_kpi(self, x0, y0, x1, y1, itens, cor_valor="white"):
        """Linha de números: um cartão preto só, números soltos e brancos, rótulo cinza-claro."""
        self.d.rounded_rectangle(z(x0, y0, x1, y1), radius=RAIO * S, fill=PRETO)
        n = len(itens)
        for i, (valor, rotulo) in enumerate(itens):
            cx = x0 + (x1 - x0) * (i + 0.5) / n
            self.texto(cx, y0 + (y1 - y0) * 0.40, valor, 30, "r", cor_valor, "mm")
            self.texto(cx, y0 + (y1 - y0) * 0.76, rotulo, 12, "r", CINZA_CLARO, "mm")

    def botao_preto(self, x0, y0, x1, y1, txt):
        self.texto(x0, (y0 + y1) / 2, txt + "  »", 14, "r", PRETO, "lm")
        self.d.line(z(x0, y1 + 4, x1, y1 + 4), fill=CINZA_CLARO, width=S)

    def salvar(self, pasta):
        pasta.mkdir(parents=True, exist_ok=True)
        self.img.save(pasta / f"{self.nome}.png")

    def colar_grafico(self, fig, x0, y0, x1, y1, topo=44):
        fig.canvas.draw()
        im = Image.frombuffer("RGBA", fig.canvas.get_width_height(), fig.canvas.buffer_rgba()).convert("RGB")
        larg, alt = int((x1 - x0 - 24) * S), int((y1 - y0 - topo - 12) * S)
        self.img.paste(im.resize((larg, alt)), z(x0 + 12, y0 + topo)[0:2])
        plt.close(fig)


# ---------- gráficos das prévias (o Tableau reproduz o mesmo desenho) ----------
plt.rcParams.update({"font.family": "Trebuchet MS", "font.size": 10, "axes.edgecolor": CINZA_CLARO,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
                     "xtick.color": CINZA_TXT, "ytick.color": CINZA_TXT, "axes.labelcolor": CINZA_TXT})


def fig_para(rect, topo=44):
    x0, y0, x1, y1 = rect
    return plt.figure(figsize=((x1 - x0 - 24) / 100, (y1 - y0 - topo - 12) / 100), dpi=100 * S)


def eixo_limpo(ax, grade="y"):
    ax.grid(axis=grade, color="#ECE9E6", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def carregar():
    d = json.loads((RES / "resultados.json").read_text(encoding="utf-8"))
    csv = {n: pd.read_csv(RES / f"{n}.csv") for n in
           ["exp_receita_mensal", "rfm_perfil", "rfm_selecao_k", "recompra_lift", "recompra_importancia",
            "previsao_tableau", "previsao_erro"]}
    return d, csv


def pagina_inicio(d, csv):
    p = Pagina("inicio")
    base = d["base"][0]
    st = {s["status"]: s["pct"] / 100 for s in d["status"]}
    receita = csv["exp_receita_mensal"]["receita_liquida"].sum()
    p.titulo(tx("Quem compra, quem volta e quanto a loja vai vender?",
                "Who buys, who comes back, and how much will the store sell?"),
             tx(f"Loja de roupas com dados sintéticos do Google, de {f_data(base['primeiro_dia'])} a "
                f"{f_data(base['ultimo_dia'])}. Tudo calculado com SQL e BigQuery ML.",
                f"A clothing store with synthetic Google data, from {f_data(base['primeiro_dia'])} to "
                f"{f_data(base['ultimo_dia'])}. Everything computed with SQL and BigQuery ML."))
    kpis = [(f_int(base["clientes"]), tx("Clientes com pedido", "Customers with an order")),
            (f_int(base["pedidos"]), tx("Pedidos", "Orders")),
            (f_usd_mi(receita), tx("Receita líquida (sem cancelados e devolvidos)",
                                   "Net revenue (excluding canceled and returned)")),
            (f_pct(st["Returned"]), tx(f"Itens devolvidos ({f_pct(st['Cancelled'])} cancelados)",
                                       f"Items returned ({f_pct(st['Cancelled'])} canceled)"))]
    p.faixa_kpi(20, 150, 1380, 240, kpis)
    r = LAYOUT["inicio"]["receita_mensal"]
    p.cartao(*r, tx("Receita líquida por mês (US$)", "Net revenue by month (US$)"),
             tx("A loja cresce todo ano; o último mês completo é novembro de 2026.",
                "The store grows every year; the last full month is November 2026."))

    p.texto(940, 258, tx("Por onde começar", "Where to start"), 17, "g")
    botoes = tx(["1. Clientes: quem sustenta a receita", "2. Recompra: quem volta em 90 dias",
                 "3. Demanda: as próximas 13 semanas", "4. Método e limites"],
                ["1. Customers: who drives revenue", "2. Repurchase: who comes back in 90 days",
                 "3. Demand: the next 13 weeks", "4. Method and limits"])
    for i, b in enumerate(botoes):
        p.botao_preto(940, 292 + i * 50, 1380, 332 + i * 50, b)
    p.texto(940, 500, tx("Em uma linha", "In one line"), 17, "g")
    perf = {s["segmento"]: s for s in d["rfm_perfil"]}
    lift = {x["decil"]: x for x in d["recompra_lift"]}
    tot = next(e for e in d["previsao_erro"] if e["categoria"] == "TOTAL")
    fieis = perf["Fiéis de alto valor"]
    pc = f_pct(fieis["clientes"] / d["rfm_base"][0]["clientes"], 0)
    frase = [(f_pct(fieis["participacao_receita"]),
              tx(f"da receita vem dos fiéis, {pc} dos clientes", f"of revenue comes from loyal buyers, {pc} of customers")),
             (f_dec(lift[1]["lift"]) + "×", tx("mais recompra nos 10% que o modelo aponta",
                                                "more repurchase in the top 10% the model flags")),
             (f_pct(tot["wape_arima"]), tx("de erro semanal na previsão do total (WAPE)",
                                           "weekly error in the total forecast (WAPE)"))]
    for i, (v, t) in enumerate(frase):
        y0 = 534 + i * 73
        p.cartao(940, y0, 1380, y0 + 62)
        p.texto(960, y0 + 31, v, 24, "r", PRETO, "lm")
        p.texto(1075, y0 + 31, t, 12.5, "r", CINZA_TXT, "lm")
    fundo = p.img.copy()  # tudo acima é fixo; só o gráfico de receita vem do Tableau

    m = csv["exp_receita_mensal"].copy()
    m["mes"] = pd.to_datetime(m["mes"])
    m = m.sort_values("mes")
    fig = fig_para(r, 64)
    ax = fig.add_subplot(111)
    ax.plot(m["mes"], m["receita_liquida"], color=PRETO, linewidth=1.8)
    ult = m.iloc[-1]
    ax.scatter([ult["mes"]], [ult["receita_liquida"]], color=VERMELHO, zorder=3, s=22)
    ax.annotate(f_usd(ult["receita_liquida"]).replace(",00", "").replace(".00", ""),
                (ult["mes"], ult["receita_liquida"]),
                xytext=(-8, 8), textcoords="offset points", ha="right", color=VERMELHO, fontsize=10, weight="bold")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f_mil(v)))
    eixo_limpo(ax)
    fig.tight_layout(pad=0.4)
    p.colar_grafico(fig, *r, topo=64)
    return fundo, p


def pagina_clientes(d, csv):
    p = Pagina("clientes")
    perf = {s["segmento"]: s for s in d["rfm_perfil"]}
    total = d["rfm_base"][0]["clientes"]
    f = perf["Fiéis de alto valor"]
    p.titulo(tx("Quem são os clientes que sustentam a receita?", "Who are the customers that drive revenue?"),
             tx(f"{f_pct(f['clientes'] / total, 0)} dos clientes (fiéis de alto valor) geram "
                f"{f_pct(f['participacao_receita'])} da receita; os clientes em risco são os mais baratos de reativar.",
                f"{f_pct(f['clientes'] / total, 0)} of customers (loyal high-value) bring in "
                f"{f_pct(f['participacao_receita'])} of revenue; at-risk customers are the cheapest to win back."))
    p.faixa_kpi(20, 150, 1380, 240, [
        (f_int(perf[sg]["clientes"]),
         f"{L.dado(sg)}: {f_pct(perf[sg]['participacao_receita'])} {tx('da receita', 'of revenue')}")
        for sg in SEGMENTOS])
    r1, r2, r3 = (LAYOUT["clientes"][k] for k in ["clientes_vs_receita", "escolha_k", "perfil_segmentos"])
    p.cartao(*r1, tx("Parte dos clientes x parte da receita", "Share of customers x share of revenue"),
             tx("Cinza: % dos clientes. Cor: % da receita.", "Gray: % of customers. Color: % of revenue."))
    p.cartao(*r2, tx("Por que 4 grupos?", "Why 4 groups?"),
             tx("Índice Davies-Bouldin por número de grupos (menor é melhor).",
                "Davies-Bouldin index by number of groups (lower is better)."))
    p.cartao(*r3, tx("Perfil de cada segmento e ação sugerida", "Profile of each segment and suggested action"),
             tx("Médias por cliente; recência em dias até 01/12/2026.",
                "Averages per customer; recency in days up to 12/01/2026."))
    tabela_segmentos(p, perf, r3)
    fundo = p.img.copy()  # a tabela é fixa e fica no fundo

    fig = fig_para(r1, 64)
    ax = fig.add_subplot(111)
    ys = range(len(SEGMENTOS))[::-1]
    pc = [perf[s]["clientes"] / total for s in SEGMENTOS]
    pr = [perf[s]["participacao_receita"] for s in SEGMENTOS]
    ax.barh([y + 0.19 for y in ys], pc, height=0.36, color=CINZA_CLARO)
    ax.barh([y - 0.19 for y in ys], pr, height=0.36, color=[COR_SEG[s] for s in SEGMENTOS])
    for y, a, b in zip(ys, pc, pr):
        ax.text(a + 0.006, y + 0.19, f_pct(a), va="center", fontsize=9, color=CINZA_TXT)
        ax.text(b + 0.006, y - 0.19, f_pct(b), va="center", fontsize=9, color=PRETO, weight="bold")
    ax.set_yticks(list(ys), [L.dado(s) for s in SEGMENTOS])
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_xlim(0, 0.5)
    eixo_limpo(ax, "x")
    fig.tight_layout(pad=0.4)
    p.colar_grafico(fig, *r1, topo=64)

    k = csv["rfm_selecao_k"].sort_values("k")
    fig = fig_para(r2, 64)
    ax = fig.add_subplot(111)
    ax.plot(k["k"], k["davies_bouldin_index"], color=PRETO, marker="o", linewidth=1.6)
    k4 = k[k["k"] == 4].iloc[0]
    ax.scatter([4], [k4["davies_bouldin_index"]], color=PRETO, s=70, zorder=3)
    ax.annotate(tx("escolhido: 4", "chosen: 4"), (4, k4["davies_bouldin_index"]), xytext=(8, 10),
                textcoords="offset points", color=PRETO, weight="bold")
    for _, row in k.iterrows():
        ax.annotate(f_dec(row["davies_bouldin_index"]), (row["k"], row["davies_bouldin_index"]),
                    xytext=(0, -15), textcoords="offset points", ha="center", fontsize=9, color=CINZA_TXT)
    ax.set_xticks(k["k"])
    ax.set_xlabel(tx("número de grupos (k)", "number of groups (k)"))
    ax.set_ylim(1.0, 1.35)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f_dec(v)))
    eixo_limpo(ax)
    fig.tight_layout(pad=0.4)
    p.colar_grafico(fig, *r2, topo=64)
    return fundo, p


def tabela_segmentos(p, perf, r3):
    x0, y0, x1, _ = r3
    cols = [(tx("Segmento", "Segment"), x0 + 16, "la"), (tx("Clientes", "Customers"), x0 + 330, "ra"),
            (tx("Recência (dias)", "Recency (days)"), x0 + 460, "ra"), (tx("Pedidos", "Orders"), x0 + 545, "ra"),
            (tx("Gasto médio", "Avg. spend"), x0 + 655, "ra")]
    yh = y0 + 70
    p.d.line(z(x0 + 16, yh + 32, x1 - 16, yh + 32), fill=CINZA_CLARO, width=S)
    for nome, x, anc in cols:
        p.texto(x, yh + 15, nome, 12, "b", CINZA_TXT, anc[0] + "m")
    for i, s in enumerate(SEGMENTOS):
        g = perf[s]
        y = yh + 40 + i * 98
        if i:
            p.d.line(z(x0 + 16, y - 8, x1 - 16, y - 8), fill=CINZA_BORDA, width=S)
        vals = [L.dado(s), f_int(g["clientes"]), f_int(g["recencia_media"]), f_dec(g["frequencia_media"]),
                f_usd(g["monetario_medio"])]
        for j, ((nome, x, anc), v) in enumerate(zip(cols, vals)):
            p.texto(x if j else x + 8, y + 14, v, 13, "sb" if j == 0 else "r", PRETO, anc[0] + "m")
        rot = tx("Ação sugerida:", "Suggested action:")
        p.texto(x0 + 24, y + 48, rot, 12, "sb", CINZA_MED)
        p.texto(x0 + 24 + p.d.textlength(rot, font=fonte(12, "sb")) / S + 8, y + 48, L.dado(ACAO[s]), 12, "r",
                CINZA_TXT)


def pagina_recompra(d, csv):
    p = Pagina("recompra")
    met = {m["modelo"]: m for m in d["recompra_metricas"]}
    lift = {x["decil"]: x for x in d["recompra_lift"]}
    sc = d["recompra_scores"][0]
    auc = f_dec(met["boosted_tree"]["roc_auc"], 3)
    cap3 = f_pct(lift[3]["captura_acumulada"])
    p.titulo(tx("Quem vai comprar de novo nos próximos 90 dias?", "Who will buy again in the next 90 days?"),
             tx(f"O modelo não acerta cliente a cliente (AUC {auc}), mas ordena bem: os 30% de cima concentram "
                f"{cap3} das recompras.",
                f"The model does not get each customer right (AUC {auc}), but it ranks well: the top 30% hold "
                f"{cap3} of repurchases."))
    auc_log = f_dec(met["regressao_logistica"]["roc_auc"], 3)
    kpis = [(auc, tx(f"AUC das árvores (logística: {auc_log})", f"Tree AUC (logistic: {auc_log})")),
            (f_dec(lift[1]["lift"]) + "×", tx("Recompra dos 10% de cima vs média", "Top 10% repurchase vs average")),
            (cap3, tx("Das recompras estão nos 30% de cima", "Of repurchases are in the top 30%")),
            (f_int(sc["acima_15pct"]), tx("Clientes hoje com chance acima de 15%", "Customers now above a 15% chance"))]
    p.faixa_kpi(20, 150, 1380, 240, kpis)
    r1, r2 = LAYOUT["recompra"]["lift"], LAYOUT["recompra"]["importancia"]
    p.cartao(*r1, tx("Lift por decil de probabilidade e recompras capturadas",
                     "Lift by probability decile and repurchases captured"),
             tx("Barras: quantas vezes a recompra do decil supera a média. Linha: % acumulado das recompras.",
                "Bars: how many times the decile's repurchase beats the average. Line: cumulative % of repurchases."))
    p.cartao(*r2, tx("O que mais pesa no modelo", "What weighs most in the model"),
             tx("Ganho de informação nas árvores (top 5).", "Information gain in the trees (top 5)."))
    p.cartao(915, 535, 1380, 750, tx("Como ler", "How to read"))
    teste = next(r for r in d["recompra_base"] if r["conjunto"] == "teste")
    p.texto_quebrado(931, 570, tx(
        f"Cada cliente recebe uma probabilidade de comprar de novo em 90 dias. Ordenados do mais provável ao menos "
        f"provável e cortados em 10 grupos iguais, o 1º decil recompra {f_dec(lift[1]['lift'])}× mais que a média "
        f"({f_pct(teste['taxa'])}).\nUso prático: mandar a campanha de recompra só para os 3 primeiros decis.",
        f"Each customer gets a probability of buying again within 90 days. Sorted from most to least likely and cut "
        f"into 10 equal groups, the 1st decile repurchases {f_dec(lift[1]['lift'])}× more than the average "
        f"({f_pct(teste['taxa'])}).\nIn practice: send the repurchase campaign only to the top 3 deciles."),
        430, 12.5, "r", CINZA_TXT)
    fundo = p.img.copy()

    lf = csv["recompra_lift"]
    fig = fig_para(r1, 64)
    ax = fig.add_subplot(111)
    cores = [VERMELHO if dec <= 3 else CINZA_CLARO for dec in lf["decil"]]
    ax.bar(lf["decil"], lf["lift"], color=cores, width=0.66)
    for dx, v in zip(lf["decil"], lf["lift"]):
        ax.text(dx, v + 0.04, f_dec(v), ha="center", fontsize=9.5, color=PRETO)
    ax.axhline(1, color=CINZA_TXT, linewidth=0.8, linestyle="--")
    ax.text(10.45, 1.03, tx("média", "average"), fontsize=9, color=CINZA_TXT, ha="right")
    ax.set_xticks(lf["decil"], [f"{x}º" if not L.en else str(x) for x in lf["decil"]])
    ax.set_xlabel(tx("decil de probabilidade (1º = mais provável)", "probability decile (1 = most likely)"))
    ax.set_ylabel("lift")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f_dec(v, 1)))
    eixo_limpo(ax)
    ax2 = ax.twinx()
    ax2.plot(lf["decil"], lf["captura_acumulada"], color=PRETO, marker="o", linewidth=1.6, markersize=4)
    for dx, v in zip(lf["decil"], lf["captura_acumulada"]):
        if dx in (1, 3, 5, 10):
            ax2.annotate(f_pct(v, 0), (dx, v), xytext=(0, 7), textcoords="offset points", ha="center",
                         fontsize=9, weight="bold")
    ax2.set_ylim(0, 1.12)
    ax2.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax2.spines["right"].set_visible(False)
    ax2.tick_params(length=0)
    fig.tight_layout(pad=0.4)
    p.colar_grafico(fig, *r1, topo=64)

    imp = csv["recompra_importancia"].head(5).iloc[::-1]
    fig = fig_para(r2, 64)
    ax = fig.add_subplot(111)
    ax.barh([L.dado(NOME_VAR.get(v, v)) for v in imp["feature"]], imp["ganho"], color=PRETO, height=0.6)
    for y, v in enumerate(imp["ganho"]):
        ax.text(v + 0.2, y, f_dec(v, 1), va="center", fontsize=9)
    eixo_limpo(ax, "x")
    ax.set_xticks([])
    fig.tight_layout(pad=0.4)
    p.colar_grafico(fig, *r2, topo=64)
    return fundo, p


def pagina_demanda(d, csv):
    p = Pagina("demanda")
    tot = next(e for e in d["previsao_erro"] if e["categoria"] == "TOTAL")
    res = d["previsao_resumo"]
    wa, wi = f_pct(tot["wape_arima"]), f_pct(tot["wape_ingenuo"])
    p.titulo(tx("Quanto a loja vai vender nas próximas 13 semanas?", "How much will the store sell in the next 13 weeks?"),
             tx(f"O ARIMA_PLUS erra {wa} no total contra {wi} do modelo ingênuo e ganha em {res['arima_vence']} de "
                f"{res['series']} séries: serve de ponto de partida.",
                f"ARIMA_PLUS misses the total by {wa} against {wi} for the naive model and wins in "
                f"{res['arima_vence']} of {res['series']} series: a starting point."))
    kpis = [(wa, tx("Erro do ARIMA_PLUS no total (WAPE)", "ARIMA_PLUS error on the total (WAPE)")),
            (wi, tx("Erro do ingênuo (média de 4 semanas)", "Naive error (4-week average)")),
            (f"{res['arima_vence']} {tx('de', 'of')} {res['series']}",
             tx("Séries em que o ARIMA_PLUS ganha", "Series where ARIMA_PLUS wins"))]
    p.faixa_kpi(20, 150, 980, 240, kpis)
    rf = LAYOUT["demanda"]["filtro_categoria"]
    p.cartao(*rf, tx("Categoria", "Category"))
    r1, r2 = LAYOUT["demanda"]["previsao"], LAYOUT["demanda"]["erro_series"]
    p.cartao(*r1, tx("Receita semanal: real e prevista (US$)", "Weekly revenue: actual and forecast (US$)"),
             tx("Preto: real. Vermelho: previsão do modelo final, com faixa de 90%. Desde 2025.",
                "Black: actual. Red: final model forecast, with a 90% band. Since 2025."))
    p.cartao(*r2, tx("Erro por série nas 13 semanas de teste", "Error by series in the 13 test weeks"),
             tx("WAPE: erro absoluto somado / receita somada.", "WAPE: total absolute error / total revenue."))
    tabela_erro(p, csv, r2)
    fundo = p.img.copy()  # a tabela é fixa e fica no fundo

    # filtro (só na prévia)
    p.d.rounded_rectangle(z(1016, 190, 1110, 222), radius=12 * S, fill=PRETO)
    p.texto(1063, 206, "TOTAL", 11.5, "b", "white", "mm")
    p.texto(1124, 206, tx("ou escolha: Outerwear & Coats, Jeans, Sweaters…", "or pick: Outerwear & Coats, Jeans, "
                          "Sweaters…"), 11.5, "r", CINZA_TXT, "lm")

    pv = csv["previsao_tableau"].copy()
    pv["semana"] = pd.to_datetime(pv["semana"])
    pv = pv[(pv["categoria"] == "TOTAL") & (pv["semana"] >= "2025-01-01")]
    real, prev = pv[pv["tipo"] == "real"], pv[pv["tipo"] == "previsto"]
    fig = fig_para(r1, 64)
    ax = fig.add_subplot(111)
    ax.fill_between(prev["semana"], prev["limite_inf"], prev["limite_sup"], color=VERMELHO, alpha=0.15, linewidth=0)
    ax.plot(real["semana"], real["receita"], color=PRETO, linewidth=1.6)
    ax.plot(prev["semana"], prev["receita"], color=VERMELHO, linewidth=2)
    meses = tx(["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"],
               ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax.xaxis.set_major_formatter(FuncFormatter(
        lambda v, _: meses[mdates.num2date(v).month - 1] + ("/" if not L.en else " ") + mdates.num2date(v).strftime("%y")))
    ax.axvline(prev["semana"].min(), color=CINZA_CLARO, linewidth=0.8, linestyle="--")
    ax.text(prev["semana"].min(), ax.get_ylim()[1] * 0.97, tx("  previsão", "  forecast"), color=VERMELHO,
            fontsize=9.5, va="top")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f_mil(v)))
    eixo_limpo(ax)
    fig.tight_layout(pad=0.4)
    p.colar_grafico(fig, *r1, topo=64)
    return fundo, p


def tabela_erro(p, csv, r2):
    er = csv["previsao_erro"].sort_values("receita_periodo", ascending=False)
    x0, y0, x1, _ = r2
    yh = y0 + 70
    p.d.line(z(x0 + 16, yh + 32, x1 - 16, yh + 32), fill=CINZA_CLARO, width=S)
    for nome, x, a in [(tx("Série", "Series"), x0 + 22, "lm"), ("ARIMA", x0 + 300, "rm"),
                       (tx("Ingênuo", "Naive"), x0 + 375, "rm"), (tx("Melhor", "Best"), x0 + 425, "rm")]:
        p.texto(x, yh + 15, nome, 12, "b", CINZA_TXT, a)
    for i, (_, e) in enumerate(er.iterrows()):
        y = yh + 32 + i * 41
        ganha = e["wape_arima"] < e["wape_ingenuo"]
        nome = tx("Total da loja", "Store total") if e["categoria"] == "TOTAL" else e["categoria"]
        if len(nome) > 26:
            nome = nome[:25] + "…"
        p.texto(x0 + 22, y + 20, nome, 12.5, "sb" if e["categoria"] == "TOTAL" else "r", PRETO, "lm")
        p.texto(x0 + 300, y + 20, f_pct(e["wape_arima"]), 12.5, "b" if ganha else "r", PRETO, "rm")
        p.texto(x0 + 375, y + 20, f_pct(e["wape_ingenuo"]), 12.5, "r" if ganha else "b", PRETO, "rm")
        p.texto(x0 + 425, y + 20, "ARIMA" if ganha else tx("Ingênuo", "Naive"), 11, "sb",
                PRETO if ganha else CINZA_MED, "rm")


def pagina_metodo(d, csv):
    p = Pagina("metodo")
    p.titulo(tx("Como o projeto foi feito e o que ele não permite dizer",
                "How the project was built, and what it does not allow you to say"),
             tx("Seis arquivos SQL rodam no BigQuery; um script refaz tudo do zero e um teste confere cada número do "
                "README.",
                "Six SQL files run in BigQuery; one script rebuilds everything from scratch and a test checks every "
                "number in the README."))
    p.cartao(20, 150, 690, 750, tx("Do dado bruto ao painel", "From raw data to dashboard"))
    passos = tx(
        [("01", "Foto da base", "Copia o thelook_ecommerce com corte em 01/12/2026: a base pública muda todo dia."),
         ("02", "Exploração", "Receita mensal, status dos itens, margem e devolução por categoria."),
         ("03", "Segmentos RFM", "Recência, frequência e valor; k-means com sementes fixas (resultado repetível)."),
         ("04", "Base de recompra", "Um corte por trimestre; só o passado entra nas variáveis."),
         ("05", "Modelos de recompra", "Regressão logística x árvores com boosting; teste sempre depois do treino."),
         ("06", "Previsão semanal", "ARIMA_PLUS por categoria; 13 semanas fora da amostra contra um modelo ingênuo.")],
        [("01", "Data snapshot", "Copies thelook_ecommerce with a cut-off on 12/01/2026: the public dataset changes "
                                 "every day."),
         ("02", "Exploration", "Monthly revenue, item status, margin and returns by category."),
         ("03", "RFM segments", "Recency, frequency and monetary value; k-means with fixed seeds (repeatable result)."),
         ("04", "Repurchase base", "One cut per quarter; only the past goes into the features."),
         ("05", "Repurchase models", "Logistic regression x boosted trees; test always after training."),
         ("06", "Weekly forecast", "ARIMA_PLUS by category; 13 out-of-sample weeks against a naive model.")])
    for i, (n, t, desc) in enumerate(passos):
        y = 196 + i * 90
        p.texto(72, y + 32, n, 26, "g", PRETO, "mm")
        p.texto(122, y + 6, t, 15, "g")
        p.texto_quebrado(122, y + 30, desc, 545, 12.5, "r", CINZA_TXT, 1.35)
        if i < len(passos) - 1:
            p.d.line(z(40, y + 77, 670, y + 77), fill=CINZA_BORDA, width=S)
    p.cartao(705, 150, 1380, 440, tx("Limites", "Limits"))
    limites = tx(
        ["Dados sintéticos: mostram o método, não clientes reais.",
         "A base não guarda a data do cancelamento; pedido cancelado depois do corte some do histórico.",
         "Semanas recentes ainda não tiveram tempo de ter devoluções: receita um pouco otimista.",
         "Recompra é rara (4% a 6%): o modelo serve para ordenar clientes, não para cravar quem volta.",
         "O ARIMA_PLUS ganha pouco do modelo ingênuo; não usar sozinho para comprar estoque."],
        ["Synthetic data: it shows the method, not real customers.",
         "The dataset does not keep the cancellation date; an order canceled after the cut-off disappears from history.",
         "Recent weeks have not had time to get returns yet: revenue is slightly optimistic.",
         "Repurchase is rare (4% to 6%): the model ranks customers, it does not pinpoint who comes back.",
         "ARIMA_PLUS barely beats the naive model; do not use it alone to buy stock."])
    y = 192
    for li in limites:
        p.d.ellipse(z(724, y + 6, 732, y + 14), fill=CINZA_MED)
        y = p.texto_quebrado(744, y, li, 610, 13, "r", PRETO, 1.4) + 2
    p.cartao(705, 455, 1380, 600, tx("Ferramentas", "Tools"))
    p.texto_quebrado(721, 490, tx(
        "BigQuery (SQL): foto da base, exploração e bases dos modelos.\n"
        "BigQuery ML: k-means, regressão logística, árvores com boosting e ARIMA_PLUS.\n"
        "Python: dispara os SQL, exporta os resultados e testa o README. Tableau Public: este painel.",
        "BigQuery (SQL): data snapshot, exploration and model bases.\n"
        "BigQuery ML: k-means, logistic regression, boosted trees and ARIMA_PLUS.\n"
        "Python: runs the SQL, exports the results and tests the README. Tableau Public: this dashboard."),
        640, 12.5, "r", PRETO, 1.3)
    p.cartao(705, 615, 1380, 750, tx("Como reproduzir", "How to reproduce"))
    p.texto_quebrado(721, 650, tx("pip install -r requirements.txt\n$env:BQ_PROJECT=\"<seu-projeto>\"\n",
                                  "pip install -r requirements.txt\n$env:BQ_PROJECT=\"<your-project>\"\n")
                     + "python scripts/rodar_tudo.py\npython -m pytest -q", 320, 12.5, "r", PRETO, 1.15)
    p.texto_quebrado(1060, 650, tx("Código no GitHub: pasta varejo/thelook-bigquery-ml do portfolio-ds.",
                                   "Code on GitHub: varejo/thelook-bigquery-ml folder of portfolio-ds."),
                     300, 12, "r", CINZA_TXT)
    return p.img.copy(), p


def desenhar(cod):
    global L
    L = Idioma(cod)
    d, csv = carregar()
    for nome, fn in [("inicio", pagina_inicio), ("clientes", pagina_clientes), ("recompra", pagina_recompra),
                     ("demanda", pagina_demanda), ("metodo", pagina_metodo)]:
        fundo, previa = fn(d, csv)
        pasta = L.pasta("fundos")
        pasta.mkdir(parents=True, exist_ok=True)
        fundo.save(pasta / f"{nome}.png")
        previa.salvar(L.pasta("previas"))
        print(cod, nome, "ok")


def main():
    for cod in (sys.argv[1:] or ["pt", "en"]):
        desenhar(cod)


if __name__ == "__main__":
    main()
