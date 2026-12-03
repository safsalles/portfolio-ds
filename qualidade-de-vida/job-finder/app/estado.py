"""O que a pessoa já fez com as vagas: candidaturas, descartes, empresas
que não quer mais ver e as vagas que já apareceram (para o selo de nova)."""
import json
import os
import shutil
import threading
from datetime import date, datetime, timedelta

from app import local as memoria
from app import perfil
from util import empresa_base

ARQUIVO = "estado.json"
TRAVA = threading.RLock()  # leitura-modificação-escrita do estado, neste processo
DIAS_VISIVEL_CANDIDATEI = 30


def _caminho(caminho):
  return caminho or os.path.join(perfil.PASTA_DADOS, ARQUIVO)


def carregar(caminho=None):
  with TRAVA:
    return _carregar(_caminho(caminho))


def _carregar(caminho):
  try:
    with open(caminho, encoding="utf-8") as f:
      dados = json.load(f)
    return dados if isinstance(dados, dict) else {}
  except FileNotFoundError:
    return {}
  except (OSError, ValueError):
    # Guarda o arquivo estragado: o próximo salvar o sobrescreveria e o
    # histórico de candidaturas se perderia em silêncio.
    try:
      shutil.copyfile(caminho, f"{caminho}.corrompido-{datetime.now():%Y%m%d-%H%M%S}")
    except OSError:
      pass
    return {}


def salvar(estado, caminho=None):
  caminho = _caminho(caminho)
  os.makedirs(os.path.dirname(caminho), exist_ok=True)
  tmp = f"{caminho}.{os.getpid()}.{threading.get_ident()}.tmp"
  with TRAVA:
    with open(tmp, "w", encoding="utf-8") as f:
      json.dump(estado, f, ensure_ascii=False, indent=2)
    os.replace(tmp, caminho)


def _hoje(hoje):
  return hoje or date.today()


def _data(texto):
  return datetime.strptime(texto, "%Y-%m-%d").date()


def marcar(estado, vaga, acao, hoje=None):
  """Registra a ação da pessoa sobre a vaga e devolve o mesmo estado."""
  data = _hoje(hoje).isoformat()
  if acao == "descartada":
    estado.setdefault("descartadas", {}).update({k: data for k in memoria.chaves(vaga)})
  elif acao == "candidatei":
    estado.setdefault("candidaturas", []).append({
        "titulo": vaga["titulo"], "empresa": vaga["empresa"], "link": vaga["link"],
        "modelo": vaga.get("modelo", ""), "candidatei_em": data,
        "chaves": memoria.chaves(vaga)})
  elif acao == "nunca_empresa":
    base = empresa_base(vaga["empresa"])
    lista = estado.setdefault("empresas_nunca", [])
    if base not in lista:
      lista.append(base)
  else:
    raise ValueError(f"ação desconhecida: {acao}")
  return estado


def esconder(vagas, estado, hoje=None):
  """Tira descartadas, candidatadas há mais de 30 dias e empresas 'nunca mais'.
  As candidatadas recentes ficam, com `candidatei_em`."""
  hoje = _hoje(hoje)
  descartadas = estado.get("descartadas", {})
  nunca = set(estado.get("empresas_nunca", []))
  candidatadas = {}
  for c in estado.get("candidaturas", []):
    for k in c["chaves"]:
      candidatadas[k] = c["candidatei_em"]
  visiveis = []
  for vaga in vagas:
    chaves = memoria.chaves(vaga)
    if any(k in descartadas for k in chaves) or empresa_base(vaga["empresa"]) in nunca:
      continue
    quando = next((candidatadas[k] for k in chaves if k in candidatadas), None)
    if quando:
      if hoje - _data(quando) > timedelta(days=DIAS_VISIVEL_CANDIDATEI):
        continue
      vaga = {**vaga, "candidatei_em": quando}
    visiveis.append(vaga)
  return visiveis


def historico(estado):
  itens = [{k: v for k, v in c.items() if k != "chaves"}
           for c in estado.get("candidaturas", [])]
  return sorted(itens, key=lambda c: c["candidatei_em"], reverse=True)


def marcar_novas(vagas, estado, hoje=None):
  """Põe `nova: True` nas vagas que não apareceram em coletas anteriores e
  registra todas como vistas. A primeira coleta nunca marca nada como nova."""
  hoje = _hoje(hoje)
  primeira = "vistas" not in estado
  limite = (hoje - timedelta(days=memoria.DIAS_PARA_ESQUECER)).isoformat()
  vistas = {k: d for k, d in estado.get("vistas", {}).items() if d >= limite}
  for vaga in vagas:
    chaves = memoria.chaves(vaga)
    vaga["nova"] = (not primeira) and not any(k in vistas for k in chaves)
  for vaga in vagas:
    for k in memoria.chaves(vaga):
      vistas[k] = hoje.isoformat()
  estado["vistas"] = vistas
  return vagas
