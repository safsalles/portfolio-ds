import numpy as np
import pandas as pd

import pedidos


def plano_fake():
    linhas = [(d, "FOODS", m, s, v, 100.0) for d in ("A", "B") for m in ("2016-06", "2016-07", "2016-08")
              for s in ("principal", "robustez") for v in (-0.1, 0.0, 0.1)]
    return pd.DataFrame(linhas, columns=["dept_id", "cat_id", "mes_chegada", "spec_elasticidade",
                                         "var_preco", "otb_custo"])


def test_uma_linha_por_departamento_e_mes_dentro_das_faixas():
    r = pedidos.simular(plano_fake())
    assert len(r) == 6 and (r["orcamento"] == 100).all()
    faixas = [(0.60, 1.10), (0.25, 0.55), (0.0, 0.20)]
    for mes, (lo, hi) in zip(sorted(r["mes_chegada"].unique()), faixas):
        assert r.loc[r["mes_chegada"] == mes, "pct_usado"].between(lo, hi).all()
    np.testing.assert_allclose(r["saldo"], r["orcamento"] - r["comprado"])


def test_semente_reproduz_e_semente_diferente_muda():
    a, b = pedidos.simular(plano_fake()), pedidos.simular(plano_fake())
    pd.testing.assert_frame_equal(a, b)
    assert not a["comprado"].equals(pedidos.simular(plano_fake(), semente=7)["comprado"])
