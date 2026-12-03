import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import previsao as pv  # noqa: E402


def _s(valores, inicio="2017-01"):
    idx = pd.period_range(inicio, periods=len(valores), freq="M").astype(str)
    return pd.Series(np.asarray(valores, dtype=float), index=idx)


def test_naive_e_media_movel():
    y = np.array([10.0, 20.0, 30.0, 40.0])
    assert list(pv.naive(y, 2)) == [40.0, 40.0]
    assert list(pv.media_movel(y, 2, k=3)) == [30.0, 30.0]


def test_suavizacao_serie_constante_prevê_a_constante():
    y = np.full(12, 100.0)
    assert np.allclose(pv.suavizacao_simples(y, 3), 100.0)
    assert np.allclose(pv.holt_amortecido(y, 3), 100.0)


def test_holt_acompanha_tendencia_linear():
    y = np.arange(10.0, 10.0 + 10 * 5, 5.0)  # 10, 15, ..., 55
    prev = pv.holt_amortecido(y, 3)
    assert prev[0] > y[-1] and prev[0] < y[-1] + 6  # sobe, mas amortecido
    assert prev[1] > prev[0]
    assert pv.naive(y, 3)[0] == y[-1]  # o baseline não sobe


def test_holt_bate_o_ingenuo_em_tendencia():
    s = _s(np.arange(100.0, 100.0 + 15 * 10, 10.0))
    av = pv.avaliar(s, h_max=1)
    erro = {m: pv.wape(g) for m, g in av.groupby("modelo")}
    assert erro["Holt amortecido"] < erro["ingênuo"]


def test_sem_vazamento_do_futuro():
    # mudar o que acontece depois da origem não pode alterar a previsão feita nela
    base = _s([10, 12, 11, 13, 12, 14, 13, 15, 14, 16, 15, 17])
    alterada = base.copy()
    alterada.iloc[10:] = [900.0, 5000.0]
    a, b = pv.avaliar(base), pv.avaliar(alterada)
    ka = a[a["alvo"].isin(base.index[:10])].reset_index(drop=True)
    kb = b[b["alvo"].isin(base.index[:10])].reset_index(drop=True)
    pd.testing.assert_frame_equal(
        ka[["origem", "h", "modelo", "previsto"]], kb[["origem", "h", "modelo", "previsto"]])


def test_origens_e_horizontes():
    s = _s(np.arange(1.0, 13.0))
    av = pv.avaliar(s, origem_min=9, h_max=3)
    assert set(av["origem"]) == {s.index[8], s.index[9], s.index[10]}
    # a última origem só tem 1 mês pela frente
    assert av[av["origem"] == s.index[10]]["h"].max() == 1
    assert (av["alvo"] > av["origem"]).all()


def test_wape():
    df = pd.DataFrame({"real": [100.0, 100.0], "previsto": [90.0, 120.0]})
    assert abs(pv.wape(df) - 0.15) < 1e-12


def test_serie_mensal_preenche_meses_sem_venda_com_zero():
    base = pd.DataFrame({"categoria": ["x", "x"], "mes": ["2017-01", "2017-03"], "receita": [5.0, 7.0]})
    s = pv.serie_mensal(base, "x")
    assert len(s) == 20 and s["2017-02"] == 0.0 and s.sum() == 12.0
