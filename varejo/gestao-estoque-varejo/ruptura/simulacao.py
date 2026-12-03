"""Simulação diária de estoque de loja, CD, pedidos de reposição, trânsito, compras e entrega direta."""
from dataclasses import dataclass

import numpy as np

from .cadastro import Cadastro
from .carga import DadosM5
from .classificador import classificar
from .config import Config
from .estado import Causa, Estado, Subtipo
from .fornecedores import historico_semeado, prazo_planejado


@dataclass
class Resultado:
    estado: Estado
    historico: np.ndarray            # int32 (N,6): coluna_dia, loja_idx, cat_idx, causa, ativos, zerados
    entregas: list                   # dicts: fornecedor, produto, regiao, data_pedido, data_entrega (colunas do M5)
    causa_injetada: np.ndarray       # int8 (S,)
    subtipo_injetado: np.ndarray     # int8 (S,)
    pedidos_por_dow: np.ndarray      # (7,) pedidos de reposição digitados por dia da semana (seg=0)
    regioes: list
    produtos: list
    lojas: list
    categorias: list
    regiao: np.ndarray
    produto: np.ndarray
    loja_idx: np.ndarray
    cat_idx: np.ndarray
    ideal_cx: np.ndarray
    po_aberta: np.ndarray            # (R,P) bool
    po_dia: np.ndarray               # (R,P) coluna do dia do pedido
    po_qtd_un: np.ndarray            # (R,P)
    dia_final: int                   # coluna do último dia simulado
    primeiro_dia: int                # coluna do primeiro dia simulado
    zerou_dia: np.ndarray            # (S,) coluna em que a sequência atual de estoque zero começou; -1 com estoque
    ultima_venda_dia: np.ndarray     # (S,) último dia com venda ou sem estoque (dia sem estoque interrompe a contagem)
    despacho_dia: np.ndarray         # (S,) dia do despacho da mercadoria em trânsito; -1 sem trânsito
    dsd_pedido_dia: np.ndarray       # (S,) dia do pedido aberto da loja ao fornecedor (entrega direta); -1 sem pedido
    dsd_pedido_un: np.ndarray = None  # (S,) unidades do pedido aberto da entrega direta; 0 sem pedido


def _estado(t, stock, uc, ideal_cx, act, reg, prod, cd, transit_active, transit_order_day,
            repo_open, po_open, po_day, prazo_pr, lt, dsd, dsd_open, dsd_day, prazo_serie) -> Estado:
    return Estado(
        stock.copy(), uc, ideal_cx, act, reg, prod, cd.copy(),
        np.where(transit_active, t - transit_order_day, -1),
        repo_open & ~transit_active,
        np.where(po_open, t - po_day, -1), prazo_pr, lt,
        dsd, np.where(dsd_open, t - dsd_day, -1), prazo_serie)


def simular(d: DadosM5, cad: Cadastro, ideal_cx: np.ndarray, cfg: Config) -> Resultado:
    rng = np.random.default_rng(cfg.semente + 1)
    h = cfg.hoje
    S = len(d.item_id)
    regioes = sorted(set(d.estado_id)); reg = np.array([regioes.index(x) for x in d.estado_id])
    produtos = sorted(set(d.item_id)); pmap = {p: i for i, p in enumerate(produtos)}
    prod = np.array([pmap[i] for i in d.item_id])
    lojas = sorted(set(d.loja_id)); loja_i = np.array([lojas.index(x) for x in d.loja_id])
    cats = sorted(set(d.cat_id)); cat_i = np.array([cats.index(x) for x in d.cat_id])
    R, P = len(regioes), len(produtos)
    uc, act = cad.un_caixa, cad.ativo
    dsd = cad.dsd
    actc = act & ~dsd                  # séries abastecidas pelo CD
    lt = np.array([cad.lt_loja[l] for l in d.loja_id])
    forn_prod = np.zeros(P, int); forn_prod[prod] = cad.fornecedor
    uc_prod = np.zeros(P, int); uc_prod[prod] = uc
    key = reg * P + prod
    ideal_un = ideal_cx * uc

    v = d.vendas[:, h - cfg.janela_venda:h].astype(np.float64)
    mu, sg = v.mean(axis=1), v.std(axis=1)
    mu_g = np.bincount(key[actc], weights=mu[actc], minlength=R * P).reshape(R, P)
    var_g = np.bincount(key[actc], weights=sg[actc] ** 2, minlength=R * P).reshape(R, P)
    ativo_g = np.bincount(key[actc], minlength=R * P).reshape(R, P) > 0
    prazo_v = cad.prazo_verdadeiro[forn_prod]                       # (P,) prazo real (sorteio das entregas)
    prazo_plan = prazo_planejado(cad.fornecedor, d.item_id, d.estado_id, h - cfg.dias_simulados,
                                 cad.prazo_verdadeiro, cfg)          # (24,) o que o comprador conhece
    hz = prazo_plan[forn_prod] + cfg.intervalo_pedidos
    ponto_cd = mu_g * hz + 1.65 * np.sqrt(var_g) * np.sqrt(hz)      # (R,P)
    ate_cd = ponto_cd + mu_g * cfg.ciclo_compra_dias
    ponto_loja = np.maximum(ideal_un - mu * cfg.intervalo_pedidos, 0)
    prazo_serie_v = cad.prazo_verdadeiro[cad.fornecedor]            # (S,)
    alvo_dsd = ideal_un + mu * prazo_plan[cad.fornecedor]                         # pede para chegar no ideal

    # estoque inicial
    fator = np.where(rng.random(S) < cfg.frac_excesso_inicial, rng.uniform(1.6, 3.5, S), rng.uniform(1.0, 1.3, S))
    stock = np.where(act, np.ceil(ideal_cx * fator) * uc, 0).astype(np.int64)
    cd = np.bincount(key[actc], weights=ideal_un[actc] * cfg.cd_cobertura, minlength=R * P).reshape(R, P)
    cd = (np.ceil(cd / uc_prod) * uc_prod).astype(np.int64)

    # histórico semeado de entregas (12 meses antes da simulação); o planejamento usa o prazo médio dele
    inicio = h - cfg.dias_simulados
    entregas = historico_semeado(cad.fornecedor, d.item_id, d.estado_id, inicio, cad.prazo_verdadeiro, cfg)
    soma_d, cont_d = np.zeros(cfg.n_fornecedores), np.zeros(cfg.n_fornecedores)
    for e_ in entregas:
        soma_d[e_["fornecedor"]] += e_["data_entrega"] - e_["data_pedido"]; cont_d[e_["fornecedor"]] += 1

    # estado dinâmico
    transit_active = np.zeros(S, bool); transit_arrive = np.zeros(S, int)
    transit_qty = np.zeros(S, int); transit_order_day = np.zeros(S, int)
    repo_open = np.zeros(S, bool); repo_day = np.zeros(S, int)
    repo_qty = np.zeros(S, int); stalled = np.zeros(S, bool); esq = np.full(S, -1)
    inj_s = np.zeros(S, np.int8); inj_sub = np.zeros(S, np.int8)
    po_open = np.zeros((R, P), bool); po_day = np.zeros((R, P), int); po_arrive = np.zeros((R, P), int)
    po_qty = np.zeros((R, P), np.int64); esq_g = np.full((R, P), -1)
    inj_g = np.zeros((R, P), np.int8)
    pedidos_dow = np.zeros(7, int)
    dsd_open = np.zeros(S, bool); dsd_day = np.full(S, -1); dsd_arrive = np.zeros(S, int)
    dsd_qty = np.zeros(S, np.int64); esq_d = np.full(S, -1)
    despacho_dia = np.full(S, -1); zerou = np.full(S, -1)
    # último dia com venda antes da simulação (venda real do M5); sem venda nenhuma = antes do início da base
    antes = d.vendas[:, :inicio] > 0
    ultima = np.where(antes.any(axis=1), inicio - 1 - np.argmax(antes[:, ::-1], axis=1), -1)
    historico = []
    dows = (d.datas.astype("datetime64[D]").astype(np.int64) + 3) % 7

    estado = None
    for t in range(inicio, h):
        dow = int(dows[t]); util = dow < 5; despacho = dow < 6

        # chegadas
        arr = transit_active & (transit_arrive <= t)
        stock[arr] += transit_qty[arr] * uc[arr]
        transit_active[arr] = False; inj_s[arr] = 0; inj_sub[arr] = 0; despacho_dia[arr] = -1
        darr = dsd_open & (dsd_arrive <= t)
        if darr.any():
            stock[darr] += dsd_qty[darr]
            for i in np.where(darr)[0]:
                f = int(cad.fornecedor[i])
                entregas.append({"fornecedor": f, "produto": int(prod[i]), "regiao": int(reg[i]),
                                 "data_pedido": int(dsd_day[i]), "data_entrega": t})
                soma_d[f] += t - dsd_day[i]; cont_d[f] += 1
            dsd_open[darr] = False; dsd_day[darr] = -1; inj_s[darr] = 0; inj_sub[darr] = 0
        parr = po_open & (po_arrive <= t)
        if parr.any():
            for r_, p_ in zip(*np.where(parr)):
                f = forn_prod[p_]
                entregas.append({"fornecedor": int(f), "produto": int(p_), "regiao": int(r_),
                                 "data_pedido": int(po_day[r_, p_]), "data_entrega": t})
                soma_d[f] += t - po_day[r_, p_]; cont_d[f] += 1
            cd[parr] += po_qty[parr]
            po_open[parr] = False; inj_g[parr] = 0

        # vendas
        dem = d.vendas[:, t].astype(np.int64)
        vend = np.where(act, np.minimum(dem, stock), 0)
        ultima[(vend > 0) | (stock == 0)] = t
        stock -= vend

        # reposição das lojas (supply digita; só dias úteis)
        precisa = actc & ~repo_open & ~transit_active & (stock <= ponto_loja)
        nao = ~precisa & (esq >= 0)
        esq[nao] = -1
        inj_s[nao & (inj_sub == Subtipo.SEM_PEDIDO) & (inj_s == Causa.SUPPLY)] = 0
        if util:
            decide = precisa & (esq == -1)
            esquecer = decide & (rng.random(S) < cfg.p_esquece)
            n_e = int(esquecer.sum())
            esq[esquecer] = t + rng.integers(2, 8, n_e)
            inj_s[esquecer] = Causa.SUPPLY; inj_sub[esquecer] = Subtipo.SEM_PEDIDO
            pedir = precisa & (esq <= t) & ~esquecer
            n_p = int(pedir.sum())
            if n_p:
                pedidos_dow[dow] += n_p
                repo_open[pedir] = True; repo_day[pedir] = t
                repo_qty[pedir] = np.maximum(np.ceil((ideal_un[pedir] - stock[pedir]) / uc[pedir]), 1).astype(int)
                mais = rng.random(n_p) < cfg.p_excesso
                repo_qty[pedir] = np.where(mais, repo_qty[pedir] * rng.integers(2, 5, n_p), repo_qty[pedir])
                stalled[pedir] = rng.random(n_p) < cfg.p_travado
                esq[pedir] = -1
                limpa = pedir & (inj_s == Causa.SUPPLY)
                inj_s[limpa] = 0; inj_sub[limpa] = 0
                st = pedir & stalled
                inj_s[st] = Causa.LOGISTICA; inj_sub[st] = Subtipo.SEM_DESPACHO

        # despacho do CD (seg-sáb), uma loja por vez em ordem aleatória
        if despacho:
            cand = repo_open & ~transit_active
            for li in rng.permutation(len(lojas)):
                idx = np.where(cand & (loja_i == li))[0]
                if len(idx) == 0:
                    continue
                p = np.where(stalled[idx], cfg.p_despacho_travado, cfg.p_despacho)
                idx = idx[rng.random(len(idx)) < p]
                if len(idx) == 0:
                    continue
                disp = cd[reg[idx], prod[idx]] // uc[idx]
                envia = np.minimum(repo_qty[idx], disp)
                ok = envia > 0
                idx, envia = idx[ok], envia[ok]
                if len(idx) == 0:
                    continue
                cd[reg[idx], prod[idx]] -= envia * uc[idx]
                lento = rng.random(len(idx)) < cfg.p_transito_lento
                extra = np.where(lento, rng.integers(2, 6, len(idx)), 0)
                transit_active[idx] = True; transit_qty[idx] = envia
                transit_order_day[idx] = repo_day[idx]
                transit_arrive[idx] = t + lt[idx] + extra
                despacho_dia[idx] = t
                repo_open[idx] = False; stalled[idx] = False
                sl = idx[lento]
                inj_s[sl] = Causa.LOGISTICA; inj_sub[sl] = Subtipo.TRANSITO_DEMORADO

        # compras do CD (só dias úteis)
        if util:
            pos = cd + po_qty * po_open
            precisa_g = ativo_g & ~po_open & (pos <= ponto_cd)
            nao_g = ~precisa_g & (esq_g >= 0)
            esq_g[nao_g] = -1
            decide_g = precisa_g & (esq_g == -1)
            atrasa = decide_g & (rng.random((R, P)) < cfg.p_compra)
            esq_g[atrasa] = t + rng.integers(3, 9, int(atrasa.sum()))
            inj_g[atrasa] = Causa.COMPRA
            compra = precisa_g & (esq_g <= t) & ~atrasa
            if compra.any():
                rr, pp = np.where(compra)
                qtd = np.maximum(np.ceil((ate_cd[rr, pp] - pos[rr, pp]) / uc_prod[pp]), 1) * uc_prod[pp]
                lead = prazo_v[pp] * rng.lognormal(0, 0.15, len(pp))
                atraso = rng.random(len(pp)) < cfg.p_forn_atraso
                lead = np.where(atraso, lead * cfg.mult_atraso * (1 + rng.random(len(pp))), lead)
                po_open[rr, pp] = True; po_day[rr, pp] = t
                po_qty[rr, pp] = qtd.astype(np.int64)
                po_arrive[rr, pp] = t + np.maximum(np.ceil(lead), 1).astype(int)
                esq_g[rr, pp] = -1
                inj_g[rr[atraso], pp[atraso]] = Causa.FORNECEDOR

        # entrega direta: o comprador pede da loja ao fornecedor (só dias úteis)
        precisa_d = act & dsd & ~dsd_open & (stock <= ponto_loja)
        nao_d = ~precisa_d & (esq_d >= 0)
        esq_d[nao_d] = -1
        inj_s[nao_d & dsd & (inj_s == Causa.COMPRA)] = 0
        if util:
            decide_d = precisa_d & (esq_d == -1)
            atrasa_d = decide_d & (rng.random(S) < cfg.p_compra_dsd)
            esq_d[atrasa_d] = t + rng.integers(3, 9, int(atrasa_d.sum()))
            inj_s[atrasa_d] = Causa.COMPRA; inj_sub[atrasa_d] = Subtipo.SEM_PEDIDO
            pede = precisa_d & (esq_d <= t) & ~atrasa_d
            if pede.any():
                i = np.where(pede)[0]
                qtd = np.maximum(np.ceil((alvo_dsd[i] - stock[i]) / uc[i]), 1) * uc[i]
                lead = prazo_serie_v[i] * rng.lognormal(0, 0.15, len(i))
                atraso = rng.random(len(i)) < cfg.p_forn_atraso_dsd
                lead = np.where(atraso, lead * cfg.mult_atraso * (1 + rng.random(len(i))), lead)
                dsd_open[i] = True; dsd_day[i] = t; dsd_qty[i] = qtd.astype(np.int64)
                dsd_arrive[i] = t + np.maximum(np.ceil(lead), 1).astype(int)
                esq_d[i] = -1
                inj_s[i[atraso]] = Causa.FORNECEDOR; inj_sub[i[atraso]] = Subtipo.ENTREGA_ATRASADA

        zerou[stock > 0] = -1
        zerou[(stock == 0) & (zerou == -1)] = t

        # fim do dia: foto e histórico
        pm_f = np.where(cont_d > 0, soma_d / np.maximum(cont_d, 1), cad.prazo_verdadeiro)
        prazo_pr = np.broadcast_to(pm_f[forn_prod], (R, P))
        estado = _estado(t, stock, uc, ideal_cx, act, reg, prod, cd, transit_active, transit_order_day,
                         repo_open, po_open, po_day, prazo_pr, lt, dsd, dsd_open, dsd_day, pm_f[cad.fornecedor])
        if t >= h - cfg.dias_exibidos:
            causa, _ = classificar(estado)
            zer = act & (stock == 0)
            k2 = loja_i * len(cats) + cat_i
            n2 = len(lojas) * len(cats)
            ativos = np.bincount(k2[act], minlength=n2)
            for c in range(1, 6):
                z = np.bincount(k2[zer & (causa == c)], minlength=n2)
                for k in range(n2):
                    historico.append((t, k // len(cats), k % len(cats), c, ativos[k], z[k]))

    causa_inj = np.where((inj_s > 0) | dsd, inj_s, inj_g[reg, prod]).astype(np.int8)
    return Resultado(estado, np.array(historico, dtype=np.int32), entregas, causa_inj, inj_sub.copy(),
                     pedidos_dow, regioes, produtos, lojas, cats, reg, prod, loja_i, cat_i, ideal_cx,
                     po_open, po_day, po_qty, h - 1, inicio, zerou, ultima, despacho_dia,
                     np.where(dsd_open, dsd_day, -1), np.where(dsd_open, dsd_qty, 0))
