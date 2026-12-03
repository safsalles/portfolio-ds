"""Confere que cada numero do README vem do resultados.json."""
import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
JSON = RAIZ / "data" / "resultados.json"
pytestmark = pytest.mark.skipif(not JSON.exists(), reason="rode src/rodar_tudo.py antes")


def _fmt(locale):
    mil, dec = (".", ",") if locale == "pt" else (",", ".")

    def troca(s):
        return s.replace(",", "X").replace(".", dec).replace("X", mil)

    return {
        "int": lambda v: troca(f"{round(v):,}"),
        "pct": lambda v: troca(f"{v:.1%}"),
        "dec2": lambda v: troca(f"{v:.2f}"),
    }


CAMPOS = {
    "n_deputados": "int", "n_votacoes": "int", "n_partidos": "int",
    "silhueta_k2": "dec2", "silhueta_k3": "dec2", "soma_var_k1": "int", "soma_var_k2": "int",
    "g1": "int", "g2": "int", "pct_g1": "pct", "pct_g2": "pct",
    "pct_sim_geral": "pct", "pct_sim_g1": "pct", "pct_sim_g2": "pct",
    "partidos_em_um_so_grupo": "int", "pct_deputados_no_grupo_majoritario_do_partido": "pct",
    "pt_total": "int", "pmdb_g1": "int", "pmdb_total": "int", "partido_mais_dividido_pct": "pct",
    "votacoes_diferenca_maior_50pp": "int", "votacoes_diferenca_menor_10pp": "int",
    "votacoes_sim_menor_10pct": "int",
    "arvore_acuracia": "pct", "arvore_erros": "int", "arvore_folhas": "int",
    "arvore_n_votacoes_usadas": "int", "arvore_acuracia_cv10": "pct",
    "arvore_votacao_principal_imp": "pct", "v_principal_sim_g1": "pct", "v_principal_sim_g2": "pct",
    "pct_segue_regra_principal": "pct", "arvore25_acuracia": "pct", "arvore25_erros": "int",
}


@pytest.mark.parametrize("arquivo,locale", [("README.md", "pt"), ("README.en.md", "en")])
def test_readme_confere(arquivo, locale):
    res = json.loads(JSON.read_text(encoding="utf-8"))
    f = _fmt(locale)
    texto = (RAIZ / arquivo).read_text(encoding="utf-8")
    esperados = {c: f[t](res[c]) for c, t in CAMPOS.items()}
    esperados["partido_mais_dividido"] = res["partido_mais_dividido"]
    com = "com" if locale == "pt" else "with"
    esperados["g1 (contexto)"] = f"G1 {com} {res['g1']}"
    esperados["g2 (contexto)"] = f"G2 {com} {res['g2']}"
    faltam = [f"{c} = {v}" for c, v in esperados.items() if v not in texto]
    assert not faltam, "Faltam no " + arquivo + ": " + "; ".join(faltam)
