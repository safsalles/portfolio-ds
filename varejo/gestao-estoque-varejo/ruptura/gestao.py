"""Gestão de estoque: curva do grupo e do fornecedor, DDV e lojas com estoque abaixo ou acima do ideal."""
import numpy as np

from .cadastro import Cadastro
from .carga import DadosM5
from .estado import Estado
from .estoque_ideal import _preco_preenchido


def _cortes(fat: np.ndarray, corte_a: float, corte_b: float) -> np.ndarray:
    """Curva ABC por faturamento acumulado (o que vem antes de cada item na ordem decrescente)."""
    curva = np.full(len(fat), "C", dtype="<U1")
    total = fat.sum()
    if total <= 0:
        return curva
    ordem = np.argsort(-fat, kind="stable")
    antes = (np.cumsum(fat[ordem]) - fat[ordem]) / total
    c = np.where(antes < corte_a, "A", np.where(antes < corte_b, "B", "C"))
    c[fat[ordem] <= 0] = "C"
    curva[ordem] = c
    return curva


def faturamento_90d(d: DadosM5, hoje: int, janela: int = 90) -> np.ndarray:
    """Venda em US$ de cada série nos `janela` dias antes de `hoje`."""
    preco = _preco_preenchido(d.preco, hoje)[:, hoje - janela:hoje]
    return (d.vendas[:, hoje - janela:hoje] * np.nan_to_num(preco.astype(np.float64))).sum(axis=1)


def curva_grupo(d: DadosM5, hoje: int, corte_a: float = 0.80, corte_b: float = 0.95) -> dict:
    """Curva de cada produto pela venda no grupo todo (todas as lojas)."""
    itens, inv = np.unique(d.item_id, return_inverse=True)
    fat = np.bincount(inv, weights=faturamento_90d(d, hoje))
    return dict(zip(itens, _cortes(fat, corte_a, corte_b)))


def curva_fornecedor(d: DadosM5, cad: Cadastro, hoje: int, n: int = 24,
                     corte_a: float = 0.80, corte_b: float = 0.95) -> np.ndarray:
    fat = np.bincount(cad.fornecedor, weights=faturamento_90d(d, hoje), minlength=n)
    return _cortes(fat, corte_a, corte_b)


def ddv(estoque_un: np.ndarray, venda_media: np.ndarray) -> np.ndarray:
    """Dias de venda = estoque ÷ venda média diária; NaN sem venda."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(venda_media > 0, estoque_un / np.where(venda_media > 0, venda_media, 1), np.nan)


def faixa_ideal(e: Estado) -> np.ndarray:
    """'zerado', 'abaixo' (entre zero e o ideal), 'ok', 'acima' (> 1,5× o ideal e sobra ≥ 1 caixa) ou '' (inativo)."""
    ideal_un = e.ideal_cx * e.un_caixa
    est = e.estoque_loja_un
    acima = (est > 1.5 * ideal_un) & (est // e.un_caixa - e.ideal_cx >= 1)
    f = np.where(est == 0, "zerado", np.where(est < ideal_un, "abaixo", np.where(acima, "acima", "ok")))
    return np.where(e.ativo, f, "")
