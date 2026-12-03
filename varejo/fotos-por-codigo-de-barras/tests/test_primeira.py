"""A 1ª imagem da busca pelo EAN, com o nome no título, ganha preferência na média."""
from ean_fotos.base import Produto
from ean_fotos.pontuar import Candidato, avaliar, ordenar, reforcar_primeira

EAN = "7891000100103"
P = Produto(EAN, "Leite Condensado Moça", "395 g", "Nestlé")
NOME = "Leite Condensado Moça"


def cand(titulo=NOME, imagem="https://i/1.jpg", posicao=1):
    return Candidato(titulo, imagem, "https://loja.com/p/1", 800, 800, posicao)


def _avaliar(*candidatos):
    return [avaliar(P, c, None) for c in candidatos]


def test_primeira_com_nome_sobe_de_baixa_para_media():
    primeira = cand()
    [av] = _avaliar(primeira)
    assert av.confianca == "baixa"
    reforcar_primeira(P, [av], primeira)
    assert av.confianca == "media" and "primeira_do_ean" in av.motivos


def test_primeira_sem_nome_no_titulo_nao_ganha_nada():
    primeira = cand(f"Vitamina B12 {EAN}")
    avs = _avaliar(primeira)
    antes = avs[0].confianca
    reforcar_primeira(P, avs, primeira)
    assert avs[0].confianca == antes and "primeira_do_ean" not in avs[0].motivos


def test_primeira_passa_na_frente_das_outras_medias():
    primeira = cand()
    melhor = cand(f"{NOME} 395g", "https://i/2.jpg", 2)
    avs = _avaliar(primeira, melhor)
    reforcar_primeira(P, avs, primeira)
    assert ordenar(avs)[0].candidato.url_imagem == "https://i/1.jpg"


def test_primeira_nao_passa_na_frente_da_alta():
    primeira = cand()
    alta = cand(f"foto {EAN}", "https://i/2.jpg", 2)
    avs = _avaliar(primeira, alta)
    reforcar_primeira(P, avs, primeira)
    assert ordenar(avs)[0].candidato.url_imagem == "https://i/2.jpg"


def test_primeira_nao_resgata_foto_generica():
    primeira = cand(imagem="https://i/tarja.jpg")
    avs = _avaliar(primeira)
    reforcar_primeira(P, avs, primeira)
    assert avs[0].confianca == "baixa"


def test_primeira_com_varias_unidades_continua_em_revisao():
    primeira = cand(f"{NOME} 3 unidades")
    avs = _avaliar(primeira)
    reforcar_primeira(P, avs, primeira)
    assert avs[0].confianca == "baixa"


def test_primeira_nao_resgata_eliminada():
    primeira = cand(f"{NOME} 210g")
    avs = _avaliar(primeira)
    reforcar_primeira(P, avs, primeira)
    assert avs[0].confianca is None
