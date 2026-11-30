"""Casos achados na revisão final: fotos erradas e cache corrompido."""
import pytest

from ean_fotos.base import Produto
from ean_fotos.medidas import comparar, extrair
from ean_fotos.pagina import Paginas
from ean_fotos.pontuar import Candidato, avaliar
from ean_fotos.serper import Serper
from falsos import Resposta, SessaoFalsa

EAN = "7891000100103"
OUTRO = "7891000100110"
P = Produto(EAN, "Leite Condensado Moça", "395 g", "Nestlé")


def c(titulo, pagina="https://loja.com/p/1", imagem="https://img.com/a.jpg"):
    return Candidato(titulo, imagem, pagina, 800, 800, 1)


def test_titulo_de_pagina_de_busca_nao_confirma():
    cand = c(f"Resultados para {EAN} | Drogaria", f"https://loja.com.br/busca?q={EAN}")
    assert avaliar(P, cand, None).confianca != "alta"


@pytest.mark.parametrize("url", [
    f"https://www.loja.com.br/{EAN}?_q={EAN}&map=ft",
    f"https://lista.mercadolivre.com.br/{EAN}",
    f"https://loja.com.br/resultadopesquisa?buscarpor={EAN}",
    f"https://loja.com.br/pesquisa/{EAN}",
    f"https://loja.com.br/{EAN}",
])
def test_enderecos_de_busca_comuns_nao_confirmam(url):
    assert avaliar(P, c("foto", url), f"resultados {EAN}").confianca != "alta"


def test_ean_so_na_pagina_exige_nome():
    pagina = f'{{"relacionados":[{{"ean":"{EAN}"}}]}}'
    assert avaliar(P, c("Pudim qualquer"), pagina).confianca is None
    assert avaliar(P, c("Leite Condensado Moça"), pagina).confianca == "media"
    assert avaliar(Produto(EAN), c("Pudim qualquer"), pagina).confianca == "baixa"


@pytest.mark.parametrize("produto, titulo", [
    ("1.000 UI COM REV CT X 30", "7.000UI 30 comprimidos"),
    ("7.000 UI CAP X 4", "50.000 UI 4 capsulas"),
    ("100 UI/ML SOL INJ", "300 UI/ML solução"),
    ("100 U/ML SOL INJ", "300 U/ML solução"),
])
def test_dose_em_ui_divergente(produto, titulo):
    assert comparar(extrair(produto), extrair(titulo)) == "diverge"


def test_outro_ean_no_titulo_rebaixa():
    assert avaliar(P, c(f"Leite Condensado Moça 395g {OUTRO}"), None).confianca == "baixa"


def test_outro_ean_no_endereco_rebaixa():
    cand = c("Leite Condensado Moça 395g", f"https://loja.com/leite-moca-{OUTRO}")
    assert avaliar(P, cand, None).confianca == "baixa"


def test_ean_da_pagina_nao_vence_outro_ean_no_titulo():
    cand = c(f"Leite Condensado Moça 395g {OUTRO}")
    assert avaliar(P, cand, f"veja também {EAN}").confianca == "baixa"


@pytest.mark.parametrize("titulo", [
    "Kit 2 Shampoo Seda Ceramidas 325ml", "Kit Shampoo Seda Ceramidas 325ml",
    "Shampoo Seda Ceramidas 325ml Kit c/ 3", "Combo Shampoo Seda Ceramidas 325ml",
    "Leve 3 Pague 2 Shampoo Seda Ceramidas 325ml",
])
def test_kit_nao_serve_para_unidade(titulo):
    p = Produto(EAN, "Shampoo Seda Ceramidas", "325ml", "Seda")
    assert avaliar(p, c(titulo), None).confianca is None


def test_produto_que_e_kit_aceita_kit():
    p = Produto(EAN, "Kit Shampoo Seda", "325ml", "Seda")
    assert avaliar(p, c("Kit Shampoo Seda 325ml"), None).confianca == "media"


@pytest.mark.parametrize("detalhe, titulo", [
    ("325ml", "Shampoo Seda 2 x 325ml"),
    ("", "Shampoo Seda 3 unidades"),
])
def test_varias_unidades_para_produto_unitario_pede_revisao(detalhe, titulo):
    p = Produto(EAN, "Shampoo Seda", detalhe, "Seda")
    assert avaliar(p, c(titulo), None).confianca == "baixa"


def test_cache_corrompido_da_serper_e_refeito(tmp_path):
    corpo = {"images": [{"title": "A", "imageUrl": "https://i/a.jpg"}]}
    sessao = SessaoFalsa([Resposta(corpo=corpo), Resposta(corpo=corpo)])
    serper = Serper("k", tmp_path, 5, sessao)
    serper.buscar("x")
    next(tmp_path.iterdir()).write_text('{"ima', encoding="utf-8")
    assert serper.em_cache("x") is None
    assert serper.buscar("x")[0].titulo == "A"
    assert [a.suffix for a in tmp_path.iterdir()] == [".json"]


def test_cache_corrompido_de_pagina_e_refeito(tmp_path):
    sessao = SessaoFalsa([Resposta(200, "ola", "text/html")] * 2)
    paginas = Paginas(tmp_path, sessao, esperar=lambda s: None)
    paginas.texto("https://l/a")
    next(tmp_path.iterdir()).write_text("", encoding="utf-8")
    assert paginas.texto("https://l/a") == "ola"


def test_tamanho_em_texto_na_resposta_nao_quebra(tmp_path):
    corpo = {"images": [{"title": "A", "imageUrl": "https://i/a.jpg",
                         "imageWidth": "800", "imageHeight": "x", "position": "2"}]}
    [cand] = Serper("k", tmp_path, 5, SessaoFalsa([Resposta(corpo=corpo)])).buscar("x")
    assert (cand.largura, cand.altura, cand.posicao) == (800, None, 2)


@pytest.mark.parametrize("largura, altura", [(685, 400), (800, 400), (400, 900)])
def test_imagem_com_formato_de_banner_vai_para_revisao(largura, altura):
    cand = Candidato(f"Leite Condensado Moca 395g {EAN}", "https://img/a.jpg",
                     "https://loja.com/p/1", largura, altura, 1)
    av = avaliar(P, cand, None)
    assert av.confianca == "baixa" and "formato_banner" in av.motivos


def test_foto_um_pouco_alongada_continua_valendo():
    cand = Candidato(f"foto {EAN}", "https://img/a.jpg", "https://loja.com/p/1", 600, 400, 1)
    assert avaliar(P, cand, None).confianca == "alta"
