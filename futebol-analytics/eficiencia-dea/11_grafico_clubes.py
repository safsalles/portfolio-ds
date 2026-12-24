"""Gera o gráfico dos clubes do README, em português e inglês, a partir de powerbi/dados/clubes.csv."""
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "auxiliar"))
import estilo_graficos as eg  # noqa: E402

CLUBE = "Mirassol"
c = pd.read_csv(AQUI / "powerbi" / "dados" / "clubes.csv")
c = c[c.serie == "Série A"].sort_values("acima_esperado", ignore_index=True)

for en in (False, True):
    lugar = int(c.loc[c.clube == CLUBE, "colocacao"].iloc[0])
    fig, ax = eg.figura(
        f"{CLUBE} finished {lugar}th, but did far more than its money predicted" if en
        else f"O {CLUBE} terminou em {lugar}º, mas fez bem mais do que o dinheiro previa",
        "Points per game above or below what squad value and revenue predict. Série A 2026, final position in brackets" if en
        else "Pontos por jogo acima ou abaixo do que elenco e receita preveem. Série A 2026, colocação final entre parênteses",
        tamanho=(10, 7.4), esquerda=0.25, base=0.03, topo=0.88)
    ax.barh(c.index, c.acima_esperado, height=0.7, color=[eg.DESTAQUE if n == CLUBE else eg.NEUTRO for n in c.clube])
    for i, v in enumerate(c.acima_esperado):
        ax.annotate(("+" if v >= 0.005 else "") + eg.br(v if abs(v) >= 0.005 else 0, 2, en), (v, i), xytext=(5 if v >= 0 else -5, 0),
                    textcoords="offset points", ha="left" if v >= 0 else "right", va="center", fontsize=10.5,
                    weight="bold" if c.clube[i] == CLUBE else "normal")
    ax.axvline(0, color=eg.FRACO, linewidth=1)
    ax.set_yticks(c.index, [f"{n} ({p})" for n, p in zip(c.clube, c.colocacao)])
    ax.tick_params(axis="y", labelcolor=eg.TEXTO)
    ax.set_xlim(-0.52, 0.52)
    ax.set_ylim(-0.6, len(c) - 0.4)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    eg.salvar(fig, AQUI / "figuras" / ("en" if en else "") / "clubes_acima_do_esperado.png")
