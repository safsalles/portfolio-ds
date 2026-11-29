import pytest

from ean_fotos.medidas import comparar, extrair


@pytest.mark.parametrize("texto, esperado", [
    ("500 MG COM REV CT BL AL PLAS X 30", {"massa": {500}, "unidades": {30}}),
    ("Dipirona 1g 10 comprimidos", {"massa": {1000}, "unidades": {10}}),
    ("Refrigerante 1,5L", {"volume": {1500}}),
    ("100 MG/ML SOL OR CT FR X 20 ML", {"concentracao": {100}, "volume": {20}}),
    ("Pack 2 x 500 ml", {"volume": {500}, "unidades": {2}}),
    ("Vitamina 1.000 mg", {"massa": {1000}}),
    ("Sabonete Glicerina", {}),
])
def test_extrair(texto, esperado):
    assert extrair(texto) == esperado


def test_comparar():
    p = extrair("500 mg x 30")
    assert comparar(p, extrair("500mg 30 comprimidos")) == "bate"
    assert comparar(p, extrair("500mg")) == "incompleta"
    assert comparar(p, extrair("1g 30 comprimidos")) == "diverge"
    assert comparar({}, extrair("1 L")) == "sem_medida"
