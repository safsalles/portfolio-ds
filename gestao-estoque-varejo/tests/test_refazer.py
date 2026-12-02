import hashlib
from pathlib import Path

import pytest

from refazer import main

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def _hashes(pasta):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(pasta.glob("*.csv"))}


@pytest.mark.skipif(not (RAW / "sales_train_evaluation.csv").exists(), reason="M5 não baixado")
def test_refazer_idempotente(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    r1, r2 = main(a), main(b)
    assert _hashes(a) == _hashes(b) and len(_hashes(a)) == 14
    assert r1 == r2

    for k in ["perda_ate_hoje", "perda_projetada", "ruptura_venda_itens", "ruptura_venda_pct", "transferencias",
              "caixas_transferidas", "perda_evitada", "pct_venda_curva_A", "pct_valor_curva_A",
              "pct_valor_vende_antes_pagar", "itens_acima_pct", "itens_abaixo_pct", "valor_acima_ideal",
              "produtos_dsd_pct"]:
        assert k in r1, k
    assert 0 <= r1["ruptura_venda_pct"] <= 100 and r1["perda_projetada"] >= 0
    assert r1["caixas_transferidas"] >= r1["transferencias"] > 0
