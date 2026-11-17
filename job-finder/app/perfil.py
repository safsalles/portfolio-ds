"""Perfil de busca: o que a pessoa procura em cada modelo de trabalho."""
import copy
import json
import os

PASTA_DADOS = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "JobFinder")
ARQUIVO = "perfil.json"
MODELOS = ("remoto", "hibrido", "presencial")
ROTULO = {"remoto": "Remoto", "hibrido": "Híbrido", "presencial": "Presencial"}


def perfil_padrao():
  base = {"ativo": False, "cargos": [], "palavras_excluir": []}
  return {
      "ferramentas": [],
      "empresas_evitar": [],
      "remoto": {**base, "aceita_exterior": False},
      "hibrido": {**base, "cidades": [], "max_dias_escritorio": 2},
      "presencial": {**base, "cidades": []},
  }


def _caminho(caminho):
  return caminho or os.path.join(PASTA_DADOS, ARQUIVO)


def _completar(lido):
  """Põe por cima do padrão só o que veio com o tipo certo."""
  p = perfil_padrao()
  if not isinstance(lido, dict):
    return p
  for chave in ("ferramentas", "empresas_evitar"):
    if isinstance(lido.get(chave), list):
      p[chave] = [str(x) for x in lido[chave]]
  for modelo in MODELOS:
    bloco = lido.get(modelo)
    if not isinstance(bloco, dict):
      continue
    for chave, padrao in p[modelo].items():
      if chave not in bloco:
        continue
      valor = bloco[chave]
      if isinstance(padrao, bool) and isinstance(valor, bool):
        p[modelo][chave] = valor
      elif isinstance(padrao, int) and not isinstance(padrao, bool) and isinstance(valor, int):
        p[modelo][chave] = valor
      elif isinstance(padrao, list) and isinstance(valor, list):
        p[modelo][chave] = [str(x) for x in valor]
  return p


def carregar(caminho=None):
  """Devolve (perfil, aviso). Arquivo ausente: padrão sem aviso."""
  caminho = _caminho(caminho)
  if not os.path.exists(caminho):
    return perfil_padrao(), None
  try:
    with open(caminho, encoding="utf-8") as f:
      return _completar(json.load(f)), None
  except (OSError, ValueError):
    return perfil_padrao(), "Não consegui ler o seu perfil salvo; voltei ao padrão."


def salvar(perfil, caminho=None):
  caminho = _caminho(caminho)
  os.makedirs(os.path.dirname(caminho), exist_ok=True)
  tmp = caminho + ".tmp"
  with open(tmp, "w", encoding="utf-8") as f:
    json.dump(_completar(copy.deepcopy(perfil)), f, ensure_ascii=False, indent=2)
  os.replace(tmp, caminho)


def modelos_ativos(perfil):
  return [m for m in MODELOS if perfil.get(m, {}).get("ativo")]


def validar(perfil):
  """Problemas em português; lista vazia = perfil pronto para buscar."""
  ativos = modelos_ativos(perfil)
  if not ativos:
    return ["Ligue pelo menos um modelo (remoto, híbrido ou presencial)."]
  problemas = []
  for m in ativos:
    nome = ROTULO[m]
    if not perfil[m]["cargos"]:
      problemas.append(f"{nome}: informe pelo menos um cargo.")
    if m in ("hibrido", "presencial") and not perfil[m]["cidades"]:
      problemas.append(f"{nome}: informe pelo menos uma cidade.")
  return problemas
