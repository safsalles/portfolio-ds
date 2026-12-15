"""Extra ou contratar: ponto de virada e cenários conferidos à mão."""
import pytest

from conftest import RAIZ
from src import custo

P = custo.ler_premissas(RAIZ / "config" / "premissas.yaml")
A = custo.acrescimos(P, 40)
PESO = A["hora_extra"] / A["contratar"]


def cob(n, horas, nova, c=4200.0, b=0.0):
    return custo.cobertura(n, horas, nova, c, b, PESO, P["limite_extra_semana"])


def test_hora_extra_custa_75_por_cento_a_mais():
    assert PESO == pytest.approx(1.75)
    a42 = custo.acrescimos(P, 42)
    assert a42["hora_extra"] / a42["contratar"] == pytest.approx(PESO)


def test_dez_pessoas_de_44_para_42_sem_beneficios():
    c = cob(10, 44, 42)                                            # pessoa: R$ 4.200; hora extra: 1,75 x 100 = R$ 175
    assert c["falta"] == 20 and c["virada"] == pytest.approx(24) and c["equipe_maxima"] == 12
    assert c["melhor"] == 10                                       # só hora extra
    s = c["cenarios"]
    assert s["tudo"]["pessoas"] == 11 and s["tudo"]["custo"] == pytest.approx(4200)
    assert s["mesma"]["extra_por_pessoa"] == pytest.approx(2) and s["mesma"]["custo"] == pytest.approx(3500)
    assert s["corte"]["pessoas"] == 9 and s["corte"]["custo"] == pytest.approx(62 * 175 - 4200)
    assert s["corte"]["dentro_da_lei"] and not s["corte_dobro"]["dentro_da_lei"]   # 13h por pessoa passam de 10h


def test_beneficios_empurram_a_virada():
    """R$ 1.050 de benefícios: contratar custa 5.250 = 30 horas extras, e não mais 24."""
    c = cob(10, 44, 42, b=1050)
    assert c["virada"] == pytest.approx(30) and c["equipe_maxima"] == 15
    assert c["cenarios"]["tudo"]["custo"] == pytest.approx(5250)
    assert c["cenarios"]["mesma"]["custo"] == pytest.approx(3500)  # a extra não gera benefício
    assert c["cenarios"]["corte"]["custo"] == pytest.approx(62 * 175 - 5250)


def test_virada_em_numero_de_pessoas():
    """Sem benefícios, 42h: até 12 pessoas a hora extra ganha. 40h: até 5."""
    melhor = lambda n, j: cob(n, 44, j)["melhor"] - n
    assert [melhor(n, 42) for n in (1, 12, 13, 21)] == [0, 0, 1, 1]
    assert [melhor(n, 40) for n in (5, 6, 10)] == [0, 1, 1]


@pytest.mark.parametrize("nova", [42, 40])
@pytest.mark.parametrize("horas", [30, 36, 40, 41, 42, 43, 44])
@pytest.mark.parametrize("b", [0, 1000, 3000, 4000])
def test_melhor_e_o_minimo_de_todas_as_equipes_sem_corte(nova, horas, b):
    j = min(nova, horas)
    for n in range(1, 130):
        c = cob(n, horas, nova, b=b)
        custo_de = lambda m: (m - n) * (4200 + b) + PESO * 4200 * max(0, n * horas - m * j) / j
        assert custo_de(c["melhor"]) == pytest.approx(min(custo_de(m) for m in range(n, 2 * n + 1)), abs=0.01)
        for s in c["cenarios"].values():
            assert s["custo"] == pytest.approx(custo_de(s["pessoas"]), abs=0.01)


def test_cortar_so_compensa_com_beneficio_acima_de_75_por_cento_do_custo():
    """Tirar uma pessoa poupa custo + benefícios e volta como hora extra a 1,75 vez o custo."""
    dif = lambda b: (lambda s: s["corte"]["custo"] - s["mesma"]["custo"])(cob(10, 44, 42, b=b)["cenarios"])
    assert dif(0) > 0 and dif(3100) > 0 and dif(3150) == pytest.approx(0, abs=0.01) and dif(3200) < 0


def test_quem_ja_faz_40h_ou_menos_nao_muda():
    c = cob(10, 36, 40, b=1000)
    assert c["falta"] == 0 and c["melhor"] == 10 and c["cenarios"]["mesma"]["custo"] == 0
    assert "tudo" not in c["cenarios"] and c["equipe_maxima"] is None
