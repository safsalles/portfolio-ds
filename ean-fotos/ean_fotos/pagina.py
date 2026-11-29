"""Texto das páginas de origem, usado para confirmar o EAN."""
import hashlib
import time
from pathlib import Path
from urllib.parse import urlsplit

import requests

from ean_fotos.cache import gravar_json, ler_json

LIMITE_BYTES = 2 * 1024 * 1024
PAUSA = 1.0
CABECALHOS = {"User-Agent": "ean-fotos/0.1"}


class Paginas:
    def __init__(self, pasta_cache: Path, sessao=None, esperar=time.sleep,
                 relogio=time.monotonic):
        self.pasta = Path(pasta_cache)
        self.sessao = sessao or requests.Session()
        self.esperar = esperar
        self.relogio = relogio
        self._ultimo_acesso: dict[str, float] = {}

    def texto(self, url: str) -> str | None:
        """HTML da página (até 2 MB) ou None se não der para ler."""
        try:
            partes = urlsplit(url)
        except ValueError:
            return None
        if partes.scheme not in ("http", "https") or not partes.netloc:
            return None
        arquivo = self.pasta / (hashlib.sha256(url.encode()).hexdigest() + ".json")
        guardado = ler_json(arquivo)
        if guardado is not None:
            return guardado["texto"]
        anterior = self._ultimo_acesso.get(partes.netloc)
        if anterior is not None and self.relogio() - anterior < PAUSA:
            self.esperar(PAUSA - (self.relogio() - anterior))
        texto = self._baixar(url)
        self._ultimo_acesso[partes.netloc] = self.relogio()
        gravar_json(arquivo, {"texto": texto})
        return texto

    def _baixar(self, url: str) -> str | None:
        try:
            resposta = self.sessao.get(url, headers=CABECALHOS, timeout=10, stream=True)
            try:
                tipo = resposta.headers.get("content-type", "").lower()
                if resposta.status_code != 200 or not tipo.startswith("text/html"):
                    return None
                dados = bytearray()
                for pedaco in resposta.iter_content(65536):
                    dados += pedaco
                    if len(dados) >= LIMITE_BYTES:
                        break
            finally:
                resposta.close()
            try:
                return bytes(dados[:LIMITE_BYTES]).decode(resposta.encoding or "utf-8",
                                                          "replace")
            except LookupError:
                return bytes(dados[:LIMITE_BYTES]).decode("utf-8", "replace")
        except (requests.RequestException, ValueError):
            return None
