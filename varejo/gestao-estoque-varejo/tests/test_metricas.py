import numpy as np

from ruptura.estado import Estado
from ruptura.metricas import ruptura_por_produto, ruptura_total


def _estado(estoque, produto, ativo=None):
    n = len(estoque)
    return Estado(np.array(estoque), np.full(n, 12), np.ones(n, int),
                  np.ones(n, bool) if ativo is None else np.array(ativo), np.zeros(n, int),
                  np.array(produto), np.zeros((1, int(max(produto)) + 1), int), np.full(n, -1),
                  np.zeros(n, bool), np.full((1, int(max(produto)) + 1), -1), np.full((1, int(max(produto)) + 1), 10.0),
                  np.full(n, 2))


def test_dois_de_dez_e_20_porcento():
    e = _estado([0, 0] + [5] * 8, [0] * 10)
    assert ruptura_por_produto(e)[0] == 0.2


def test_ruptura_total():
    # 4 produtos, um loja cada: só o produto 3 zerado
    e = _estado([5, 5, 5, 0], [0, 1, 2, 3])
    assert ruptura_total(e) == 0.25


def test_inativo_nao_conta():
    e = _estado([0, 5], [0, 1], ativo=[False, True])
    assert ruptura_total(e) == 0.0
