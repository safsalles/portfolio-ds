"""Pedidos de compra SIMULADOS, para o painel mostrar orçamento, comprado e saldo.

A M5 não tem pedidos. Então o comprado de cada departamento e mês é o orçamento do OTB vezes uma fração
sorteada (semente fixa): quanto mais perto o mês de chegada, mais já foi comprado. Tudo aqui é fictício.
"""
import numpy as np
import pandas as pd

SEMENTE = 42
FAIXAS = [(0.60, 1.10), (0.25, 0.55), (0.0, 0.20)]   # fração do orçamento já comprada: 1º, 2º e 3º mês de chegada


def simular(plano: pd.DataFrame, semente: int = SEMENTE) -> pd.DataFrame:
    """Uma linha por departamento e mês de chegada, no cenário de preço atual (estimativa principal)."""
    base = plano[(plano["var_preco"] == 0.0) & (plano["spec_elasticidade"] == "principal")]
    base = base.sort_values(["dept_id", "mes_chegada"])
    meses = sorted(base["mes_chegada"].unique())
    rng = np.random.default_rng(semente)
    linhas = []
    for r in base.itertuples():
        lo, hi = FAIXAS[meses.index(r.mes_chegada)]
        frac = float(rng.uniform(lo, hi))
        comprado = r.otb_custo * frac
        linhas.append((r.dept_id, r.cat_id, r.mes_chegada, r.otb_custo, comprado, r.otb_custo - comprado, frac))
    return pd.DataFrame(linhas, columns=["dept_id", "cat_id", "mes_chegada", "orcamento", "comprado",
                                         "saldo", "pct_usado"])
