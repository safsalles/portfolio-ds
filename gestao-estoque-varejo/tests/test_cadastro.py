import numpy as np

from ruptura.cadastro import criar_cadastro
from ruptura.config import Config

CFG = Config()


def test_ativo_ancorado_na_venda(m5):
    cad = criar_cadastro(m5, CFG)
    v90 = m5.vendas[:, CFG.hoje - 90:CFG.hoje].sum(axis=1) > 0
    v365 = m5.vendas[:, CFG.hoje - 365:CFG.hoje].sum(axis=1) > 0
    assert cad.ativo[v90].mean() >= 0.90
    assert not cad.ativo[~v365].any()


def test_ativo_sem_venda_existe(m5):
    cad = criar_cadastro(m5, CFG)
    v90 = m5.vendas[:, CFG.hoje - 90:CFG.hoje].sum(axis=1) > 0
    assert (cad.ativo & ~v90).sum() > 0


def test_cadastro_deterministico(m5):
    a, b = criar_cadastro(m5, CFG), criar_cadastro(m5, CFG)
    assert (a.ativo == b.ativo).all()
    assert (a.un_caixa == b.un_caixa).all()
    assert (a.fornecedor == b.fornecedor).all()
    assert a.lt_loja == b.lt_loja


def test_faixas(m5):
    cad = criar_cadastro(m5, CFG)
    assert set(np.unique(cad.un_caixa)) <= {6, 12, 24}
    assert all(1 <= v <= 3 for v in cad.lt_loja.values())
    assert set(cad.lt_loja) == set(m5.loja_id)
    assert len(cad.prazo_verdadeiro) == 24
    assert ((cad.prazo_verdadeiro >= 5) & (cad.prazo_verdadeiro <= 25)).all()
    assert cad.fornecedor.min() >= 0 and cad.fornecedor.max() < 24


def test_mesmo_item_mesma_caixa_e_fornecedor(m5):
    cad = criar_cadastro(m5, CFG)
    for item in m5.item_id[:50]:
        m = m5.item_id == item
        assert len(set(cad.un_caixa[m])) == 1
        assert len(set(cad.fornecedor[m])) == 1


def test_dsd_so_em_foods_e_por_item(m5):
    cad = criar_cadastro(m5, CFG)
    assert not cad.dsd[m5.cat_id != "FOODS"].any()
    assert 0.15 <= cad.dsd[m5.cat_id == "FOODS"].mean() <= 0.25
    for item in np.unique(m5.item_id[cad.dsd])[:50]:
        assert cad.dsd[m5.item_id == item].all()


def test_comprador_por_departamento(m5):
    cad = criar_cadastro(m5, CFG)
    assert set(cad.comprador[m5.dept_id == "FOODS_3"]) == {1}
    assert set(cad.comprador[np.isin(m5.dept_id, ["FOODS_1", "FOODS_2"])]) == {2}
    assert set(cad.comprador[m5.cat_id == "HOUSEHOLD"]) == {3}
    assert set(cad.comprador[m5.cat_id == "HOBBIES"]) == {4}


def test_prazo_pagamento_e_custo(m5):
    from ruptura.cadastro import custo
    cad = criar_cadastro(m5, CFG)
    assert len(cad.prazo_pagamento) == 24 and set(cad.prazo_pagamento) <= {28, 45, 60, 90}
    c = custo(np.full(len(m5.item_id), 10.0), cad)
    assert np.allclose(c[m5.cat_id == "FOODS"], 7.5)
    assert np.allclose(c[m5.cat_id == "HOUSEHOLD"], 6.5)
    assert np.allclose(c[m5.cat_id == "HOBBIES"], 6.0)
