import pytest
import requests

from ean_fotos.serper import BuscaError, LimiteError, ParadaError, Serper
from falsos import Resposta, SessaoFalsa

CORPO = {"images": [
    {"title": "A", "imageUrl": "https://i/a.jpg", "imageWidth": 500,
     "imageHeight": 600, "link": "https://l/a", "position": 1},
    {"title": "sem imagem", "link": "https://l/b"},
]}


def cria(tmp_path, respostas, limite=10):
    sessao = SessaoFalsa(respostas)
    return Serper("chave-secreta", tmp_path, limite, sessao, esperar=lambda s: None), sessao


def test_monta_chamada_e_candidatos(tmp_path):
    serper, sessao = cria(tmp_path, [Resposta(corpo=CORPO)])
    [candidato] = serper.buscar("789")
    assert (candidato.titulo, candidato.url_imagem, candidato.url_pagina,
            candidato.largura, candidato.altura, candidato.posicao) == (
        "A", "https://i/a.jpg", "https://l/a", 500, 600, 1)
    url, kwargs = sessao.chamadas[0]
    assert url == "https://google.serper.dev/images"
    assert kwargs["headers"]["X-API-KEY"] == "chave-secreta"
    assert kwargs["json"] == {"q": "789", "gl": "br", "hl": "pt-br", "num": 10}


def test_cache_nao_gasta_cota(tmp_path):
    serper, sessao = cria(tmp_path, [Resposta(corpo=CORPO)])
    assert serper.buscar("789") == serper.buscar("789")
    assert len(sessao.chamadas) == 1 and serper.usadas == 1


def test_limite(tmp_path):
    serper, sessao = cria(tmp_path, [Resposta(corpo=CORPO)], limite=1)
    serper.buscar("a")
    with pytest.raises(LimiteError):
        serper.buscar("b")
    assert serper.buscar("a")  # o que está em cache continua disponível
    assert len(sessao.chamadas) == 1


def test_repete_em_500_e_desiste(tmp_path):
    serper, sessao = cria(tmp_path, [Resposta(500), requests.ConnectionError(), Resposta(429)])
    with pytest.raises(BuscaError):
        serper.buscar("a")
    assert len(sessao.chamadas) == 3 and serper.usadas == 3
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("resposta", [
    Resposta(403, {"message": "Unauthorized"}),
    Resposta(400, {"message": "Not enough credits"}),
])
def test_chave_ou_cota_para(tmp_path, resposta):
    serper, sessao = cria(tmp_path, [resposta])
    with pytest.raises(ParadaError):
        serper.buscar("a")
    assert len(sessao.chamadas) == 1


@pytest.mark.parametrize("resposta", [
    Resposta(200, {"outra": 1}), Resposta(200, "<html>"), Resposta(400, {"message": "x"}),
])
def test_resposta_inesperada_nao_vai_para_o_cache(tmp_path, resposta):
    serper, _ = cria(tmp_path, [resposta])
    with pytest.raises(BuscaError):
        serper.buscar("a")
    assert list(tmp_path.iterdir()) == []


def test_chave_nao_vai_para_o_cache(tmp_path):
    serper, _ = cria(tmp_path, [Resposta(corpo=CORPO)])
    serper.buscar("789")
    arquivos = list(tmp_path.iterdir())
    assert arquivos and all("chave-secreta" not in a.read_text("utf-8") for a in arquivos)


def test_sem_chave_so_le_cache(tmp_path):
    serper, _ = cria(tmp_path, [Resposta(corpo=CORPO)])
    serper.buscar("789")
    leitor = Serper("", tmp_path, 0, SessaoFalsa([]))
    assert leitor.em_cache("789")[0].titulo == "A"
    assert leitor.em_cache("outra") is None
