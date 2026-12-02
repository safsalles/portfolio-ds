"""Prazo médio de entrega de cada fornecedor, calculado do histórico de pedidos entregues."""
import numpy as np


def prazo_medio(entregas, prazo_verdadeiro: np.ndarray) -> np.ndarray:
    """Média de (data_entrega - data_pedido) por fornecedor; sem entregas cai no prazo configurado."""
    n = len(prazo_verdadeiro)
    soma, cont = np.zeros(n), np.zeros(n)
    for e in entregas:
        soma[e["fornecedor"]] += e["data_entrega"] - e["data_pedido"]
        cont[e["fornecedor"]] += 1
    return np.where(cont > 0, soma / np.maximum(cont, 1), prazo_verdadeiro)


def historico_semeado(fornecedor, item_id, estado_id, inicio: int, prazo_verdadeiro: np.ndarray, cfg) -> list:
    """Entregas dos 12 meses antes da simulação: 40 por fornecedor com produto, prazo verdadeiro com ruído.

    Sorteio com semente própria, para o estoque ideal (antes da simulação) e a simulação verem o mesmo histórico.
    """
    rng = np.random.default_rng(cfg.semente + 11)
    produtos = sorted(set(item_id)); pmap = {p: i for i, p in enumerate(produtos)}
    regioes = sorted(set(estado_id))
    forn_prod = np.zeros(len(produtos), int)
    forn_prod[[pmap[i] for i in item_id]] = fornecedor
    entregas = []
    for f in range(len(prazo_verdadeiro)):
        prods_f = np.where(forn_prod == f)[0]
        if len(prods_f) == 0:
            continue
        for _ in range(40):
            dur = max(1, int(round(prazo_verdadeiro[f] * rng.lognormal(0, 0.15))))
            ent = inicio - int(rng.integers(1, 365))
            entregas.append({"fornecedor": f, "produto": int(rng.choice(prods_f)),
                             "regiao": int(rng.integers(len(regioes))), "data_pedido": ent - dur, "data_entrega": ent})
    return entregas


def prazo_planejado(fornecedor, item_id, estado_id, inicio: int, prazo_verdadeiro: np.ndarray, cfg) -> np.ndarray:
    """Prazo médio que o comprador conhece no início da simulação (média do histórico semeado)."""
    return prazo_medio(historico_semeado(fornecedor, item_id, estado_id, inicio, prazo_verdadeiro, cfg),
                       prazo_verdadeiro)
