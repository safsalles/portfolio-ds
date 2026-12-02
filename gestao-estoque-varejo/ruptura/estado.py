"""Estado do dia (a foto de hoje) e enums de causa."""
from dataclasses import dataclass
from enum import IntEnum

import numpy as np


class Causa(IntEnum):
    NENHUMA = 0
    COMPRA = 1
    SUPPLY = 2
    LOGISTICA = 3
    FORNECEDOR = 4
    DESBALANCEAMENTO = 5


class Subtipo(IntEnum):
    NENHUM = 0
    SEM_PEDIDO = 1
    PEDIDO_TARDIO = 2
    TRANSITO_DEMORADO = 3
    SEM_DESPACHO = 4
    ENTREGA_ATRASADA = 5


@dataclass
class Estado:
    estoque_loja_un: np.ndarray       # (S,) unidades na loja
    un_caixa: np.ndarray              # (S,)
    ideal_cx: np.ndarray              # (S,) estoque ideal em caixas
    ativo: np.ndarray                 # (S,) bool
    regiao: np.ndarray                # (S,) int, índice do CD
    produto: np.ndarray               # (S,) int, índice do produto
    estoque_cd_un: np.ndarray         # (R, P) unidades no CD
    transito_idade: np.ndarray        # (S,) -1 sem trânsito, senão dias desde o pedido
    reposicao_aberta: np.ndarray      # (S,) bool, pedido de reposição digitado
    compra_aberta_idade: np.ndarray   # (R, P) -1 sem pedido de compra, senão idade do mais antigo
    prazo_medio_fornecedor: np.ndarray  # (R, P) dias
    sla_logistica: np.ndarray         # (S,) dias
    # entrega direta na loja (None = nenhum produto de entrega direta)
    dsd: np.ndarray = None            # (S,) bool
    dsd_pedido_idade: np.ndarray = None  # (S,) -1 sem pedido da loja ao fornecedor, senão idade em dias
    prazo_forn_serie: np.ndarray = None  # (S,) prazo médio do fornecedor da série


def idade_pedido_mais_antigo(idades) -> int:
    """Com vários pedidos de compra abertos do mesmo produto vale o mais antigo; -1 se não há."""
    idades = list(idades)
    return max(idades) if idades else -1
