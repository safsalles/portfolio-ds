"""Ruptura por produto e total."""
import numpy as np

from .estado import Estado


def zeradas(e: Estado) -> np.ndarray:
    return e.ativo & (e.estoque_loja_un == 0)


def ruptura_por_produto(e: Estado) -> np.ndarray:
    n = int(e.produto.max()) + 1
    ativos = np.bincount(e.produto[e.ativo], minlength=n).astype(float)
    zer = np.bincount(e.produto[zeradas(e)], minlength=n).astype(float)
    return np.divide(zer, ativos, out=np.zeros(n), where=ativos > 0)


def ruptura_total(e: Estado) -> float:
    n = int(e.produto.max()) + 1
    ativos = np.bincount(e.produto[e.ativo], minlength=n) > 0
    com_ruptura = np.bincount(e.produto[zeradas(e)], minlength=n) > 0
    return float(com_ruptura.sum() / ativos.sum()) if ativos.any() else 0.0
