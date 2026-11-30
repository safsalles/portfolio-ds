"""Formatos de apresentação encontrados na lista real da CMED."""
import pytest

from ean_fotos.medidas import comparar, extrair


@pytest.mark.parametrize("texto, esperado", [
    ("(80,0 + 12,5) MG COM CT X 30", {"massa": {80, 12.5}, "unidades": {30}}),
    ("(1 + 100 + 50) MG COM REV CT X 20", {"massa": {1, 100, 50}, "unidades": {20}}),
    ("(2 + 5) MG/ML SOL OFT X 10 ML", {"concentracao": {2, 5}, "volume": {10}}),
    ("10 MG/G + 0,443 MG/G CREM DERM CT BG AL X 40 G",
     {"concentracao_g": {10, 0.443}, "massa": {40000}}),
    ("3 MG/G POM CT BG AL X 20 G", {"concentracao_g": {3}, "massa": {20000}}),
])
def test_combinacoes_e_concentracao_por_grama(texto, esperado):
    assert extrair(texto) == esperado


@pytest.mark.parametrize("produto, titulo", [
    ("(80,0 + 12,5) MG X 30", "Bratelm HCT 40mg 30 comprimidos"),
    ("(2 + 5) MG/ML X 10 ML", "Britens 20mg/ml 10ml"),
    ("3 MG/G POM X 20 G", "Hirudoid 5mg/g pomada 20g"),
])
def test_dose_combinada_ou_por_grama_divergente(produto, titulo):
    assert comparar(extrair(produto), extrair(titulo)) == "diverge"
