import numpy as np
import pandas as pd
import pytest

import previsao

SAZ = np.array([1.0, 0.9, 1.0, 1.1, 1.2, 1.3, 1.2, 1.1, 1.0, 1.0, 1.2, 1.6])


def serie(n=48, crescimento=0.0, ruido=0.0, seed=0, dept="D"):
    meses = pd.period_range("2012-01", periods=n, freq="M")
    t = np.arange(n)
    y = 1000 * SAZ[t % 12] * (1 + crescimento) ** t
    if ruido:
        y = y * np.exp(np.random.default_rng(seed).normal(0, ruido, n))
    return pd.Series(y, index=meses)


def painel(*series_):
    linhas = []
    for i, s in enumerate(series_):
        for m, v in s.items():
            linhas.append((f"D{i}", m, v))
    return pd.DataFrame(linhas, columns=["dept_id", "mes", "unidades"])


def test_sazonal_ingenuo_repete_o_ano_anterior():
    s = serie(36)
    p = previsao.prever("sazonal_ingenuo", s, 3)
    np.testing.assert_allclose(p, s.iloc[-12:-9].to_numpy())


def test_regressao_log_recupera_sazonalidade_e_crescimento():
    s = serie(48, crescimento=0.01)
    hist, futuro = s.iloc[:45], s.iloc[45:]
    p = previsao.prever("regressao_log", hist, 3)
    np.testing.assert_allclose(p, futuro.to_numpy(), rtol=0.02)


def test_sazonal_com_crescimento_acompanha_alta_anual():
    s = serie(48, crescimento=0.01)
    hist, futuro = s.iloc[:45], s.iloc[45:]
    erro_com = previsao.wape(futuro, previsao.prever("sazonal_com_crescimento", hist, 3))
    erro_sem = previsao.wape(futuro, previsao.prever("sazonal_ingenuo", hist, 3))
    assert erro_com < erro_sem


def test_indice_sazonal_recupera_o_padrao():
    s = serie(48, crescimento=0.005)
    idx = previsao.indice_sazonal(s)
    assert idx.mean() == pytest.approx(1.0)
    np.testing.assert_allclose(idx, SAZ / SAZ.mean(), rtol=0.03)


def test_nivel_x_sazonal_acompanha_pico_e_crescimento():
    s = serie(48, crescimento=0.005)
    hist, futuro = s.iloc[:45], s.iloc[45:]
    p = previsao.prever("nivel_x_sazonal", hist, 3)
    np.testing.assert_allclose(p, futuro.to_numpy(), rtol=0.03)
    # a média simples não vê o pico de dezembro
    assert previsao.wape(futuro, p) < previsao.wape(futuro, previsao.prever("media_3m", hist, 3))


def test_media_3m_e_constante():
    s = serie(30)
    p = previsao.prever("media_3m", s, 3)
    assert len(set(p)) == 1
    assert p[0] == pytest.approx(s.iloc[-3:].mean())


def test_historico_curto_e_recusado():
    with pytest.raises(ValueError):
        previsao.prever("sazonal_ingenuo", serie(20), 3)


def test_backtest_nao_usa_o_futuro():
    """Mudar valores depois da origem não pode alterar a previsão feita naquela origem."""
    s = serie(46, crescimento=0.005, ruido=0.05)
    p1 = painel(s)
    s2 = s.copy()
    s2.iloc[40:] = s2.iloc[40:] * 3  # estraga só os meses 41 a 46
    p2 = painel(s2)
    b1, b2 = previsao.backtest(p1, origem_min=36), previsao.backtest(p2, origem_min=36)
    origem_corte = s.index[35]  # origem com 36 meses de histórico
    a = b1[b1["origem"] == origem_corte].sort_values(["modelo", "h"])["previsto"].to_numpy()
    b = b2[b2["origem"] == origem_corte].sort_values(["modelo", "h"])["previsto"].to_numpy()
    np.testing.assert_allclose(a, b)


def test_backtest_conta_origens_e_alinha_real_e_mes():
    s = serie(46, ruido=0.02)
    bt = previsao.backtest(painel(s), origem_min=36, h_max=3)
    n_origens = 46 - 3 - 36 + 1
    assert len(bt) == n_origens * 3 * len(previsao.MODELOS)
    esperado = s.loc[bt["mes"].to_numpy()].to_numpy()
    np.testing.assert_allclose(bt["real"].to_numpy(), esperado)
    assert (bt["mes"] > bt["origem"]).all()


def test_wape_e_vies():
    assert previsao.wape([100, 100], [110, 90]) == pytest.approx(0.10)
    assert previsao.vies([100, 100], [110, 90]) == pytest.approx(0.0)
    assert previsao.vies([100, 100], [120, 120]) == pytest.approx(0.20)


def test_escolher_exige_margem_sobre_o_ingenuo():
    def av(w_base, w_outro):
        return pd.DataFrame({
            "modelo": ["sazonal_ingenuo", "regressao_log"],
            "horizonte": ["todos", "todos"],
            "wape": [w_base, w_outro],
        })
    assert previsao.escolher(av(0.10, 0.085)) == "regressao_log"
    assert previsao.escolher(av(0.10, 0.095)) == "sazonal_ingenuo"   # ganho de 0,5 p.p. não basta
    assert previsao.escolher(av(0.10, 0.12)) == "sazonal_ingenuo"
