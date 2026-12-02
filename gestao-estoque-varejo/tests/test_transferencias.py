import numpy as np

from ruptura.estado import Causa, Estado
from ruptura.transferencias import sugerir_transferencias


def est(estoque, regiao, ideal=2, cd=0, dsd=None, pedido=None):
    """Um produto, caixa de 6, uma série por loja."""
    n = len(estoque)
    regiao = np.array(regiao)
    R = regiao.max() + 1
    return Estado(np.array(estoque), np.full(n, 6), np.full(n, ideal), np.ones(n, bool), regiao, np.zeros(n, int),
                  np.full((R, 1), cd), np.full(n, -1), np.zeros(n, bool), np.full((R, 1), -1),
                  np.full((R, 1), 10.0), np.full(n, 2),
                  np.zeros(n, bool) if dsd is None else np.array(dsd),
                  np.full(n, -1) if pedido is None else np.array(pedido), np.full(n, 10.0))


def rodar(e, causa, curva, perda=None, media=None, preco=None):
    n = len(e.estoque_loja_un)
    return sugerir_transferencias(e, np.array(causa), np.array(curva),
                                  np.zeros(n) if perda is None else np.array(perda, float),
                                  np.ones(n) if media is None else np.array(media, float),
                                  np.ones(n) if preco is None else np.array(preco, float))


D = Causa.DESBALANCEAMENTO


def test_sobra_nao_e_gasta_duas_vezes():
    # origem: 4 caixas com ideal 2 = sobra 2; dois destinos zerados precisando de 2 cada
    e = est([24, 0, 0], [0, 0, 0])
    t = rodar(e, [0, D, D], ["C", "A", "A"], perda=[0, 10, 50])
    assert sum(x["caixas"] for x in t) == 2
    assert len(t) == 1 and t[0]["destino"] == 2 and t[0]["origem"] == 0 and t[0]["perda_evitada"] == 50


def test_so_mesma_regiao_e_lojas_diferentes():
    e = est([24, 0], [1, 0])
    assert rodar(e, [0, D], ["C", "A"]) == []
    e = est([24, 0, 30], [0, 0, 0])
    t = rodar(e, [0, D, 0], ["C", "A", "C"], perda=[0, 5, 0])
    assert all(x["origem"] != x["destino"] for x in t)
    assert t[0]["origem"] == 2               # a de maior sobra (5 caixas - 2)


def test_zerado_antes_de_curva_a_abaixo():
    # destino 1: curva A com 1 caixa (ideal 2), CD zerado; destino 2: zerado por desbalanceamento
    e = est([30, 6, 0], [0, 0, 0], cd=0)    # origem com sobra de 3 caixas
    t = rodar(e, [0, 0, D], ["C", "A", "A"], perda=[0, 0, 1], media=[1, 100, 1], preco=[1, 100, 1])
    assert [x["tipo"] for x in t] == ["zerado", "curva A abaixo"]
    assert [x["caixas"] for x in t] == [2, 1]
    assert [x["prioridade"] for x in t] == [1, 2]


def test_curva_a_abaixo_so_se_abastecimento_nao_resolve():
    e = est([24, 6], [0, 0], cd=60)          # CD tem estoque: abastecimento normal resolve
    assert rodar(e, [0, 0], ["C", "A"]) == []
    e = est([24, 6], [0, 0], cd=0, dsd=[True, True], pedido=[-1, 3])   # DSD com pedido aberto resolve
    assert rodar(e, [0, 0], ["C", "A"]) == []
    e = est([24, 6], [0, 0], cd=0, dsd=[True, True], pedido=[-1, -1])
    t = rodar(e, [0, 0], ["C", "A"])
    assert len(t) == 1 and t[0]["caixas"] == 1 and t[0]["tipo"] == "curva A abaixo"


def test_perda_evitada_nao_duplica_com_duas_origens():
    e = est([18, 18, 0], [0, 0, 0])          # duas origens com sobra 1; destino zerado precisa de 2
    t = rodar(e, [0, 0, D], ["C", "C", "A"], perda=[0, 0, 40])
    assert sum(x["caixas"] for x in t) == 2 and len(t) == 2
    assert sum(x["perda_evitada"] for x in t) == 40


def test_curva_a_abaixo_com_mercadoria_em_transito_nao_recebe():
    # CD zerado, mas a reposição já está a caminho da loja: o abastecimento normal resolve
    e = est([24, 6], [0, 0], cd=0)
    e.transito_idade[1] = 1
    assert rodar(e, [0, 0], ["C", "A"]) == []
