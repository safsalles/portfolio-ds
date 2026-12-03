import numpy as np

from ruptura.classificador import classificar
from ruptura.estado import Causa
from ruptura.metricas import ruptura_total, zeradas


def _zer(sim):
    res, _ = sim
    e = res.estado
    causa, _ = classificar(e)
    return res, e, causa, zeradas(e)


def test_ruptura_loja_produto_entre_2_e_6_porcento(sim):
    res, e, causa, zer = _zer(sim)
    taxa = zer.sum() / e.ativo.sum()
    assert 0.02 <= taxa <= 0.06
    assert 0 < ruptura_total(e) < 1


def test_cada_causa_tem_pelo_menos_5_porcento(sim):
    res, e, causa, zer = _zer(sim)
    total = zer.sum()
    for c in (Causa.COMPRA, Causa.SUPPLY, Causa.LOGISTICA, Causa.FORNECEDOR, Causa.DESBALANCEAMENTO):
        assert (causa == c).sum() / total >= 0.05, c.name


def test_ouro_classificacao_bate_com_causa_injetada(sim):
    res, e, causa, zer = _zer(sim)
    inj = res.causa_injetada
    m = zer & (inj > 0) & (causa != Causa.DESBALANCEAMENTO)  # com excedente, a regra manda desbalancear
    assert m.sum() > 200
    matriz = np.array([[((causa == a) & (inj == b) & zer).sum() for b in range(6)] for a in range(6)])
    print("matriz (linhas = classificada, colunas = injetada):\n", matriz)
    acerto = (causa[m] == inj[m]).mean()
    assert acerto >= 0.90, acerto


def test_ouro_por_fluxo(sim):
    res, e, causa, zer = _zer(sim)
    inj = res.causa_injetada
    for nome, fluxo in (("CD", ~e.dsd), ("DSD", e.dsd)):
        m = zer & fluxo & (inj > 0) & (causa != Causa.DESBALANCEAMENTO)
        assert m.sum() > 20, nome
        assert (causa[m] == inj[m]).mean() >= 0.90, nome


def test_dsd_nao_e_supply_nem_logistica(sim):
    res, e, causa, zer = _zer(sim)
    assert (zer & e.dsd).sum() > 0
    assert not np.isin(causa[zer & e.dsd], [Causa.SUPPLY, Causa.LOGISTICA]).any()
