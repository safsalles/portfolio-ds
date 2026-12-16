import numpy as np
import pandas as pd
import pytest

import elasticidade


def painel(b=-1.5, n_itens=60, semanas=80, seed=1, ruido=0.15, escala=2000):
    """Painel sintético: 2 estados x n_itens, preço com variação própria e elasticidade b conhecida."""
    rng = np.random.default_rng(seed)
    estados = np.array(["CA", "TX"])
    item = np.repeat(np.arange(n_itens), 2)
    estado = np.tile(estados, n_itens)
    S = len(item)
    base_serie = rng.normal(0, 0.8, S)
    efeito_sem = {e: rng.normal(0, 0.3, semanas) for e in estados}
    lp = np.log(5) + rng.normal(0, 0.12, (S, semanas))
    lp[::7] = np.log(5)                                    # algumas séries sem variação de preço
    lq = np.log(escala) + base_serie[:, None] + b * (lp - np.log(5))
    lq += np.vstack([efeito_sem[e] for e in estado]) + rng.normal(0, ruido, (S, semanas))
    return {
        "q": np.exp(lq).round().astype(np.int32), "p": np.exp(lp).astype(np.float32),
        "dept_id": np.full(S, "D"), "cat_id": np.full(S, "C"),
        "item_id": np.array([f"I{i}" for i in item]), "estado_id": estado,
    }


def test_recupera_a_elasticidade_verdadeira():
    d = painel(b=-1.5)
    r = elasticidade.estimar_grupo(d, np.ones(len(d["q"]), bool), 1)
    assert r["ic95_inf"] < -1.5 < r["ic95_sup"]
    assert r["elasticidade"] == pytest.approx(-1.5, abs=0.05)
    assert r["itens"] == 60


def test_efeito_de_estado_semana_e_de_serie_nao_viesam():
    """Um choque comum de semana que também mexe no preço enviesa um OLS simples, mas não o modelo com efeitos."""
    d = painel(b=-0.8, seed=3)
    S, W = d["q"].shape
    choque = np.random.default_rng(9).normal(0, 0.3, W)
    d["p"] = (d["p"] * np.exp(choque)[None, :]).astype(np.float32)
    d["q"] = (d["q"] * np.exp(0.6 * choque)[None, :]).round().astype(np.int32)  # demanda sobe junto com o preço
    r = elasticidade.estimar_grupo(d, np.ones(S, bool), 1)
    assert r["elasticidade"] == pytest.approx(-0.8, abs=0.06)


def test_filtro_de_volume_reduz_observacoes():
    d = painel(escala=6)
    a = elasticidade.estimar_grupo(d, np.ones(len(d["q"]), bool), 1)
    b = elasticidade.estimar_grupo(d, np.ones(len(d["q"]), bool), 5)
    assert b["obs"] < a["obs"]


def test_semana_sem_preco_fica_de_fora():
    d = painel()
    d["p"][:, :10] = np.nan
    r = elasticidade.estimar_grupo(d, np.ones(len(d["q"]), bool), 1)
    assert r["obs"] <= d["q"].shape[0] * (d["q"].shape[1] - 10)


def test_classe():
    assert elasticidade.classe(-2.0, -1.2) == "elástica"
    assert elasticidade.classe(-0.8, -0.3) == "inelástica"
    assert elasticidade.classe(-1.3, -0.7) == "sem evidência"   # o intervalo cruza -1
    assert elasticidade.classe(-0.4, 0.1) == "sem evidência"    # o intervalo cruza 0


def test_por_grupo_e_robustez():
    t = elasticidade.por_grupo(painel(b=-1.5))
    assert set(t["nivel"]) == {"departamento", "categoria"}
    assert set(t["especificacao"]) == {"principal", "robustez"}
    assert (t.loc[t["especificacao"] == "principal", "classe"] == "elástica").all()
    assert elasticidade.robusta(t).all()
