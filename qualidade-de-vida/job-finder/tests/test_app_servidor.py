import json
import os
import socket
import sys
import threading
import time
import urllib.error
import urllib.request

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import perfil, servidor  # noqa: E402


def porta_livre():
  with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    return s.getsockname()[1]


def vaga(titulo, link=None):
  return {"titulo": titulo, "empresa": "Acme", "link": link or f"https://x/{titulo}",
          "local": "Brasil", "modelo": "remoto", "descricao": ""}


def coletor_falso(vagas, falhas=None, espera=None):
  def coletor(perfil_, progresso=None):
    if progresso:
      progresso("Buscando em Falsa...")
    if espera:
      espera.wait(5)
    return {"vagas": {"remoto": list(vagas), "hibrido": [], "presencial": []},
            "cortes": {"cargo não casa": 3}, "falhas": falhas or {}}
  return coletor


class Cliente:
  def __init__(self, pasta, coletor):
    self.srv = servidor.criar_servidor(str(pasta), coletor=coletor, porta_inicial=porta_livre())
    self.base = f"http://127.0.0.1:{self.srv.server_port}"
    threading.Thread(target=self.srv.serve_forever, daemon=True).start()

  def pedir(self, metodo, rota, corpo=None):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(self.base + rota, data=dados, method=metodo,
                                 headers={"Content-Type": "application/json"})
    try:
      with urllib.request.urlopen(req) as r:
        return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
      return e.code, json.loads(e.read() or b"null")

  def esperar_fim(self):
    for _ in range(100):
      if not self.pedir("GET", "/api/status")[1]["rodando"]:
        return
      time.sleep(0.05)
    raise AssertionError("coleta não terminou")

  def fechar(self):
    self.srv.shutdown()
    self.srv.server_close()


@pytest.fixture
def cliente_factory(tmp_path):
  criados = []

  def criar(coletor, pasta=None):
    c = Cliente(pasta or tmp_path, coletor)
    criados.append(c)
    return c

  yield criar
  for c in criados:
    c.fechar()


def perfil_valido():
  p = perfil.perfil_padrao()
  p["remoto"].update(ativo=True, cargos=["Designer"])
  return p


def test_perfil_invalido_devolve_400_com_problemas(cliente_factory):
  c = cliente_factory(coletor_falso([]))
  codigo, corpo = c.pedir("PUT", "/api/perfil", perfil.perfil_padrao())
  assert codigo == 400 and corpo["problemas"]


def test_perfil_valido_e_salvo_e_lido(cliente_factory):
  c = cliente_factory(coletor_falso([]))
  assert c.pedir("PUT", "/api/perfil", perfil_valido())[0] == 200
  assert c.pedir("GET", "/api/perfil")[1]["perfil"]["remoto"]["cargos"] == ["Designer"]


def test_atualizar_duas_vezes_devolve_409(cliente_factory):
  espera = threading.Event()
  c = cliente_factory(coletor_falso([vaga("A")], espera=espera))
  c.pedir("PUT", "/api/perfil", perfil_valido())
  assert c.pedir("POST", "/api/atualizar")[0] == 202
  assert c.pedir("POST", "/api/atualizar")[0] == 409
  espera.set()
  c.esperar_fim()


def test_atualizar_sem_perfil_valido_devolve_400(cliente_factory):
  c = cliente_factory(coletor_falso([]))
  assert c.pedir("POST", "/api/atualizar")[0] == 400


def test_falhas_aparecem_no_status(cliente_factory):
  c = cliente_factory(coletor_falso([], falhas={"LinkedIn": "bloqueada"}))
  c.pedir("PUT", "/api/perfil", perfil_valido())
  c.pedir("POST", "/api/atualizar")
  c.esperar_fim()
  assert c.pedir("GET", "/api/status")[1]["falhas"] == {"LinkedIn": "bloqueada"}


def test_vagas_descartadas_nao_voltam(cliente_factory):
  c = cliente_factory(coletor_falso([vaga("A"), vaga("B")]))
  c.pedir("PUT", "/api/perfil", perfil_valido())
  c.pedir("POST", "/api/atualizar")
  c.esperar_fim()
  assert c.pedir("POST", "/api/acao", {"link": "https://x/A", "acao": "descartada"})[0] == 200
  vagas = c.pedir("GET", "/api/vagas")[1]
  assert [v["titulo"] for v in vagas["vagas"]["remoto"]] == ["B"]
  assert vagas["cortes"] == {"cargo não casa": 3}


def test_acao_em_vaga_desconhecida_devolve_404(cliente_factory):
  c = cliente_factory(coletor_falso([]))
  assert c.pedir("POST", "/api/acao", {"link": "https://nada", "acao": "descartada"})[0] == 404


def test_porta_ocupada_usa_a_proxima(tmp_path):
  porta = porta_livre()
  with socket.socket() as ocupada:
    ocupada.bind(("127.0.0.1", porta))
    ocupada.listen()
    srv = servidor.criar_servidor(str(tmp_path), coletor=coletor_falso([]), porta_inicial=porta)
    try:
      assert srv.server_port != porta
    finally:
      srv.server_close()


def test_ultima_coleta_sobrevive_a_reinicio(cliente_factory, tmp_path):
  c = cliente_factory(coletor_falso([vaga("A")]))
  c.pedir("PUT", "/api/perfil", perfil_valido())
  c.pedir("POST", "/api/atualizar")
  c.esperar_fim()
  c2 = cliente_factory(coletor_falso([]))
  assert [v["titulo"] for v in c2.pedir("GET", "/api/vagas")[1]["vagas"]["remoto"]] == ["A"]


def test_candidaturas_lista_o_historico(cliente_factory):
  c = cliente_factory(coletor_falso([vaga("A")]))
  c.pedir("PUT", "/api/perfil", perfil_valido())
  c.pedir("POST", "/api/atualizar")
  c.esperar_fim()
  c.pedir("POST", "/api/acao", {"link": "https://x/A", "acao": "candidatei"})
  historico = c.pedir("GET", "/api/candidaturas")[1]
  assert [h["titulo"] for h in historico] == ["A"]


def test_vaga_nova_vem_marcada_so_na_coleta_em_que_apareceu(cliente_factory):
  vagas = [vaga("A")]
  c = cliente_factory(coletor_falso(vagas))
  c.pedir("PUT", "/api/perfil", perfil_valido())
  c.pedir("POST", "/api/atualizar")
  c.esperar_fim()
  vagas.append(vaga("B"))
  c.pedir("POST", "/api/atualizar")
  c.esperar_fim()
  marcadas = {v["titulo"]: v["nova"] for v in c.pedir("GET", "/api/vagas")[1]["vagas"]["remoto"]}
  assert marcadas == {"A": False, "B": True}
  c.pedir("GET", "/api/vagas")  # ler de novo não muda nada
  assert c.pedir("GET", "/api/vagas")[1]["vagas"]["remoto"][1]["nova"] is True
