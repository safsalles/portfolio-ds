"""Perda de venda por ruptura: venda média, preço de hoje, data prevista de volta e perdas em US$."""
import numpy as np

from .carga import DadosM5
from .estado import Causa, Estado
from .estoque_ideal import _preco_preenchido


def venda_media(d: DadosM5, hoje: int, janela: int = 90) -> np.ndarray:
    """Venda média diária real dos `janela` dias antes de `hoje` (exclusivo), a mesma do estoque ideal."""
    return d.vendas[:, hoje - janela:hoje].astype(np.float64).mean(axis=1)


def preco_hoje(d: DadosM5, t: int) -> np.ndarray:
    """Último preço conhecido até o dia t (inclusive); 0 se a série nunca teve preço."""
    return np.nan_to_num(_preco_preenchido(d.preco, t + 1)[:, t].astype(np.float64))


def volta_prevista(e: Estado, causa: np.ndarray, despacho_dia: np.ndarray, compra_dia: np.ndarray,
                   dsd_pedido_dia: np.ndarray, t: int, transferir: bool = True) -> np.ndarray:
    """Dia previsto de o produto voltar à loja (tabela da seção 7 do desenho); -1 se não está zerado.

    compra_dia: (R, P) dia do pedido de compra aberto do CD, -1 sem pedido.
    transferir=False dá a volta pelo abastecimento normal, sem a transferência (base da perda evitada).
    """
    S = len(e.estoque_loja_un)
    dsd = np.zeros(S, bool) if e.dsd is None else e.dsd
    zer = e.ativo & (e.estoque_loja_un == 0)
    lt = e.sla_logistica
    amanha = t + 1
    prazo_cd = np.ceil(e.prazo_medio_fornecedor[e.regiao, e.produto]).astype(int)
    prazo_dsd = np.ceil(e.prazo_forn_serie).astype(int) if e.prazo_forn_serie is not None else prazo_cd
    cd_tem = e.estoque_cd_un[e.regiao, e.produto] >= e.un_caixa
    transito = e.transito_idade >= 0
    po = compra_dia[e.regiao, e.produto]

    v = np.full(S, -1)
    # CD zerado: com pedido de compra, chega no prazo do fornecedor + CD->loja; sem pedido, pede amanhã
    com_po = np.where(po + prazo_cd + lt > t, po + prazo_cd + lt, amanha + lt)
    v = np.where(po >= 0, com_po, amanha + prazo_cd + lt)
    v = np.where(cd_tem, amanha + lt, v)                                  # CD tem: despacha amanhã
    v = np.where(transito, np.maximum(despacho_dia + lt, amanha), v)      # em trânsito
    # entrega direta
    v_dsd = np.where(dsd_pedido_dia >= 0, np.maximum(dsd_pedido_dia + prazo_dsd, amanha), amanha + prazo_dsd)
    v = np.where(dsd, v_dsd, v)
    if transferir:
        v = np.where(causa == Causa.DESBALANCEAMENTO, amanha, v)              # transferência feita hoje
    return np.where(zer, v, -1)


def perdas(media: np.ndarray, preco: np.ndarray, zerou_dia: np.ndarray, volta: np.ndarray, t: int,
           zer: np.ndarray) -> dict:
    """Perda até hoje = dias zerado × venda média × preço; projetada = dias até a volta × venda média × preço."""
    dias = np.where(zer, t - zerou_dia + 1, 0)
    a_perder = np.where(zer, volta - t, 0)
    valor_dia = np.where(zer, media * preco, 0.0)
    return {"dias_zerado": dias, "dias_ate_voltar": a_perder,
            "perda_ate_hoje": dias * valor_dia, "perda_projetada": a_perder * valor_dia}
