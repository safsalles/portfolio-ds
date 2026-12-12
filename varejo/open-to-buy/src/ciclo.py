"""Ciclo mensal: a cada mês que chega, reajusta, compara previsto com realizado, alerta e reavalia o modelo.

Regras fixadas antes de rodar:
1. Reajuste: os modelos são refeitos com todo o histórico conhecido (nada é guardado entre meses).
2. Reescolha: a regra da etapa 1 (`previsao.escolher`) é reaplicada só com as previsões cujo mês-alvo já é conhecido.
3. Alerta: o erro da previsão de 1 mês de um departamento passa de FATOR_ALERTA vezes o WAPE histórico dele
   (mesmo modelo, previsões de 1 mês já avaliadas). Alerta pede olhar o departamento; não troca modelo sozinho.
4. A previsão de cada mês é a feita no mês anterior, antes de se conhecer o realizado (sem olhar o futuro).
"""
import pandas as pd

import previsao

FATOR_ALERTA = 2.0
MESES_REPLAY = 12


def _historico(bt: pd.DataFrame, ate) -> pd.DataFrame:
    """Previsões já avaliáveis em `ate` (mês-alvo conhecido)."""
    return bt[bt["mes"] <= ate]


def modelo_vigente(bt: pd.DataFrame, ate) -> str:
    return previsao.escolher(previsao.avaliar(_historico(bt, ate)))


def limites(bt: pd.DataFrame, modelo: str, ate, fator: float = FATOR_ALERTA) -> dict:
    """Limite de erro relativo por departamento (e '_total') para a previsão de 1 mês."""
    h = _historico(bt, ate)
    h = h[(h["modelo"] == modelo) & (h["h"] == 1)]
    out = {d: fator * previsao.wape(g["real"], g["previsto"]) for d, g in h.groupby("dept_id")}
    out["_total"] = fator * previsao.wape(h["real"], h["previsto"])
    return out


def replay(painel: pd.DataFrame, bt: pd.DataFrame, n_meses: int = MESES_REPLAY,
           fator: float = FATOR_ALERTA) -> pd.DataFrame:
    """Refaz o ciclo mês a mês nos últimos `n_meses`, como se cada dado tivesse acabado de chegar."""
    series = {d: g.sort_values("mes").set_index("mes")["unidades"] for d, g in painel.groupby("dept_id")}
    meses = list(next(iter(series.values())).index)
    linhas = []
    for k in range(len(meses) - n_meses, len(meses)):
        T, alvo = meses[k - 1], meses[k]            # T: último mês conhecido; alvo: o que chega agora
        modelo = modelo_vigente(bt, T)
        lim = limites(bt, modelo, T, fator)
        for d, s in series.items():
            prev = float(previsao.prever(modelo, s.iloc[:k], 1)[0])
            real = float(s.iloc[k])
            erro = abs(prev - real) / real
            linhas.append((alvo, d, modelo, prev, real, erro, lim[d], erro > lim[d]))
    return pd.DataFrame(linhas, columns=["mes", "dept_id", "modelo", "previsto", "real",
                                         "erro_rel", "limite", "alerta"])


def proximos_meses(painel: pd.DataFrame, bt: pd.DataFrame, h: int = previsao.H_MAX) -> pd.DataFrame:
    """Previsão de produção: com o histórico inteiro, o modelo vigente prevê os próximos `h` meses."""
    ultimo = painel["mes"].max()
    modelo = modelo_vigente(bt, ultimo)
    linhas = []
    for d, g in painel.groupby("dept_id"):
        s = g.sort_values("mes").set_index("mes")["unidades"]
        for k, v in enumerate(previsao.prever(modelo, s, h), start=1):
            linhas.append((d, modelo, ultimo + k, k, float(v)))
    return pd.DataFrame(linhas, columns=["dept_id", "modelo", "mes", "h", "previsto"])


def resumo(rp: pd.DataFrame, bt: pd.DataFrame, painel: pd.DataFrame) -> dict:
    por_mes = rp.groupby("mes")["modelo"].first()
    return {
        "meses": int(rp["mes"].nunique()),
        "previsoes": int(len(rp)),
        "fator_alerta": FATOR_ALERTA,
        "wape_1_mes": previsao.wape(rp["real"], rp["previsto"]),
        "alertas": int(rp["alerta"].sum()),
        "meses_com_alerta": int(rp[rp["alerta"]]["mes"].nunique()),
        "trocas_de_modelo": int((por_mes != por_mes.shift()).sum() - 1),
        "modelos_usados": sorted(por_mes.unique().tolist()),
        "alertas_por_departamento": {d: int(v) for d, v in rp.groupby("dept_id")["alerta"].sum().items()},
        "modelo_proximo_ciclo": modelo_vigente(bt, painel["mes"].max()),
        "proximo_mes": str(painel["mes"].max() + 1),
    }
