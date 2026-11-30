"""Nota de confiança de cada foto candidata."""
import re
from dataclasses import dataclass
from urllib.parse import parse_qs, unquote, urlsplit

from ean_fotos.base import Produto
from ean_fotos.ean import aparece_em, normalizar
from ean_fotos.medidas import comparar, extrair, simplificar

MENOR_LADO = 300
PROPORCAO_MAXIMA = 1.6
PARAMETROS_DE_BUSCA = {"q", "_q", "ft", "k", "s", "busca", "buscarpor", "search", "query",
                       "termo", "term", "text", "keyword", "palavra"}
TRECHOS_DE_BUSCA = ("/busca", "/search", "/s/", "/pesquisa", "/resultadopesquisa")
KIT = re.compile(r"\b(?:kit|combo|pack|fardo)\b|\bleve \d")
# Nomes de arquivo que as lojas dão à caixa genérica e ao "sem imagem".
FOTO_GENERICA = re.compile(r"tarja|mockup|placeholder|sem[-_ ]?(?:imagem|foto)|no[-_ ]?image"
                           r"|medicamento[-_ ]?(?:rx[-_ ]?)?generico|/generic/")
PALAVRAS_GENERICAS = {"laboratorio", "laboratorios", "industria", "comercio", "farmaceutica",
                      "produtos", "grupo", "cia", "ltda", "the"}
ORDEM = {"alta": 0, "media": 1, "baixa": 2}
SUSPEITAS = {"foto_generica", "formato_banner", "outro_ean", "foto_repetida"}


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
    primeiro = caminho.strip("/").split("/")[0]
    return (any(p.lower() in PARAMETROS_DE_BUSCA for p in consulta)
            or "ft" in consulta.get("map", [])
            or any(t in caminho for t in TRECHOS_DE_BUSCA)
            or partes.netloc.lower().startswith("lista.")
            # um código puro no começo do caminho é busca; produto tem texto
            or re.fullmatch(r"[0-9]{8,14}", primeiro) is not None)


def _tem_outro_ean(ean: str, titulo: str, urls: list[str]) -> bool:
    """Há um código de barras válido que não é o deste produto."""
    achados = [n for n in re.findall(r"[0-9]+", titulo) if 12 <= len(n) <= 14]
    # Em endereços há muitos números internos: só contam os com prefixo brasileiro.
    achados += [n for url in urls for n in re.findall(r"[0-9]+", url)
                if len(n) == 13 and n.startswith(("789", "790"))]
    return any(normalizar(n)[0] and n.lstrip("0") != ean.lstrip("0") for n in achados)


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

    descricao = simplificar(f"{produto.nome} {produto.detalhe}")
    if KIT.search(simplificar(candidato.titulo)) and not KIT.search(descricao):
        return eliminado("kit_diferente")

    fontes = [("url_imagem", candidato.url_imagem)]
    urls = [candidato.url_imagem]
    if pagina_de_busca(candidato.url_pagina):
        # título e texto de uma busca repetem o código pesquisado
        texto_pagina = None
    else:
        fontes = [("titulo", candidato.titulo), *fontes,
                  ("url_pagina", candidato.url_pagina), ("pagina", texto_pagina or "")]
        urls.append(candidato.url_pagina)
    ean_em = [nome for nome, texto in fontes if aparece_em(produto.ean, texto)]

    titulo = _palavras(candidato.titulo)
    tem_nome = bool(produto.nome or produto.extras)
    nome = tem_nome and _nome_bate(produto, titulo)
    marca = _marca_aparece(produto.marca, titulo + _palavras(texto_pagina or ""))
    # O HTML traz códigos de produtos relacionados: sozinho, exige que o nome bata.
    so_na_pagina = ean_em == ["pagina"]
    outro = (so_na_pagina or not ean_em) and _tem_outro_ean(
        produto.ean, candidato.titulo, urls)
    if so_na_pagina and not nome:
        ean_em = []

    motivos = [f"ean_em_{f}" for f in ean_em]
    motivos += [m for m, vale in (("nome", nome), ("medidas", medidas == "bate"),
                                  ("marca", marca)) if vale]
    pontos = 2 * marca + 2 * (medidas == "bate") + bool(nome)

    # A página do produto também traz fotos de outros: só vale alta o EAN junto da foto.
    junto_da_foto = {"titulo", "url_imagem"} & set(ean_em)
    if junto_da_foto and not outro:
        confianca = "alta"
    elif nome:
        confirmado = (ean_em or medidas == "bate"
                      or (medidas == "sem_medida" and marca))
        confianca = "media" if confirmado else "baixa"
    elif ean_em or not tem_nome:
        confianca = "baixa"
    else:
        return eliminado("nome_nao_bate")
    if outro:
        confianca = "baixa"
        motivos.append("outro_ean")
    # Capa de bula e de artigo costuma ser banner com foto genérica de remédio.
    if len(lados) == 2 and max(lados) / min(lados) > PROPORCAO_MAXIMA:
        confianca = "baixa"
        motivos.append("formato_banner")
    if FOTO_GENERICA.search(simplificar(unquote(candidato.url_imagem))):
        confianca = "baixa"
        motivos.append("foto_generica")
    return Avaliacao(candidato, confianca, pontos, motivos)


def reforcar_primeira(produto: Produto, avaliacoes: list[Avaliacao],
                      primeira: Candidato) -> None:
    """A 1ª imagem da busca pelo EAN, com o nome no título, vale ao menos média."""
    if not _nome_bate(produto, _palavras(primeira.titulo)):
        return
    # várias unidades num produto unitário continua pedindo revisão
    unidades = extrair(primeira.titulo).get("unidades", ())
    if ("unidades" not in extrair(f"{produto.nome} {produto.detalhe}")
            and any(n > 1 for n in unidades)):
        return
    for a in avaliacoes:
        if (a.confianca and a.candidato.url_imagem == primeira.url_imagem
                and not SUSPEITAS & set(a.motivos)):
            a.motivos.append("primeira_do_ean")
            if a.confianca == "baixa":
                a.confianca = "media"


def ordenar(avaliacoes: list[Avaliacao]) -> list[Avaliacao]:
    validas = [a for a in avaliacoes if a.confianca]

    def chave(a):
        preferida = a.confianca == "media" and "primeira_do_ean" in a.motivos
        return ORDEM[a.confianca], not preferida, -a.pontos, a.candidato.posicao

    return sorted(validas, key=chave)
