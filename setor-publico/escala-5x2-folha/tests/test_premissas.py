"""Os encargos do cenário base estão preenchidos e somam o que se espera."""
import re

import pytest

from conftest import RAIZ


def numeros():
    texto = (RAIZ / "config" / "premissas.yaml").read_text(encoding="utf-8")
    return {k: float(v) for k, v in re.findall(r"^(\w+): ([\d.]+)", texto, re.M)}


def test_encargos_do_cenario_base():
    p = numeros()
    assert p["inss_patronal"] + p["rat"] + p["fgts"] + p["terceiros"] == pytest.approx(0.358)
    assert p["decimo_terceiro"] == pytest.approx(1 / 12)
    assert p["um_terco_ferias"] == pytest.approx(1 / 36)
