"""Regras de leitura de vagas usadas pelo app (autônomo, sem módulos de fora)."""
import re

from util import empresa_base, normalizar

DIAS_PARA_ESQUECER = 120


def chaves(vaga):
  """Três chaves por vaga: o link, título+empresa e título+empresa sem
  sufixos (Ltda, Tecnologia, Brasil...). As duas últimas pegam a mesma vaga
  publicada em duas fontes ("Vetta Tecnologia" no Gupy, "Vetta" no LinkedIn).
  As chaves antigas continuam valendo: a memória já guardada não se perde."""
  titulo = normalizar(vaga["titulo"])
  return [
      vaga["link"].split("?")[0].rstrip("/"),
      f"{titulo}|{normalizar(vaga['empresa'])}",
      f"{titulo}|{empresa_base(vaga['empresa'])}",
  ]


# --- LOCAL ---
PADRAO_BRASIL = re.compile(
    r"\bbrazil\b|\bbrasil\b|"
    # O LinkedIn às vezes dá só a região metropolitana, sem o país.
    r"greater (rio de janeiro|sao paulo|porto alegre|belo horizonte|curitiba|campinas|"
    r"recife|fortaleza|salvador|brasilia|florianopolis|goiania|vitoria\b)")
PADRAO_RESTRITO = re.compile(
    r"(based|located|reside|residing|resident|living) in (the )?"
    r"(us|u\.s\.|usa|united states|uk|united kingdom|europe|eu|canada)\b|"
    r"(right|authori[sz]ed|eligible|permission) to (live and )?work in (the )?"
    r"(us|u\.s\.|united states|uk|united kingdom|eu|europe|canada)|"
    r"\b(us|uk|eu)[- ]only|not eligible for sponsorship|"
    r"(unable|not able) to (offer|provide) (visa )?sponsorship|"
    r"remote candidates in the (uk|us)|candidates currently based in"
)

# Modelo de trabalho escrito na descrição. Híbrido e presencial são testados
# antes de remoto: "remote flex days" numa vaga 4 dias no escritório é híbrida.
_HIBRIDO = re.compile(r"hibrid|hybrid")
_BENEFICIO_HOME = re.compile(
    r"(auxilio|ajuda de custo|verba|vale|bonus|beneficio|stipend|allowance)"
    r"\s*(de |para |-)?\s*home ?office|home ?office\s*(allowance|stipend)")
_PRESENCIAL = re.compile(
    r"100% presencial|modalidade:? presencial|modelo de trabalho:? presencial|"
    r"trabalho presencial|atuacao presencial|\bon-?site\b|in[- ]office|"
    r"office.{0,30}(\d|four|five|three) days a week"
)
_REMOTO = re.compile(
    r"100% remot|totalmente remot|trabalho remoto|modalidade:? remot|"
    r"modelo de trabalho:? remot|home ?office|fully remote|remote[- ]first|"
    r"\bead\b|educacao a distancia|ensino a distancia|aulas? online|"
    r"\bremote (role|position|job|work|opportunity)|(role|position|job) is remote|"
    r"work from (home|anywhere)|\bremot[eo]\b"
)


def modelo_pela_descricao(titulo, local, descricao):
  """'remoto', 'hibrido', 'presencial' ou '' lendo título, local e descrição."""
  topo = normalizar(f"{titulo} {local}")
  if re.search(r"\bremot[eo]\b|home office|work from home", topo):
    return "remoto"
  if _HIBRIDO.search(topo):
    return "hibrido"
  # "Auxílio home office: R$ 200" é benefício, não o modelo da vaga.
  texto = _BENEFICIO_HOME.sub("", normalizar(descricao))
  if _HIBRIDO.search(texto):
    return "hibrido"
  if _PRESENCIAL.search(texto):
    return "presencial"
  if _REMOTO.search(texto):
    return "remoto"
  return ""


_NUM = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5,
        "one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
_N = r"(\d|um|uma|dois|duas|tres|quatro|cinco|one|two|three|four|five)"
_DIAS = r"(dias?|vezes|days?|x)"
_ESCRITORIO = r"presenc|escritorio|office|on-?site|na empresa|sede"
_HOME = r"remot|home ?office|casa|home"


# Local que não amarra a vaga a um país: vazio, só "Remote", ou uma região



# "3 dias presenciais", "3x por semana no escritório", "3 days in the office"
_PADROES_PRESENCIAL = [
    re.compile(rf"{_N}\s*{_DIAS}\s*(por semana\s*)?(de |no |na |em |in |at |on )?(the )?({_ESCRITORIO})"),
    re.compile(rf"({_ESCRITORIO})\D{{0,25}}?{_N}\s*{_DIAS}"),
    re.compile(rf"{_N}\s*{_DIAS}\s*(por|na|a|per|in a)\s*(semana|week)\D{{0,40}}({_ESCRITORIO})"),
    re.compile(rf"({_ESCRITORIO})\D{{0,40}}{_N}\s*{_DIAS}\s*(por|na|a|per|in a)\s*(semana|week)"),
    # "atuar de forma híbrida (2x na semana)"
    re.compile(rf"(hibrid|hybrid)\D{{0,40}}?{_N}\s*(x|vezes|dias?|days?)\s*(por|na|a|per|in a)\s*(semana|week)"),
]
# "2 dias remotos / home office": o resto da semana é no escritório.
_PADRAO_REMOTO = re.compile(rf"{_N}\s*{_DIAS}\s*(por semana\s*)?(de |em |in |at )?({_REMOTO})")


def _numero(s):
  return int(s) if s.isdigit() else _NUM.get(s)


def dias_presenciais(texto):
  """Dias por semana no escritório lidos no texto, ou None se não diz."""
  t = normalizar(texto)
  for padrao in _PADROES_PRESENCIAL:
    for m in padrao.finditer(t):
      n = next((_numero(g) for g in m.groups() if g and _numero(g)), None)
      if n and 1 <= n <= 5:
        return n
  m = _PADRAO_REMOTO.search(t)
  if m:
    n = _numero(m.group(1))
    if n and 1 <= n <= 4:
      return 5 - n
  return None


