"""Leitura de qualquer base CSV/XLSX com EANs, descrita por um config TOML."""
import csv
import random
import tomllib
from dataclasses import dataclass
from pathlib import Path

import openpyxl

from ean_fotos.ean import normalizar


@dataclass
class Produto:
    ean: str
    nome: str = ""
    detalhe: str = ""
    marca: str = ""
    extras: tuple[str, ...] = ()


@dataclass
class Config:
    nome_base: str
    arquivo: Path
    colunas_ean: list[str]
    coluna_nome: str | None
    colunas_detalhe: list[str]
    coluna_marca: str | None
    colunas_extras: list[str]
    aba: str | None
    linhas_pular: int
    separador: str
    codificacao: str
    amostra: int
    semente: int
    limite_buscas: int
    filtro: dict[str, list[str]]


def carregar_config(caminho: Path) -> Config:
    caminho = Path(caminho)
    dados = tomllib.loads(caminho.read_text(encoding="utf-8-sig"))
    colunas = dados.get("colunas", {})
    if not dados.get("nome_base") or not dados.get("arquivo") or not colunas.get("ean"):
        raise ValueError(f"{caminho}: preencha nome_base, arquivo e [colunas] ean")

    def lista(valor):
        return [valor] if isinstance(valor, str) else list(valor or [])

    return Config(
        nome_base=dados["nome_base"],
        arquivo=caminho.parent / dados["arquivo"],
        colunas_ean=lista(colunas["ean"]),
        coluna_nome=colunas.get("nome"),
        colunas_detalhe=lista(colunas.get("detalhe")),
        coluna_marca=colunas.get("marca"),
        colunas_extras=lista(colunas.get("extras")),
        aba=dados.get("aba"),
        linhas_pular=dados.get("linhas_pular", 0),
        separador=dados.get("separador", ";"),
        codificacao=dados.get("codificacao", "utf-8-sig"),
        amostra=dados.get("amostra", 100),
        semente=dados.get("semente", 42),
        limite_buscas=dados.get("limite_buscas", 250),
        filtro={c: lista(v) for c, v in dados.get("filtro", {}).items()},
    )


def _linhas(cfg: Config):
    if cfg.arquivo.suffix.lower() == ".xlsx":
        livro = openpyxl.load_workbook(cfg.arquivo, read_only=True, data_only=True)
        try:
            if cfg.aba and cfg.aba not in livro.sheetnames:
                raise ValueError(f"Aba {cfg.aba!r} não existe. Abas: {livro.sheetnames}")
            aba = livro[cfg.aba] if cfg.aba else livro.worksheets[0]
            yield from aba.iter_rows(values_only=True)
        finally:
            livro.close()
    elif cfg.arquivo.suffix.lower() == ".csv":
        with open(cfg.arquivo, newline="", encoding=cfg.codificacao) as f:
            yield from csv.reader(f, delimiter=cfg.separador)
    else:
        raise ValueError(f"Formato não suportado: {cfg.arquivo.name} (use CSV ou XLSX)")


def _texto(valor: object) -> str:
    return "" if valor is None else " ".join(str(valor).split())


def ler_base(cfg: Config) -> tuple[list[Produto], list[dict]]:
    """Devolve os produtos (um por EAN) e as linhas ou células rejeitadas."""
    linhas = enumerate(_linhas(cfg), start=1)
    cabecalho = None
    for numero, linha in linhas:
        if numero > cfg.linhas_pular:
            cabecalho = [_texto(c) for c in linha]
            break
    if cabecalho is None:
        raise ValueError(f"{cfg.arquivo.name}: não há linha de cabeçalho")

    pedidas = [*cfg.colunas_ean, cfg.coluna_nome, *cfg.colunas_detalhe,
               cfg.coluna_marca, *cfg.colunas_extras, *cfg.filtro]
    for coluna in filter(None, pedidas):
        if coluna not in cabecalho:
            raise ValueError(f"Coluna {coluna!r} não existe. Disponíveis: {cabecalho}")

    aceitos = {c: {_texto(v).casefold() for v in vs} for c, vs in cfg.filtro.items()}
    produtos: dict[str, Produto] = {}
    rejeitados: list[dict] = []
    for numero, linha in linhas:
        registro = dict(zip(cabecalho, linha))
        if all(not _texto(v) for v in registro.values()):
            continue
        if any(_texto(registro.get(c)).casefold() not in v for c, v in aceitos.items()):
            continue
        eans, problemas = [], []
        for coluna in cfg.colunas_ean:
            bruto = registro.get(coluna)
            ean, motivo = normalizar(bruto)
            if ean:
                eans.append(ean)
            else:
                problemas.append({"linha": numero, "coluna": coluna,
                                  "valor": _texto(bruto), "motivo": motivo})
        # Célula vazia só importa quando a linha ficou sem nenhum EAN.
        com_erro = [p for p in problemas if p["motivo"] != "vazio"]
        rejeitados.extend(com_erro or ([] if eans else problemas[:1]))

        def campo(coluna):
            return _texto(registro.get(coluna)) if coluna else ""

        for ean in eans:
            produtos.setdefault(ean, Produto(
                ean=ean,
                nome=campo(cfg.coluna_nome),
                detalhe=" ".join(filter(None, map(campo, cfg.colunas_detalhe))),
                marca=campo(cfg.coluna_marca),
                extras=tuple(filter(None, map(campo, cfg.colunas_extras))),
            ))
    return list(produtos.values()), rejeitados


def sortear(produtos: list[Produto], n: int, semente: int) -> list[Produto]:
    """Amostra reprodutível; n = 0 devolve todos."""
    if n <= 0 or n >= len(produtos):
        return list(produtos)
    return random.Random(semente).sample(produtos, n)
