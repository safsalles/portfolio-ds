"""Cliente da busca de imagens da Serper, com cache e limite de cota."""
import hashlib
import json
import time
from pathlib import Path

import requests

from ean_fotos.pontuar import Candidato

URL = "https://google.serper.dev/images"
TENTATIVAS = 3


class ParadaError(Exception):
    """Não adianta continuar: chave inválida, cota esgotada ou limite atingido."""


class LimiteError(ParadaError):
    """O limite de buscas desta execução foi atingido."""


class BuscaError(Exception):
    """Falha só desta consulta; ela será tentada de novo na próxima execução."""


class Serper:
    def __init__(self, chave: str, pasta_cache: Path, limite: int,
                 sessao=None, esperar=time.sleep):
        self.chave = chave
        self.pasta = Path(pasta_cache)
        self.limite = limite
        self.sessao = sessao or requests.Session()
        self.esperar = esperar
        self.usadas = 0

    def _arquivo(self, consulta: str) -> Path:
        return self.pasta / (hashlib.sha256(consulta.encode()).hexdigest() + ".json")

    def em_cache(self, consulta: str) -> list[Candidato] | None:
        arquivo = self._arquivo(consulta)
        if not arquivo.exists():
            return None
        return _candidatos(json.loads(arquivo.read_text(encoding="utf-8")))

    def buscar(self, consulta: str) -> list[Candidato]:
        guardado = self.em_cache(consulta)
        if guardado is not None:
            return guardado
        corpo = self._chamar(consulta)
        self.pasta.mkdir(parents=True, exist_ok=True)
        self._arquivo(consulta).write_text(
            json.dumps(corpo, ensure_ascii=False), encoding="utf-8")
        return _candidatos(corpo)

    def _chamar(self, consulta: str) -> dict:
        if not self.chave:
            raise ParadaError("Defina SERPER_API_KEY no arquivo .env (veja .env.example).")
        falha = ""
        for tentativa in range(TENTATIVAS):
            if self.usadas >= self.limite:
                raise LimiteError(f"Limite de {self.limite} buscas atingido nesta execução.")
            if tentativa:
                self.esperar(2 ** tentativa)
            self.usadas += 1
            try:
                resposta = self.sessao.post(
                    URL, headers={"X-API-KEY": self.chave}, timeout=30,
                    json={"q": consulta, "gl": "br", "hl": "pt-br", "num": 10})
            except requests.RequestException as erro:
                falha = type(erro).__name__
                continue
            status = resposta.status_code
            if status in (401, 403) or (status != 200 and "credits" in resposta.text.lower()):
                raise ParadaError(f"A Serper recusou a chave ou a cota acabou (HTTP {status}).")
            if status == 429 or status >= 500:
                falha = f"HTTP {status}"
                continue
            if status != 200:
                raise BuscaError(f"HTTP {status}")
            try:
                corpo = resposta.json()
            except ValueError:
                raise BuscaError("resposta não é JSON") from None
            if not isinstance(corpo, dict) or not isinstance(corpo.get("images"), list):
                raise BuscaError("resposta sem a lista 'images'")
            return corpo
        raise BuscaError(f"falhou {TENTATIVAS} vezes ({falha})")


def _candidatos(corpo: dict) -> list[Candidato]:
    return [Candidato(titulo=str(item.get("title") or ""),
                      url_imagem=item["imageUrl"],
                      url_pagina=str(item.get("link") or ""),
                      largura=item.get("imageWidth"),
                      altura=item.get("imageHeight"),
                      posicao=item.get("position") or indice)
            for indice, item in enumerate(corpo["images"], start=1)
            if isinstance(item, dict) and item.get("imageUrl")]
