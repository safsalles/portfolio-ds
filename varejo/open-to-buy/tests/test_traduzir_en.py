import csv
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import gerar_pbip as g  # noqa: E402
import traduzir_en as t  # noqa: E402


@pytest.fixture(scope="module")
def en(tmp_path_factory):
    """Gera o português e o inglês do zero numa pasta temporária: o teste não depende do que está gravado."""
    with pytest.MonkeyPatch.context() as mp:
        pt, saida = tmp_path_factory.mktemp("pt"), tmp_path_factory.mktemp("en") / "powerbi-en"
        mp.setattr(g, "PBI", pt)
        mp.setattr(g, "SM", pt / f"{g.NOME}.SemanticModel")
        mp.setattr(g, "RP", pt / f"{g.NOME}.Report")
        mp.setattr(t, "ORIGEM", pt)
        mp.setattr(t, "DESTINO", saida)
        mp.setattr(sys, "argv", ["traduzir_en.py", "--publicar"])
        g.main()
        t.main()
        yield saida


def _textos(pasta):
    return {f: f.read_text(encoding="utf-8") for f in pasta.rglob("*")
            if f.suffix in (".json", ".tmdl", ".csv") and "StaticResources" not in f.parts}


def test_nada_ficou_em_portugues(en):
    for f, txt in _textos(en).items():
        assert not re.findall(r"\w*[áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ]\w*", txt), f
        assert "US$" not in txt and "pt-BR" not in txt, f


def test_toda_medida_tem_traducao_e_nome_unico():
    medidas = [m[0] for tab in g.TABELAS.values() for m in tab["medidas"]]
    assert set(medidas) == set(t.MEDIDAS)
    assert len({n.lower() for n in t.NOMES.values()}) == len(medidas)


def test_todo_campo_usado_pelos_visuais_existe_no_modelo_em_ingles(en):
    campos = {(nome, c) for nome, tab in g.TABELAS.items() for c, _ in tab["cols"]}
    campos |= {(nome, t.NOMES[m[0]]) for nome, tab in g.TABELAS.items() for m in tab["medidas"]}
    usados = set()

    def andar(o):
        if isinstance(o, dict):
            ent = o.get("Expression", {}).get("SourceRef", {}).get("Entity") if isinstance(o.get("Expression"), dict) else None
            if "Property" in o and ent:
                usados.add((ent, o["Property"]))
            if "queryRef" in o:
                usados.add(tuple(o["queryRef"].split(".", 1)))
            for v in o.values():
                andar(v)
        elif isinstance(o, list):
            for v in o:
                andar(v)

    for f in en.rglob("visual.json"):
        andar(json.loads(f.read_text(encoding="utf-8")))
    assert usados and usados <= campos, usados - campos


def test_valor_marcado_nos_botoes_existe_nos_dados_em_ingles(en):
    """Um valor marcado que não está nos dados deixa a página inteira vazia, sem erro nenhum."""
    valores = {v for f in (en / "dados").glob("*.csv") for l in csv.reader(f.open(encoding="utf-8")) for v in l}
    marcados = set()
    for f in en.rglob("visual.json"):
        marcados |= set(re.findall(r'"Value": "\'([^\']*)\'"', json.dumps(_condicoes(json.loads(f.read_text(encoding="utf-8"))), ensure_ascii=False)))
    assert {"Jun", "Main", "Current", "+10%"} <= marcados and marcados <= valores


def _condicoes(o):
    if isinstance(o, dict):
        return [o["Where"]] if "Where" in o else [c for v in o.values() for c in _condicoes(v)]
    return [c for v in o for c in _condicoes(v)] if isinstance(o, list) else []


def test_numeros_dos_dados_sao_os_mesmos(en):
    for nome, tab in g.TABELAS.items():
        ler = lambda p: list(csv.DictReader(p.open(encoding="utf-8")))
        a, b = ler(t.RAIZ / "data" / tab["csv"]), ler(en / "dados" / tab["csv"])
        cols = [c for c, k in tab["cols"] if k != g.T]
        assert [[l[c] for c in cols] for l in a] == [[l[c] for c in cols] for l in b], nome


def test_texto_sem_traducao_para_o_script():
    with pytest.raises(KeyError):
        t.texto("Frase nova")
    with pytest.raises(KeyError):
        t.traduz_dax('IF ( 1, "Frase nova" )')


def test_paginas_e_localidade(en):
    rel = en / f"{g.NOME}.Report" / "definition"
    assert json.loads((rel / "report.json").read_text(encoding="utf-8"))["settings"]["locale"] == "en-US"
    nomes = {json.loads(f.read_text(encoding="utf-8"))["displayName"] for f in rel.glob("pages/*/page.json")}
    assert nomes == {"Summary", "Category", "Scenarios", "Accuracy", "Methods"}
    assert "C:\\path\\to\\" in (en / f"{g.NOME}.SemanticModel" / "definition" / "expressions.tmdl").read_text(encoding="utf-8")
