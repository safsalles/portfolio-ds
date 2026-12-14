"""Todo número do README sai de scripts/atualizar_readme.py: o bloco gravado tem de ser igual ao gerado hoje."""
import sys

import pytest

from tests.conftest import RAIZ, exigir

sys.path.insert(0, str(RAIZ / "scripts"))
ARQUIVOS = {"pt": RAIZ / "README.md", "en": RAIZ / "README.en.md"}


def _bloco(texto):
    from atualizar_readme import BEGIN, END
    return texto.split(BEGIN)[1].split(END)[0].strip()


@pytest.mark.parametrize("cod", ["pt", "en"])
def test_bloco_de_resultados_bate_com_os_dados(cod):
    exigir(RAIZ / "data" / "processado" / "custo_por_setor.csv", "rode py src/rodar_tudo.py --baixar")
    from atualizar_readme import render
    assert _bloco(ARQUIVOS[cod].read_text(encoding="utf-8")) == render(cod).strip()


def test_readmes_tem_os_mesmos_numeros():
    import re
    pt, en = (_bloco(a.read_text(encoding="utf-8")) for a in ARQUIVOS.values())
    numeros = lambda s: sorted(re.findall(r"\d+", s.replace(".", "").replace(",", "")))
    assert numeros(pt) == numeros(en)


def test_readme_avisa_empresa_ficticia_e_link_cruzado():
    pt, en = (a.read_text(encoding="utf-8") for a in ARQUIVOS.values())
    assert "fictícia" in pt and "fictional" in en.lower()
    assert "README.en.md" in pt and "README.md" in en
