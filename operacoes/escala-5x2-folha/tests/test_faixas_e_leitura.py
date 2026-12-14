"""Testes unitários, sem dados baixados: faixas de horas e leitura de linha de largura fixa."""
import pytest

from scripts.agregar_horas_pnadc import CAMPOS, FAIXAS, agregar, campo, faixa


@pytest.mark.parametrize("horas,esperada", [
    (1, "1-39"), (39, "1-39"), (40, "40"), (41, "41-43"), (43, "41-43"),
    (44, "44"), (45, "45-48"), (48, "45-48"), (49, "49+"), (120, "49+"),
])
def test_faixa_nos_limites(horas, esperada):
    assert faixa(horas) == esperada


def test_zero_horas_nao_cai_em_nenhuma_faixa():
    assert faixa(0) is None


def test_faixas_nao_se_sobrepoem_e_cobrem_1_a_120():
    for h in range(1, 121):
        assert sum(lo <= h <= hi for lo, hi, _ in FAIXAS) == 1


def _linha(**v):
    """Monta uma linha de 500 colunas com os campos nas posições do layout."""
    buf = [" "] * 500
    for nome, texto in v.items():
        ini, larg = CAMPOS[nome]
        assert len(texto) == larg, nome
        buf[ini - 1: ini - 1 + larg] = texto
    return "".join(buf) + "\n"


def test_agregar_soma_peso_so_de_ocupados_e_guarda_sem_informacao(tmp_path):
    arq = tmp_path / "mini.txt"
    arq.write_text(
        _linha(ano="2025", tri="4", peso="000100.50000000", horas="044", ocup="1", posicao="01", setor="04")
        + _linha(ano="2025", tri="4", peso="000200.00000000", horas="044", ocup="1", posicao="01", setor="04")
        + _linha(ano="2025", tri="4", peso="000999.00000000", horas="044", ocup="2", posicao="  ", setor="  ")
        + _linha(ano="2025", tri="4", peso="000050.00000000", horas="   ", ocup="1", posicao="02", setor="04"),
        encoding="latin-1")
    ano_tri, pessoas, amostra = agregar(arq)
    assert ano_tri == ("2025", "4")
    assert pessoas[("04", "01", "44")] == pytest.approx(300.5)
    assert amostra[("04", "01", "44")] == 2
    assert pessoas[("04", "02", "sem_informacao")] == pytest.approx(50.0)
    assert sum(pessoas.values()) == pytest.approx(350.5)  # o não ocupado ficou de fora


def test_campo_le_a_posicao_certa():
    linha = _linha(ano="2025", tri="4", peso="000001.00000000", horas="040", ocup="1", posicao="01", setor="02")
    assert campo(linha, "horas") == "040"
    assert campo(linha, "setor") == "02"
