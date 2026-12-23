"""Refaz em inglês as figuras da capa que só existem em português (as demais vêm dos painéis em inglês)."""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).parent.parent
SAIDA = RAIZ / "assets" / "en"
BASE = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ.parent / "dados-fotmob/consolidado/br40"

# Partidos por grupo
c = pd.read_csv(RAIZ / "setor-publico/votacao-camara-kmeans/data/partidos_por_grupo.csv", index_col=0).sort_values("total")
fig, ax = plt.subplots(figsize=(7, 7))
ax.barh(c.index, c.G1, color="#2a6f97", label="G1")
ax.barh(c.index, c.G2, left=c.G1, color="#c9503c", label="G2")
ax.set(xlabel="deputies", title="Deputies from each party, by group")
ax.legend()
fig.tight_layout()
fig.savefig(SAIDA / "camara.png", dpi=130)
plt.close(fig)

# Jogadores eficientes por posição
POSICOES = {"Goleiro": "Goalkeeper", "Lateral E": "Left back", "Lateral D": "Right back", "Zagueiro E": "Left center back",
            "Zagueiro D": "Right center back", "Volante": "Defensive mid", "Meia atacante": "Attacking mid",
            "Ponta E": "Left winger", "Ponta D": "Right winger", "Atacante": "Forward"}
FUNDO, TINTA, TINTA2, GRADE, AZUL, LARANJA = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df", "#2a78d6", "#eb6834"
r = pd.read_csv(BASE / "resultados_dea_2026.csv")
t = r.groupby("grupo_lado")[["eficiente_ccr", "eficiente"]].mean().sort_values("eficiente")
with plt.rc_context({"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "DejaVu Sans"], "font.size": 10,
                     "figure.facecolor": FUNDO, "axes.facecolor": FUNDO, "savefig.facecolor": FUNDO, "text.color": TINTA,
                     "xtick.color": TINTA2, "ytick.color": TINTA2, "axes.edgecolor": GRADE, "axes.grid": True,
                     "grid.color": GRADE, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.axisbelow": True, "legend.frameon": False}):
    fig, ax = plt.subplots(figsize=(8, 5.2))
    y = range(len(t))
    ax.hlines(y, t.eficiente, t.eficiente_ccr, color=GRADE, linewidth=3)
    ax.scatter(t.eficiente_ccr, y, s=70, color=LARANJA, label="Free CCR (as in 2018)", zorder=3)
    ax.scatter(t.eficiente, y, s=70, color=AZUL, label="With AHP weights (main)", zorder=3)
    for i, (livre, pesos) in enumerate(zip(t.eficiente_ccr, t.eficiente)):
        ax.annotate(f"{pesos:.0%}", (pesos, i), xytext=(-9, 0), textcoords="offset points", ha="right", va="center")
        ax.annotate(f"{livre:.0%}", (livre, i), xytext=(9, 0), textcoords="offset points", ha="left", va="center")
    ax.set_yticks(list(y), [POSICOES[p] for p in t.index])
    ax.set_xlim(-0.06, 0.82)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}" if v >= 0 else "")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
    titulo = f"Weights cut the share of efficient players from {r.eficiente_ccr.mean():.1%} to {r.eficiente.mean():.1%}"
    fig.text(0.01, 0.99, titulo, ha="left", va="top", fontsize=13, fontweight="bold")
    fig.text(0.01, 0.99 - 0.30 / 5.2, "Share of efficient players in each position", ha="left", va="top", color=TINTA2)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(SAIDA / "dea.png", dpi=160)
    plt.close(fig)
print(len(r), titulo)

# Escalações: só os títulos têm texto em português; o resto são nomes de jogadores
img = Image.open(RAIZ / "futebol-analytics/escalacao-e-contratacoes/escalacao/images/times.png").convert("RGB")
img = img.crop((0, 0, img.width, int(img.height * .245)))
d = ImageDraw.Draw(img)
d.rectangle((0, 0, img.width, 44), fill="#ffffff")
fonte = ImageFont.truetype(str(Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans.ttf"), 22)
for x, texto in ((13, "Free: score 0.9739"), (570, "4-4-2: score 0.9608"), (1127, "4-3-3: score 0.9412")):
    d.text((x, 10), texto, font=fonte, fill="#0b0b0b")
img.save(SAIDA / "futebol.png", optimize=True)
