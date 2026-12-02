import numpy as np
import pytest

from ruptura.config import Config
from ruptura.simulacao import simular

CFG = Config()


def test_simulacao_deterministica(sim):
    res, (m5, cad, ideal) = sim
    outra = simular(m5, cad, ideal, CFG)
    assert (res.estado.estoque_loja_un == outra.estado.estoque_loja_un).all()
    assert (res.historico == outra.historico).all()


def test_estoque_nunca_negativo(sim):
    res, _ = sim
    assert (res.estado.estoque_loja_un >= 0).all()
    assert (res.estado.estoque_cd_un >= 0).all()


def test_pedido_reposicao_so_em_dia_util(sim):
    res, _ = sim
    assert res.pedidos_por_dow[5:].sum() == 0
    assert res.pedidos_por_dow[:5].sum() > 0


def test_historico_90_dias(sim):
    res, _ = sim
    assert len(set(res.historico[:, 0])) == CFG.dias_exibidos
    assert res.historico[:, 0].max() == CFG.hoje - 1


def test_dsd_nunca_tem_cd_nem_transito(sim):
    res, (m5, cad, ideal) = sim
    e = res.estado
    assert e.dsd.sum() > 0
    assert (e.transito_idade[e.dsd] == -1).all() and not e.reposicao_aberta[e.dsd].any()
    so_dsd = np.zeros(e.estoque_cd_un.shape, bool)
    so_dsd[e.regiao[e.dsd], e.produto[e.dsd]] = True
    assert (e.estoque_cd_un[so_dsd] == 0).all()


def test_dsd_tem_pedidos_e_entregas(sim):
    res, _ = sim
    e = res.estado
    assert (e.dsd_pedido_idade[e.dsd] >= 0).sum() > 0
    assert (e.dsd_pedido_idade[~e.dsd] == -1).all()


def test_rastreadores_coerentes(sim):
    res, _ = sim
    e = res.estado
    zer = e.ativo & (e.estoque_loja_un == 0)
    assert zer.sum() > 0
    assert (res.zerou_dia[zer] >= res.primeiro_dia).all() and (res.zerou_dia[zer] <= res.dia_final).all()
    assert (res.zerou_dia[e.estoque_loja_un > 0] == -1).all()
    assert (res.ultima_venda_dia <= res.dia_final).all()
    tem = e.transito_idade >= 0
    assert (res.despacho_dia[tem] >= res.primeiro_dia).all() and (res.despacho_dia[~tem] == -1).all()
    assert ((res.dsd_pedido_dia >= 0) == (e.dsd_pedido_idade >= 0)).all()
