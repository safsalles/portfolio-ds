import numpy as np
import pandas as pd
import pytest

import ml
import otb
import previsao
import tabelas_painel as tp
from test_ml import painel_sintetico


def test_matriz_ml_bate_com_o_backtest_e_ultima_linha_vazia():
    p = painel_sintetico(42)
    b = ml.backtest_ml(p, origem_min=36, h_max=3)
    F = tp.previsoes_ml_para_otb(p, b, origem_min=36)
    dept = p["dept_id"].iloc[0]
    M = F[(dept, "gbm_global")]
    assert M.shape == (42 - 3 - 35 + 1, 3)
    meses = sorted(p["mes"].unique())
    o = meses[35]                       # primeira origem: último mês do histórico mínimo
    lin = b[(b.dept_id == dept) & (b.modelo == "gbm_global") & (b.origem == o)].sort_values("h")
    np.testing.assert_allclose(M[0], lin["previsto"].to_numpy())
    assert np.isnan(M[-1]).all()


def test_capital_do_ml_roda_pelo_otb():
    p = painel_sintetico(48)
    p["cat_id"], p["preco_medio"] = "FOODS", 2.0
    b = ml.backtest_ml(p)
    F = tp.previsoes_ml_para_otb(p, b)
    r = otb.resumo(otb.backtest(p, F, list(ml.MODELOS_ML), prazo=1)).set_index("modelo")
    assert (r["capital_medio"] > 0).all()


def test_cenarios_tem_um_valor_por_preco_e_estimativa():
    linhas = [(d, "FOODS", "2016-06", s, v, 10.0, 11.0, 5.0, 20.0, 4.0) for d in ("A", "B")
              for s in ("principal", "robustez") for v in (-0.1, -0.05, 0.0, 0.1)]
    plano = pd.DataFrame(linhas, columns=["dept_id", "cat_id", "mes_chegada", "spec_elasticidade", "var_preco",
                                          "vendas_previstas", "otb_unidades", "otb_custo", "receita", "margem"])
    c = tp.cenarios(plano)
    assert c.drop_duplicates("preco").sort_values("ordem")["preco"].tolist() == ["-10%", "Atual", "+10%"]
    assert (c.groupby(["dept_id", "mes_chegada", "estimativa", "preco"]).size() == 1).all()


def test_dim_metodo_soma_capital_e_conta_quem_nao_atinge():
    met = pd.DataFrame({"modelo": ["media_3m", "media_3m", "gbm_global", "gbm_global"], "tipo": ["estatistico"] * 2 + ["ml"] * 2,
                        "dept_id": ["A", "B"] * 2, "wape": 0.1, "capital_medio": [1.0, 2.0, 3.0, 4.0],
                        "cobertura": 0.1, "atingiu": [True, False, True, True]})
    d = tp.dim_metodo(met, pd.Series({"media_3m": 0.05, "gbm_global": 0.07}), "media_3m").set_index("modelo")
    assert d.loc["media_3m", ["capital", "sem_atingir", "grupo"]].tolist() == [3.0, 1, "escolhido"]
    assert d.loc["gbm_global", ["capital", "sem_atingir", "grupo"]].tolist() == [7.0, 0, "ml"]


def test_serie_tem_3_meses_sem_real():
    meses = pd.period_range("2015-05", periods=12, freq="M")
    rp = pd.DataFrame({"mes": meses, "dept_id": "A", "previsto": 1.0, "real": 2.0, "alerta": True})
    prox = pd.DataFrame({"dept_id": "A", "mes": pd.period_range("2016-05", periods=3, freq="M"),
                         "h": [1, 2, 3], "previsto": 3.0})
    s = tp.serie(rp, prox, {"A": "FOODS"})
    assert s["alerta"].sum() == 12   # os meses à frente não têm alerta
    assert len(s) == 15 and s["real"].isna().sum() == 3 and (s["cat_id"] == "FOODS").all()


def test_orcamento_somado_na_categoria_nao_perde_departamento_estourado():
    ped = pd.DataFrame({"dept_id": ["A", "B"], "cat_id": "F", "mes_chegada": "2016-06",
                        "orcamento": [100.0, 100.0], "comprado": [120.0, 50.0], "saldo": [-20.0, 50.0],
                        "pct_usado": [1.2, 0.5]})
    assert ped["saldo"].sum() == 30 and (ped["saldo"] < 0).any()


def test_dim_mes_em_ordem_com_rotulos():
    d = tp.dim_mes(pd.DataFrame({"mes_chegada": ["2016-07", "2016-06", "2016-07"]}))
    assert d["rotulo"].tolist() == ["jun", "jul"] and d["nome"].tolist() == ["junho", "julho"]
