import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import acao_categorias as ac  # noqa: E402


def test_grupos_de_acao():
    rec = pd.Series({"a": 40.0, "b": 30.0, "c": 20.0, "d": 9.0, "e": 1.0})  # e tem 1% < 3%
    el = pd.DataFrame({
        "categoria": ["a", "b", "c", "d", "e"],
        "elasticidade": [-1.5, -0.5, -2.0, -1.2, -3.0],
        "significativa": [True, True, False, True, True],
    })
    g = ac.grupo_de_acao(rec, el)["grupo"].to_dict()
    assert g == {"a": "Vigiar concorrência", "b": "Promoção rende menos",
                 "c": "Sem evidência de sensibilidade", "d": "Vigiar concorrência",
                 "e": "Receita menor"}


def test_top_produtos_filtra_e_ordena():
    c = pd.DataFrame({
        "product_id": ["p1", "p2", "p3", "p4", "p5"],
        "receita": [10.0, 50.0, 30.0, 99.0, 70.0],
        "recorte": ["Geral", "Geral", "Geral", "Sudeste", "Geral"],
        "classe_6": ["A-alta", "A-alta", "A-alta", "A-alta", "B-alta"],
        "sensibilidade_categoria": ["elástica", "elástica", "inelástica", "elástica", "elástica"],
    })
    t = ac.top_produtos(c, "elástica", n=2)
    assert list(t.product_id) == ["p2", "p1"]
