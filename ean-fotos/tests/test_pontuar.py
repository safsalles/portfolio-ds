from ean_fotos.base import Produto
from ean_fotos.pontuar import Avaliacao, Candidato, avaliar, ordenar

P = Produto("7891000100103", "Leite Condensado Moça", "395 g", "Nestlé")


def c(titulo, pagina="https://loja.com/p/1", largura=800,
      imagem="https://img.com/a.jpg", posicao=1):
    return Candidato(titulo, imagem, pagina, largura, 800, posicao)


def test_media_por_ean_na_pagina():
    assert avaliar(P, c("Leite Condensado Moça"), "EAN: 7891000100103").confianca == "media"


def test_alta_por_ean_no_endereco_da_imagem():
    cand = c("foto", imagem="https://img.com/7891000100103.jpg")
    assert avaliar(P, cand, None).confianca == "alta"


def test_medida_divergente_elimina_mesmo_com_ean():
    assert avaliar(P, c("Moça 210g 7891000100103"), None).confianca is None


def test_pagina_de_busca_nao_confirma():
    for url in ("https://loja.com/busca?q=7891000100103",
                "https://loja.com/search/7891000100103",
                "https://loja.com/s/7891000100103",
                "https://loja.com/lista?termo=7891000100103"):
        av = avaliar(P, c("foto", pagina=url), "resultados para 7891000100103")
        assert av.confianca != "alta", url


def test_media_baixa_eliminado():
    assert avaliar(P, c("Leite condensado Moca 395g"), None).confianca == "media"
    assert avaliar(P, c("Leite condensado Moça"), None).confianca == "baixa"
    assert avaliar(P, c("Creme de leite 395g"), None).confianca is None


def test_termo_extra_vale_como_nome():
    p = Produto("96385074", "NOVALGINA", "500 MG", "SANOFI", ("DIPIRONA",))
    assert avaliar(p, c("Dipirona 500mg"), None).confianca == "media"


def test_sem_medida_exige_marca_para_media():
    p = Produto("96385074", "Sabonete Glicerina", "", "Granado")
    assert avaliar(p, c("Sabonete Glicerina Granado"), None).confianca == "media"
    assert avaliar(p, c("Sabonete Glicerina"), "fabricante Granado").confianca == "media"
    assert avaliar(p, c("Sabonete Glicerina"), None).confianca == "baixa"


def test_so_ean_sem_confirmacao_vai_para_revisao():
    assert avaliar(Produto("7891000100103"), c("qualquer"), None).confianca == "baixa"


def test_imagem_pequena():
    av = avaliar(P, c("x", largura=200), "7891000100103")
    assert av.confianca is None and "imagem_pequena" in av.motivos


def test_ordenar_prefere_alta_depois_pontos_depois_posicao():
    def a(conf, pontos, posicao):
        return Avaliacao(c("t", posicao=posicao), conf, pontos, [])

    lista = [a("baixa", 9, 1), a(None, 9, 1), a("media", 1, 1),
             a("media", 3, 5), a("media", 3, 2), a("alta", 0, 9)]
    assert [(x.confianca, x.pontos, x.candidato.posicao) for x in ordenar(lista)] == [
        ("alta", 0, 9), ("media", 3, 2), ("media", 3, 5), ("media", 1, 1), ("baixa", 9, 1)]
