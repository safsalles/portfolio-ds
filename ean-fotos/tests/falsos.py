"""Dublês de rede para os testes: nenhum teste acessa a internet."""
import json


class Resposta:
    def __init__(self, status=200, corpo=b"", tipo="application/json"):
        if isinstance(corpo, (dict, list)):
            corpo = json.dumps(corpo)
        self.content = corpo.encode() if isinstance(corpo, str) else corpo
        self.status_code = status
        self.headers = {"content-type": tipo}
        self.encoding = "utf-8"

    @property
    def text(self):
        return self.content.decode("utf-8", "replace")

    def json(self):
        return json.loads(self.content)

    def iter_content(self, tamanho):
        for i in range(0, len(self.content), tamanho):
            yield self.content[i:i + tamanho]

    def close(self):
        pass


class SessaoFalsa:
    """Responde com uma fila de respostas ou com um dicionário url -> resposta."""

    def __init__(self, respostas):
        self.respostas = respostas
        self.chamadas = []

    def _responder(self, url, kwargs):
        self.chamadas.append((url, kwargs))
        if isinstance(self.respostas, dict):
            resposta = self.respostas[url]
        else:
            resposta = self.respostas.pop(0)
        if isinstance(resposta, Exception):
            raise resposta
        return resposta

    def get(self, url, **kwargs):
        return self._responder(url, kwargs)

    def post(self, url, **kwargs):
        return self._responder(url, kwargs)
