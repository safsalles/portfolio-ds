"""Ruptura de venda: produto com estoque no sistema que não vende (provável falta na gôndola). Dono: Loja."""
import numpy as np

from .config import Config


def ruptura_de_venda(estoque_un: np.ndarray, ativo: np.ndarray, curva: np.ndarray, media: np.ndarray,
                     ultima_venda_dia: np.ndarray, t: int, cfg: Config):
    """Devolve (dias_sem_venda, flag).

    dias_sem_venda = dias seguidos até hoje com estoque e sem venda. Flag: ativo, com estoque, mais de X dias
    sem venda (X pela curva da loja) e venda esperada no período (média × dias) de pelo menos 3 unidades.
    """
    dias = t - ultima_venda_dia
    limite = np.array([cfg.dias_sem_venda[c] for c in curva])
    flag = ativo & (estoque_un > 0) & (dias > limite) & (media * dias >= cfg.min_un_esperadas)
    return dias, flag
