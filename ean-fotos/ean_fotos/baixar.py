"""Download da melhor foto candidata, conferindo se é mesmo uma imagem."""
import io
from pathlib import Path
from urllib.parse import urlsplit

import requests
from PIL import Image

from ean_fotos.pagina import CABECALHOS
from ean_fotos.pontuar import MENOR_LADO, Avaliacao

LIMITE_BYTES = 10 * 1024 * 1024
EXTENSOES = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}


def _conteudo(url: str, sessao) -> bytes | None:
    try:
        if urlsplit(url).scheme not in ("http", "https"):
            return None
        resposta = sessao.get(url, headers=CABECALHOS, timeout=20, stream=True)
        try:
            if resposta.status_code != 200:
                return None
            dados = bytearray()
            for pedaco in resposta.iter_content(65536):
                dados += pedaco
                if len(dados) > LIMITE_BYTES:
                    return None
            return bytes(dados)
        finally:
            resposta.close()
    except (requests.RequestException, ValueError):
        return None


def _extensao(dados: bytes) -> str | None:
    """Extensão pelo formato real; None se não for imagem aceitável."""
    try:
        with Image.open(io.BytesIO(dados)) as imagem:
            formato, lado = imagem.format, min(imagem.size)
            if formato not in EXTENSOES or lado < MENOR_LADO:
                return None
            imagem.load()  # pega arquivo truncado
    except Exception:  # o Pillow levanta tipos variados para arquivo ruim
        return None
    return EXTENSOES[formato]


def baixar_melhor(ean: str, avaliacoes: list[Avaliacao], pasta: Path,
                  sessao=None) -> tuple[Avaliacao, Path] | None:
    """Salva a primeira candidata válida (lista já ordenada) como <ean>.<ext>."""
    sessao = sessao or requests.Session()
    pasta = Path(pasta)
    escolhida = None
    for avaliacao in avaliacoes:
        dados = _conteudo(avaliacao.candidato.url_imagem, sessao)
        extensao = dados and _extensao(dados)
        if extensao:
            escolhida = avaliacao, pasta / f"{ean}.{extensao}", dados
            break
    pasta.mkdir(parents=True, exist_ok=True)
    for extensao in EXTENSOES.values():
        (pasta / f"{ean}.{extensao}").unlink(missing_ok=True)
    if not escolhida:
        return None
    avaliacao, arquivo, dados = escolhida
    arquivo.write_bytes(dados)
    return avaliacao, arquivo
