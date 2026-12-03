import io
import urllib.error

import pytest

import util
from fontes import linkedin

CARD = ('<li><a href="https://br.linkedin.com/jobs/view/vaga-{n}"></a>'
        '<h3 class="base-search-card__title">Analista {n}</h3></li>')


def pagina(inicio, quantas=10):
  return "".join(CARD.format(n=inicio + i) for i in range(quantas))


@pytest.fixture
def esperas(monkeypatch):
  dormidas = []
  monkeypatch.setattr(util.time, "sleep", dormidas.append)
  linkedin.zerar_ritmo()
  yield dormidas
  linkedin.zerar_ritmo()


def servidor(monkeypatch, respostas):
  """Cada item é o texto devolvido ou o código de erro HTTP, na ordem."""
  pedidos = []

  def abrir(pedido, timeout=0):
    pedidos.append(pedido.full_url)
    r = respostas.pop(0)
    if isinstance(r, int):
      raise urllib.error.HTTPError(pedido.full_url, r, "erro", {}, None)
    return io.BytesIO(r.encode())

  monkeypatch.setattr(util.urllib.request, "urlopen", abrir)
  return pedidos


def test_bloqueio_tenta_de_novo_com_espera_crescente(monkeypatch, esperas):
  pedidos = servidor(monkeypatch, [429, 429, 429, "ok"])
  assert linkedin.pedir("https://x") == "ok"
  assert len(pedidos) == 4
  assert esperas[:3] == [20, 40, 80]


def test_pausa_entre_pedidos_nao_muda_com_bloqueio(monkeypatch, esperas):
  servidor(monkeypatch, [429, "a", "b"])
  linkedin.pedir("https://x")
  linkedin.pedir("https://x")
  assert esperas == [20, linkedin.PAUSA, linkedin.PAUSA]


def test_bloqueio_total_para_de_insistir(monkeypatch, esperas):
  pedidos = servidor(monkeypatch, [429] * 40)
  for _ in range(linkedin.DESISTENCIAS_SEGUIDAS):
    assert linkedin.pedir("https://x") is None
  antes = len(pedidos)
  linkedin.pedir("https://x")
  assert len(pedidos) - antes == 2


def test_outro_erro_nao_ganha_as_esperas_longas(monkeypatch, esperas):
  pedidos = servidor(monkeypatch, [403])
  assert linkedin.pedir("https://x") is None
  assert len(pedidos) == 1


def test_pagina_que_falhou_volta_na_repescagem_com_as_seguintes(monkeypatch, esperas):
  respostas = [pagina(0)] + [429] * 4 + [pagina(100, 1)] + [pagina(10), pagina(20, 3)]
  pedidos = servidor(monkeypatch, respostas)
  vagas = linkedin.buscar([("a", linkedin.BRASIL, True, linkedin.MES, 3),
                           ("b", linkedin.BRASIL, True, linkedin.MES)])
  assert len(vagas) == 24
  assert "start=10" in pedidos[-2] and "start=20" in pedidos[-1]


def test_repescagem_acontece_uma_vez_so(monkeypatch, esperas):
  pedidos = servidor(monkeypatch, [429] * 8)
  assert linkedin.buscar([("a", linkedin.BRASIL, True, linkedin.MES)]) == []
  assert len(pedidos) == 8
