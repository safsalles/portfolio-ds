import numpy as np

from ruptura.estado import Causa, Estado
from ruptura.perda import perdas, preco_hoje, venda_media, volta_prevista
from tests.test_estoque_ideal import _mini

H = 1941


def est(*, transito=-1, cd=0, dsd=False, prazo=10.0, sla=2, pedido_dsd=-1):
    """Uma série zerada; caixa de 12."""
    return Estado(np.array([0]), np.array([12]), np.array([2]), np.array([True]), np.array([0]), np.array([0]),
                  np.full((1, 1), cd), np.array([transito]), np.array([False]), np.full((1, 1), -1),
                  np.full((1, 1), prazo), np.array([sla]),
                  np.array([dsd]), np.array([pedido_dsd]), np.array([prazo]))


def volta(e, causa, despacho=-1, compra=-1, pedido=-1):
    return int(volta_prevista(e, np.array([causa]), np.array([despacho]), np.full((1, 1), compra),
                              np.array([pedido]), H)[0])


def test_volta_transito():
    assert volta(est(transito=2, sla=3), Causa.SUPPLY, despacho=1939) == 1942
    assert volta(est(transito=6, sla=3), Causa.LOGISTICA, despacho=1935) == H + 1   # já passou: amanhã


def test_volta_cd_com_estoque():
    assert volta(est(cd=24, sla=2), Causa.SUPPLY) == H + 1 + 2


def test_volta_cd_zerado_com_e_sem_compra():
    assert volta(est(sla=2, prazo=10.0), Causa.COMPRA) == H + 1 + 10 + 2
    assert volta(est(sla=2, prazo=10.0), Causa.COMPRA, compra=1935) == 1935 + 10 + 2
    assert volta(est(sla=2, prazo=10.0), Causa.FORNECEDOR, compra=1920) == H + 1 + 2   # já passou


def test_volta_desbalanceamento():
    assert volta(est(sla=2), Causa.DESBALANCEAMENTO) == H + 1
    assert volta(est(dsd=True), Causa.DESBALANCEAMENTO) == H + 1


def test_volta_sem_transferencia_usa_abastecimento_normal():
    e = est(sla=2, prazo=10.0)
    v = volta_prevista(e, np.array([Causa.DESBALANCEAMENTO]), np.array([-1]), np.full((1, 1), -1),
                       np.array([-1]), H, transferir=False)
    assert v[0] == H + 1 + 10 + 2


def test_volta_dsd():
    assert volta(est(dsd=True, prazo=10.0, pedido_dsd=6), Causa.COMPRA, pedido=1935) == 1945
    assert volta(est(dsd=True, prazo=10.0, pedido_dsd=20), Causa.FORNECEDOR, pedido=1921) == H + 1
    assert volta(est(dsd=True, prazo=10.0), Causa.COMPRA) == H + 1 + 10


def test_preco_nan_usa_ultimo_conhecido():
    p = np.full((2, 100), 2.0)
    p[0, 99] = np.nan
    p[1, :] = np.nan
    d = _mini(np.ones((2, 100)), p)
    assert list(preco_hoje(d, 99)) == [2.0, 0.0]


def test_perdas_contas_e_media_zero():
    media, preco = np.array([2.0, 0.0, 1.0]), np.array([3.0, 5.0, 1.0])
    zerou, volta_ = np.array([1939, 1930, -1]), np.array([1945, 1950, -1])
    zer = np.array([True, True, False])
    r = perdas(media, preco, zerou, volta_, H, zer)
    assert list(r["dias_zerado"]) == [3, 12, 0]
    assert np.allclose(r["perda_ate_hoje"], [3 * 2 * 3, 0, 0])
    assert np.allclose(r["perda_projetada"], [4 * 2 * 3, 0, 0])
    assert np.isfinite(r["perda_ate_hoje"]).all()


def test_venda_media():
    v = np.zeros((1, 100)); v[0, 10:] = 2
    assert venda_media(_mini(v, np.ones((1, 100))), 100, 90)[0] == 2.0
