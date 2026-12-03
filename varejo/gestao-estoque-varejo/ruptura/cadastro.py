"""Cadastro simulado: situação de compra, caixa, fornecedor, prazo CD->loja, entrega direta,
comprador, prazo de pagamento e margem."""
import zlib
from dataclasses import dataclass

import numpy as np

from .carga import DadosM5
from .config import Config


@dataclass
class Cadastro:
    ativo: np.ndarray            # bool (S,)
    un_caixa: np.ndarray         # int (S,)
    fornecedor: np.ndarray       # int (S,)
    lt_loja: dict                # loja -> dias (1..3), também o nível de serviço da logística
    prazo_verdadeiro: np.ndarray  # float (24,) prazo real de cada fornecedor
    dsd: np.ndarray              # bool (S,) entrega direta na loja (não passa pelo CD)
    comprador: np.ndarray        # int (S,) 1..4
    prazo_pagamento: np.ndarray  # int (24,) dias
    margem: np.ndarray           # float (S,)


def criar_cadastro(d: DadosM5, cfg: Config) -> Cadastro:
    rng = np.random.default_rng(cfg.semente)
    h = cfg.hoje
    v365 = d.vendas[:, h - 365:h].sum(axis=1) > 0
    v90 = d.vendas[:, h - 90:h].sum(axis=1) > 0
    p = np.where(v90, 0.97, np.where(v365, 0.75, 0.0))
    ativo = rng.random(len(p)) < p

    itens = sorted(set(d.item_id))
    caixa_item = {i: int(rng.choice(cfg.caixas)) for i in itens}
    un_caixa = np.array([caixa_item[i] for i in d.item_id])

    depts = sorted(set(d.dept_id))
    dept_idx = {x: k for k, x in enumerate(depts)}
    forn_item = {}
    for i, dpt in zip(d.item_id, d.dept_id):
        forn_item[i] = (dept_idx[dpt] * 3 + zlib.crc32(i.encode()) % 6) % cfg.n_fornecedores
    fornecedor = np.array([forn_item[i] for i in d.item_id])

    lt_loja = {l: int(rng.integers(cfg.lt_min, cfg.lt_max + 1)) for l in sorted(set(d.loja_id))}
    prazo = rng.uniform(cfg.prazo_forn_min, cfg.prazo_forn_max, cfg.n_fornecedores)

    corte = int(round(100 * cfg.frac_dsd))
    dsd = (d.cat_id == "FOODS") & np.array([zlib.crc32(i.encode()) % 100 < corte for i in d.item_id])
    comprador = np.array([cfg.compradores[x] for x in d.dept_id])
    pagamento = np.random.default_rng(cfg.semente + 7).choice(cfg.prazos_pagamento, cfg.n_fornecedores)
    margem = np.array([cfg.margem[c] for c in d.cat_id])
    return Cadastro(ativo, un_caixa, fornecedor, lt_loja, prazo, dsd, comprador, pagamento, margem)


def custo(preco: np.ndarray, cad: Cadastro) -> np.ndarray:
    """Custo unitário = preço × (1 − margem da categoria)."""
    return preco * (1 - cad.margem)
