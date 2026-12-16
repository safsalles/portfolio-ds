import numpy as np
import pandas as pd
import pytest

import otb


def test_decidir_formula_sem_prazo():
    # vendas previstas 100, cobertura 0,5 x 120, estoque de hoje 30 => 100 + 60 - 30
    assert otb.decidir([100, 120], 30, [], 0, 0.5) == pytest.approx(130)


def test_decidir_desconta_pedido_em_aberto():
    # prazo 1: estoque projetado no início do mês de chegada = 50 + 80 (aberto) - 100 (venda do mês 1) = 30
    assert otb.decidir([100, 100, 100], 50, [80], 1, 1.0) == pytest.approx(100 + 100 - 30)


def test_decidir_nao_fica_negativo_e_estoque_projetado_nao_fica_negativo():
    assert otb.decidir([10, 10], 1000, [], 0, 0.5) == 0.0
    # sem estoque nem pedido, a venda do mês 1 passa de tudo: o projetado trava em 0, não em negativo
    assert otb.decidir([500, 100, 100], 10, [0], 1, 1.0) == pytest.approx(200)


def painel_sintetico(n=48, nivel=1000.0, cat="FOODS", ruido=0.0, seed=0):
    meses = pd.period_range("2012-01", periods=n, freq="M")
    saz = np.array([1.0, .9, 1.0, 1.1, 1.2, 1.3, 1.2, 1.1, 1.0, 1.0, 1.2, 1.6])
    y = nivel * saz[np.arange(n) % 12] * np.exp(np.random.default_rng(seed).normal(0, ruido, n))
    return pd.DataFrame({"cat_id": cat, "dept_id": f"{cat}_1", "mes": meses, "unidades": y,
                         "receita": y * 4.0, "preco_medio": 4.0})


@pytest.mark.parametrize("prazo", [0, 1, 2])
def test_oraculo_atende_tudo_com_cobertura_zero(prazo):
    p = painel_sintetico()
    prev = otb.previsoes_backtest(p, [otb.ORACULO])
    r = otb.backtest(p, prev, [otb.ORACULO], prazo=prazo).iloc[0]
    assert r["atingiu"] and r["cobertura"] == 0.0
    assert r["perdido"] == pytest.approx(0.0, abs=1e-6)


def test_previsao_pior_precisa_de_mais_cobertura_e_capital():
    p = painel_sintetico(ruido=0.04)
    mods = [otb.ORACULO, "nivel_x_sazonal", "media_3m"]
    prev = otb.previsoes_backtest(p, mods)
    r = otb.resumo(otb.backtest(p, prev, mods)).set_index("modelo")
    assert r.loc[otb.ORACULO, "cobertura_necessaria"] <= r.loc["nivel_x_sazonal", "cobertura_necessaria"]
    assert r.loc["nivel_x_sazonal", "cobertura_necessaria"] < r.loc["media_3m", "cobertura_necessaria"]
    assert r.loc["media_3m", "capital_extra_sobre_oraculo"] > r.loc["nivel_x_sazonal", "capital_extra_sobre_oraculo"] > 0


def test_nivel_de_servico_maior_pede_mais_cobertura():
    p = painel_sintetico(ruido=0.05, seed=2)
    prev = otb.previsoes_backtest(p, ["media_3m"])
    c95 = otb.backtest(p, prev, ["media_3m"], nivel_servico=0.95).iloc[0]["cobertura"]
    c99 = otb.backtest(p, prev, ["media_3m"], nivel_servico=0.99).iloc[0]["cobertura"]
    assert c99 >= c95


def test_previsao_alta_nao_gera_ruptura_e_baixa_gera():
    p = painel_sintetico()
    prev = otb.previsoes_backtest(p, [otb.ORACULO])
    y, pr = p["unidades"].to_numpy(), p["preco_medio"].to_numpy()
    F = prev[("FOODS_1", otb.ORACULO)]
    assert otb.simular(y, pr, F * 1.4, "FOODS", 1, 0.0)["perdido"] == pytest.approx(0.0, abs=1e-6)
    assert otb.simular(y, pr, F * 0.7, "FOODS", 1, 0.0)["perdido"] > 0


def test_previsoes_nao_usam_o_futuro():
    p = painel_sintetico()
    p2 = p.copy()
    p2.loc[p2.index[-6:], "unidades"] *= 3
    a = otb.previsoes_backtest(p, ["nivel_x_sazonal"])
    b = otb.previsoes_backtest(p2, ["nivel_x_sazonal"])
    k = ("FOODS_1", "nivel_x_sazonal")
    np.testing.assert_allclose(a[k][:5], b[k][:5])   # origens que ainda não enxergam os 6 meses alterados


def test_sensibilidade_tem_9_cenarios_e_vencedores():
    p = painel_sintetico(ruido=0.03)
    mods = [otb.ORACULO, "media_3m", "nivel_x_sazonal"]
    prev = otb.previsoes_backtest(p, mods)
    s = otb.sensibilidade(p, prev, mods)
    assert s["cenario"].nunique() == 9
    v = otb.vencedores(s)
    assert len(v) == 9 and otb.ORACULO not in set(v)
    assert (v == "nivel_x_sazonal").mean() >= 0.8


def test_plano_escala_com_a_elasticidade():
    p = painel_sintetico()
    el = {"FOODS_1": {"principal": -0.5, "robustez": -1.5}}
    pl = otb.plano(p, "nivel_x_sazonal", el, {"FOODS_1": 0.1})
    assert pl["mes_chegada"].nunique() == otb.H_PLANO
    base = pl[(pl["var_preco"] == 0) & (pl["spec_elasticidade"] == "principal")]
    barato = pl[(pl["var_preco"] == -0.10) & (pl["spec_elasticidade"] == "principal")]
    mais = pl[(pl["var_preco"] == -0.10) & (pl["spec_elasticidade"] == "robustez")]
    np.testing.assert_allclose(barato["vendas_previstas"].to_numpy() / base["vendas_previstas"].to_numpy(),
                               0.9 ** -0.5)
    assert (mais["vendas_previstas"].to_numpy() > barato["vendas_previstas"].to_numpy()).all()
    b2 = pl[(pl["var_preco"] == 0) & (pl["spec_elasticidade"] == "robustez")]   # sem variação: spec não importa
    np.testing.assert_allclose(base["otb_unidades"].to_numpy(), b2["otb_unidades"].to_numpy())


def test_plano_custo_e_margem_unitarios():
    p = painel_sintetico()
    el = {"FOODS_1": {"principal": -0.5, "robustez": -0.5}}
    pl = otb.plano(p, "media_3m", el, {"FOODS_1": 0.1})
    b = pl[(pl["var_preco"] == 0) & (pl["spec_elasticidade"] == "principal")].iloc[0]
    assert b["margem"] / b["vendas_previstas"] == pytest.approx(4.0 * otb.MARGEM["FOODS"])
    assert b["otb_custo"] / b["otb_unidades"] == pytest.approx(4.0 * (1 - otb.MARGEM["FOODS"]))
