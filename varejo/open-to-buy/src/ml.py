"""Teste de machine learning contra os modelos estatísticos, no mesmo backtest.

Pergunta: com os dados que temos (63 meses por departamento, 7 departamentos), um modelo de
aprendizado de máquina prevê melhor que o `nivel_x_sazonal`? Não é para "usar ML porque sim":
é para medir. O protocolo foi fixado antes de rodar:

- Um modelo GLOBAL por horizonte, treinado com os 7 departamentos juntos (é a chance mais justa
  que o ML tem com tão poucos pontos), refeito a cada origem só com o passado.
- Atributos na escala do nível do departamento (média dos 12 meses anteriores): vendas dos 3 últimos
  meses, vendas do mesmo mês do ano anterior e mês do ano (seno e cosseno). Alvo: vendas / nível.
- Hiperparâmetros FIXOS, sem ajuste nos dados de teste (ajustar com 63 pontos seria vazar o teste).
- Mesma regra de escolha dos modelos estatísticos: só vale trocar se o ML bater o melhor modelo
  estatístico por pelo menos 1 ponto percentual de WAPE.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor

import previsao

JANELA = 12     # meses para o nível e para o mesmo mês do ano anterior
C_MIN = 12      # primeira origem possível para montar atributos

MODELOS_ML = {
    "gbm_global": lambda: GradientBoostingRegressor(
        n_estimators=200, learning_rate=0.05, max_depth=2, subsample=0.8, random_state=0),
    "floresta_global": lambda: RandomForestRegressor(
        n_estimators=300, min_samples_leaf=2, random_state=0, n_jobs=1),
}


def _atributos(y: np.ndarray, c: int, h: int, mes_alvo: int):
    """Quem está parado no fim do mês c-1 e prevê o mês c+h-1 (índices de 0): devolve nível e atributos."""
    nivel = y[c - JANELA:c].mean()
    return nivel, np.array([
        y[c - 1] / nivel, y[c - 2] / nivel, y[c - 3] / nivel, y[c + h - 1 - 12] / nivel,
        np.sin(2 * np.pi * mes_alvo / 12), np.cos(2 * np.pi * mes_alvo / 12),
    ])


def _montar(series: dict, n: int, h: int):
    """Linhas de treino com tudo que se sabia até o mês n-1 (alvo no máximo em n-1)."""
    X, alvo = [], []
    for y, meses in series.values():
        for c in range(C_MIN, n - h + 1):
            nivel, f = _atributos(y[:n], c, h, meses[c + h - 1])
            X.append(f)
            alvo.append(y[c + h - 1] / nivel)
    return np.array(X), np.array(alvo)


def backtest_ml(painel: pd.DataFrame, origem_min: int = previsao.ORIGEM_MIN,
                h_max: int = previsao.H_MAX) -> pd.DataFrame:
    """Mesmo formato de previsao.backtest: depto x origem x horizonte x modelo."""
    series = {}
    for dept, g in painel.groupby("dept_id"):
        s = g.sort_values("mes").set_index("mes")["unidades"]
        series[dept] = (s.to_numpy(dtype=float), np.asarray(s.index.month), s.index)
    n_total = len(next(iter(series.values()))[0])
    base = {d: (y, m) for d, (y, m, _) in series.items()}
    linhas = []
    for n in range(origem_min, n_total - h_max + 1):
        for h in range(1, h_max + 1):
            X, alvo = _montar(base, n, h)
            for nome, fabrica in MODELOS_ML.items():
                modelo = fabrica().fit(X, alvo)
                for dept, (y, meses, idx) in series.items():
                    nivel, f = _atributos(y[:n], n, h, (idx[n - 1] + h).month)
                    prev = float(modelo.predict(f[None, :])[0] * nivel)
                    linhas.append((dept, nome, idx[n - 1], h, idx[n + h - 1], float(y[n + h - 1]), prev))
    return pd.DataFrame(linhas, columns=["dept_id", "modelo", "origem", "h", "mes", "real", "previsto"])


def _wape_em(tudo: pd.DataFrame, modelo: str, origens) -> float:
    g = tudo[(tudo["modelo"] == modelo) & tudo["origem"].isin(origens)]
    return previsao.wape(g["real"], g["previsto"])


def resumo_ml(bt_stat: pd.DataFrame, bt_ml: pd.DataFrame, referencia: str,
              margem: float = previsao.MARGEM_ESCOLHA) -> dict:
    """Compara cada modelo de ML com o melhor modelo estatístico (`referencia`) no mesmo conjunto de previsões."""
    tudo = pd.concat([bt_stat, bt_ml], ignore_index=True)
    av = previsao.avaliar(tudo)
    w = av[av["horizonte"] == "todos"].set_index("modelo")
    origens = sorted(tudo["origem"].unique())
    meio = len(origens) // 2
    metades = {"primeira": origens[:meio], "segunda": origens[meio:]}
    por_dept = previsao.avaliar_por_departamento(tudo).pivot(index="dept_id", columns="modelo", values="wape")
    out = {"referencia": referencia, "wape_referencia": float(w.loc[referencia, "wape"]), "modelos": {}}
    for nome in MODELOS_ML:
        gap = {k: (_wape_em(tudo, nome, os_) - _wape_em(tudo, referencia, os_)) for k, os_ in metades.items()}
        out["modelos"][nome] = {
            "wape": float(w.loc[nome, "wape"]),
            "vies": float(w.loc[nome, "vies"]),
            "diferenca_pp": float((w.loc[nome, "wape"] - w.loc[referencia, "wape"]) * 100),
            "vale_a_troca": bool(w.loc[referencia, "wape"] - w.loc[nome, "wape"] >= margem),
            "wape_por_horizonte": {h: float(av[(av["modelo"] == nome) & (av["horizonte"] == h)]["wape"].iloc[0])
                                   for h in ("1", "2", "3")},
            "departamentos_em_que_vence": int((por_dept[nome] < por_dept[referencia]).sum()),
            "diferenca_pp_por_metade": {k: float(v * 100) for k, v in gap.items()},
        }
    out["origens_por_metade"] = {k: len(v) for k, v in metades.items()}
    # o ML bate os modelos simples (sazonal ingênuo e média de 3 meses)?
    out["ganho_pp_sobre_ingenuo"] = {
        n: float((w.loc[previsao.BASE, "wape"] - w.loc[n, "wape"]) * 100) for n in MODELOS_ML}
    return out
