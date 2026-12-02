import math

import numpy as np

from ruptura.cadastro import Cadastro, criar_cadastro
from ruptura.carga import DadosM5
from ruptura.config import Config
from ruptura.estoque_ideal import _preco_preenchido, curva_abc, estoque_ideal

CFG = Config()


def _mini(vendas, preco, lojas=None):
    s, n = vendas.shape
    lojas = lojas or ["CA_1"] * s
    return DadosM5(np.array([f"I{i}" for i in range(s)]), np.array(["D"] * s), np.array(["C"] * s),
                   np.array(lojas), np.array(["CA"] * s), vendas.astype(np.int16),
                   preco.astype(np.float32), np.arange(n).astype("datetime64[D]"))


def _cad(s, un=12, lt=2, dsd=None, prazo_forn=10.0):
    dsd = np.zeros(s, bool) if dsd is None else np.asarray(dsd)
    return Cadastro(np.ones(s, bool), np.full(s, un), np.zeros(s, int), {"CA_1": lt}, np.full(24, prazo_forn),
                    dsd, np.ones(s, int), np.full(24, 45), np.full(s, 0.25))


def test_curva_por_loja(m5):
    curva = curva_abc(m5, CFG.hoje)
    h = CFG.hoje
    preco = _preco_preenchido(m5.preco, h)[:, h - 90:h]
    fat = (m5.vendas[:, h - 90:h] * np.nan_to_num(preco.astype(np.float64))).sum(axis=1)
    for loja in set(m5.loja_id):
        m = m5.loja_id == loja
        tot = fat[m].sum()
        assert fat[m & (curva == "A")].sum() >= 0.80 * tot - 1e-6
        assert fat[m & np.isin(curva, ["A", "B"])].sum() >= 0.95 * tot - 1e-6


def test_sem_faturamento_e_C():
    v = np.zeros((2, 100)); v[0] = 5
    p = np.full((2, 100), 2.0)
    curva = curva_abc(_mini(v, p), 100)
    assert curva[1] == "C"


def test_preco_ausente_usa_ultimo_conhecido():
    v = np.full((2, 100), 3.0)
    p = np.full((2, 100), 2.0)
    p[0, 50:] = np.nan        # preço some no meio: usa o último conhecido (2.0)
    p[1, :] = np.nan          # nunca teve preço: C
    curva = curva_abc(_mini(v, p), 100)
    assert curva[0] == "A" and curva[1] == "C"


def test_ideal_minimo_uma_caixa():
    v = np.zeros((1, 100)); p = np.full((1, 100), 1.0)
    d = _mini(v, p)
    ideal = estoque_ideal(d, _cad(1), np.array(["C"]), 100, CFG)
    assert ideal[0] == 1


def test_ideal_formula():
    rng = np.random.default_rng(1)
    v = np.tile([8, 12], 50).astype(float).reshape(1, 100)   # média 10, σ 2 (população)
    d = _mini(v, np.full((1, 100), 1.0))
    mu, sigma = v[:, 10:100].mean(), v[:, 10:100].std()
    esperado = math.ceil((mu * 4 + 2.05 * sigma * math.sqrt(4)) / 12)
    ideal = estoque_ideal(d, _cad(1, un=12, lt=2), np.array(["A"]), 100, CFG)
    assert ideal[0] == esperado


def test_ideal_dsd_usa_prazo_do_fornecedor():
    v = np.tile([8, 12], 50).astype(float).reshape(1, 100)
    v = np.vstack([v, v])
    d = _mini(v, np.full((2, 100), 1.0))
    ideal = estoque_ideal(d, _cad(2, un=12, lt=2, dsd=[True, False], prazo_forn=20.0), np.array(["A", "A"]), 100, CFG)
    mu, sigma = v[0, 10:100].mean(), v[0, 10:100].std()
    from ruptura.fornecedores import prazo_planejado
    cad = _cad(2, un=12, lt=2, dsd=[True, False], prazo_forn=20.0)
    pp = prazo_planejado(cad.fornecedor, d.item_id, d.estado_id, 100 - CFG.dias_simulados, cad.prazo_verdadeiro, CFG)
    h = pp[0] + CFG.intervalo_pedidos         # prazo médio do histórico, não o verdadeiro
    assert pp[0] != 20.0
    assert ideal[0] == math.ceil((mu * h + 2.05 * sigma * math.sqrt(h)) / 12)
    assert ideal[0] > ideal[1]
