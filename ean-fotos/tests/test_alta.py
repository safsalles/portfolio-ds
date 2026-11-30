"""Alta exige o EAN junto da própria foto: no endereço da imagem ou no título."""
from ean_fotos.base import Produto
from ean_fotos.pontuar import Candidato, avaliar

EAN = "7891000100103"
P = Produto(EAN, "Leite Condensado Moça", "395 g", "Nestlé")
NOME = "Leite Condensado Moça"


def cand(titulo=NOME, imagem="https://img.com/a.jpg", pagina="https://loja.com/p/1"):
    return Candidato(titulo, imagem, pagina, 800, 800, 1)


def test_ean_no_endereco_da_imagem_e_alta():
    c = cand(imagem=f"https://img.com/{EAN}.jpg")
    assert avaliar(P, c, None).confianca == "alta"


def test_ean_no_titulo_e_alta():
    assert avaliar(P, cand(f"{NOME} {EAN}"), None).confianca == "alta"


def test_ean_so_no_texto_da_pagina_e_media():
    av = avaliar(P, cand(), f"codigo {EAN}")
    assert av.confianca == "media" and "ean_em_pagina" in av.motivos


def test_ean_so_no_endereco_da_pagina_e_media():
    c = cand(pagina=f"https://loja.com/leite-moca-{EAN}")
    assert avaliar(P, c, None).confianca == "media"


def test_ean_no_endereco_da_pagina_sem_nome_pede_revisao():
    c = cand("Pudim qualquer", pagina=f"https://loja.com/produto-{EAN}")
    assert avaliar(P, c, None).confianca == "baixa"
