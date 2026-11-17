"""Testes das correções da revisão final do branch."""
import glob
import http.client
import os
import socket
import sys
import threading

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import coleta, estado, perfil, servidor, sugestoes  # noqa: E402


def vaga(titulo, empresa="Acme", modelo="remoto", link=None, descricao=""):
  return {"titulo": titulo, "empresa": empresa, "link": link or f"https://x/{titulo}/{empresa}",
          "local": "Brasil", "modelo": modelo, "descricao": descricao, "fonte": "Falsa"}


def perfil_remoto():
  p = perfil.perfil_padrao()
  p["remoto"].update(ativo=True, cargos=["Designer"])
  return p


def sem_descricao(lista, progresso):
  return None


# --- coleta ---

def test_empresa_evitada_com_vaga_sem_modelo_nao_derruba_a_busca():
  p = perfil_remoto()
  p["empresas_evitar"] = ["Evitada"]
  vagas = [vaga("Designer A", empresa="Evitada", modelo="", link="https://x/1"),
           vaga("Designer B", modelo="", link="https://x/2"),
           vaga("Designer C", modelo="", link="https://x/3")]
  res = coleta.coletar(p, fontes={"F": lambda t, c, m, b: vagas}, completar=sem_descricao)
  assert res["cortes"] == {"empresa a evitar": 1, "modelo não informado": 2}


def test_fonte_que_nao_traz_nenhuma_vaga_vira_aviso():
  res = coleta.coletar(perfil_remoto(), fontes={
      "Muda": lambda t, c, m, b: [], "Boa": lambda t, c, m, b: [vaga("Designer UI")]})
  assert "nenhuma vaga" in res["falhas"]["Muda"] and "Boa" not in res["falhas"]


def test_fonte_que_nao_se_aplica_nao_vira_aviso():
  res = coleta.coletar(perfil_remoto(), fontes={"NaoSeAplica": lambda t, c, m, b: None})
  assert res["falhas"] == {}


def test_remotar_so_com_remoto_ativo_devolve_none():
  assert coleta.fontes_reais()["Remotar"](["Designer"], [], ["hibrido"], None) is None


def test_afinidade_usa_so_as_ferramentas_do_perfil_atual():
  p = perfil_remoto()
  p["ferramentas"] = ["Figma", "Procreate"]
  d = "Usamos Figma e Procreate."
  res = coleta.coletar(p, fontes={"F": lambda t, c, m, b: [vaga("Designer UI", descricao=d)]},
                       completar=sem_descricao)
  assert res["vagas"]["remoto"][0]["afinidade"] == (100, ["Figma", "Procreate"], [])


# --- estado ---

def test_estado_corrompido_e_guardado_antes_de_ser_sobrescrito(tmp_path):
  caminho = tmp_path / "estado.json"
  caminho.write_text("{ historico perdido", encoding="utf-8")
  assert estado.carregar(str(caminho)) == {}
  copias = glob.glob(str(tmp_path / "estado.json.corrompido-*"))
  assert len(copias) == 1
  assert open(copias[0], encoding="utf-8").read() == "{ historico perdido"


def test_salvar_em_paralelo_nao_quebra(tmp_path):
  caminho = str(tmp_path / "estado.json")
  erros = []

  def gravar(n):
    try:
      for i in range(30):
        estado.salvar({"n": n, "i": i}, caminho)
    except Exception as erro:  # noqa: BLE001
      erros.append(erro)

  threads = [threading.Thread(target=gravar, args=(n,)) for n in range(6)]
  for t in threads:
    t.start()
  for t in threads:
    t.join()
  assert erros == [] and "n" in estado.carregar(caminho)


# --- servidor ---

def coletor_vazio(perfil_, progresso=None):
  return {"vagas": {"remoto": [], "hibrido": [], "presencial": []}, "cortes": {}, "falhas": {}}


@pytest.fixture
def servidor_no_ar(tmp_path):
  with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    porta = s.getsockname()[1]
  srv = servidor.criar_servidor(str(tmp_path), coletor=coletor_vazio, porta_inicial=porta)
  threading.Thread(target=srv.serve_forever, daemon=True).start()
  yield srv
  srv.shutdown()
  srv.server_close()


def pedir(srv, metodo, rota, cabecalhos=None, corpo=None):
  conexao = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=5)
  conexao.request(metodo, rota, body=corpo, headers=cabecalhos or {})
  resposta = conexao.getresponse()
  resposta.read()
  conexao.close()
  return resposta.status


def test_host_de_outro_site_e_recusado(servidor_no_ar):
  assert pedir(servidor_no_ar, "GET", "/api/perfil", {"Host": "evil.example.com"}) == 403
  assert pedir(servidor_no_ar, "GET", "/api/perfil") == 200


def test_origin_de_outro_site_e_recusado(servidor_no_ar):
  assert pedir(servidor_no_ar, "POST", "/api/atualizar", {"Origin": "https://evil.example.com"}) == 403


def test_origin_da_propria_pagina_e_aceito(servidor_no_ar):
  origem = f"http://127.0.0.1:{servidor_no_ar.server_port}"
  assert pedir(servidor_no_ar, "GET", "/api/status", {"Origin": origem}) == 200


def test_segunda_instancia_nao_divide_a_porta(servidor_no_ar, tmp_path):
  outra = servidor.criar_servidor(str(tmp_path / "outra"), coletor=coletor_vazio,
                                  porta_inicial=servidor_no_ar.server_port)
  try:
    assert outra.server_port != servidor_no_ar.server_port
  finally:
    outra.server_close()


def test_rota_de_sugestoes(servidor_no_ar):
  conexao = http.client.HTTPConnection("127.0.0.1", servidor_no_ar.server_port, timeout=5)
  conexao.request("GET", "/api/sugestoes?q=designer")
  resposta = conexao.getresponse()
  assert resposta.status == 200 and b"UI Designer" in resposta.read()
  conexao.close()


# --- sugestões de cargos ---

def test_sugerir_a_partir_de_uma_palavra():
  assert "UI Designer" in sugestoes.sugerir("designer")
  assert "Analista de BI" in sugestoes.sugerir("DADOS")


def test_sugerir_sem_acento_e_por_pedaco():
  assert "Assistente Administrativo" in sugestoes.sugerir("administrativ")


def test_sugerir_palavra_desconhecida_ou_vazia_devolve_lista_vazia():
  assert sugestoes.sugerir("xyzqq") == [] and sugestoes.sugerir("  ") == []
