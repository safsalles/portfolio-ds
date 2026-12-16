import numpy as np
import pandas as pd
import pytest

import ml
import previsao
from test_previsao import painel, serie


def painel_sintetico(n=60):
    return painel(*[serie(n, crescimento=0.003 * (i + 1), ruido=0.03, seed=i) for i in range(3)])


def test_backtest_ml_tem_o_mesmo_formato_do_estatistico():
    p = painel_sintetico(42)
    b = ml.backtest_ml(p, origem_min=36, h_max=3)
    assert list(b.columns) == ["dept_id", "modelo", "origem", "h", "mes", "real", "previsto"]
    assert set(b["modelo"]) == set(ml.MODELOS_ML)
    # 3 deptos x (42-36-3+1 = 4 origens) x 3 horizontes, por modelo
    assert (b.groupby("modelo").size() == 3 * 4 * 3).all()
    assert (b["previsto"] > 0).all()


def test_backtest_ml_nao_olha_o_futuro():
    """Mudar os valores depois da origem não pode alterar a previsão feita nela."""
    p = painel_sintetico(42)
    a = ml.backtest_ml(p, origem_min=36, h_max=1)
    p2 = p.copy()
    ultimo = p2["mes"].max()
    p2.loc[p2["mes"] == ultimo, "unidades"] *= 10
    b = ml.backtest_ml(p2, origem_min=36, h_max=1)
    # a última origem prevê o último mês; as anteriores nem o conhecem como alvo de treino
    antes = a["origem"] < a["origem"].max()
    pd.testing.assert_series_equal(a[antes]["previsto"].reset_index(drop=True),
                                   b[antes]["previsto"].reset_index(drop=True))


def test_resumo_ml_compara_com_a_referencia():
    p = painel_sintetico(48)
    bt = previsao.backtest(p)
    r = ml.resumo_ml(bt, ml.backtest_ml(p), "nivel_x_sazonal")
    assert set(r["modelos"]) == set(ml.MODELOS_ML)
    for m in r["modelos"].values():
        assert m["diferenca_pp"] == pytest.approx((m["wape"] - r["wape_referencia"]) * 100)
        assert 0 <= m["departamentos_em_que_vence"] <= 3
    assert sum(r["origens_por_metade"].values()) == len(bt["origem"].unique())
