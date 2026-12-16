import numpy as np
import pandas as pd

import ciclo
import previsao
from test_previsao import painel, serie


def _tudo(n=60, quebra=None):
    series_ = [serie(n, crescimento=0.003 * (i + 1), ruido=0.02, seed=i) for i in range(3)]
    if quebra:
        s = series_[0].copy()
        s.iloc[quebra:] *= 1.6          # salto de demanda no meio do replay
        series_[0] = s
    p = painel(*series_)
    return p, previsao.backtest(p)


def test_replay_tem_uma_previsao_por_departamento_e_mes():
    p, bt = _tudo()
    rp = ciclo.replay(p, bt, n_meses=6)
    assert len(rp) == 3 * 6 and rp["mes"].nunique() == 6
    assert (rp["erro_rel"] >= 0).all() and (rp["limite"] > 0).all()


def test_previsao_do_ciclo_nao_enxerga_o_mes_que_chega():
    """Trocar o valor do mês-alvo não pode mudar a previsão feita para ele."""
    p, bt = _tudo()
    a = ciclo.replay(p, bt, n_meses=3)
    p2 = p.copy()
    p2.loc[p2["mes"] == p2["mes"].max(), "unidades"] *= 5
    b = ciclo.replay(p2, bt, n_meses=3)
    np.testing.assert_allclose(a["previsto"], b["previsto"])


def test_salto_de_demanda_dispara_alerta_no_departamento_certo():
    p, bt = _tudo(quebra=55)
    rp = ciclo.replay(p, bt, n_meses=6)
    assert rp[rp["alerta"]]["dept_id"].eq("D0").any()
    assert not rp[rp["dept_id"] != "D0"]["alerta"].all()


def test_proximos_meses_vao_alem_do_ultimo_mes():
    p, bt = _tudo()
    pr = ciclo.proximos_meses(p, bt)
    assert pr["mes"].min() == p["mes"].max() + 1 and set(pr["h"]) == {1, 2, 3}
    assert (pr["previsto"] > 0).all()
