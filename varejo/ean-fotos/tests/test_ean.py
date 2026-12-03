from ean_fotos.ean import aparece_em, normalizar


def test_normalizar():
    assert normalizar(" 7891000100103 ") == ("7891000100103", None)
    assert normalizar(7891000100103.0) == ("7891000100103", None)
    assert normalizar(36000291452) == ("036000291452", None)
    assert normalizar("96385074") == ("96385074", None)
    assert normalizar("7891000100104") == (None, "digito_verificador")
    assert normalizar("7,89E+12") == (None, "nao_numerico")
    assert normalizar("    -     ") == (None, "vazio")
    assert normalizar(None) == (None, "vazio")
    assert normalizar("123") == (None, "tamanho")


def test_aparece_em():
    assert aparece_em("7891000100103", "/produto-7891000100103.html")
    assert aparece_em("036000291452", "GTIN 0036000291452")
    assert not aparece_em("7891000100103", "sku 178910001001035")
