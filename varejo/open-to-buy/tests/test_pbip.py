import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import gerar_pbip as g  # noqa: E402

PALETA = {"#111111", "#FFFFFF", "#E3DFDB", "#C9C5C1", "#8A8683", "#4A4745", "#D62828"}


def _refs(obj, achados=None):
    achados = [] if achados is None else achados
    if isinstance(obj, dict):
        if "Property" in obj and "Expression" in obj and "SourceRef" in obj["Expression"]:
            ent = obj["Expression"]["SourceRef"].get("Entity")
            if ent:
                achados.append((ent, obj["Property"]))
        for v in obj.values():
            _refs(v, achados)
    elif isinstance(obj, list):
        for v in obj:
            _refs(v, achados)
    return achados


def _campos_do_modelo():
    campos = set()
    for nome, t in g.TABELAS.items():
        campos |= {(nome, c) for c, _ in t["cols"]} | {(nome, m[0]) for m in t["medidas"]}
    return campos


def test_todo_campo_usado_pelos_visuais_existe_no_modelo():
    modelo = _campos_do_modelo()
    faltam = {r for f in g.PAGINAS for v in f().visuais for r in _refs(v)} - modelo
    assert not faltam, faltam


def test_pct_usado_e_divisao_segura_e_estouro_fica_vermelho():
    meds = {m[0]: m[1] for t in g.TABELAS.values() for m in t["medidas"]}
    assert meds["Pct usado"].startswith("DIVIDE")
    assert '"#D62828"' in meds["Cor do saldo"] and "< 0" in meds["Cor do saldo"]


def test_medida_nao_repete_nome_de_coluna():
    """O Power BI ignora maiúsculas: medida e coluna com o mesmo nome fazem o modelo não abrir."""
    for nome, t in g.TABELAS.items():
        assert not {m[0].lower() for m in t["medidas"]} & {c.lower() for c, _ in t["cols"]}, nome


def test_paleta_fontes_e_tamanho_minimo_do_texto():
    for f in g.PAGINAS:
        txt = json.dumps(f().visuais)
        assert set(h.upper() for h in re.findall(r"#[0-9A-Fa-f]{6}", txt)) <= PALETA
        assert "Segoe" not in txt
        assert min([float(n) for n in re.findall(r'"fontSize": (?:\{"expr": \{"Literal": \{"Value": )?"(\d+)(?:pt|D)"', txt)]) >= 12


def test_vermelho_fixo_so_no_que_passou_do_orcamento():
    for v in g.pagina_categoria().visuais:
        if "#D62828" in json.dumps(v) and v["visual"]["visualType"] not in ("pageNavigator", "textbox"):
            assert "Acima do orçamento" in json.dumps(v, ensure_ascii=False)


def test_visuais_cabem_na_pagina():
    for f in g.PAGINAS:
        for v in f().visuais:
            q = v["position"]
            assert q["x"] >= 0 and q["x"] + q["width"] <= 1920 and q["y"] + q["height"] <= 1080, v["name"]


def test_aviso_de_pedidos_ficticios_no_rodape():
    txt = json.dumps(g.pagina_categoria().visuais, ensure_ascii=False)
    assert "pedidos fictícios" in txt and "Comprado (fictício)" in txt


def test_formato_entre_aspas_sai_escapado_no_tmdl():
    assert g.texto_tmdl('"US$ "#,0," mil"') == '"""US$ ""#,0,"" mil"""'
    assert g.texto_tmdl("#,0") == "#,0"


def test_combinacao_usa_a_mesma_escala_nos_dois_eixos():
    """Barra e linha em escalas diferentes fazem o previsto parecer maior que o real sem ser."""
    combos = [v["visual"] for f in g.PAGINAS for v in f().visuais if "ComboChart" in v["visual"]["visualType"]]
    assert combos
    for v in combos:
        e = v["objects"]["valueAxis"][0]["properties"]
        assert e["end"] == e["secEnd"] and e["start"] == e["secStart"]


def test_cada_categoria_tem_sua_funcao_de_acesso(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "SM", tmp_path)
    g.gerar_modelo()
    modelo = (tmp_path / "definition" / "model.tmdl").read_text(encoding="utf-8")
    for c in ("FOODS", "HOBBIES", "HOUSEHOLD"):
        txt = (tmp_path / "definition" / "roles" / f"{c}.tmdl").read_text(encoding="utf-8")
        assert f'dim_departamento[cat_id] = "{c}"' in txt and f"ref role {c}" in modelo


def test_paginas_na_ordem_do_desenho_e_nomes_de_visual_unicos():
    ps = [f() for f in g.PAGINAS]
    assert [p.nome for p in ps] == ["Resumo", "Categoria", "Cenários", "Confiança", "Métodos"]
    for p in ps:
        nomes = [v["name"] for v in p.visuais]
        assert len(nomes) == len(set(nomes)), p.nome


def test_medida_citada_em_dax_existe():
    """Um [Nome] sem tabela na frente tem de ser uma medida do modelo."""
    medidas = {m[0] for t in g.TABELAS.values() for m in t["medidas"]}
    for t in g.TABELAS.values():
        for nome, dax, fmt, _ in t["medidas"]:
            for ref in re.findall(r"(?<![\w])\[([^\]]+)\]", dax + (fmt if fmt and fmt.startswith("=") else "")):
                assert ref in medidas, (nome, ref)


def test_formato_dinamico_nao_repete_o_sinal_de_menos():
    """O Power BI já escreve o "-" do valor negativo; se o texto também trouxer, sai "--63"."""
    fmts = {m[0]: m[2] for t in g.TABELAS.values() for m in t["medidas"]}
    for nome in ("Saldo a comprar", "Mudança na margem", "Mudança na compra"):
        assert "ABS" in fmts[nome] and '"-"' not in fmts[nome], nome
