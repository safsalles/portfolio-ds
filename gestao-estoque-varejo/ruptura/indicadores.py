"""Junta as contas por item (perda, ruptura de venda, transferências, gestão de estoque) para exportar e resumir."""
import numpy as np

from .cadastro import Cadastro, custo
from .carga import DadosM5
from .config import Config
from .gestao import curva_fornecedor, curva_grupo, ddv, faixa_ideal, faturamento_90d
from .perda import perdas, preco_hoje, venda_media, volta_prevista
from .ruptura_venda import ruptura_de_venda
from .transferencias import sugerir_transferencias


def indicadores(res, d: DadosM5, cad: Cadastro, curva: np.ndarray, cls, cfg: Config = Config()) -> dict:
    e = res.estado
    causa, _ = cls
    t = res.dia_final
    zer = e.ativo & (e.estoque_loja_un == 0)
    media = venda_media(d, cfg.hoje, cfg.janela_venda)
    preco = preco_hoje(d, t)
    custo_un = custo(preco, cad)

    compra_dia = np.where(res.po_aberta, res.po_dia, -1)
    volta = volta_prevista(e, causa, res.despacho_dia, compra_dia, res.dsd_pedido_dia, t)
    volta_sem = volta_prevista(e, causa, res.despacho_dia, compra_dia, res.dsd_pedido_dia, t, transferir=False)
    evitada = np.where(zer, (volta_sem - volta) * media * preco, 0.0)

    dias_sv, rv = ruptura_de_venda(e.estoque_loja_un, e.ativo, curva, media, res.ultima_venda_dia, t, cfg)
    tr = sugerir_transferencias(e, causa, curva, evitada, media, preco)
    # desbalanceado sem sobra que chegue até ele (a região gastou antes): volta pelo abastecimento normal
    servido = np.zeros(len(zer), bool)
    servido[[x["destino"] for x in tr]] = True
    sem_transf = zer & ~servido & (volta != volta_sem)
    volta = np.where(sem_transf, volta_sem, volta)
    evitada = np.where(sem_transf, 0.0, evitada)
    p = perdas(media, preco, res.zerou_dia, volta, t, zer)
    faixa = faixa_ideal(e)
    cg = curva_grupo(d, cfg.hoje, cfg.corte_a, cfg.corte_b)
    cf = curva_fornecedor(d, cad, cfg.hoje, cfg.n_fornecedores, cfg.corte_a, cfg.corte_b)

    # por produto (grupo todo): estoque das lojas + CD, venda média, custo médio, DDV
    P = len(res.produtos)
    est_lojas = np.bincount(e.produto, weights=e.estoque_loja_un, minlength=P)
    est_cd = e.estoque_cd_un.sum(axis=0)
    venda_g = np.bincount(e.produto, weights=np.where(e.ativo, media, 0.0), minlength=P)
    n_ser = np.bincount(e.produto, minlength=P)
    custo_p = np.bincount(e.produto, weights=custo_un, minlength=P) / np.maximum(n_ser, 1)
    forn_p = np.zeros(P, int); forn_p[e.produto] = cad.fornecedor
    ddv_p = ddv(est_lojas + est_cd, venda_g)
    pagamento_p = cad.prazo_pagamento[forn_p]
    return {
        "t": t, "zer": zer, "media": media, "preco": preco, "custo_un": custo_un,
        "volta": volta, "evitada": evitada, **p,
        "dias_sem_venda": dias_sv, "ruptura_venda": rv, "transferencias": tr, "faixa": faixa,
        "curva_grupo": cg, "curva_fornecedor": cf,
        "valor_custo_loja": e.estoque_loja_un * custo_un,
        # dinheiro parado: unidades acima do ideal, a custo, só nos itens da faixa 'acima'
        "valor_acima": np.where(faixa == "acima", (e.estoque_loja_un - e.ideal_cx * e.un_caixa) * custo_un, 0.0),
        "est_lojas_p": est_lojas, "est_cd_p": est_cd, "venda_grupo_p": venda_g, "custo_p": custo_p,
        "valor_custo_p": (est_lojas + est_cd) * custo_p, "ddv_p": ddv_p, "pagamento_p": pagamento_p,
        "fornecedor_p": forn_p,
        "venda_90d_p": np.bincount(e.produto, weights=faturamento_90d(d, cfg.hoje, cfg.janela_venda), minlength=P),
    }
