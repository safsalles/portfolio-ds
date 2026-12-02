import csv
from pathlib import Path

import numpy as np
import pytest

from ruptura.classificador import classificar
from ruptura.config import Config
from ruptura.estoque_ideal import curva_abc
from ruptura.exportar import exportar

CFG = Config()
ARQUIVOS = ["dim_data", "dim_loja", "dim_produto", "dim_fornecedor", "dim_causa", "fato_estoque_hoje",
            "fato_estoque_cd", "fato_pedido_compra_aberto", "fato_ruptura_diaria", "fato_ativos",
            "entregas_fornecedor", "dim_comprador", "fato_transferencia", "fato_estoque_produto"]

CABECALHOS = {
    "dim_produto": ["produto", "departamento", "categoria", "fornecedor_id", "un_caixa", "comprador_id",
                    "entrega_direta", "curva_grupo", "margem"],
    "dim_comprador": ["comprador_id", "comprador", "departamentos"],
    "dim_fornecedor": ["fornecedor_id", "fornecedor", "prazo_medio_dias", "entregas_no_historico",
                       "prazo_pagamento_dias", "curva_fornecedor"],
    "fato_estoque_hoje": ["loja", "produto", "ativo", "curva", "estoque_loja_un", "estoque_loja_cx", "ideal_cx",
                          "excedente_cx", "em_transito", "transito_idade_dias", "reposicao_aberta", "ruptura",
                          "causa_id", "subtipo", "dias_zerado", "volta_prevista", "venda_media_un", "preco",
                          "custo_un", "perda_ate_hoje", "perda_projetada", "dias_sem_venda", "ruptura_venda",
                          "faixa_ideal", "valor_custo_loja", "curva_grupo", "valor_acima_ideal", "ddv_produto"],
    "fato_transferencia": ["prioridade", "regiao", "produto", "loja_origem", "loja_destino", "caixas", "unidades",
                           "tipo", "perda_evitada"],
    "fato_estoque_produto": ["produto", "estoque_lojas_un", "estoque_cd_un", "venda_media_grupo", "ddv",
                             "valor_custo", "prazo_pagamento_dias", "vende_antes_de_pagar", "venda_90d_usd"],
    "fato_pedido_compra_aberto": ["regiao", "produto", "fornecedor_id", "data_pedido", "idade_dias", "caixas",
                                  "prazo_medio_dias", "atrasado", "tipo", "loja"],
}


def _ler(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def saida(sim, tmp_path_factory):
    res, (m5, cad, ideal) = sim
    pasta = tmp_path_factory.mktemp("saida")
    curva = curva_abc(m5, CFG.hoje)
    exportar(res, m5, cad, curva, classificar(res.estado), pasta)
    return pasta


def test_arquivos_gerados(saida):
    for a in ARQUIVOS:
        assert (saida / f"{a}.csv").exists(), a


def test_chaves_unicas(saida):
    for arq, chave in [("dim_data", ["data"]), ("dim_loja", ["loja"]), ("dim_produto", ["produto"]),
                       ("dim_fornecedor", ["fornecedor_id"]), ("dim_causa", ["causa_id"]),
                       ("fato_estoque_hoje", ["loja", "produto"]), ("fato_estoque_cd", ["regiao", "produto"])]:
        linhas = _ler(saida / f"{arq}.csv")
        chaves = [tuple(l[c] for c in chave) for l in linhas]
        assert len(chaves) == len(set(chaves)), arq


def test_integridade_referencial(saida):
    lojas = {l["loja"] for l in _ler(saida / "dim_loja.csv")}
    prods = {l["produto"] for l in _ler(saida / "dim_produto.csv")}
    forn = {l["fornecedor_id"] for l in _ler(saida / "dim_fornecedor.csv")}
    causas = {l["causa_id"] for l in _ler(saida / "dim_causa.csv")}
    datas = {l["data"] for l in _ler(saida / "dim_data.csv")}
    for l in _ler(saida / "fato_estoque_hoje.csv"):
        assert l["loja"] in lojas and l["produto"] in prods and l["causa_id"] in causas
    for l in _ler(saida / "fato_ruptura_diaria.csv"):
        assert l["loja"] in lojas and l["causa_id"] in causas and l["data"] in datas
    for l in _ler(saida / "fato_pedido_compra_aberto.csv"):
        assert l["produto"] in prods and l["fornecedor_id"] in forn
    for l in _ler(saida / "entregas_fornecedor.csv"):
        assert l["fornecedor_id"] in forn


def test_ruptura_diaria_soma_com_hoje(saida):
    hoje = _ler(saida / "dim_data.csv")[-1]["data"]
    diaria = sum(int(l["itens_zerados"]) for l in _ler(saida / "fato_ruptura_diaria.csv") if l["data"] == hoje)
    estoque = sum(1 for l in _ler(saida / "fato_estoque_hoje.csv") if l["ruptura"] == "1")
    assert diaria == estoque


def test_cabecalhos_novos(saida):
    for arq, cab in CABECALHOS.items():
        with open(saida / f"{arq}.csv", newline="", encoding="utf-8") as f:
            assert next(csv.reader(f)) == cab, arq


def test_sem_nan_nem_inf(saida):
    for p in saida.glob("*.csv"):
        for linha in _ler(p):
            assert not {"nan", "inf", "-inf"} & {v.lower() for v in linha.values()}, p.name


def test_transferencia_mesma_regiao(saida):
    regiao = {l["loja"]: l["regiao"] for l in _ler(saida / "dim_loja.csv")}
    linhas = _ler(saida / "fato_transferencia.csv")
    assert len(linhas) > 0
    for l in linhas:
        assert l["loja_origem"] != l["loja_destino"]
        assert regiao[l["loja_origem"]] == regiao[l["loja_destino"]] == l["regiao"]



def test_desbalanceamento_sem_transferencia_volta_pelo_abastecimento(sim):
    """Item zerado por desbalanceamento sem transferência sugerida não volta 'amanhã': volta pelo abastecimento."""
    from ruptura.estado import Causa
    from ruptura.indicadores import indicadores
    from ruptura.perda import volta_prevista
    res, (m5, cad, ideal) = sim
    cls = classificar(res.estado)
    ind = indicadores(res, m5, cad, curva_abc(m5, CFG.hoje), cls, CFG)
    t = res.dia_final
    compra_dia = np.where(res.po_aberta, res.po_dia, -1)
    volta_sem = volta_prevista(res.estado, cls[0], res.despacho_dia, compra_dia, res.dsd_pedido_dia, t,
                               transferir=False)
    servido = np.zeros(len(ind["zer"]), bool)
    servido[[x["destino"] for x in ind["transferencias"]]] = True
    alvo = ind["zer"] & (cls[0] == Causa.DESBALANCEAMENTO) & ~servido
    assert alvo.any()
    assert (ind["volta"][alvo] == volta_sem[alvo]).all()
    assert (ind["evitada"][alvo & (volta_sem > t + 1)] == 0).all()


def test_pedido_entrega_direta_tem_caixas(saida):
    dsd = [l for l in _ler(saida / "fato_pedido_compra_aberto.csv") if l["tipo"] == "Entrega direta"]
    assert dsd
    assert all(l["caixas"].isdigit() and int(l["caixas"]) >= 1 for l in dsd)
