"""Exporta o modelo estrela (CSV) que o Power BI consome."""
import csv
from pathlib import Path

import numpy as np

from .config import Config
from .fornecedores import prazo_medio
from .indicadores import indicadores

CAUSAS = {0: ("Sem ruptura", "Sem ruptura"), 1: ("Compra", "Compras"), 2: ("Supply", "Supply"),
          3: ("Logística", "Logística"), 4: ("Fornecedor", "Fornecedor"), 5: ("Desbalanceamento", "Supply")}
SUBTIPOS = {0: "", 1: "Sem pedido", 2: "Pedido tardio", 3: "Trânsito demorado", 4: "Sem despacho", 5: "Entrega atrasada"}
REGIOES = {"CA": "Califórnia", "TX": "Texas", "WI": "Wisconsin"}
ESTADO_MAPA = {"CA": "California", "TX": "Texas", "WI": "Wisconsin"}
COMPRADORES = {1: "FOODS_3", 2: "FOODS_1, FOODS_2", 3: "HOUSEHOLD_1, HOUSEHOLD_2", 4: "HOBBIES_1, HOBBIES_2"}
DIAS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]


def _gravar(pasta: Path, nome: str, cabecalho: list, linhas) -> None:
    with open(pasta / f"{nome}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cabecalho)
        w.writerows(linhas)


def _r(x, n=2):
    """Número para o CSV: arredondado; vazio se NaN."""
    return "" if x is None or np.isnan(x) else round(float(x), n)


def exportar(res, d, cad, curva, cls, saida: Path, cfg: Config = Config()) -> dict:
    """Grava os CSV e devolve os indicadores por item (usados também no resumo)."""
    ind = indicadores(res, d, cad, curva, cls, cfg)
    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    e = res.estado
    causa, sub = cls
    base = d.datas[0]

    def data(col):
        return str(base + np.timedelta64(int(col), "D"))

    # dimensões
    dias = sorted(set(int(x) for x in res.historico[:, 0]))
    _gravar(saida, "dim_data", ["data", "dia_semana_num", "dia_semana", "eh_hoje"],
            [(data(c), (int(d.datas[c].astype("datetime64[D]").astype(np.int64)) + 3) % 7,
              DIAS[(int(d.datas[c].astype("datetime64[D]").astype(np.int64)) + 3) % 7],
              int(c == res.dia_final)) for c in dias])
    lojas_estado = {}
    for l, est in zip(d.loja_id, d.estado_id):
        lojas_estado[l] = est
    _gravar(saida, "dim_loja", ["loja", "regiao", "regiao_nome", "estado_mapa", "cd", "prazo_cd_loja_dias"],
            [(l, lojas_estado[l], REGIOES.get(lojas_estado[l], lojas_estado[l]),
              ESTADO_MAPA.get(lojas_estado[l], lojas_estado[l]),
              f"CD {REGIOES.get(lojas_estado[l], lojas_estado[l])}", cad.lt_loja[l]) for l in res.lojas])
    prod_info = {}
    cg = ind["curva_grupo"]
    for i, (item, dept, cat, fn, uc) in enumerate(zip(d.item_id, d.dept_id, d.cat_id, cad.fornecedor, cad.un_caixa)):
        prod_info.setdefault(item, (dept, cat, int(fn), int(uc), int(cad.comprador[i]), int(cad.dsd[i]), cg[item],
                                    float(cad.margem[i])))
    _gravar(saida, "dim_produto", ["produto", "departamento", "categoria", "fornecedor_id", "un_caixa",
                                   "comprador_id", "entrega_direta", "curva_grupo", "margem"],
            [(p, *prod_info[p]) for p in res.produtos])
    _gravar(saida, "dim_comprador", ["comprador_id", "comprador", "departamentos"],
            [(k, f"Comprador {k}", v) for k, v in COMPRADORES.items()])
    pm = prazo_medio(res.entregas, cad.prazo_verdadeiro)
    n_ent = np.bincount([x["fornecedor"] for x in res.entregas], minlength=len(pm))
    _gravar(saida, "dim_fornecedor", ["fornecedor_id", "fornecedor", "prazo_medio_dias", "entregas_no_historico",
                                      "prazo_pagamento_dias", "curva_fornecedor"],
            [(f, f"Fornecedor {f + 1:02d}", round(float(pm[f]), 2), int(n_ent[f]), int(cad.prazo_pagamento[f]),
              ind["curva_fornecedor"][f]) for f in range(len(pm))])
    _gravar(saida, "dim_causa", ["causa_id", "causa", "dono"], [(k, v[0], v[1]) for k, v in CAUSAS.items()])

    # fatos do dia
    zer = e.ativo & (e.estoque_loja_un == 0)
    est_cx = e.estoque_loja_un // e.un_caixa
    linhas = []
    for s in range(len(e.estoque_loja_un)):
        linhas.append((d.loja_id[s], d.item_id[s], int(e.ativo[s]), curva[s], int(e.estoque_loja_un[s]),
                       int(est_cx[s]), int(e.ideal_cx[s]), int(est_cx[s] - e.ideal_cx[s]),
                       int(e.transito_idade[s] >= 0), int(e.transito_idade[s]),
                       int(e.reposicao_aberta[s]), int(zer[s]), int(causa[s]) if zer[s] else 0,
                       SUBTIPOS[int(sub[s])] if zer[s] else "",
                       int(ind["dias_zerado"][s]), data(ind["volta"][s]) if zer[s] else "",
                       _r(ind["media"][s], 3), _r(ind["preco"][s]), _r(ind["custo_un"][s]),
                       _r(ind["perda_ate_hoje"][s]), _r(ind["perda_projetada"][s]),
                       int(ind["dias_sem_venda"][s]) if e.estoque_loja_un[s] > 0 else 0, int(ind["ruptura_venda"][s]),
                       ind["faixa"][s], _r(ind["valor_custo_loja"][s]), cg[d.item_id[s]],
                       _r(ind["valor_acima"][s]), _r(ind["ddv_p"][res.produto[s]], 1)))
    _gravar(saida, "fato_estoque_hoje",
            ["loja", "produto", "ativo", "curva", "estoque_loja_un", "estoque_loja_cx", "ideal_cx", "excedente_cx",
             "em_transito", "transito_idade_dias", "reposicao_aberta", "ruptura", "causa_id", "subtipo",
             "dias_zerado", "volta_prevista", "venda_media_un", "preco", "custo_un", "perda_ate_hoje",
             "perda_projetada", "dias_sem_venda", "ruptura_venda", "faixa_ideal", "valor_custo_loja", "curva_grupo",
             "valor_acima_ideal", "ddv_produto"],
            linhas)
    R, P = e.estoque_cd_un.shape
    uc_prod = np.zeros(P, int); uc_prod[res.produto] = cad.un_caixa
    _gravar(saida, "fato_estoque_cd", ["regiao", "produto", "estoque_cd_un", "estoque_cd_cx"],
            [(res.regioes[r], res.produtos[p], int(e.estoque_cd_un[r, p]), int(e.estoque_cd_un[r, p] // uc_prod[p]))
             for r in range(R) for p in range(P)])
    forn_prod = np.zeros(P, int); forn_prod[res.produto] = cad.fornecedor
    pedidos = []
    for r in range(R):
        for p in np.where(res.po_aberta[r])[0]:
            idade = res.dia_final - int(res.po_dia[r, p])
            pedidos.append((res.regioes[r], res.produtos[p], int(forn_prod[p]), data(res.po_dia[r, p]), idade,
                            int(res.po_qtd_un[r, p] // uc_prod[p]), round(float(pm[forn_prod[p]]), 2),
                            int(idade > pm[forn_prod[p]]), "CD", ""))
    for s_ in np.where(res.dsd_pedido_dia >= 0)[0]:
        f = int(cad.fornecedor[s_])
        idade = res.dia_final - int(res.dsd_pedido_dia[s_])
        pedidos.append((res.regioes[res.regiao[s_]], d.item_id[s_], f, data(res.dsd_pedido_dia[s_]), idade,
                        int(res.dsd_pedido_un[s_] // cad.un_caixa[s_]),
                        round(float(pm[f]), 2), int(idade > pm[f]), "Entrega direta", d.loja_id[s_]))
    _gravar(saida, "fato_pedido_compra_aberto",
            ["regiao", "produto", "fornecedor_id", "data_pedido", "idade_dias", "caixas", "prazo_medio_dias",
             "atrasado", "tipo", "loja"], pedidos)
    _gravar(saida, "fato_transferencia",
            ["prioridade", "regiao", "produto", "loja_origem", "loja_destino", "caixas", "unidades", "tipo",
             "perda_evitada"],
            [(x["prioridade"], res.regioes[x["regiao"]], res.produtos[x["produto"]], d.loja_id[x["origem"]],
              d.loja_id[x["destino"]], x["caixas"], x["unidades"], x["tipo"], _r(x["perda_evitada"]))
             for x in ind["transferencias"]])
    ddv_p, pag = ind["ddv_p"], ind["pagamento_p"]
    _gravar(saida, "fato_estoque_produto",
            ["produto", "estoque_lojas_un", "estoque_cd_un", "venda_media_grupo", "ddv", "valor_custo",
             "prazo_pagamento_dias", "vende_antes_de_pagar", "venda_90d_usd"],
            [(res.produtos[p], int(ind["est_lojas_p"][p]), int(ind["est_cd_p"][p]), _r(ind["venda_grupo_p"][p], 3),
              _r(ddv_p[p], 1), _r(ind["valor_custo_p"][p]), int(pag[p]),
              "" if np.isnan(ddv_p[p]) else int(ddv_p[p] < pag[p]), _r(ind["venda_90d_p"][p])) for p in range(P)])

    # histórico diário de ruptura (por loja x produto) e itens ativos (estáticos)
    h = res.historico
    _gravar(saida, "fato_ruptura_diaria", ["data", "loja", "categoria", "causa_id", "itens_zerados"],
            [(data(r[0]), res.lojas[r[1]], res.categorias[r[2]], int(r[3]), int(r[5])) for r in h])
    ativos = {}
    for l, c, a in zip(res.loja_idx, res.cat_idx, e.ativo):
        ativos[(l, c)] = ativos.get((l, c), 0) + int(a)
    _gravar(saida, "fato_ativos", ["loja", "categoria", "itens_ativos"],
            [(res.lojas[l], res.categorias[c], n) for (l, c), n in sorted(ativos.items())])
    _gravar(saida, "entregas_fornecedor", ["fornecedor_id", "produto", "regiao", "data_pedido", "data_entrega",
                                           "prazo_dias"],
            [(x["fornecedor"], res.produtos[x["produto"]], res.regioes[x["regiao"]], data(x["data_pedido"]),
              data(x["data_entrega"]), x["data_entrega"] - x["data_pedido"]) for x in res.entregas])
    return ind
