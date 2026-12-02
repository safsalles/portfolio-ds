"""Sugestões de transferência entre lojas da mesma região (desbalanceamento). Regra gulosa simples."""
import numpy as np

from .estado import Causa, Estado


def sugerir_transferencias(e: Estado, causa: np.ndarray, curva: np.ndarray, perda_evitada: np.ndarray,
                           media: np.ndarray, preco: np.ndarray) -> list:
    """Lista de transferências {regiao, produto, origem, destino (índices de série), caixas, unidades, tipo,
    perda_evitada, prioridade}.

    Destinos: zerados com causa Desbalanceamento (pela perda evitada) e depois itens curva A abaixo
    do ideal que o abastecimento normal não resolve a tempo (CD zerado, ou entrega direta sem pedido), pela
    venda diária em US$. Origens: lojas da mesma região com sobra de pelo menos 1 caixa acima do ideal.
    """
    S = len(e.estoque_loja_un)
    uc, est, ideal = e.un_caixa, e.estoque_loja_un, e.ideal_cx
    dsd = np.zeros(S, bool) if e.dsd is None else e.dsd
    pedido_dsd = np.full(S, -1) if e.dsd_pedido_idade is None else e.dsd_pedido_idade
    cd_zerado = e.estoque_cd_un[e.regiao, e.produto] < uc
    nao_resolve = np.where(dsd, pedido_dsd < 0, cd_zerado & (e.transito_idade < 0))   # trânsito já resolve

    zer = e.ativo & (est == 0) & (causa == Causa.DESBALANCEAMENTO)
    abaixo = e.ativo & (est > 0) & (est < ideal * uc) & (curva == "A") & nao_resolve
    falta = np.ceil((ideal * uc - est) / uc).astype(int)
    sobra = np.where(e.ativo, est // uc - ideal, 0)

    destinos = [(0, -perda_evitada[i], i) for i in np.where(zer)[0]]
    destinos += [(1, -media[i] * preco[i], i) for i in np.where(abaixo)[0]]
    destinos.sort()

    # origens por (região, produto)
    chave = e.regiao.astype(np.int64) * (int(e.produto.max()) + 1) + e.produto
    restante = {}
    for i in np.where(sobra >= 1)[0]:
        restante.setdefault(int(chave[i]), {})[int(i)] = int(sobra[i])

    saida = []
    for grupo, _, i in destinos:
        origens = restante.get(int(chave[i]), {})
        precisa = int(falta[i])
        primeiro = True
        while precisa > 0 and origens:
            o = max(origens, key=lambda k: (origens[k], -k))
            n = min(origens[o], precisa)
            saida.append({"regiao": int(e.regiao[i]), "produto": int(e.produto[i]), "origem": o, "destino": int(i),
                          "caixas": n, "unidades": int(n * uc[i]),
                          "tipo": "zerado" if grupo == 0 else "curva A abaixo",
                          # a perda evitada vai só na primeira linha do destino, para não somar duas vezes
                          "perda_evitada": float(perda_evitada[i]) if grupo == 0 and primeiro else 0.0})
            primeiro = False
            origens[o] -= n
            precisa -= n
            if origens[o] == 0:
                del origens[o]
    for k, x in enumerate(saida, 1):
        x["prioridade"] = k
    return saida
