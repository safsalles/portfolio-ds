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
        "int": lambda v: troca(f"{int(v):,}"),
        "pct": lambda v: troca(f"{v:.1%}"),
        "dec2": lambda v: troca(f"{v:.2f}"),
    }


CAMPOS = {
    "n_deputados": "int", "n_votacoes": "int", "n_partidos": "int",
    "silhueta_k2": "dec2", "soma_var_k1": "int", "soma_var_k2": "int",
    "g1": "int", "g2": "int", "pct_g1": "pct", "pct_g2": "pct",
    "g1_artigo": "int", "g2_artigo": "int", "concordancia_com_artigo": "pct",
    "partidos_em_um_so_grupo": "int",
    "pct_deputados_no_grupo_majoritario_do_partido": "pct",
    "arvore_acuracia": "pct", "arvore_erros": "int", "arvore_folhas": "int",
    "arvore_acuracia_cv10": "pct", "arvore25_acuracia": "pct", "arvore25_erros": "int",
}


@pytest.mark.parametrize("arquivo,locale", [("README.md", "pt"), ("README.en.md", "en")])
def test_readme_confere(arquivo, locale):
    res = json.loads(JSON.read_text(encoding="utf-8"))
    f = _fmt(locale)
    texto = (RAIZ / arquivo).read_text(encoding="utf-8")
    esperados = {c: f[t](res[c]) for c, t in CAMPOS.items()}
    esperados["arvore_votacao_principal"] = res["arvore_votacao_principal"]
    com = "com" if locale == "pt" else "with"
    esperados["g1 (contexto)"] = f"G1 {com} {res['g1']}"
    esperados["g2 (contexto)"] = f"G2 {com} {res['g2']}"
    esperados["acertos 25 grupos (contexto)"] = f"{f['pct'](res['arvore25_acuracia'])} "
    faltam = [f"{c} = {v}" for c, v in esperados.items() if v not in texto]
    assert not faltam, "Faltam no " + arquivo + ": " + "; ".join(faltam)
