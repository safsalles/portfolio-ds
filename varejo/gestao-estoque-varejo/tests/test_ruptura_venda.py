import numpy as np

from ruptura.config import Config
from ruptura.ruptura_venda import ruptura_de_venda

CFG = Config()
T = 1940


def caso(curva, dias, media, estoque=10, ativo=True):
    dsv, flag = ruptura_de_venda(np.array([estoque]), np.array([ativo]), np.array([curva]), np.array([media]),
                                 np.array([T - dias]), T, CFG)
    return int(dsv[0]), bool(flag[0])


def test_curva_a_4_dias_vende_1_por_dia():
    assert caso("A", 4, 1.0) == (4, True)


def test_venda_esperada_abaixo_de_3_unidades():
    assert caso("A", 4, 0.5)[1] is False          # 2 unidades esperadas


def test_limite_por_curva():
    assert caso("A", 3, 5.0)[1] is False          # precisa de MAIS de 3 dias
    assert caso("B", 8, 1.0)[1] is True
    assert caso("C", 10, 5.0)[1] is False
    assert caso("C", 15, 1.0)[1] is True


def test_sem_estoque_ou_inativo_nao_conta():
    assert caso("A", 10, 5.0, estoque=0)[1] is False
    assert caso("A", 10, 5.0, ativo=False)[1] is False
