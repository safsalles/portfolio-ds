"""Coleta as vagas das fontes guiada pelo perfil e entrega já filtradas."""
import afinidade
import memoria
from app import filtro, perfil as perfil_mod
from fontes import glassdoor, gupy, infojobs, linkedin, remotar, vagas_com

MAX_DESCRICOES = 60  # páginas de vaga abertas para ler a descrição
FONTES_COM_NAVEGADOR = ("Glassdoor", "InfoJobs", "Remotar")


def fontes_reais():
  """nome -> função (termos, cidades, modelos, browser) -> vagas."""

  def _gupy(termos, cidades, modelos, browser):
    vagas = gupy.buscar(termos)
    for cidade in cidades:
      vagas += gupy.buscar_cidade(cidade)
    return vagas

  def _linkedin(termos, cidades, modelos, browser):
    so_remoto = modelos == ["remoto"]
    vagas = linkedin.buscar([(t, linkedin.BRASIL, so_remoto, linkedin.MES, 2) for t in termos])
    for cidade in cidades:
      vagas += linkedin.buscar_cidade(f"{cidade}, Brazil")
    return vagas

  def _so_remoto(buscar):
    def fonte(termos, cidades, modelos, browser):
      return buscar(termos, browser) if "remoto" in modelos else None
    return fonte

  return {
      "Gupy": _gupy,
      "LinkedIn": _linkedin,
      "Glassdoor": _so_remoto(glassdoor.buscar),
      "InfoJobs": lambda termos, cidades, modelos, browser: infojobs.buscar(termos, browser),
      "Vagas.com": lambda termos, cidades, modelos, browser: vagas_com.buscar(termos),
      "Remotar": _so_remoto(remotar.buscar),
  }


def _sem_duplicadas(vagas):
  vistas, unicas = set(), []
  for v in vagas:
    chaves = memoria.chaves(v)
    if any(k in vistas for k in chaves):
      continue
    vistas.update(chaves)
    unicas.append(v)
  return unicas


def _completar_descricoes(vagas, progresso):
  """LinkedIn e Vagas.com não trazem a descrição na lista: abre a página só
  das vagas que sobraram, para conferir modelo, dias no escritório e exigências."""
  abertas = 0
  for v in vagas:
    if abertas >= MAX_DESCRICOES or len(v.get("descricao", "")) >= 600:
      continue
    try:
      if v["fonte"] == "LinkedIn":
        linkedin.completar_descricao(v)
      elif v["fonte"] == "Vagas.com":
        vagas_com.completar_descricao(v)
      else:
        continue
      abertas += 1
    except Exception as erro:  # noqa: BLE001 - uma vaga ruim não pode parar tudo
      progresso(f"Não consegui abrir a descrição de {v['link']}: {erro}")


def coletar(perfil, fontes=None, progresso=None, completar=None):
  problemas = perfil_mod.validar(perfil)
  if problemas:
    raise ValueError(" ".join(problemas))
  progresso = progresso or (lambda texto: None)
  modelos = perfil_mod.modelos_ativos(perfil)
  termos = []
  for m in modelos:
    termos += [c for c in perfil[m]["cargos"] if c not in termos]
  cidades = []
  for m in ("hibrido", "presencial"):
    if perfil[m]["ativo"]:
      cidades += [c for c in perfil[m]["cidades"] if c not in cidades]

  falhas, todas = {}, []
  reais = fontes is None
  fontes = fontes_reais() if reais else fontes
  navegador, contexto = None, None
  if reais and any(n in FONTES_COM_NAVEGADOR for n in fontes):
    try:
      from playwright.sync_api import sync_playwright
      contexto = sync_playwright().start()
      navegador = contexto.chromium.launch(headless=True)
    except Exception as erro:  # noqa: BLE001
      for nome in FONTES_COM_NAVEGADOR:
        falhas[nome] = f"navegador indisponível: {erro}"
  try:
    for nome, fonte in fontes.items():
      if nome in falhas:
        continue
      progresso(f"Buscando em {nome}...")
      try:
        achadas = fonte(termos, cidades, modelos, navegador)
        if achadas is None:  # a fonte não se aplica a este perfil
          continue
        if not achadas:
          falhas[nome] = "nenhuma vaga (a busca pode ter sido bloqueada)"
        todas += achadas
      except Exception as erro:  # noqa: BLE001 - uma fonte fora do ar não derruba as outras
        falhas[nome] = str(erro) or erro.__class__.__name__
  finally:
    if navegador:
      navegador.close()
    if contexto:
      contexto.stop()

  progresso("Filtrando pelo seu perfil...")
  unicas = _sem_duplicadas(todas)
  por_modelo, cortes = filtro.filtrar(unicas, perfil)
  # Vaga sem modelo e com cargo que serve não é cortada ainda: a descrição,
  # lida abaixo, diz se é remota, híbrida ou presencial.
  indefinidas = [v for v in unicas if filtro.aguarda_descricao(v, perfil)]
  if indefinidas:
    cortes["modelo não informado"] -= len(indefinidas)
    if not cortes["modelo não informado"]:
      del cortes["modelo não informado"]
  progresso("Lendo as descrições das vagas...")
  restantes = [v for lista in por_modelo.values() for v in lista] + indefinidas
  (completar or _completar_descricoes)(restantes, progresso)
  por_modelo, de_novo = filtro.filtrar(restantes, perfil)
  for motivo, n in de_novo.items():
    cortes[motivo] = cortes.get(motivo, 0) + n
  minhas = afinidade.minhas_do_perfil(perfil["ferramentas"])
  tabela = afinidade.compilados_do_perfil(perfil["ferramentas"])
  for lista in por_modelo.values():
    afinidade.completar(lista, minhas, tabela)
  return {"vagas": por_modelo, "cortes": cortes, "falhas": falhas}
