import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import elasticidade as el  # noqa: E402


def _sintetico(beta=-1.5, n_prod=120, n_mes=6, ruido=0.05, seed=0, nome="cat"):
    """Painel com elasticidade conhecida: ln q = a_produto + b_mes + beta*ln p + ruído."""
    rng = np.random.default_rng(seed)
    meses = [f"2017-{m:02d}" for m in range(1, n_mes + 1)]
    a = rng.normal(2, 1, n_prod)
    b = rng.normal(0, 0.3, n_mes)
    linhas = []
    for i in range(n_prod):
        base = rng.uniform(20, 200)
        for t, mes in enumerate(meses):
            preco = base * np.exp(rng.normal(0, 0.15))
            lnq = a[i] + b[t] + beta * np.log(preco) + rng.normal(0, ruido)
            linhas.append({"categoria": nome, "product_id": f"p{i}", "mes": mes,
                           "qtd": np.exp(lnq), "preco": preco})
    return pd.DataFrame(linhas)


def test_recupera_elasticidade_conhecida():
    r = el.elasticidade_categoria(_sintetico(beta=-1.5))
    assert abs(r["elasticidade"] - (-1.5)) < 0.1
    assert r["ic_inf"] < -1.5 < r["ic_sup"]


def test_recupera_outro_valor_e_sinal():
    r = el.elasticidade_categoria(_sintetico(beta=-0.4, seed=3))
    assert abs(r["elasticidade"] - (-0.4)) < 0.1


def test_diferenca_de_nivel_entre_produtos_nao_contamina():
    # produtos caros e baratos vendem quantidades muito diferentes; o efeito fixo deve absorver isso
    r = el.elasticidade_categoria(_sintetico(beta=-1.0, seed=7))
    assert abs(r["elasticidade"] - (-1.0)) < 0.1


def test_poucos_meses_devolve_none():
    p = _sintetico(n_mes=2)
    assert el.elasticidade_categoria(p, min_meses=3) is None


def test_preco_constante_devolve_none():
    p = _sintetico()
    p["preco"] = 100.0
    assert el.elasticidade_categoria(p) is None


def test_elasticidades_filtra_categoria_pequena_e_marca_significancia():
    grande = _sintetico(n_prod=60, nome="grande")
    pequena = _sintetico(n_prod=10, nome="pequena", seed=5)
    out = el.elasticidades(pd.concat([grande, pequena]))
    assert list(out["categoria"]) == ["grande"]
    assert bool(out.loc[0, "significativa"]) is True
