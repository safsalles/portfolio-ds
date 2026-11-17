"""Sugestões de cargos a partir de uma palavra ("designer" -> UI Designer...)."""
from util import normalizar

AREAS = {
    "design": ["UI Designer", "UX Designer", "Product Designer", "Designer Gráfico",
               "Designer de Interfaces", "Motion Designer", "Designer de Marca"],
    "dados": ["Analista de Dados", "Analista de BI", "Analytics", "Analista de Business Intelligence",
              "Analista de Pricing"],
    "administrativ": ["Assistente Administrativo", "Analista Administrativo",
                      "Auxiliar Administrativo", "Assistente de Escritório"],
    "marketing": ["Analista de Marketing", "Social Media", "Analista de Conteúdo",
                  "Assistente de Marketing"],
    "financ": ["Analista Financeiro", "Assistente Financeiro", "Analista de Controladoria"],
    "desenvolv": ["Desenvolvedor Front-end", "Desenvolvedor Back-end", "Desenvolvedor Full Stack"],
    "program": ["Desenvolvedor Front-end", "Desenvolvedor Back-end", "Desenvolvedor Full Stack"],
    "rh": ["Analista de RH", "Recrutador", "Analista de Recrutamento e Seleção"],
    "vendas": ["Analista Comercial", "Representante de Vendas", "Executivo de Contas"],
    "logistic": ["Analista de Logística", "Assistente de Logística", "Analista de Supply Chain"],
    "producao": ["Engenheiro de Produção", "Analista de PCP", "Analista de Planejamento"],
    "projeto": ["Gerente de Projetos", "Analista de Projetos", "Scrum Master"],
}
# Palavras que levam a uma área ("designer" e "ux" -> design).
SINONIMOS = {"designer": "design", "ux": "design", "ui": "design", "grafic": "design",
             "analytics": "dados", "bi": "dados", "admin": "administrativ",
             "dev": "desenvolv", "contabil": "financ", "recrut": "rh"}


def sugerir(texto, limite=8):
  """Cargos parecidos com o texto digitado, ou [] se nada combinar."""
  alvo = normalizar(texto or "").strip()
  if not alvo:
    return []
  sugeridos = []
  for chave, cargos in AREAS.items():
    if alvo in chave or chave in alvo:
      sugeridos += cargos
  for termo, area in SINONIMOS.items():
    if alvo == termo or (len(alvo) > 2 and alvo in termo) or termo in alvo.split():
      sugeridos += AREAS[area]
  for cargos in AREAS.values():
    sugeridos += [c for c in cargos if alvo in normalizar(c)]
  unicos = []
  for cargo in sugeridos:
    if cargo not in unicos:
      unicos.append(cargo)
  return unicos[:limite]
