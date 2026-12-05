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



PADRAO = Path(__file__).resolve().parents[3] / "auxiliar" / "padrao-paineis" / "PADRAO.md"


def _paleta():
    import re
    secao = PADRAO.read_text(encoding="utf-8").split("## Paleta")[1].split("\n## ")[0]
    return {h.upper() for h in re.findall(r"#[0-9A-Fa-f]{6}", secao)}


def _texto_todo():
    """Todos os visuais e o modelo (medidas de cor) como texto."""
    vis = json.dumps([v for p in g.paginas() for v in p.visuais], ensure_ascii=False)
    med = json.dumps([m for t in g.TABELAS.values() for m in t["medidas"]], ensure_ascii=False)
    return vis + med


def test_padrao_visual_fontes_e_cores():
    import re
    txt = _texto_todo()
    assert "Segoe" not in txt
    fora = {h.upper() for h in re.findall(r"#[0-9A-Fa-f]{6}", txt)} - _paleta()
    assert not fora, fora


def test_padrao_visual_sem_caixas_e_linha_reta():
    for p in g.paginas():
        for v in p.visuais:
            vco = v["visual"].get("visualContainerObjects", {})
            for item in vco.get("dropShadow", []):
                assert item["properties"].get("show") != lit_true(), (p.pid, v["name"], "sombra")
            for item in vco.get("background", []):   # fundo só branco (cartão), preto (topo, números) ou o fio
                if item["properties"].get("show") == lit_true():
                    assert item["properties"]["color"] in [g.cor(c) for c in ("#FFFFFF", "#111111", "#E3DFDB")], \
                        (p.pid, v["name"])
            for item in vco.get("border", []):       # borda só para arredondar: mesma cor do fundo, invisível
                if item["properties"].get("show") == lit_true():
                    assert item["properties"]["color"] == _fundo(v), (p.pid, v["name"])
            if v["visual"]["visualType"] == "lineChart":
                estilo = v["visual"]["objects"]["lineStyles"][0]["properties"]
                assert estilo["lineChartType"] == g.lit("'linear'"), (p.pid, v["name"])


def lit_true():
    return g.lit("true")


def test_relatorio_usa_tema_do_padrao():
    rep = json.dumps(g.report_json())
    assert "tema-vasco.json" in rep and "VascoMercados.json" not in rep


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


def _fundo(v):
    for item in v["visual"].get("visualContainerObjects", {}).get("background", []):
        if item["properties"].get("show") == g.lit("true"):
            return item["properties"]["color"]


def _raio(v):
    for item in v["visual"].get("visualContainerObjects", {}).get("border", []):
        return item["properties"].get("radius")


def test_visual_a_cartoes_arredondados_e_numeros_em_preto():
    """Amostra A da rodada 3 (Sérgio): cartões brancos arredondados; a linha de números num cartão preto."""
    paginas_com_numeros = {"p0inicio", "p1visaogeral", "p3perda", "p4desbal", "p5estoque"}
    for p in g.paginas():
        pretos = [v for v in p.visuais if _fundo(v) == g.cor("#111111") and v["position"]["y"] > 0]
        assert (len(pretos) == 1) == (p.pid in paginas_com_numeros), (p.pid, [v["name"] for v in pretos])
        for v in pretos:
            assert _raio(v) == g.lit(f"{g.RAIO}D"), p.pid
        for v in p.visuais:
            if _fundo(v) == g.cor("#FFFFFF"):
                assert _raio(v) == g.lit(f"{g.RAIO}D"), (p.pid, v["name"])   # todo cartão branco arredondado


def test_visual_b_topo_escuro_e_blocos_brancos():
    """Topo escuro, fundo cinza quente, seções em cartões brancos sem borda visível."""
    for p in g.paginas():
        topo = [v for v in p.visuais if _fundo(v) == g.cor("#111111") and v["position"]["y"] == 0]
        assert len(topo) == 1 and topo[0]["position"]["width"] == 1920, p.pid
        nav = [v for v in p.visuais if v["visual"]["visualType"] == "pageNavigator"][0]
        assert "#FFFFFF" in json.dumps(nav), p.pid               # menu claro sobre o topo escuro
        z_conteudo = min(v["position"]["z"] for v in p.visuais if _fundo(v) is None)
        for v in p.visuais:
            if _fundo(v) in (g.cor("#111111"),) or (v["name"].find("bloco") >= 0):
                assert v["position"]["z"] < z_conteudo, (p.pid, v["name"])   # faixa e blocos ficam atrás
            titulo_ = v["visual"].get("visualContainerObjects", {}).get("title", [{}])[0].get("properties", {})
            if titulo_.get("show") == g.lit("true") and v["visual"]["visualType"] != "textbox":
                assert _fundo(v) == g.cor("#FFFFFF"), (p.pid, v["name"])     # visual com título = bloco branco
    tema = json.loads((g.PADRAO / "powerbi" / g.TEMA).read_text(encoding="utf-8"))
    assert tema["visualStyles"]["page"]["*"]["background"][0]["color"]["solid"]["color"] == "#E3DFDB"


def test_topo_sem_banner_e_proximo_discreto():
    for p in g.paginas():
        txt = json.dumps(p.visuais, ensure_ascii=False)
        assert "banner-vasco-mercados.png" not in txt, p.pid
        prox = [v for v in p.visuais if v["visual"]["visualType"] == "actionButton" and "Próximo" in json.dumps(v, ensure_ascii=False)][0]
        fill = prox["visual"]["objects"]["fill"][0]["properties"]
        assert fill["show"] == g.lit("false"), p.pid             # "Próximo" sem fundo vermelho
    assert "banner-vasco-mercados.png" not in json.dumps(g.report_json())


def test_inicio_sem_icones_botoes_cheios_e_um_destaque():
    inicio = g.paginas()[0]
    txt = json.dumps(inicio.visuais, ensure_ascii=False)
    assert "icone-" not in txt and all("icone-" not in a for a in g.IMAGENS)
    for v in inicio.visuais:
        if v["visual"]["visualType"] == "actionButton":
            for f in v["visual"]["objects"].get("fill", []):
                assert f["properties"]["show"] == g.lit("false"), v["name"]
    vermelhos = [v for v in inicio.visuais if v["visual"]["visualType"] == "card" and "#D62828" in json.dumps(v)]
    assert len(vermelhos) == 1


def test_no_maximo_um_destaque_vermelho_por_pagina():
    for p in g.paginas():
        vermelhos = [v["name"] for v in p.visuais
                     if v["visual"]["visualType"] != "pageNavigator" and "#D62828" in json.dumps(v)]
        assert len(vermelhos) <= 1, (p.pid, vermelhos)
