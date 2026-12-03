import json
from datetime import date, timedelta

import pytest

from fontes import linkedin

ABERTA = '<div class="show-more-less-html__markup">Trabalho 100% remoto</div>'
FECHADA = "<p>No longer accepting applications</p>" + ABERTA


def vaga(n=1):
  return {"link": f"https://br.linkedin.com/jobs/view/analista-{n}", "descricao": "",
          "fonte": "LinkedIn"}


@pytest.fixture
def memoria(tmp_path):
  caminho = tmp_path / "lidas.jsonl"
  linkedin.usar_memoria(str(caminho))
  yield caminho
  linkedin.usar_memoria(None)


def site(monkeypatch, *respostas):
  """Troca o download por respostas prontas; devolve a lista de pedidos."""
  fila, pedidos = list(respostas), []

  def pedir(url):
    pedidos.append(url)
    return fila.pop(0)

  monkeypatch.setattr(linkedin, "pedir", pedir)
  return pedidos


def anotar(caminho, dias, **dados):
  lida = (date.today() - timedelta(days=dias)).isoformat()
  with open(caminho, "a", encoding="utf-8") as f:
    f.write(json.dumps({"id": "1", "lida": lida, **dados}) + "\n")
  linkedin.usar_memoria(str(caminho))


def test_vaga_lida_nao_e_aberta_de_novo_na_rodada_seguinte(monkeypatch, memoria):
  pedidos = site(monkeypatch, ABERTA)
  assert linkedin.completar_descricao(vaga())
  linkedin.usar_memoria(str(memoria))  # rodada seguinte: relê o arquivo
  de_novo = vaga()
  assert linkedin.ja_lida(de_novo)
  assert linkedin.completar_descricao(de_novo)
  assert de_novo["descricao"] == "Trabalho 100% remoto"
  assert len(pedidos) == 1


def test_vaga_encerrada_continua_encerrada_sem_novo_pedido(monkeypatch, memoria):
  pedidos = site(monkeypatch, FECHADA)
  assert not linkedin.completar_descricao(vaga())
  de_novo = vaga()
  assert not linkedin.completar_descricao(de_novo)
  assert de_novo["encerrada"]
  assert len(pedidos) == 1


@pytest.mark.parametrize("resposta", [None, "<html>entre para ver a vaga</html>"])
def test_leitura_que_nao_deu_certo_nao_e_guardada(monkeypatch, memoria, resposta):
  site(monkeypatch, resposta)
  linkedin.completar_descricao(vaga())
  assert not linkedin.ja_lida(vaga())


def test_leitura_velha_e_esquecida(monkeypatch, memoria):
  anotar(memoria, linkedin.DIAS_NA_MEMORIA + 1, descricao="antiga")
  assert not linkedin.ja_lida(vaga())
  assert memoria.read_text(encoding="utf-8") == ""


def test_linha_estragada_nao_derruba_a_memoria(monkeypatch, memoria):
  memoria.write_text("{cortada\n", encoding="utf-8")
  anotar(memoria, 0, descricao="boa")
  assert linkedin.ja_lida(vaga())


def test_sem_memoria_ligada_abre_sempre(monkeypatch):
  pedidos = site(monkeypatch, ABERTA, ABERTA)
  linkedin.completar_descricao(vaga())
  linkedin.completar_descricao(vaga())
  assert len(pedidos) == 2


def test_aprovada_vinda_da_memoria_e_conferida_e_sai_se_fechou(monkeypatch, memoria):
  anotar(memoria, 1, descricao="antiga")
  v = vaga()
  linkedin.completar_descricao(v)
  pedidos = site(monkeypatch, FECHADA)
  assert linkedin.tirar_encerradas([v]) == []
  assert len(pedidos) == 1
  assert not linkedin.completar_descricao(vaga())


def test_aprovada_conferida_nao_e_aberta_duas_vezes_no_dia(monkeypatch, memoria):
  anotar(memoria, 1, descricao="antiga")
  v = vaga()
  linkedin.completar_descricao(v)
  pedidos = site(monkeypatch, ABERTA)
  assert linkedin.tirar_encerradas([v]) == [v]
  assert linkedin.tirar_encerradas([v]) == [v]
  assert len(pedidos) == 1


def test_na_duvida_a_vaga_fica_e_as_outras_nao_geram_pedido(monkeypatch, memoria):
  anotar(memoria, 1, descricao="antiga")
  v = vaga()
  linkedin.completar_descricao(v)
  de_hoje = vaga(2)
  outra = {"link": "https://x.gupy.io/job/3", "fonte": "Gupy", "descricao": ""}
  pedidos = site(monkeypatch, None)
  assert linkedin.tirar_encerradas([v, de_hoje, outra]) == [v, de_hoje, outra]
  assert len(pedidos) == 1
