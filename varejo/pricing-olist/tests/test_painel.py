"""Conferências do painel (arquivos PBIR/TMDL do projeto Power BI) e dos textos que o descrevem."""
import json
import re
from pathlib import Path

PROJ = Path(__file__).resolve().parent.parent
REP = PROJ / "powerbi" / "pbip" / "pricing-olist.Report" / "definition"
MODELO = PROJ / "powerbi" / "pbip" / "pricing-olist.SemanticModel" / "definition" / "tables"
INICIO = REP / "pages" / "d5a0000000000000p000" / "visuals"


def _visual(pasta):
    return json.loads((INICIO / pasta / "visual.json").read_text(encoding="utf-8"))


def _medida_cor(visual):
    fill = visual["visual"]["objects"]["dataPoint"][0]["properties"]["fill"]
    return fill["solid"]["color"]["expr"]["Measure"]["Property"]


def test_botoes_levam_a_paginas_que_existem():
    ordem = json.loads((REP / "pages" / "pages.json").read_text(encoding="utf-8"))["pageOrder"]
    for f in (REP / "pages").glob("*/visuals/*/visual.json"):
        v = json.loads(f.read_text(encoding="utf-8"))
        for link in v["visual"].get("visualContainerObjects", {}).get("visualLink", []):
            destino = link["properties"]["navigationSection"]["expr"]["Literal"]["Value"].strip("'")
            assert destino in ordem, f"{f} aponta para página inexistente {destino}"


def test_pontos_sem_evidencia_da_inicio_sao_cinza_escuro():
    # cinza claro (#BDBDBD) só com rótulo; os pontos da Início não têm rótulo, então usam #6C757D
    medida = _medida_cor(_visual("in2p3grafico00000000"))
    tmdl = (MODELO / "elasticidades.tmdl").read_text(encoding="utf-8")
    definicao = re.search(rf"measure '{medida}' = (.+)", tmdl).group(1)
    assert "#6C757D" in definicao and "#BDBDBD" not in definicao


def test_rotulo_do_grupo_cabe_no_mini_grafico():
    eixo = _visual("in2p2grafico00000000")["visual"]["objects"]["categoryAxis"][0]["properties"]
    assert float(eixo["maxMarginFactor"]["expr"]["Literal"]["Value"].rstrip("D")) >= 55


def test_readme_da_raiz_diz_seis_paginas():
    pt = (PROJ.parents[1] / "README.md").read_text(encoding="utf-8")
    en = (PROJ.parents[1] / "README.en.md").read_text(encoding="utf-8")
    assert "painel Power BI de 6 páginas" in pt and "5 páginas" not in pt
    assert "6-page Power BI dashboard" in en and "5-page" not in en


def test_medidas_dax_sem_definicao_repetida():
    dax = (PROJ / "powerquery" / "medidas.dax").read_text(encoding="utf-8")
    nomes = re.findall(r"^([^\s/-][^=\n]*?) = ", dax, flags=re.M)
    repetidos = {n for n in nomes if nomes.count(n) > 1}
    assert not repetidos, repetidos
