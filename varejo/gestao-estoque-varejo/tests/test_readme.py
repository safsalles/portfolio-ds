import re
from pathlib import Path

import pytest

from refazer import main

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
MARCA = re.compile(r"([0-9]+(?:[.,][0-9]+)?)\s*%?\s*<!-- n:(\w+) -->")


@pytest.fixture(scope="module")
def esperado(tmp_path_factory):
    r = main(tmp_path_factory.mktemp("dados"))
    prazos = r["prazo_medio_fornecedores"]
    v = {"series_ativas": r["series_ativas"], "series_zeradas": r["series_zeradas"],
         "rupt_ls": r["ruptura_loja_produto_pct"], "rupt_total": r["ruptura_total_pct"],
         "prazo_min": min(prazos), "prazo_max": max(prazos)}
    v.update({f"causa_{k}": x for k, x in r["causas_pct"].items()})
    v.update({f"reg_{k}": x for k, x in r["ruptura_por_regiao_pct"].items()})
    v.update({"perda_mil": r["perda_ate_hoje"] / 1000, "projetada_mil": r["perda_projetada"] / 1000,
              "rv_itens": r["ruptura_venda_itens"], "rv_pct": r["ruptura_venda_pct"],
              "transf": r["transferencias"], "caixas": r["caixas_transferidas"],
              "evitada_mil": r["perda_evitada"] / 1000, "valor_mi": r["valor_estoque"] / 1e6,
              "parado_mil": r["valor_acima_ideal"] / 1000, "dsd_pct": r["produtos_dsd_pct"],
              "venda_A": r["pct_venda_curva_A"], "valor_A": r["pct_valor_curva_A"],
              "antes_pagar": r["pct_valor_vende_antes_pagar"], "abaixo": r["itens_abaixo_pct"],
              "acima": r["itens_acima_pct"]})
    return v


@pytest.mark.skipif(not (RAW / "sales_train_evaluation.csv").exists(), reason="M5 não baixado")
@pytest.mark.parametrize("arquivo", ["README.md", "README.en.md"])
def test_readme_confere_numeros(arquivo, esperado):
    texto = (RAIZ / arquivo).read_text(encoding="utf-8")
    achados = {k: float(n.replace(",", ".")) for n, k in MARCA.findall(texto)}
    assert set(achados) == set(esperado), set(esperado) ^ set(achados)
    for k, v in achados.items():
        assert abs(v - esperado[k]) <= 0.051, (arquivo, k, v, esperado[k])
