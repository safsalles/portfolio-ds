import csv
import json
from pathlib import Path

import pytest

import gerar_pbip as g

DADOS = Path(__file__).resolve().parents[1] / "powerbi" / "dados"


@pytest.mark.skipif(not (DADOS / "dim_data.csv").exists(), reason="CSV não gerados")
def test_colunas_do_modelo_existem_nos_csv():
    for nome, t in g.TABELAS.items():
        with open(DADOS / t["csv"], encoding="utf-8") as f:
            cab = next(csv.reader(f))
        assert [c for c, _ in t["cols"]] == cab, nome


def test_relacoes_apontam_para_colunas_do_modelo():
    for de, cde, para, cpara in g.RELACOES:
        assert cde in [c for c, _ in g.TABELAS[de]["cols"]], (de, cde)
        assert cpara in [c for c, _ in g.TABELAS[para]["cols"]], (para, cpara)


def test_campos_dos_visuais_existem_no_modelo():
    medidas = {m[0] for t in g.TABELAS.values() for m in t["medidas"]}
    colunas = {(n, c) for n, t in g.TABELAS.items() for c, _ in t["cols"]}

    def campos(o):
        if isinstance(o, dict):
            for k in ("Column", "Measure"):
                if k in o and "Property" in o[k] and "Entity" in o[k]["Expression"]["SourceRef"]:
                    yield k, o[k]["Expression"]["SourceRef"]["Entity"], o[k]["Property"]
            for v in o.values():
                yield from campos(v)
        elif isinstance(o, list):
            for v in o:
                yield from campos(v)

    for p in g.paginas():
        for v in p.visuais:
            for tipo, ent, prop in campos(v):
                if tipo == "Measure":
                    assert prop in medidas, (p.nome, prop)
                else:
                    assert (ent, prop) in colunas, (p.nome, ent, prop)
            json.dumps(v)  # serializável


def _destino(v):
    return v["visual"]["visualContainerObjects"]["visualLink"][0]["properties"]["navigationSection"]["expr"]["Literal"]["Value"].strip("'")


def test_nove_paginas_em_ordem_e_proximo_encadeado():
    ps = g.paginas()
    ids = ["p0inicio", "p1visaogeral", "p2area", "p3perda", "p4desbal", "p5estoque", "p6lojas", "p7fornecedores",
           "p8detalhe"]
    assert [p.pid for p in ps] == ids
    for k, p in enumerate(ps):
        botoes = [v for v in p.visuais if v["visual"]["visualType"] == "actionButton"]
        destinos = {_destino(v) for v in botoes}
        assert ids[(k + 1) % len(ids)] in destinos, p.pid
        assert "p0inicio" in destinos, p.pid        # logo


def test_inicio_tem_botao_para_cada_pagina():
    inicio = g.paginas()[0]
    destinos = {_destino(v) for v in inicio.visuais if v["visual"]["visualType"] == "actionButton"}
    assert {p.pid for p in g.paginas()[1:]} <= destinos


def test_perda_empilha_perdido_e_a_perder():
    p3 = [p for p in g.paginas() if p.pid == "p3perda"][0]
    empilhados = [v for v in p3.visuais if v["visual"]["visualType"] in ("barChart", "columnChart")]
    assert len(empilhados) == 3
    for v in empilhados:
        props = [x["field"]["Measure"]["Property"] for x in v["visual"]["query"]["queryState"]["Y"]["projections"]]
        assert props == ["Perda até hoje", "Perda projetada"]



def _visual(pid, sufixo):
    p = [p for p in g.paginas() if p.pid == pid][0]
    return [v for v in p.visuais if v["name"].endswith(sufixo)][0]


def test_ajustes_finais_do_painel():
    """Venda diária só de ativos, matriz com ruptura e perda, DDV por departamento e na tabela, Sim/Não."""
    dax = {m[0]: m[1] for m in g.TABELAS["fato_estoque_hoje"]["medidas"]}
    assert "fato_estoque_hoje[ativo] = 1" in dax["Venda diária (US$)"]
    prod = g.tmdl_tabela("dim_produto", g.TABELAS["dim_produto"])
    assert r'formatString: \S\i\m;\S\i\m;\N\ã\o' in prod.split("column entrega_direta")[1].split("column")[0]
    mat = _visual("p7fornecedores", "mat")
    assert len(mat["visual"]["query"]["queryState"]["Values"]["projections"]) == 2
    ddv = _visual("p5estoque", "ddv")
    assert ddv["visual"]["query"]["queryState"]["Category"]["projections"][0]["field"]["Column"]["Property"] == "departamento"
    assert "ddv_produto" in json.dumps(_visual("p8detalhe", "det"))
    nota = json.dumps(_visual("p0inicio", "tnu"), ensure_ascii=False)
    assert "à parte" in nota
