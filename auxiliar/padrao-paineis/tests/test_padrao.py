"""Confere que PADRAO.md, o tema Power BI e a paleta do Tableau estão de acordo."""
import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
PADRAO = RAIZ / "PADRAO.md"
TEMA = RAIZ / "powerbi" / "tema-vasco.json"
TPS = RAIZ / "tableau" / "paleta-vasco.tps"
HEX = re.compile(r"#[0-9A-Fa-f]{6}\b")
FONTES = {"Georgia", "Trebuchet MS"}


def _secao(texto, titulo):
    m = re.search(rf"^## {re.escape(titulo)}\s*$(.*?)(?=^## |\Z)", texto, re.S | re.M)
    assert m, f"seção '## {titulo}' ausente em PADRAO.md"
    return m.group(1)


def _paleta():
    linhas = _secao(PADRAO.read_text(encoding="utf-8"), "Paleta").splitlines()
    cores = {}
    for l in linhas:
        cel = [c.strip().strip("`") for c in l.strip().strip("|").split("|")]
        if len(cel) >= 2 and re.fullmatch(r"#[0-9A-F]{6}", cel[1]):
            cores[cel[0]] = cel[1]
    return cores


def test_paleta_tem_vermelho_base():
    assert "#D62828" in _paleta().values()


def test_paleta_minima():
    assert len(_paleta()) >= 8


def test_fontes_declaradas():
    sec = _secao(PADRAO.read_text(encoding="utf-8"), "Fontes")
    for f in FONTES:
        assert f in sec


def test_tema_segue_padrao():
    if not TEMA.exists():
        pytest.skip("powerbi/tema-vasco.json ainda não existe")
    texto = TEMA.read_text(encoding="utf-8")
    paleta = set(_paleta().values())
    fora = {c.upper() for c in HEX.findall(texto)} - paleta
    assert not fora, f"cores fora da paleta: {fora}"
    faces = set(re.findall(r'"fontFace"\s*:\s*"([^"]+)"', texto))
    assert faces <= FONTES, f"fontes fora do padrão: {faces - FONTES}"


def test_tema_serie_sem_cor_nao_sai_vermelha_e_sem_subtitulo():
    """Série sem cor própria pega a 1ª dataColor: tem que ser preto, vermelho só por último (destaque)."""
    import json
    tema = json.loads(TEMA.read_text(encoding="utf-8"))
    assert tema["dataColors"][0] == "#111111"
    assert tema["dataColors"][-1] == "#D62828"
    assert tema["visualStyles"]["*"]["*"]["subTitle"] == [{"show": False}]


def test_tps_usa_mesmos_hex():
    if not TPS.exists():
        pytest.skip("tableau/paleta-vasco.tps ainda não existe")
    cores = {c.upper() for c in HEX.findall(TPS.read_text(encoding="utf-8"))}
    assert cores, "nenhum hex no .tps"
    assert cores <= set(_paleta().values())
