"""Previsão da receita mensal por categoria: baselines simples contra suavização exponencial.

Validação temporal em origem móvel: em cada origem t o modelo só vê os meses anteriores a t e
prevê os próximos h meses; nada do futuro entra no ajuste. Com 20 meses de dados não há como
estimar sazonalidade anual, então nenhum modelo sazonal é testado (limitação declarada).
"""
import itertools

import numpy as np
import pandas as pd

ALFAS = (0.1, 0.2, 0.3, 0.5, 0.7, 0.9)
BETAS = (0.05, 0.1, 0.2, 0.4)
PHIS = (0.8, 0.9, 0.98)


def serie_mensal(base: pd.DataFrame, categoria: str, valor: str = "receita") -> pd.Series:
    """Receita mensal da categoria em todos os meses da janela (mês sem venda = 0)."""
    meses = pd.period_range(analise_janela()[0], analise_janela()[1], freq="M").astype(str)
    s = base[base["categoria"] == categoria].groupby("mes")[valor].sum()
    return s.reindex(meses, fill_value=0.0)


def analise_janela() -> tuple[str, str]:
    import analise
    return analise.JANELA


def naive(y: np.ndarray, h: int) -> np.ndarray:
    """Repete o último valor."""
    return np.full(h, y[-1], dtype=float)


def media_movel(y: np.ndarray, h: int, k: int = 3) -> np.ndarray:
    """Repete a média dos últimos k meses."""
    return np.full(h, y[-k:].mean(), dtype=float)


def _holt(y, alfa, beta, phi):
    """Nível e tendência finais e a soma dos erros quadrados de um passo à frente."""
    n = min(3, len(y) - 1)
    nivel, tend = float(y[0]), float(np.mean(np.diff(y[: n + 1]))) if beta > 0 else 0.0
    sse = 0.0
    for v in y[1:]:
        pred = nivel + phi * tend
        sse += (v - pred) ** 2
        novo = alfa * v + (1 - alfa) * pred
        tend = beta * (novo - nivel) + (1 - beta) * phi * tend if beta > 0 else 0.0
        nivel = novo
    return nivel, tend, sse


def _ajustar(y, alfas, betas, phis):
    melhor = None
    for a, b, p in itertools.product(alfas, betas, phis):
        nivel, tend, sse = _holt(y, a, b, p)
        if melhor is None or sse < melhor[0]:
            melhor = (sse, nivel, tend, p)
    return melhor


def suavizacao_simples(y: np.ndarray, h: int) -> np.ndarray:
    """Nível suavizado, sem tendência; alfa escolhido no próprio histórico."""
    _, nivel, _, _ = _ajustar(y, ALFAS, (0.0,), (1.0,))
    return np.full(h, nivel, dtype=float)


def holt_amortecido(y: np.ndarray, h: int) -> np.ndarray:
    """Nível mais tendência amortecida (a tendência perde força a cada mês)."""
    _, nivel, tend, phi = _ajustar(y, ALFAS, BETAS, PHIS)
    return np.array([nivel + sum(phi ** i for i in range(1, k + 1)) * tend for k in range(1, h + 1)])


MODELOS = {
    "ingênuo": naive,
    "média móvel 3": media_movel,
    "suavização simples": suavizacao_simples,
    "Holt amortecido": holt_amortecido,
}


def avaliar(serie: pd.Series, modelos=None, origem_min: int = 9, h_max: int = 3) -> pd.DataFrame:
    """Previsões em origem móvel. Uma linha por (origem, horizonte, modelo) com real e previsto.

    `origem_min` = meses mínimos de treino. O modelo da origem t usa só serie[:t].
    """
    modelos = modelos or MODELOS
    y = serie.to_numpy(dtype=float)
    linhas = []
    for t in range(origem_min, len(y)):
        h = min(h_max, len(y) - t)
        for nome, f in modelos.items():
            prev = f(y[:t], h)
            for k in range(h):
                linhas.append({"origem": serie.index[t - 1], "alvo": serie.index[t + k],
                               "h": k + 1, "modelo": nome, "real": y[t + k], "previsto": float(prev[k])})
    return pd.DataFrame(linhas)


def wape(df: pd.DataFrame) -> float:
    """Erro absoluto total sobre o total real (menor é melhor)."""
    return float((df["real"] - df["previsto"]).abs().sum() / df["real"].abs().sum())


def comparar(base: pd.DataFrame, categorias: list[str], **kw) -> pd.DataFrame:
    """Previsões de todas as categorias empilhadas, para calcular erro por modelo e horizonte."""
    partes = [avaliar(serie_mensal(base, c), **kw).assign(categoria=c) for c in categorias]
    return pd.concat(partes, ignore_index=True)


def resumo(av: pd.DataFrame) -> pd.DataFrame:
    """WAPE por modelo e horizonte, mais o ganho sobre o ingênuo no mesmo horizonte."""
    t = av.groupby(["h", "modelo"]).apply(wape, include_groups=False).unstack("modelo")
    ganho = 1 - t.div(t["ingênuo"], axis=0)
    return t.round(4), ganho.round(4)
