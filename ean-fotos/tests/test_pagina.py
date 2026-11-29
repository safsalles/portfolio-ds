import requests

from ean_fotos.pagina import LIMITE_BYTES, Paginas
from falsos import Resposta, SessaoFalsa


def cria(tmp_path, respostas):
    sessao, esperas = SessaoFalsa(respostas), []
    paginas = Paginas(tmp_path, sessao, esperar=esperas.append, relogio=lambda: 100.0)
    return paginas, sessao, esperas


def html(texto="<p>ola</p>"):
    return Resposta(200, texto, "text/html; charset=utf-8")


def test_le_e_guarda_em_cache(tmp_path):
    paginas, sessao, _ = cria(tmp_path, [html()])
    assert paginas.texto("https://l/a") == "<p>ola</p>"
    assert paginas.texto("https://l/a") == "<p>ola</p>"
    assert len(sessao.chamadas) == 1
    assert sessao.chamadas[0][1]["timeout"] == 10


def test_ignora_esquema_tipo_e_falhas(tmp_path):
    paginas, sessao, _ = cria(tmp_path, [
        Resposta(200, b"x", "image/png"), Resposta(404, "nao", "text/html"),
        requests.Timeout()])
    assert paginas.texto("file:///etc/passwd") is None
    assert sessao.chamadas == []
    for url in ("https://a/1", "https://b/2", "https://c/3"):
        assert paginas.texto(url) is None
        assert paginas.texto(url) is None  # resultado vazio também fica em cache
    assert len(sessao.chamadas) == 3


def test_corta_em_2mb(tmp_path):
    paginas, _, _ = cria(tmp_path, [html("a" * (LIMITE_BYTES + 500_000))])
    assert len(paginas.texto("https://l/a")) == LIMITE_BYTES == 2 * 1024 * 1024


def test_pausa_por_dominio(tmp_path):
    paginas, _, esperas = cria(tmp_path, [html(), html(), html()])
    paginas.texto("https://loja.com/1")
    paginas.texto("https://outra.com/1")
    assert esperas == []
    paginas.texto("https://loja.com/2")
    assert esperas == [1.0]
