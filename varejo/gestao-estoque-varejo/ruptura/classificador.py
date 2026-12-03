"""Regras de causa. Só leem o estado (estoque, pedidos, trânsito)."""
import numpy as np

from .estado import Causa, Estado, Subtipo
from .metricas import zeradas


def classificar(e: Estado):
    S = len(e.estoque_loja_un)
    causa = np.zeros(S, dtype=np.int8)
    sub = np.zeros(S, dtype=np.int8)
    dsd = np.zeros(S, bool) if e.dsd is None else e.dsd
    zer_dsd = zeradas(e) & dsd
    zer = zeradas(e) & ~dsd
    R, P = e.estoque_cd_un.shape
    cd_tem = e.estoque_cd_un[e.regiao, e.produto] >= e.un_caixa
    transito = e.transito_idade >= 0

    # excedente >= 1 caixa acima do ideal, por (região, produto)
    excedente = (e.estoque_loja_un // e.un_caixa - e.ideal_cx) >= 1
    chave = e.regiao * P + e.produto
    n_exc = np.bincount(chave[excedente & e.ativo], minlength=R * P)
    ha_excedente = n_exc[chave] > 0

    def marca(mask, c, s):
        causa[mask] = c
        sub[mask] = s

    m = zer & transito
    marca(m & (e.transito_idade > e.sla_logistica), Causa.LOGISTICA, Subtipo.TRANSITO_DEMORADO)
    marca(m & (e.transito_idade <= e.sla_logistica), Causa.SUPPLY, Subtipo.PEDIDO_TARDIO)

    m = zer & ~transito & cd_tem
    marca(m & e.reposicao_aberta, Causa.LOGISTICA, Subtipo.SEM_DESPACHO)
    marca(m & ~e.reposicao_aberta, Causa.SUPPLY, Subtipo.SEM_PEDIDO)

    m = zer & ~transito & ~cd_tem
    marca(m & ha_excedente, Causa.DESBALANCEAMENTO, Subtipo.NENHUM)

    m = m & ~ha_excedente
    idade = e.compra_aberta_idade[e.regiao, e.produto]
    prazo = e.prazo_medio_fornecedor[e.regiao, e.produto]
    marca(m & (idade >= 0) & (idade > prazo), Causa.FORNECEDOR, Subtipo.ENTREGA_ATRASADA)
    marca(m & ((idade < 0) | (idade <= prazo)), Causa.COMPRA, Subtipo.PEDIDO_TARDIO)
    marca(m & (idade < 0), Causa.COMPRA, Subtipo.SEM_PEDIDO)

    # entrega direta na loja: não passa pelo CD, o pedido é do comprador
    if zer_dsd.any():
        idade = e.dsd_pedido_idade
        prazo = e.prazo_forn_serie
        m = zer_dsd
        marca(m & (idade >= 0) & (idade > prazo), Causa.FORNECEDOR, Subtipo.ENTREGA_ATRASADA)
        marca(m & (idade >= 0) & (idade <= prazo), Causa.COMPRA, Subtipo.PEDIDO_TARDIO)
        marca(m & (idade < 0) & ha_excedente, Causa.DESBALANCEAMENTO, Subtipo.NENHUM)
        marca(m & (idade < 0) & ~ha_excedente, Causa.COMPRA, Subtipo.SEM_PEDIDO)
    return causa, sub
