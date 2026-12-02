import numpy as np

from ruptura.classificador import classificar
from ruptura.estado import Causa, Estado, Subtipo, idade_pedido_mais_antigo


def mk(estoque, *, regiao=None, ideal=None, cd=0, transito=None, repo=None, compra=-1, prazo=10.0, sla=2):
    """Um produto; uma série por loja; caixa de 12 unidades."""
    n = len(estoque)
    regiao = np.zeros(n, int) if regiao is None else np.array(regiao)
    R = int(regiao.max()) + 1
    return Estado(
        np.array(estoque), np.full(n, 12), np.full(n, 2) if ideal is None else np.array(ideal),
        np.ones(n, bool), regiao, np.zeros(n, int),
        np.full((R, 1), cd), np.full(n, -1) if transito is None else np.array(transito),
        np.zeros(n, bool) if repo is None else np.array(repo),
        np.full((R, 1), compra), np.full((R, 1), prazo), np.full(n, sla))


def res(e, i=0):
    c, s = classificar(e)
    return Causa(c[i]), Subtipo(s[i])


def test_transito_acima_do_sla_e_logistica_demorado():
    assert res(mk([0], transito=[3], sla=2)) == (Causa.LOGISTICA, Subtipo.TRANSITO_DEMORADO)


def test_transito_dentro_do_sla_e_supply_tardio():
    assert res(mk([0], transito=[2], sla=2)) == (Causa.SUPPLY, Subtipo.PEDIDO_TARDIO)


def test_cd_com_estoque_pedido_sem_transito_e_logistica_sem_despacho():
    assert res(mk([0], cd=24, repo=[True])) == (Causa.LOGISTICA, Subtipo.SEM_DESPACHO)


def test_cd_com_estoque_sem_pedido_e_supply_sem_pedido():
    assert res(mk([0], cd=24, repo=[False])) == (Causa.SUPPLY, Subtipo.SEM_PEDIDO)


def test_cd_zerado_com_excedente_e_desbalanceamento():
    # loja 1 tem 5 caixas (60 un) com ideal 2: excedente de 3 caixas
    assert res(mk([0, 60], cd=0)) == (Causa.DESBALANCEAMENTO, Subtipo.NENHUM)


def test_excedente_so_conta_na_mesma_regiao():
    e = mk([0, 60], regiao=[0, 1], cd=0)
    assert res(e)[0] == Causa.COMPRA


def test_sem_excedente_nunca_desbalanceia():
    # outra loja com exatamente o ideal (2 caixas = 24 un): não sobra nada
    assert res(mk([0, 24], cd=0))[0] != Causa.DESBALANCEAMENTO


def test_pedido_alem_do_prazo_e_fornecedor():
    assert res(mk([0], cd=0, compra=12, prazo=10.0)) == (Causa.FORNECEDOR, Subtipo.ENTREGA_ATRASADA)


def test_pedido_dentro_do_prazo_e_compra_tardio():
    assert res(mk([0], cd=0, compra=10, prazo=10.0)) == (Causa.COMPRA, Subtipo.PEDIDO_TARDIO)


def test_sem_pedido_e_compra_sem_pedido():
    assert res(mk([0], cd=0, compra=-1)) == (Causa.COMPRA, Subtipo.SEM_PEDIDO)


def test_dois_pedidos_vale_o_mais_antigo():
    assert idade_pedido_mais_antigo([3, 14]) == 14
    assert idade_pedido_mais_antigo([]) == -1
    assert res(mk([0], cd=0, compra=idade_pedido_mais_antigo([3, 14]), prazo=10.0))[0] == Causa.FORNECEDOR


def test_loja_nao_zerada_e_nenhuma():
    assert res(mk([10], cd=0)) == (Causa.NENHUMA, Subtipo.NENHUM)


def mk_dsd(estoque, *, pedido=-1, prazo=10.0, ideal=None):
    """Produto de entrega direta: sem CD; pedido da loja ao fornecedor por série."""
    e = mk(estoque, ideal=ideal, cd=0)
    n = len(estoque)
    e.dsd = np.ones(n, bool)
    e.dsd_pedido_idade = np.array(pedido if isinstance(pedido, list) else [pedido] * n)
    e.prazo_forn_serie = np.full(n, prazo)
    return e


def test_dsd_pedido_alem_do_prazo_e_fornecedor():
    assert res(mk_dsd([0], pedido=12, prazo=10.0)) == (Causa.FORNECEDOR, Subtipo.ENTREGA_ATRASADA)


def test_dsd_pedido_dentro_do_prazo_e_compra_tardio():
    assert res(mk_dsd([0], pedido=5, prazo=10.0)) == (Causa.COMPRA, Subtipo.PEDIDO_TARDIO)


def test_dsd_sem_pedido_com_excedente_e_desbalanceamento():
    assert res(mk_dsd([0, 60], pedido=[-1, -1])) == (Causa.DESBALANCEAMENTO, Subtipo.NENHUM)


def test_dsd_sem_pedido_e_compra_sem_pedido():
    assert res(mk_dsd([0], pedido=-1)) == (Causa.COMPRA, Subtipo.SEM_PEDIDO)


def test_dsd_ignora_cd_e_transito():
    e = mk_dsd([0], pedido=-1)
    e.estoque_cd_un[:] = 240
    assert res(e)[0] == Causa.COMPRA
