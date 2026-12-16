"""Modelo de custo conferido à mão em um caso pequeno."""
import pytest

from conftest import RAIZ
from src import custo

P = custo.ler_premissas(RAIZ / "config" / "premissas.yaml")


def test_acrescimos_de_44_para_40():
    a = custo.acrescimos(P, 40)
    assert a["contratar"] == pytest.approx(0.10)
    assert a["hora_extra"] == pytest.approx(0.15 * 7 / 6)
    assert a["reduzir_cobertura"] == 0


def test_multiplicador():
    assert custo.multiplicador(P) == pytest.approx((1 + 1 / 12 + 1 / 36) * 1.358)


def test_custo_so_sobre_quem_faz_44h():
    m = custo.multiplicador(P)
    linha = custo.calcular({"04": (10, 10)}, {"04": ((2000.0, 2000 * m, 2000 * m), (1000.0, 1000 * m, 1000 * m))}, P)[1]
    assert linha["folha_atual"] == pytest.approx(30000 * m)
    assert linha["extra_contratar"] == pytest.approx(2000 * m)
    assert linha["pct_contratar"] == pytest.approx(2000 / 30000)


def test_salario_ignora_publico_inativo_e_nao_clt():
    tabela = [{"cnae_divisao": "47", "setor_vd4010": "04"}]
    base = {"cnae_divisao": "47", "natureza_1dig": "2", "tipo_vinculo": "10", "ativo_3112": "1",
            "horas_contratuais": "44", "simples": "0", "isento": "0", "vinculos": "3", "vinculos_com_rem": "2", "soma_rem_media_nom": "4000"}
    rais = [base, {**base, "horas_contratuais": "30", "soma_rem_media_nom": "2000"},
            {**base, "ativo_3112": "0"}, {**base, "tipo_vinculo": "30"}, {**base, "natureza_1dig": "1"}]
    (s44, c44, _), (smenos, _, _) = custo.salarios(rais, tabela, P)["04"]
    assert (s44, smenos) == (2000.0, 1000.0)
    assert c44 == pytest.approx(2000 * custo.multiplicador(P))


def test_fase_de_42h_e_isentos():
    assert custo.acrescimos(P, 42)["contratar"] == pytest.approx(44 / 42 - 1)
    tabela = [{"cnae_divisao": "47", "setor_vd4010": "04"}]
    base = {"cnae_divisao": "47", "natureza_1dig": "2", "tipo_vinculo": "10", "ativo_3112": "1", "simples": "0",
            "horas_contratuais": "44", "vinculos": "1", "vinculos_com_rem": "1", "soma_rem_media_nom": "1000", "isento": "0"}
    alto = {**base, "soma_rem_media_nom": "30000", "isento": "1"}
    (_, custo_todos, custo_afetado), _ = custo.salarios([base, alto], tabela, P)["04"]
    assert custo_todos == pytest.approx(15500 * custo.multiplicador(P))
    assert custo_afetado == pytest.approx(500 * custo.multiplicador(P))


def test_pelo_contrato_mantem_total():
    tabela = [{"cnae_divisao": "47", "setor_vd4010": "04"}]
    base = {"cnae_divisao": "47", "natureza_1dig": "2", "tipo_vinculo": "10", "ativo_3112": "1",
            "horas_contratuais": "44", "vinculos": "3"}
    rais = [base, {**base, "horas_contratuais": "30", "vinculos": "1"}]
    assert custo.pelo_contrato({"04": (50, 50)}, rais, tabela) == {"04": (75, 25)}


def test_regimes():
    m = custo.provisoes(P)
    assert custo.multiplicador(P, "simples") == pytest.approx(m * 1.08)
    assert custo.multiplicador(P, "domestico") == pytest.approx(m * 1.20)
    assert custo.regime({"simples": "1", "cnae_divisao": "47"}) == "simples"
    assert custo.regime({"simples": "1", "cnae_divisao": "81"}) == "simples_anexo_iv"
    assert custo.regime({"simples": "0", "cnae_divisao": "81"}) == "geral"


def test_hora_99_e_sem_informacao():
    base = {"ativo_3112": "1", "tipo_vinculo": "10", "natureza_1dig": "2", "horas_contratuais": "99"}
    assert not custo.vinculo_valido(base)
    assert custo.vinculo_valido({**base, "horas_contratuais": "44"})
