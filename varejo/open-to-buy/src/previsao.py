"""Previsão mensal de unidades por departamento, com validação de origem móvel.

Regra de escolha (definida antes de rodar): entre os modelos, vale o de menor WAPE somado nos
horizontes de 1 a 3 meses, desde que bata o sazonal ingênuo por pelo menos MARGEM_ESCOLHA
(1 ponto percentual). Se nenhum bater por essa margem, fica o sazonal ingênuo, que é o mais simples.
"""
import numpy as np
import pandas as pd

H_MAX = 3
ORIGEM_MIN = 36          # meses de histórico no primeiro corte
MARGEM_ESCOLHA = 0.01    # 1 ponto percentual de WAPE
BASE = "sazonal_ingenuo"


def _sazonal_ingenuo(hist: pd.Series, h: int) -> np.ndarray:
    y = hist.to_numpy(dtype=float)
    n = len(y)
    return np.array([y[n + k - 12] for k in range(h)])


def _sazonal_com_crescimento(hist: pd.Series, h: int) -> np.ndarray:
    y = hist.to_numpy(dtype=float)
    fator = y[-12:].sum() / y[-24:-12].sum()
    return _sazonal_ingenuo(hist, h) * fator


def _media_3m(hist: pd.Series, h: int) -> np.ndarray:
    return np.full(h, hist.to_numpy(dtype=float)[-3:].mean())


def _desenho(meses: pd.PeriodIndex, t: np.ndarray) -> np.ndarray:
    """Constante, tendência linear e 11 dummies de mês."""
    m = np.asarray(meses.month)
    dummies = (m[:, None] == np.arange(2, 13)[None, :]).astype(float)
    return np.column_stack([np.ones(len(t)), t, dummies])


def _regressao_log(hist: pd.Series, h: int) -> np.ndarray:
    """log(unidades) ~ tendência + mês, em toda a história; correção de Duan para voltar à escala original."""
    n = len(hist)
    t = np.arange(n, dtype=float)
    X = _desenho(hist.index, t)
    ly = np.log(hist.to_numpy(dtype=float))
    beta, *_ = np.linalg.lstsq(X, ly, rcond=None)
    suavizacao = np.mean(np.exp(ly - X @ beta))
    futuro = hist.index[-1] + np.arange(1, h + 1)
    Xf = _desenho(pd.PeriodIndex(futuro), np.arange(n, n + h, dtype=float))
    return np.exp(Xf @ beta) * suavizacao


def indice_sazonal(hist: pd.Series) -> np.ndarray:
    """Índice por mês do ano (posição 0 = janeiro, média 1) pela razão à média móvel centrada de 12 meses."""
    y = hist.to_numpy(dtype=float)
    pesos = np.r_[0.5, np.ones(11), 0.5] / 12
    mm = np.convolve(y, pesos, mode="valid")          # mm[k] está centrada em y[k + 6]
    razao = y[6:6 + len(mm)] / mm
    meses = np.asarray(hist.index.month)[6:6 + len(mm)]
    idx = np.array([razao[meses == m].mean() for m in range(1, 13)])
    return idx / idx.mean()


def _nivel_x_sazonal(hist: pd.Series, h: int) -> np.ndarray:
    """Nível recente (média dos últimos 3 meses sem sazonalidade) vezes o índice do mês previsto."""
    idx = indice_sazonal(hist)
    y = hist.to_numpy(dtype=float)
    meses = np.asarray(hist.index.month)
    nivel = np.mean(y[-3:] / idx[meses[-3:] - 1])
    futuro = np.asarray(pd.PeriodIndex(hist.index[-1] + np.arange(1, h + 1)).month)
    return nivel * idx[futuro - 1]


MODELOS = {
    BASE: _sazonal_ingenuo,
    "sazonal_com_crescimento": _sazonal_com_crescimento,
    "regressao_log": _regressao_log,
    "media_3m": _media_3m,
    "nivel_x_sazonal": _nivel_x_sazonal,  # acrescentado depois da primeira rodada (ver README)
}


def prever(modelo: str, hist: pd.Series, h: int = H_MAX) -> np.ndarray:
    """Previsão dos h meses seguintes ao fim de `hist` (série mensal com PeriodIndex, em ordem)."""
    if len(hist) < 24:
        raise ValueError("precisa de pelo menos 24 meses de histórico")
    return MODELOS[modelo](hist, h)


def backtest(painel: pd.DataFrame, col: str = "unidades", origem_min: int = ORIGEM_MIN,
             h_max: int = H_MAX) -> pd.DataFrame:
    """Cada linha é uma previsão feita só com o passado até a origem: depto x origem x horizonte x modelo."""
    linhas = []
    for dept, g in painel.groupby("dept_id"):
        serie = g.sort_values("mes").set_index("mes")[col]
        n_total = len(serie)
        for n in range(origem_min, n_total - h_max + 1):
            hist = serie.iloc[:n]
            for nome in MODELOS:
                prev = prever(nome, hist, h_max)
                for k in range(h_max):
                    linhas.append((dept, nome, serie.index[n - 1], k + 1, serie.index[n + k],
                                   float(serie.iloc[n + k]), float(prev[k])))
    return pd.DataFrame(linhas, columns=["dept_id", "modelo", "origem", "h", "mes", "real", "previsto"])


def wape(real, previsto) -> float:
    real, previsto = np.asarray(real, dtype=float), np.asarray(previsto, dtype=float)
    return float(np.abs(real - previsto).sum() / real.sum())


def vies(real, previsto) -> float:
    """Previsto menos real, sobre o real: positivo = prevê a mais (compra a mais)."""
    real, previsto = np.asarray(real, dtype=float), np.asarray(previsto, dtype=float)
    return float((previsto - real).sum() / real.sum())


def avaliar(bt: pd.DataFrame) -> pd.DataFrame:
    """WAPE e viés por modelo, no total e em cada horizonte."""
    linhas = []
    for modelo, g in bt.groupby("modelo"):
        linhas.append((modelo, "todos", wape(g["real"], g["previsto"]), vies(g["real"], g["previsto"]), len(g)))
        for h, gh in g.groupby("h"):
            linhas.append((modelo, str(h), wape(gh["real"], gh["previsto"]), vies(gh["real"], gh["previsto"]), len(gh)))
    return pd.DataFrame(linhas, columns=["modelo", "horizonte", "wape", "vies", "previsoes"])


def avaliar_por_departamento(bt: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for (dept, modelo), g in bt.groupby(["dept_id", "modelo"]):
        linhas.append((dept, modelo, wape(g["real"], g["previsto"]), vies(g["real"], g["previsto"])))
    return pd.DataFrame(linhas, columns=["dept_id", "modelo", "wape", "vies"])


def escolher(av: pd.DataFrame, margem: float = MARGEM_ESCOLHA) -> str:
    """Aplica a regra de escolha sobre a linha 'todos' de avaliar()."""
    t = av[av["horizonte"] == "todos"].set_index("modelo")["wape"]
    melhor = t.idxmin()
    if melhor != BASE and t[BASE] - t[melhor] >= margem:
        return melhor
    return BASE
