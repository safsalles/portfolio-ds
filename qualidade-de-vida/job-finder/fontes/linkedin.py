"""LinkedIn pela busca pública de vagas (sem login).

Não usa a sua conta, então não tem risco de banimento. Em troca, o LinkedIn
limita quantas buscas seguidas aceita: o bot faz uma pausa entre os pedidos,
quando é bloqueado insiste com esperas maiores e, no fim das buscas, tenta de
novo o que ficou para trás. A descrição de cada vaga aberta fica guardada, e só
é conferida de novo se a vaga for para o e-mail.
"""

import json
import os
import re
import time
from datetime import date, timedelta
from urllib.parse import urlencode

from util import baixar, limpar_html, minutos_desde, nova_vaga

URL_BUSCA = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?"
URL_VAGA = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{id}"

BRASIL = "106057199"
AMERICA_LATINA = "91000011"
MUNDO = "92000000"
REMOTO = "2"  # filtro f_WT do LinkedIn

PAUSA = 6  # segundos entre pedidos (pausar mais não reduziu os bloqueios)
ESPERAS = (20, 40, 80)  # antes de cada nova tentativa depois de um bloqueio
# Depois de tantas páginas perdidas em seguida, o site está recusando tudo:
# passa a insistir uma vez só, para a rodada não ficar horas parada.
DESISTENCIAS_SEGUIDAS = 3

_ritmo = {"perdidas": 0}


def zerar_ritmo():
  _ritmo["perdidas"] = 0


def pedir(url):
  """Baixa uma página do LinkedIn respeitando o ritmo. None se não deu."""
  esperas = ESPERAS if _ritmo["perdidas"] < DESISTENCIAS_SEGUIDAS else ESPERAS[:1]
  html = baixar(url, pausa=PAUSA, esperas_429=esperas)
  _ritmo["perdidas"] = _ritmo["perdidas"] + 1 if html is None else 0
  time.sleep(PAUSA)
  return html


def _ler_cards(html):
  # O modelo (remoto/híbrido/presencial) fica vazio: a busca pública ignora o
  # filtro de remoto, então ele é lido depois na descrição da vaga.
  vagas = []
  for card in html.split("<li>")[1:]:
    m_link = re.search(r'href="(https://[a-z]+\.linkedin\.com/jobs/view/[^"?]+)', card)
    if not m_link:
      continue
    titulo = re.search(r'base-search-card__title">\s*([^<]+)', card)
    empresa = re.search(r'base-search-card__subtitle">[\s\S]*?>\s*([^<]+)</a>', card)
    local = re.search(r'job-search-card__location">\s*([^<]+)', card)
    data = re.search(r'datetime="([^"]+)"', card)
    url_empresa = re.search(r'(https://[a-z]+\.linkedin\.com/company/[^"?]+)', card)
    minutos, rotulo = minutos_desde(data.group(1) if data else None)
    vagas.append(nova_vaga(
        limpar_html(titulo.group(1)) if titulo else "",
        limpar_html(empresa.group(1)) if empresa else "",
        m_link.group(1), "LinkedIn",
        local=limpar_html(local.group(1)) if local else "",
        minutos=minutos, publicada=rotulo,
        url_empresa=url_empresa.group(1) if url_empresa else "",
    ))
  return vagas


SEMANA = "r604800"
MES = "r2592000"


def buscar(buscas):
  """buscas: lista de (palavras, geoId, só_remoto, período[, páginas]). O
  período é SEMANA ou MES (vagas de futebol são raras, então olham o mês
  todo). Cada página traz 10 vagas; sem o 5º item, só a primeira."""
  vagas = {}
  falharam = []
  for busca in buscas:
    pagina = _ler_busca(busca, 0, vagas)
    if pagina is not None:
      falharam.append((busca, pagina))
  if falharam:
    print(f"   LinkedIn: tentando de novo {len(falharam)} busca(s) que ficaram para trás")
  for busca, pagina in falharam:
    _ler_busca(busca, pagina, vagas)
  return list(vagas.values())


def _ler_busca(busca, primeira, vagas):
  """Lê as páginas de uma busca a partir de `primeira`, juntando em `vagas`.
  Devolve a página que falhou, ou None se leu todas."""
  palavras, geo, so_remoto, periodo = busca[:4]
  paginas = busca[4] if len(busca) > 4 else 1
  total = 0
  falhou = None
  for pagina in range(primeira, paginas):
    parametros = {"keywords": palavras, "geoId": geo, "f_TPR": periodo, "start": pagina * 10}
    if so_remoto:
      parametros["f_WT"] = REMOTO
    html = pedir(URL_BUSCA + urlencode(parametros))
    if html is None:
      print(f"   LinkedIn: '{palavras}' bloqueada ou falhou, pulando")
      falhou = pagina
      break
    encontradas = _ler_cards(html)
    total += len(encontradas)
    for v in encontradas:
      vagas.setdefault(v["link"], v)
    if len(encontradas) < 10:
      break
  print(f"   LinkedIn: '{palavras}' -> {total} vagas")
  return falhou


# Memória das vagas já abertas, para não reler a mesma página a cada rodada.
# Fica desligada até usar_memoria (o app e os testes leem sempre o site).
DIAS_NA_MEMORIA = 30  # a busca olha no máximo um mês para trás
_memoria = {"caminho": None, "vagas": {}}


def usar_memoria(caminho):
  """Liga a memória em `caminho` (um JSON por linha; a última linha de uma vaga
  vale) e esquece as leituras velhas. None desliga."""
  _memoria.update(caminho=caminho, vagas={})
  if not caminho:
    return
  try:
    with open(caminho, "r", encoding="utf-8") as f:
      linhas = f.readlines()
  except FileNotFoundError:
    return
  limite = (date.today() - timedelta(days=DIAS_NA_MEMORIA)).isoformat()
  for linha in linhas:
    try:
      lida = json.loads(linha)
      if lida["lida"] >= limite:
        _memoria["vagas"][lida["id"]] = lida
    except (ValueError, KeyError, TypeError):
      continue  # linha cortada por uma rodada interrompida
  with open(caminho, "w", encoding="utf-8") as f:
    f.writelines(json.dumps(v, ensure_ascii=False) + "\n" for v in _memoria["vagas"].values())


def _guardar(numero, **dados):
  if not _memoria["caminho"]:
    return
  lida = {"id": numero, "lida": date.today().isoformat(), **dados}
  _memoria["vagas"][numero] = lida
  os.makedirs(os.path.dirname(_memoria["caminho"]), exist_ok=True)
  with open(_memoria["caminho"], "a", encoding="utf-8") as f:
    f.write(json.dumps(lida, ensure_ascii=False) + "\n")


def _numero(vaga):
  m = re.search(r"-(\d+)$", vaga["link"].rstrip("/"))
  return m.group(1) if m else None


def ja_lida(vaga):
  """True se abrir esta vaga não vai custar um pedido ao site."""
  return _numero(vaga) in _memoria["vagas"]


def _ler_pagina(vaga, numero):
  """Abre a página da vaga. False se ela está encerrada, None se não deu
  para saber."""
  html = pedir(URL_VAGA.format(id=numero))
  if html is None:
    return None
  if re.search(r"no longer accepting applications|não aceita mais candidaturas", html, re.I):
    vaga["encerrada"] = True
    _guardar(numero, encerrada=True)
    return False
  corpo = re.search(r'show-more-less-html__markup[^>]*>([\s\S]*?)</div>', html)
  vaga["descricao"] = limpar_html(corpo.group(1) if corpo else html)
  if not corpo:  # pode ser a tela de login: lê de novo na próxima rodada
    return None
  _guardar(numero, descricao=vaga["descricao"])
  return True


def completar_descricao(vaga):
  """Pega a descrição (de onde saem o modelo de trabalho e se aceita quem mora
  no Brasil), da memória ou abrindo a vaga. Devolve False se a vaga já não
  aceita candidaturas."""
  numero = _numero(vaga)
  if not numero:
    return True
  lida = _memoria["vagas"].get(numero)
  if not lida:
    return _ler_pagina(vaga, numero) is not False
  if lida.get("encerrada"):
    vaga["encerrada"] = True
    return False
  vaga["descricao"] = lida["descricao"]
  vaga["lida_em"] = lida["lida"]
  return True


def tirar_encerradas(vagas):
  """Para as vagas que vão para o e-mail: tira as encerradas e confere no site
  as que vieram de uma leitura de outro dia. Na dúvida, a vaga fica."""
  hoje = date.today().isoformat()
  abertas = []
  for vaga in vagas:
    if vaga["fonte"] == "LinkedIn" and vaga.get("lida_em", hoje) < hoje:
      if _ler_pagina(vaga, _numero(vaga)) is not None:
        vaga["lida_em"] = hoje
    if not (vaga["fonte"] == "LinkedIn" and vaga.get("encerrada")):
      abertas.append(vaga)
  return abertas


def buscar_cidade(local, paginas=3, periodo=MES):
  """Todas as vagas de uma cidade (sem palavra-chave). local é o texto que o
  LinkedIn entende, como "Macaé, Rio de Janeiro, Brazil"."""
  vagas = {}
  for pagina in range(paginas):
    parametros = {"location": local, "f_TPR": periodo, "start": pagina * 10}
    html = pedir(URL_BUSCA + urlencode(parametros))
    if html is None:
      print(f"   LinkedIn: {local} bloqueada ou falhou, pulando")
      break
    encontradas = _ler_cards(html)
    for v in encontradas:
      vagas.setdefault(v["link"], v)
    if len(encontradas) < 10:
      break
  print(f"   LinkedIn: {local} -> {len(vagas)} vagas")
  return list(vagas.values())
