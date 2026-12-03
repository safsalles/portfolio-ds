"""Servidor local: serve a página e a API usadas pelo programa."""
import json
import os
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from urllib.parse import parse_qs, urlparse

from app import coleta, estado as estado_mod, perfil as perfil_mod, sugestoes

PASTA_WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
ACOES = ("candidatei", "descartada", "nunca_empresa")


class Aplicacao:
  """Estado compartilhado entre as requisições."""

  def __init__(self, pasta_dados, coletor):
    self.pasta = pasta_dados
    self.coletor = coletor
    self.trava = threading.Lock()
    self.rodando = False
    self.etapa = ""
    self.erro = None
    self.falhas = {}

  def caminho(self, nome):
    return os.path.join(self.pasta, nome)

  def ler_coleta(self):
    try:
      with open(self.caminho("ultima_coleta.json"), encoding="utf-8") as f:
        return json.load(f)
    except (OSError, ValueError):
      return {"vagas": {m: [] for m in perfil_mod.MODELOS}, "cortes": {}, "falhas": {},
              "coletado_em": None}

  def rodar_coleta(self, perfil):
    try:
      res = self.coletor(perfil, progresso=self._avisar)
      todas = [v for lista in res["vagas"].values() for v in lista]
      with estado_mod.TRAVA:
        est = estado_mod.carregar(self.caminho("estado.json"))
        estado_mod.marcar_novas(todas, est)
        estado_mod.salvar(est, self.caminho("estado.json"))
      res["coletado_em"] = datetime.now().isoformat(timespec="seconds")
      tmp = self.caminho("ultima_coleta.json") + ".tmp"
      with open(tmp, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False)
      os.replace(tmp, self.caminho("ultima_coleta.json"))
      self.falhas = res.get("falhas", {})
      self.erro = None
    except Exception as erro:  # noqa: BLE001 - qualquer falha vira mensagem na tela
      self.erro = str(erro) or erro.__class__.__name__
    finally:
      with self.trava:
        self.rodando = False
        self.etapa = ""

  def _avisar(self, texto):
    self.etapa = texto


def _manipulador(app):
  class Manipulador(BaseHTTPRequestHandler):
    def log_message(self, *args):
      pass

    def _permitido(self):
      """Só a própria página: recusa Host e Origin de outros sites (um site
      aberto no navegador não pode mexer no programa local)."""
      porta = self.server.server_port
      aceitos = {f"127.0.0.1:{porta}", f"localhost:{porta}"}
      if self.headers.get("Host") not in aceitos:
        return False
      origem = self.headers.get("Origin")
      return origem is None or origem.replace("http://", "", 1) in aceitos

    def handle_one_request(self):
      try:
        super().handle_one_request()
      except ConnectionError:
        pass

    def _json(self, codigo, corpo):
      dados = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
      self.send_response(codigo)
      self.send_header("Content-Type", "application/json; charset=utf-8")
      self.send_header("Content-Length", str(len(dados)))
      self.end_headers()
      self.wfile.write(dados)

    def _corpo(self):
      tamanho = int(self.headers.get("Content-Length") or 0)
      try:
        return json.loads(self.rfile.read(tamanho) or b"null")
      except ValueError:
        return None

    def do_GET(self):
      if not self._permitido():
        return self._json(403, {"erro": "origem não permitida"})
      if self.path in ("/", "/index.html"):
        try:
          with open(os.path.join(PASTA_WEB, "index.html"), "rb") as f:
            dados = f.read()
        except OSError:
          return self._json(404, {"erro": "página não encontrada"})
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)
      elif self.path == "/api/perfil":
        p, aviso = perfil_mod.carregar(app.caminho("perfil.json"))
        self._json(200, {"perfil": p, "aviso": aviso})
      elif self.path == "/api/status":
        self._json(200, {"rodando": app.rodando, "etapa": app.etapa, "erro": app.erro,
                         "falhas": app.falhas})
      elif self.path == "/api/vagas":
        coletada = app.ler_coleta()
        est = estado_mod.carregar(app.caminho("estado.json"))
        vagas = {m: estado_mod.esconder(coletada["vagas"].get(m, []), est)
                 for m in perfil_mod.MODELOS}
        self._json(200, {"vagas": vagas, "cortes": coletada["cortes"],
                         "coletado_em": coletada.get("coletado_em")})
      elif self.path.startswith("/api/sugestoes"):
        q = parse_qs(urlparse(self.path).query).get("q", [""])[0]
        self._json(200, sugestoes.sugerir(q))
      elif self.path == "/api/candidaturas":
        self._json(200, estado_mod.historico(estado_mod.carregar(app.caminho("estado.json"))))
      else:
        self._json(404, {"erro": "não encontrado"})

    def do_PUT(self):
      if not self._permitido():
        return self._json(403, {"erro": "origem não permitida"})
      if self.path != "/api/perfil":
        return self._json(404, {"erro": "não encontrado"})
      novo = self._corpo()
      if not isinstance(novo, dict):
        return self._json(400, {"problemas": ["Perfil inválido."]})
      problemas = perfil_mod.validar(perfil_mod._completar(novo))
      if problemas:
        return self._json(400, {"problemas": problemas})
      perfil_mod.salvar(novo, app.caminho("perfil.json"))
      self._json(200, {"ok": True})

    def do_POST(self):
      if not self._permitido():
        return self._json(403, {"erro": "origem não permitida"})
      if self.path == "/api/atualizar":
        p, _ = perfil_mod.carregar(app.caminho("perfil.json"))
        problemas = perfil_mod.validar(p)
        if problemas:
          return self._json(400, {"problemas": problemas})
        with app.trava:
          if app.rodando:
            return self._json(409, {"erro": "Já há uma busca em andamento."})
          app.rodando, app.etapa, app.erro = True, "Começando...", None
        threading.Thread(target=app.rodar_coleta, args=(p,), daemon=True).start()
        return self._json(202, {"ok": True})
      if self.path == "/api/acao":
        corpo = self._corpo() or {}
        if corpo.get("acao") not in ACOES:
          return self._json(400, {"erro": "ação desconhecida"})
        todas = [v for lista in app.ler_coleta()["vagas"].values() for v in lista]
        vaga = next((v for v in todas if v["link"] == corpo.get("link")), None)
        if vaga is None:
          return self._json(404, {"erro": "vaga não encontrada"})
        caminho = app.caminho("estado.json")
        with estado_mod.TRAVA:
          est = estado_mod.marcar(estado_mod.carregar(caminho), vaga, corpo["acao"])
          estado_mod.salvar(est, caminho)
        return self._json(200, {"ok": True})
      self._json(404, {"erro": "não encontrado"})

  return Manipulador


class _Servidor(ThreadingHTTPServer):
  # No Windows, reaproveitar a porta deixaria duas cópias do programa escutando
  # na mesma porta, cada uma com a sua própria trava de busca.
  allow_reuse_address = False
  daemon_threads = True


def criar_servidor(pasta_dados, coletor=coleta.coletar, porta_inicial=8765):
  os.makedirs(pasta_dados, exist_ok=True)
  app = Aplicacao(pasta_dados, coletor)
  ultimo = None
  for porta in range(porta_inicial, porta_inicial + 20):
    try:
      return _Servidor(("127.0.0.1", porta), _manipulador(app))
    except OSError as erro:
      ultimo = erro
  raise OSError(f"Nenhuma porta livre a partir de {porta_inicial}: {ultimo}")
