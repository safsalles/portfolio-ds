"""Estilo comum dos gráficos dos READMEs: fundo branco, um vermelho por ideia e o resto em cinza.

Uso, a partir de um script do repositório:
    sys.path.insert(0, str(REPO / "auxiliar"))
    import estilo_graficos as eg
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

TEXTO, FRACO, NEUTRO, LINHA, DESTAQUE = "#1a1a1a", "#5c5852", "#a8a196", "#dedad3", "#c62828"
TITULO = ["Georgia", "DejaVu Serif"]

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 11, "text.color": TEXTO,
    "axes.edgecolor": LINHA, "axes.labelcolor": FRACO, "xtick.color": FRACO, "ytick.color": FRACO,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "xtick.major.size": 0, "ytick.major.size": 0, "axes.axisbelow": True, "figure.facecolor": "white",
})


def figura(titulo, sub="", tamanho=(10, 4.4), esquerda=0.08, direita=0.96, base=0.13, topo=0.8, colunas=1, **eixos):
    """Figura com o título que diz o resultado e, embaixo dele, o que está sendo medido."""
    fig, ax = plt.subplots(1, colunas, figsize=tamanho, **eixos)
    fig.subplots_adjust(left=esquerda, right=direita, bottom=base, top=topo)
    alt = tamanho[1]
    fig.text(0.02, 1 - 0.16 / alt, titulo, family=TITULO, fontsize=17, va="top")
    if sub:
        fig.text(0.02, 1 - 0.56 / alt, sub, fontsize=11, color=FRACO, va="top")
    return fig, ax


def grade(ax, eixo="y"):
    ax.grid(axis=eixo, color=LINHA, linewidth=0.8)


def br(valor, casas, en=False):
    """1234.5 -> 1.234,5 em português e 1,234.5 em inglês."""
    s = f"{valor:,.{casas}f}"
    return s if en else s.replace(",", "X").replace(".", ",").replace("X", ".")


def salvar(fig, caminho):
    fig.savefig(caminho, dpi=150, facecolor="white")
    plt.close(fig)


def pares(titulo, sub, nomes, antes, depois, nome_antes, nome_depois, caminho, maximo=None, casas=None, en=False,
          esquerda=0.24):
    """Dois pontos ligados por linha: cinza (antes) e vermelho (depois). Linhas na ordem recebida, de cima para baixo.

    `casas`: com um número, escreve os dois valores ao lado dos pontos e tira o eixo.
    """
    n = len(nomes)
    alt = 1.45 + 0.36 * n
    fig, ax = figura(titulo, sub, tamanho=(10, alt), esquerda=esquerda, base=0.42 / alt, topo=1 - 1.3 / alt)
    for i, (a, d) in enumerate(zip(antes, depois)):
        ax.plot([a, d], [i, i], color=LINHA, linewidth=3, zorder=1)
        for v, cor, z in ((a, NEUTRO, 2), (d, DESTAQUE, 3)):
            ax.scatter([v], [i], s=95, color=cor, edgecolor="white", linewidth=1.5, zorder=z)
        if casas is not None:
            menor, maior = sorted((a, d))
            ax.annotate(br(menor, casas, en), (menor, i), xytext=(-9, 0), textcoords="offset points", ha="right",
                        va="center", fontsize=10, color=FRACO)
            ax.annotate(br(maior, casas, en), (maior, i), xytext=(9, 0), textcoords="offset points", va="center",
                        fontsize=10, color=FRACO)
    ax.set_yticks(range(n), nomes)
    ax.tick_params(axis="y", labelcolor=TEXTO)
    ax.set_ylim(n - 0.5, -0.5)
    ax.set_xlim(0 if casas is None else -0.07 * maximo, maximo)  # folga para o número à esquerda do ponto
    ax.xaxis.set_major_formatter(lambda v, _: br(v, 1, en))
    if casas is not None:
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
    else:
        grade(ax, "x")
    y = 1 - 1.1 / alt
    x = 0.02
    for nome, cor in ((nome_antes, NEUTRO), (nome_depois, DESTAQUE)):
        fig.text(x, y, "●", color=cor, fontsize=12)
        x += 0.022
        t = fig.text(x, y + 0.012 / alt, nome, color=FRACO, weight="bold")
        fig.canvas.draw()
        x += t.get_window_extent().width / fig.bbox.width + 0.03
    salvar(fig, caminho)
