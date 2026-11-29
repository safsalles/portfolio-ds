"""Nota de confiança de cada foto candidata."""
import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlsplit

from ean_fotos.base import Produto
from ean_fotos.ean import aparece_em
from ean_fotos.medidas import comparar, extrair, simplificar

MENOR_LADO = 300
PARAMETROS_DE_BUSCA = {"q", "busca", "search", "s", "termo", "query"}
PALAVRAS_GENERICAS = {"laboratorio", "laboratorios", "industria", "comercio", "farmaceutica",
                      "produtos", "grupo", "cia", "ltda", "the"}
ORDEM = {"alta": 0, "media": 1, "baixa": 2}


@dataclass
class Candidato:
    titulo: str
    url_imagem: str
    url_pagina: str
    largura: int | None
    altura: int | None
    posicao: int


@dataclass
class Avaliacao:
    candidato: Candidato
    confianca: str | None  # None = eliminado
    pontos: int
    motivos: list[str]


def pagina_de_busca(url: str) -> bool:
    """Páginas de busca repetem o que foi pesquisado e não confirmam nada."""
    partes = urlsplit(url)
    caminho = partes.path.lower() + "/"
    consulta = parse_qs(partes.query, keep_blank_values=True)
    return (any(p.lower() in PARAMETROS_DE_BUSCA for p in consulta)
            or any(t in caminho for t in ("/busca", "/search", "/s/")))


def _palavras(texto: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", simplificar(texto))


def _contem_frase(palavras: list[str], frase: str) -> bool:
    alvo = _palavras(frase)
    return bool(alvo) and f" {' '.join(alvo)} " in f" {' '.join(palavras)} "


def _nome_bate(produto: Produto, titulo: list[str]) -> bool:
    nome = _palavras(produto.nome)
    exigidas = [p for p in nome if len(p) >= 3] or nome
    if exigidas and set(exigidas) <= set(titulo):
        return True
    return any(_contem_frase(titulo, termo) for termo in produto.extras)


def _marca_aparece(marca: str, palavras: list[str]) -> bool:
    principais = [p for p in _palavras(marca)
                  if len(p) >= 3 and p not in PALAVRAS_GENERICAS]
    return bool(principais) and principais[0] in palavras


def avaliar(produto: Produto, candidato: Candidato,
            texto_pagina: str | None) -> Avaliacao:
    def eliminado(motivo):
        return Avaliacao(candidato, None, 0, [motivo])

    lados = [lado for lado in (candidato.largura, candidato.altura) if lado]
    if lados and min(lados) < MENOR_LADO:
        return eliminado("imagem_pequena")
    medidas = comparar(extrair(f"{produto.nome} {produto.detalhe}"),
                       extrair(candidato.titulo))
    if medidas == "diverge":
        return eliminado("medida_diverge")

    fontes = [("titulo", candidato.titulo), ("url_imagem", candidato.url_imagem)]
    if pagina_de_busca(candidato.url_pagina):
        texto_pagina = None
    else:
        fontes += [("url_pagina", candidato.url_pagina), ("pagina", texto_pagina or "")]
    ean_em = [nome for nome, texto in fontes if aparece_em(produto.ean, texto)]

    titulo = _palavras(candidato.titulo)
    tem_nome = bool(produto.nome or produto.extras)
    nome = tem_nome and _nome_bate(produto, titulo)
    marca = _marca_aparece(produto.marca, titulo + _palavras(texto_pagina or ""))

    motivos = [f"ean_em_{f}" for f in ean_em]
    motivos += [m for m, vale in (("nome", nome), ("medidas", medidas == "bate"),
                                  ("marca", marca)) if vale]
    pontos = 2 * marca + 2 * (medidas == "bate") + bool(nome)

    if ean_em:
        confianca = "alta"
    elif nome:
        confirmado = medidas == "bate" or (medidas == "sem_medida" and marca)
        confianca = "media" if confirmado else "baixa"
    elif not tem_nome:
        confianca = "baixa"
    else:
        return eliminado("nome_nao_bate")
    return Avaliacao(candidato, confianca, pontos, motivos)


def ordenar(avaliacoes: list[Avaliacao]) -> list[Avaliacao]:
    validas = [a for a in avaliacoes if a.confianca]
    return sorted(validas, key=lambda a: (ORDEM[a.confianca], -a.pontos,
                                          a.candidato.posicao))
