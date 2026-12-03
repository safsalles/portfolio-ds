import importlib.util
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(__file__).parent.parent
spec = importlib.util.spec_from_file_location("figuras", RAIZ / "scripts" / "gerar_figuras.py")
figuras = importlib.util.module_from_spec(spec)
spec.loader.exec_module(figuras)

SVG = "{http://www.w3.org/2000/svg}"


def _textos(svg):
    return [t.text for t in ET.fromstring(svg).iter(f"{SVG}text")]


def test_destino_completa_os_60_com_sem_foto():
    dados = figuras.ler(RAIZ / "resultados" / "testes.csv")
    assert figuras.destino(dados["Supermercado"]) == [44, 4, 3, 9]
    assert figuras.destino(dados["Todos os medicamentos"]) == [6, 0, 27, 27]
    for base in dados.values():
        assert sum(figuras.destino(base)) == 60


def test_barras_do_destino_sao_proporcionais():
    dados = {"X": {"alta": (30, 0, 0), "media": (0, 0, 0)}}
    svg = ET.fromstring(figuras.svg_destino(dados))
    larguras = [float(r.get("width")) for r in svg.iter(f"{SVG}rect")
                if r.get("class") == "barra"]
    assert len(larguras) == 2   # certa e sem foto; categoria zerada não desenha
    assert abs(larguras[0] - larguras[1]) < 0.01


def test_acerto_mostra_percentual_e_contagem():
    dados = figuras.ler(RAIZ / "resultados" / "testes.csv")
    textos = _textos(figuras.svg_acerto(dados))
    assert "86% (36 de 42)" in textos
    assert "10% (2 de 21)" in textos


def test_versao_em_ingles_traduz_textos_e_nomes_das_bases():
    dados = figuras.ler(RAIZ / "resultados" / "testes.csv")
    acerto = _textos(figuras.FIGURAS["acerto.en.svg"](dados))
    destino = _textos(figuras.FIGURAS["destino.en.svg"](dados))
    assert "86% (36 of 42)" in acerto and "High confidence" in acerto
    assert "Right photo" in destino and "No accepted photo" in destino
    for portugues in ("Foto certa", "Supermercado", "Cosméticos", "Confiança alta"):
        assert portugues not in acerto + destino


def test_figuras_publicadas_estao_em_dia():
    dados = figuras.ler(RAIZ / "resultados" / "testes.csv")
    for nome, gerar in figuras.FIGURAS.items():
        assert (RAIZ / "docs" / nome).read_text(encoding="utf-8") == gerar(dados)
