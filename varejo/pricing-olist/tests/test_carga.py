import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import carga  # noqa: E402

# contagens reais do dataset da Olist (registradas em 2026-11-10)
ESPERADO = {
    "orders": 99441,
    "items": 112650,
    "payments": 103886,
    "customers": 99441,
    "sellers": 3095,
    "products": 32951,
    "geolocation": 1000163,
    "categorias": 71,
}

pytestmark = pytest.mark.skipif(
    not (carga.RAW / carga.ARQUIVOS["orders"]).exists(), reason="CSVs ausentes em data/raw"
)


@pytest.mark.parametrize("nome,n", ESPERADO.items())
def test_contagem_de_linhas(nome, n):
    assert len(carga.carregar(nome)) == n


def test_chaves_unicas():
    for nome in ["orders", "items", "payments", "customers", "sellers", "products", "categorias"]:
        df = carga.carregar(nome)
        assert not df.duplicated(subset=carga.CHAVES[nome]).any(), nome


def test_checar_tem_uma_linha_por_tabela():
    dfs = {"sellers": carga.carregar("sellers")}
    r = carga.checar(dfs)
    assert isinstance(r, pd.DataFrame) and len(r) == 1
