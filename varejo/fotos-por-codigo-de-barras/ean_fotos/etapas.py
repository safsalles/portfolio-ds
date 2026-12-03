"""As etapas do processo; cada uma lê e grava arquivos em saida/<base>/."""
import csv
import json
from dataclasses import asdict
from datetime import date
from pathlib import Path

from ean_fotos.baixar import baixar_melhor
from ean_fotos.base import Config, Produto, ler_base, sortear
from ean_fotos.pontuar import (Avaliacao, Candidato, avaliar, ordenar, pagina_de_busca,
                               reforcar_primeira)
from ean_fotos.relatorio import gravar_csv, gravar_html, ler_csv
from ean_fotos.serper import BuscaError, ParadaError

SUFICIENTE = ("alta", "media")
CAMPOS_AMOSTRA = ["ean", "nome", "detalhe", "marca", "extras"]


def _grava_tabela(caminho: Path, campos: list[str], linhas: list[dict]) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
        escritor = csv.DictWriter(f, campos, delimiter=";")
        escritor.writeheader()
        escritor.writerows(linhas)


def _amostra(saida: Path) -> list[Produto]:
    arquivo = saida / "amostra.csv"
    if not arquivo.exists():
        raise FileNotFoundError(f"{arquivo} não existe. Rode antes o comando preparar.")
    return [Produto(l["ean"], l["nome"], l["detalhe"], l["marca"],
                    tuple(filter(None, l["extras"].split("|"))))
            for l in ler_csv(arquivo)]


def preparar(cfg: Config, saida: Path) -> None:
    produtos, rejeitados = ler_base(cfg)
    amostra = sortear(produtos, cfg.amostra, cfg.semente)
    _grava_tabela(saida / "amostra.csv", CAMPOS_AMOSTRA,
                  [{**asdict(p), "extras": "|".join(p.extras)} for p in amostra])
    _grava_tabela(saida / "rejeitados.csv", ["linha", "coluna", "valor", "motivo"],
                  rejeitados)
    # Avaliações são derivadas da base: sem isto, ficariam as de uma leitura anterior.
    for antiga in (saida / "avaliacoes").glob("*.json"):
        antiga.unlink()
    print(f"{len(produtos)} EANs válidos, {len(rejeitados)} rejeitados, "
          f"{len(amostra)} na amostra.")


def consultas(produto: Produto) -> list[str]:
    lista = [produto.ean]
    if produto.nome:
        lista.append(" ".join(filter(None, (produto.nome, produto.detalhe, produto.marca))))
    return lista


def _avaliar(produto: Produto, candidato: Candidato, paginas) -> Avaliacao:
    sem_pagina = avaliar(produto, candidato, None)
    decidido = (sem_pagina.confianca == "alta"
                or {"imagem_pequena", "medida_diverge"} & set(sem_pagina.motivos)
                or pagina_de_busca(candidato.url_pagina))
    if decidido:
        return sem_pagina
    return avaliar(produto, candidato, paginas.texto(candidato.url_pagina))


def _percorrer(produto: Produto, obter, paginas) -> tuple[list[Avaliacao], bool]:
    """Avalia consulta por consulta. Devolve (avaliações, busca concluída)."""
    avaliacoes: list[Avaliacao] = []
    for consulta in consultas(produto):
        candidatos = obter(consulta)
        if candidatos is None:
            return avaliacoes, False
        avaliacoes += [_avaliar(produto, c, paginas) for c in candidatos]
        if any(a.confianca in SUFICIENTE for a in avaliacoes):
            break
    return avaliacoes, True


def buscar(cfg: Config, saida: Path, serper, paginas) -> str | None:
    """Faz as buscas que faltam. Devolve a mensagem se tiver de parar antes do fim."""
    erros, parada = [], None
    produtos = _amostra(saida)
    for numero, produto in enumerate(produtos, start=1):
        try:
            _percorrer(produto, serper.buscar, paginas)
        except BuscaError as erro:
            erros.append({"ean": produto.ean, "erro": str(erro)})
        except ParadaError as erro:
            parada = str(erro)
            break
        print(f"[{numero}/{len(produtos)}] {produto.ean} · buscas usadas: {serper.usadas}")
    _grava_tabela(saida / "erros.csv", ["ean", "erro"], erros)
    return parada


def _rebaixar_repetidas(percorridos: list) -> None:
    """A mesma foto servindo a produtos de nomes diferentes é caixa genérica."""
    donos: dict[str, set[str]] = {}
    for produto, avaliacoes, _ in percorridos:
        for a in avaliacoes:
            if a.confianca:
                donos.setdefault(a.candidato.url_imagem, set()).add(
                    produto.nome.casefold() or produto.ean)
    for _, avaliacoes, _ in percorridos:
        for a in avaliacoes:
            if a.confianca and len(donos[a.candidato.url_imagem]) > 1:
                a.confianca = "baixa"
                a.motivos.append("foto_repetida")


def pontuar(cfg: Config, saida: Path, serper, paginas) -> None:
    """Pontua só com o que já está em cache; não gasta cota."""
    pasta = saida / "avaliacoes"
    pasta.mkdir(parents=True, exist_ok=True)
    percorridos = [(p, *_percorrer(p, serper.em_cache, paginas)) for p in _amostra(saida)]
    _rebaixar_repetidas(percorridos)
    for produto, avaliacoes, concluida in percorridos:
        pelo_ean = serper.em_cache(produto.ean)
        if pelo_ean:
            primeira = min(pelo_ean, key=lambda c: c.posicao)
            reforcar_primeira(produto, avaliacoes, primeira)
        unicas: dict[str, Avaliacao] = {}
        for a in ordenar(avaliacoes):
            unicas.setdefault(a.candidato.url_imagem, a)
        registro = {"pendente": not concluida,
                    "avaliacoes": [asdict(a) for a in unicas.values()]}
        (pasta / f"{produto.ean}.json").write_text(
            json.dumps(registro, ensure_ascii=False), encoding="utf-8")


def _registro(saida: Path, ean: str) -> dict | None:
    arquivo = saida / "avaliacoes" / f"{ean}.json"
    return json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else None


def baixar(cfg: Config, saida: Path, sessao=None) -> None:
    for produto in _amostra(saida):
        registro = _registro(saida, produto.ean)
        if registro is None:
            continue
        avaliacoes = [] if registro["pendente"] else [
            Avaliacao(Candidato(**a["candidato"]), a["confianca"], a["pontos"], a["motivos"])
            for a in registro["avaliacoes"]]
        resultado = baixar_melhor(produto.ean, avaliacoes, saida / "imagens", sessao)
        registro["escolhida"] = asdict(resultado[0]) if resultado else None
        registro["arquivo"] = f"imagens/{resultado[1].name}" if resultado else ""
        registro["data"] = date.today().isoformat()
        (saida / "avaliacoes" / f"{produto.ean}.json").write_text(
            json.dumps(registro, ensure_ascii=False), encoding="utf-8")


def relatar(cfg: Config, saida: Path) -> None:
    linhas = []
    for produto in _amostra(saida):
        linha = {"ean": produto.ean, "nome": produto.nome, "detalhe": produto.detalhe,
                 "confianca": "sem_foto"}
        registro = _registro(saida, produto.ean)
        if registro is None or registro["pendente"]:
            linha["motivos"] = "pendente"
        elif registro.get("escolhida"):
            escolhida = registro["escolhida"]
            linha.update(confianca=escolhida["confianca"],
                         motivos=",".join(escolhida["motivos"]),
                         url_imagem=escolhida["candidato"]["url_imagem"],
                         url_pagina=escolhida["candidato"]["url_pagina"],
                         arquivo=registro["arquivo"], data=registro["data"])
        elif "escolhida" not in registro:
            linha["motivos"] = "nao_baixado"
        else:
            linha["motivos"] = "download_falhou" if registro["avaliacoes"] else "nada_passou"
            linha["data"] = registro["data"]
        linhas.append(linha)
    gravar_csv(linhas, saida / "resultado.csv")
    gravar_html(linhas, saida / "revisao.html")
    print(f"Resultado em {saida / 'resultado.csv'} e {saida / 'revisao.html'}")
