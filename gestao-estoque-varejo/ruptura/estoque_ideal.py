"""Curva ABC por loja e estoque ideal em caixas."""
import numpy as np

from .cadastro import Cadastro
from .carga import DadosM5
from .config import Config


def _preco_preenchido(preco: np.ndarray, hoje: int) -> np.ndarray:
    """Último preço conhecido até cada dia (NaN se a série nunca teve preço)."""
    p = preco[:, :hoje]
    idx = np.where(~np.isnan(p), np.arange(p.shape[1]), 0)
    idx = np.maximum.accumulate(idx, axis=1)
    cheio = np.take_along_axis(p, idx, axis=1)
    return cheio


def curva_abc(d: DadosM5, hoje: int, janela: int = 90, corte_a: float = 0.80, corte_b: float = 0.95) -> np.ndarray:
    preco = _preco_preenchido(d.preco, hoje)[:, hoje - janela:hoje]
    fat = (d.vendas[:, hoje - janela:hoje] * np.nan_to_num(preco.astype(np.float64))).sum(axis=1)
    from .gestao import _cortes
    curva = np.full(len(fat), "C", dtype="<U1")
    for loja in set(d.loja_id):
        idx = np.where(d.loja_id == loja)[0]
        curva[idx] = _cortes(fat[idx], corte_a, corte_b)
    return curva


def estoque_ideal(d: DadosM5, cad: Cadastro, curva: np.ndarray, hoje: int, cfg: Config) -> np.ndarray:
    v = d.vendas[:, hoje - cfg.janela_venda:hoje].astype(np.float64)
    mu, sigma = v.mean(axis=1), v.std(axis=1)
    lt = np.array([cad.lt_loja[l] for l in d.loja_id], dtype=np.float64)
    # entrega direta: a loja recebe do fornecedor, então o prazo é o prazo médio do fornecedor (histórico)
    if cad.dsd.any():
        from .fornecedores import prazo_planejado
        pp = prazo_planejado(cad.fornecedor, d.item_id, d.estado_id, hoje - cfg.dias_simulados,
                             cad.prazo_verdadeiro, cfg)
        lt = np.where(cad.dsd, pp[cad.fornecedor], lt)
    z = np.array([cfg.z_curva[c] for c in curva])
    horizonte = lt + cfg.intervalo_pedidos
    necessidade = mu * horizonte + z * sigma * np.sqrt(horizonte)
    caixas = np.ceil(necessidade / cad.un_caixa - 1e-9).astype(int)
    return np.maximum(caixas, 1)
