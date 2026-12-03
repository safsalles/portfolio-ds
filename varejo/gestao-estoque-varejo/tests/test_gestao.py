import numpy as np

from ruptura.estado import Estado
from ruptura.gestao import _cortes, ddv, faixa_ideal


def test_cortes_acumulados():
    assert list(_cortes(np.array([50.0, 30, 15, 5]), 0.80, 0.95)) == ["A", "A", "B", "C"]
    assert list(_cortes(np.array([0.0, 10]), 0.80, 0.95)) == ["C", "A"]


def test_ddv_sem_venda_e_nan():
    r = ddv(np.array([100.0, 50]), np.array([10.0, 0]))
    assert r[0] == 10 and np.isnan(r[1])


def _e(estoque, ideal=2, ativo=True):
    n = len(estoque)
    return Estado(np.array(estoque), np.full(n, 6), np.full(n, ideal), np.full(n, ativo), np.zeros(n, int),
                  np.zeros(n, int), np.zeros((1, 1)), np.full(n, -1), np.zeros(n, bool), np.full((1, 1), -1),
                  np.full((1, 1), 10.0), np.full(n, 2))


def test_faixa_ideal():
    # ideal 2 caixas de 6 = 12 un; acima = mais de 18 un e sobra de 1 caixa
    assert list(faixa_ideal(_e([19, 18, 12, 5, 0]))) == ["acima", "ok", "ok", "abaixo", "zerado"]
    assert list(faixa_ideal(_e([30], ativo=False))) == [""]
    # ideal 1 caixa de 6: 10 un é > 1,5x mas a sobra é 0 caixa inteira (10 // 6 - 1 = 0)
    assert list(faixa_ideal(_e([10, 12], ideal=1))) == ["ok", "acima"]
