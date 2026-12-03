"""Aplica o perfil às vagas: cada modelo tem os seus cargos, cidades e regras."""
import re

import classificacao
import hibrido_rj
from app import perfil as perfil_mod
from util import empresa_base, normalizar


def _palavras(texto):
  return re.findall(r"[a-z0-9]+", normalizar(texto))


def _casa(termo, titulo_palavras):
  """Todas as palavras do termo aparecem no título, inteiras (ou no plural)."""
  alvo = set(titulo_palavras)
  return all(p in alvo or p + "s" in alvo for p in _palavras(termo))


def _cargo_casado(titulo, cargos):
  palavras = _palavras(titulo)
  return next((c for c in cargos if _palavras(c) and _casa(c, palavras)), None)


def _na_cidade(local, cidades):
  local_norm = normalizar(local)
  return any(normalizar(c) in local_norm for c in cidades)


def _exige_morar_fora(vaga):
  if classificacao.PADRAO_BRASIL.search(normalizar(vaga["local"])):
    return False
  return bool(classificacao.PADRAO_RESTRITO.search(normalizar(vaga["descricao"])))


def filtrar(vagas, perfil):
  """Devolve ({modelo: [vagas]}, {motivo: quantidade de vagas cortadas})."""
  por_modelo = {m: [] for m in perfil_mod.MODELOS}
  cortes = {}

  def cortar(motivo):
    cortes[motivo] = cortes.get(motivo, 0) + 1

  evitar = {empresa_base(e) for e in perfil["empresas_evitar"]}
  for original in vagas:
    vaga = dict(original)
    if empresa_base(vaga["empresa"]) in evitar:
      cortar("empresa a evitar")
      continue
    if not vaga.get("modelo"):
      vaga["modelo"] = classificacao.modelo_pela_descricao(
          vaga["titulo"], vaga["local"], vaga["descricao"])
    modelo = vaga["modelo"]
    if modelo not in perfil_mod.MODELOS:
      cortar("modelo não informado")
      continue
    bloco = perfil[modelo]
    if not bloco["ativo"]:
      cortar("modelo desligado")
      continue
    cargo = _cargo_casado(vaga["titulo"], bloco["cargos"])
    if cargo is None:
      cortar("cargo não casa")
      continue
    if _cargo_casado(vaga["titulo"], bloco["palavras_excluir"]):
      cortar("palavra excluída")
      continue
    if modelo in ("hibrido", "presencial") and not _na_cidade(vaga["local"], bloco["cidades"]):
      cortar("cidade")
      continue
    if modelo == "remoto" and not bloco["aceita_exterior"] and _exige_morar_fora(vaga):
      cortar("exige morar fora")
      continue
    if modelo == "hibrido":
      dias = hibrido_rj.dias_presenciais(f"{vaga['titulo']} {vaga['descricao']}")
      if dias is not None and dias > bloco["max_dias_escritorio"]:
        cortar("dias no escritório")
        continue
      if dias is None and bloco["exige_dias"]:
        cortar("dias não informados")
        continue
      vaga["dias_escritorio"] = dias
    vaga["cargo_casado"] = cargo
    por_modelo[modelo].append(vaga)
  return por_modelo, cortes


def aguarda_descricao(vaga, perfil):
  """Vaga sem modelo informado, de empresa que não foi evitada e com cargo que
  serve: a descrição, lida depois, diz se é remota, híbrida ou presencial."""
  if vaga.get("modelo"):
    return False
  if classificacao.modelo_pela_descricao(vaga["titulo"], vaga["local"], vaga["descricao"]):
    return False
  if empresa_base(vaga["empresa"]) in {empresa_base(e) for e in perfil["empresas_evitar"]}:
    return False
  return any(_cargo_casado(vaga["titulo"], perfil[m]["cargos"])
             for m in perfil_mod.modelos_ativos(perfil))
