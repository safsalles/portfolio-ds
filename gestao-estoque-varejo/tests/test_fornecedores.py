import numpy as np

from ruptura.fornecedores import prazo_medio


def test_prazo_medio_das_entregas():
    ent = [{"fornecedor": 0, "data_pedido": 0, "data_entrega": d} for d in (4, 6, 8)]
    assert prazo_medio(ent, np.array([10.0, 12.0]))[0] == 6.0


def test_fornecedor_sem_entregas_usa_prazo_verdadeiro():
    ent = [{"fornecedor": 0, "data_pedido": 0, "data_entrega": 6}]
    out = prazo_medio(ent, np.array([10.0, 12.0]))
    assert out[1] == 12.0 and out[0] == 6.0


def test_historico_semeado_fixo_e_perto_do_prazo_verdadeiro():
    from ruptura.config import Config
    from ruptura.fornecedores import historico_semeado, prazo_planejado
    cfg = Config()
    forn = np.array([0, 0, 1, 3])               # fornecedor 2 não tem produto
    itens = np.array(["A", "A", "B", "C"])
    reg = np.array(["CA", "TX", "CA", "WI"])
    verdade = np.array([10.0, 20.0, 5.0, 8.0])
    h1 = historico_semeado(forn, itens, reg, 1000, verdade, cfg)
    assert h1 == historico_semeado(forn, itens, reg, 1000, verdade, cfg)
    assert sorted({e["fornecedor"] for e in h1}) == [0, 1, 3]
    assert all(sum(e["fornecedor"] == f for e in h1) == 40 for f in (0, 1, 3))
    assert all(e["data_entrega"] < 1000 for e in h1)
    pp = prazo_planejado(forn, itens, reg, 1000, verdade, cfg)
    assert pp[2] == 5.0                          # sem histórico, cai no prazo verdadeiro
    assert np.all(np.abs(pp - verdade) / verdade < 0.15) and not np.allclose(pp, verdade)
