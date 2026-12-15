"""Confere o script e os rótulos contra os documentos oficiais do IBGE (dicionário e input).
Pulados se os arquivos não foram baixados; veja o aviso de cada teste."""
import re

import pytest

from scripts.agregar_horas_pnadc import CAMPOS
from src.rotulos import POSICOES, SETORES
from tests.conftest import DICIONARIO_XLS, LAYOUT_INPUT, exigir

COMO = "baixe Documentacao/Dicionario_e_input_20221031.zip do FTP do IBGE (PNADC trimestral) e extraia em data/pnadc/doc/extraido"
NOME_NO_INPUT = {"peso": "V1028", "horas": "V4039", "ocup": "VD4002", "posicao": "VD4009",
                 "setor": "VD4010", "ano": "Ano", "tri": "Trimestre"}


def _layout():
    """{variavel: (inicio, largura)} lido do input SAS: '@0241 V4039   3.' (largura numérica)
    ou '@0158 V4013 $5.' (texto)."""
    achados = {}
    for linha in exigir(LAYOUT_INPUT, COMO).read_text(encoding="latin-1").splitlines():
        m = re.match(r"@(\d+)\s+(\S+)\s+\$?(\d+)\.", linha)
        if m:
            achados[m.group(2)] = (int(m.group(1)), int(m.group(3)))
    return achados


@pytest.mark.parametrize("campo", list(CAMPOS))
def test_posicao_de_cada_campo_bate_com_o_input_do_ibge(campo):
    layout = _layout()
    assert CAMPOS[campo] == layout[NOME_NO_INPUT[campo]]


def _categorias(variavel):
    import xlrd
    sh = xlrd.open_workbook(exigir(DICIONARIO_XLS, COMO)).sheet_by_index(0)
    cats = {}
    for i in range(sh.nrows):
        linha = [str(c.value).strip() for c in sh.row(i)]
        if linha[2] == variavel:
            cats[int(float(linha[5]))] = linha[6]
            for j in range(i + 1, sh.nrows):
                r = [str(c.value).strip() for c in sh.row(j)]
                if r[2]:  # começou a próxima variável
                    break
                if r[5].replace(".", "").isdigit():  # linha de categoria: código e rótulo
                    cats[int(float(r[5]))] = r[6]
            break
    return cats


@pytest.mark.parametrize("variavel,rotulos", [("VD4010", SETORES), ("VD4009", POSICOES)])
def test_rotulos_batem_com_o_dicionario_oficial(variavel, rotulos):
    oficial = _categorias(variavel)
    assert {int(k): v.lower() for k, v in rotulos.items()} == {k: v.lower() for k, v in oficial.items()}
