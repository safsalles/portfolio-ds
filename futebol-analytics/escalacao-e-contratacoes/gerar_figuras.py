"""Gera as figuras dos READMEs em português e inglês. Para rodar: python gerar_figuras.py"""
import sys
from pathlib import Path
from textwrap import fill

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "auxiliar"))
import estilo_graficos as eg  # noqa: E402
from matplotlib.patches import Arc, Circle, Rectangle  # noqa: E402

from comum.jogadores import build_scorer, load_dataset  # noqa: E402
from contratacoes.opcoes import candidates_for, starters, suggest  # noqa: E402
from escalacao.cli import strongest_team  # noqa: E402
from escalacao.formacoes import PRESETS  # noqa: E402
from memga.busca import run_ga  # noqa: E402

NOMES = {
    "Tackles": ("Desarmes", "Tackles"), "Interception": ("Interceptações", "Interceptions"),
    "Fouled": ("Faltas sofridas", "Fouls suffered"), "Fouls": ("Poucas faltas cometidas", "Few fouls committed"),
    "Yellow": ("Poucos amarelos", "Few yellow cards"), "Red": ("Poucos vermelhos", "Few red cards"),
    "Clearences": ("Bolas afastadas", "Clearances"), "ShotsW": ("Chutes certos", "Shots on target"),
    "GolsA": ("Gols na área", "Goals inside the box"), "GolsFA": ("Gols fora da área", "Goals outside the box"),
    "DribblesSuccessful": ("Dribles certos", "Successful dribbles"),
    "PossLost": ("Poucas perdas de bola", "Few lost balls"), "AerialWon": ("Disputas aéreas", "Aerial duels"),
    "AccLB": ("Passes longos", "Long passes"), "AccSP": ("Passes curtos", "Short passes"),
    "KPLong": ("Passes-chave longos", "Long key passes"), "KPShort": ("Passes-chave curtos", "Short key passes"),
    "AssistsTotal": ("Assistências", "Assists"),
}
# (posição no campo, da defesa ao ataque; lados: a esquerda do time fica em cima)
LUGARES = {"LE": [(0.29, 0.86)], "ZAG": [(0.23, 0.62), (0.23, 0.38)], "LD": [(0.29, 0.17)],
           "VOL": [(0.46, 0.64), (0.46, 0.34)], "MEI": [(0.66, 0.84), (0.66, 0.17)],
           "ATA": [(0.86, 0.64), (0.86, 0.34)]}


def sufixo(en):
    return "-en" if en else ""


def campo(dataset, time, nota, destino, en):
    """O time do 4-4-2 num campo deitado, atacando para a direita."""
    n = eg.br(nota, 2, en)
    fig, ax = eg.figura(
        f"The 4-4-2 whose players best complement each other scores {n} out of 1" if en
        else f"O 4-4-2 que mais se completa tira nota {n} de 1",
        "Brazilian Serie A 2017, one player per slot, found by the genetic algorithm. Data: WhoScored" if en
        else "Brasileirão 2017, um jogador por vaga, achado pelo algoritmo genético. Dados: WhoScored",
        tamanho=(10, 6.2), esquerda=0.02, direita=0.98, base=0.03, topo=0.85)
    ax.set_xlim(0, 1.5)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.set_aspect("auto")
    traco = dict(fill=False, edgecolor=eg.LINHA, linewidth=1.6)
    ax.add_patch(Rectangle((0.005, 0.01), 1.49, 0.98, facecolor="#faf9f7", edgecolor=eg.LINHA, linewidth=1.6))
    ax.plot([0.75, 0.75], [0.01, 0.99], color=eg.LINHA, linewidth=1.6)
    ax.add_patch(Circle((0.75, 0.5), 0.14, **traco))
    for x in (0.005, 1.295):
        ax.add_patch(Rectangle((x, 0.22), 0.2, 0.56, **traco))
    ax.add_patch(Arc((0.205, 0.5), 0.12, 0.2, theta1=-90, theta2=90, edgecolor=eg.LINHA, linewidth=1.6))
    ax.add_patch(Arc((1.295, 0.5), 0.12, 0.2, theta1=90, theta2=270, edgecolor=eg.LINHA, linewidth=1.6))

    forca = dataset.payment.sum(axis=1)
    jogadores = [(0.07, 0.5, dataset.goalkeeper["name"], eg.NEUTRO)]
    for posicao, lugares in LUGARES.items():
        da_posicao = sorted((p for p in time if dataset.positions[p] == posicao), key=lambda p: -forca[p])
        jogadores += [(x, y, dataset.players[p], eg.DESTAQUE) for (x, y), p in zip(lugares, da_posicao, strict=True)]
    for x, y, nome, cor in jogadores:
        pessoa, clube = nome.rsplit(" (", 1)
        ax.scatter([x * 1.5], [y], s=260, color=cor, edgecolor="white", linewidth=2, zorder=3)
        ax.text(x * 1.5, y - 0.045, fill(pessoa, 16), ha="center", va="top", fontsize=11, weight="bold", zorder=4,
                linespacing=1.0)
        linhas = fill(pessoa, 16).count("\n") + 1
        ax.text(x * 1.5, y - 0.05 - 0.04 * linhas, clube.rstrip(")"), ha="center", va="top", fontsize=9.5, color=eg.FRACO)
    eg.salvar(fig, destino)


def comparacao(dataset, scorer, time, tradicional, destino, en):
    antes, depois = (scorer.payment[list(t)].mean(axis=0) for t in (tradicional, time))
    ordem = np.argsort(antes - depois, kind="stable")
    n1, n2 = (eg.br(scorer.rate(t)[0], 2, en) for t in (tradicional, time))
    eg.pares(
        "MEM-GA gives up some peaks to lift the weak spots" if en else "O MEM-GA cede nos picos e sobe os pontos fracos",
        "4-4-2: team average on each criterion, adjusted by position (the values the score uses)" if en
        else "4-4-2: média do time em cada critério, já ajustada pela posição (os valores que a nota usa)",
        [NOMES[dataset.criteria[i]][en] for i in ordem], antes[ordem], depois[ordem],
        f"traditional choice, score {n1}" if en else f"escolha tradicional, nota {n1}",
        f"MEM-GA, {'score' if en else 'nota'} {n2}", destino, en=en)


def contratacao(dataset, scorer, destino, en):
    """Vasco: quem entra menos quem sai, critério a critério."""
    time = starters(dataset, "VAS")
    melhor = suggest(scorer, dataset, time, candidates_for(dataset, "VAS"))[0]
    entra, sai = (dataset.players[p].rsplit(" (", 1)[0] for p in (melhor.arrival, melhor.leaving))
    dif = scorer.payment[melhor.arrival] - scorer.payment[melhor.leaving]
    ordem = np.argsort(dif)
    fig, ax = eg.figura(
        f"What Vasco gains by swapping {sai} for {entra}" if en else f"O que o Vasco ganha trocando {sai} por {entra}",
        "Difference between the two players on each criterion, adjusted by position" if en
        else "Diferença entre os dois jogadores em cada critério, já ajustada pela posição",
        tamanho=(10, 6.8), esquerda=0.24, base=0.03, topo=0.87)
    ax.barh(range(len(ordem)), dif[ordem], color=[eg.DESTAQUE if v > 0 else eg.NEUTRO for v in dif[ordem]], height=0.7)
    for i, v in enumerate(dif[ordem]):
        sinal = "+" if v >= 0.005 else ""
        ax.annotate(f"{sinal}{eg.br(v if abs(v) >= 0.005 else 0, 2, en)}", (v, i), xytext=(5 if v >= 0 else -5, 0),
                    textcoords="offset points", ha="left" if v >= 0 else "right", va="center", fontsize=10)
    ax.axvline(0, color=eg.FRACO, linewidth=1)
    ax.set_yticks(range(len(ordem)), [NOMES[dataset.criteria[i]][en] for i in ordem])
    ax.tick_params(axis="y", labelcolor=eg.TEXTO)
    ax.margins(x=0.1)
    ax.set_ylim(-0.6, len(ordem) - 0.4)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    eg.salvar(fig, destino)


def main():
    dataset = load_dataset()
    scorer = build_scorer(dataset)
    vagas = PRESETS["4-4-2"]
    resultado = run_ga(scorer, dataset.positions, vagas, 10, seed=0)  # a mesma semente do notebook
    tradicional = strongest_team(dataset, vagas, 10)
    for en in (False, True):
        s = sufixo(en)
        campo(dataset, resultado.team, resultado.score, AQUI / f"escalacao/images/time-442{s}.png", en)
        comparacao(dataset, scorer, resultado.team, tradicional, AQUI / f"escalacao/images/comparacao-442{s}.png", en)
        contratacao(dataset, scorer, AQUI / f"contratacoes/images/contratacao-vasco{s}.png", en)


if __name__ == "__main__":
    main()
    print("figuras ok")
