# Coloca a raiz do projeto no sys.path e carrega o M5 uma vez por sessão de testes.
from pathlib import Path

import pytest

RAW = Path(__file__).resolve().parent / "data" / "raw"


@pytest.fixture(scope="session")
def m5():
    if not (RAW / "sales_train_evaluation.csv").exists():
        pytest.skip("M5 não baixado")
    from ruptura.carga import carregar
    return carregar(RAW)


@pytest.fixture(scope="session")
def sim(m5):
    from ruptura.cadastro import criar_cadastro
    from ruptura.config import Config
    from ruptura.estoque_ideal import curva_abc, estoque_ideal
    from ruptura.simulacao import simular
    CFG = Config()
    cad = criar_cadastro(m5, CFG)
    curva = curva_abc(m5, CFG.hoje)
    ideal = estoque_ideal(m5, cad, curva, CFG.hoje, CFG)
    return simular(m5, cad, ideal, CFG), (m5, cad, ideal)


