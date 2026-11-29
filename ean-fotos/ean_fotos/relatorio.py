"""CSV de resultado, página de revisão e métricas."""
import csv
import html
import io
from pathlib import Path

from ean_fotos.medidas import simplificar

COLUNAS = ["ean", "nome", "detalhe", "confianca", "motivos", "url_imagem",
           "url_pagina", "arquivo", "data", "revisao"]
CONFIANCAS = ("alta", "media", "baixa")


def ler_csv(caminho: Path) -> list[dict]:
    bruto = Path(caminho).read_bytes()
    try:
        texto = bruto.decode("utf-8-sig")
    except UnicodeDecodeError:  # o Excel pode regravar em ANSI
        texto = bruto.decode("cp1252")
    return list(csv.DictReader(io.StringIO(texto, newline=""), delimiter=";"))


def _segura(valor: object) -> str:
    """Impede que o Excel trate texto da internet como fórmula."""
    texto = "" if valor is None else str(valor)
    return "'" + texto if texto.startswith(("=", "+", "-", "@", "\t", "\r")) else texto


def gravar_csv(linhas: list[dict], caminho: Path) -> None:
    """Grava o resultado, mantendo a coluna revisao já preenchida para a mesma foto."""
    caminho = Path(caminho)
    # A chave é o endereço da foto: o Excel pode estragar a coluna do EAN.
    anteriores: dict[str, str] = {}
    if caminho.exists():
        for antiga in ler_csv(caminho):
            if antiga.get("url_imagem") and (antiga.get("revisao") or "").strip():
                anteriores[antiga["url_imagem"]] = antiga["revisao"]
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
        escritor = csv.DictWriter(f, COLUNAS, delimiter=";")
        escritor.writeheader()
        for linha in linhas:
            saida = {c: _segura(linha.get(c)) for c in COLUNAS}
            saida["revisao"] = saida["revisao"] or anteriores.get(saida["url_imagem"], "")
            escritor.writerow(saida)


def _link(url: str, texto: str) -> str:
    if not url.lower().startswith(("http://", "https://")):
        return ""
    return f'<a href="{html.escape(url)}" rel="noreferrer" target="_blank">{texto}</a>'


def gravar_html(linhas: list[dict], caminho: Path) -> None:
    cartoes = []
    for linha in linhas:
        v = {c: str(linha.get(c) or "") for c in COLUNAS}
        e = {c: html.escape(valor) for c, valor in v.items()}
        foto = (f'<img src="{e["arquivo"]}" alt="" loading="lazy">' if v["arquivo"]
                else '<div class="vazio">sem foto</div>')
        cartoes.append(
            f'<article class="{e["confianca"]}">{foto}'
            f'<h2>{e["nome"] or "(sem nome)"}</h2><p>{e["detalhe"]}</p>'
            f'<p><code>{e["ean"]}</code></p>'
            f'<p><b>{e["confianca"]}</b> · {e["motivos"]}</p>'
            f'<p>{_link(v["url_pagina"], "página")} {_link(v["url_imagem"], "imagem")}</p>'
            "</article>")
    estilo = (
        "body{font-family:system-ui,sans-serif;margin:24px;background:#f4f4f5}"
        "main{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:16px}"
        "article{background:#fff;border-radius:8px;padding:12px;border-top:6px solid #999}"
        ".alta{border-color:#15803d}.media{border-color:#ca8a04}.baixa{border-color:#dc2626}"
        "img,.vazio{width:100%;height:220px;object-fit:contain}"
        ".vazio{display:grid;place-items:center;color:#777}"
        "h2{font-size:15px}p{font-size:13px;margin:4px 0;overflow-wrap:anywhere}")
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    Path(caminho).write_text(
        '<!doctype html><html lang="pt-BR"><meta charset="utf-8">'
        f"<title>Revisão de fotos</title><style>{estilo}</style>"
        f'<h1>Revisão de fotos</h1><main>{"".join(cartoes)}</main></html>',
        encoding="utf-8")


def medir(linhas: list[dict]) -> dict:
    """Cobertura (alta ou média com arquivo) e precisão das fotos revisadas."""
    contadas = [l for l in linhas if (l.get("motivos") or "") != "pendente"]
    com_foto = sum(1 for l in contadas
                   if l.get("confianca") in ("alta", "media") and l.get("arquivo"))
    revisadas, precisao = {}, {}
    for confianca in CONFIANCAS:
        notas = [simplificar(l.get("revisao") or "").strip()
                 for l in contadas if l.get("confianca") == confianca]
        certas, erradas = notas.count("certa"), notas.count("errada")
        revisadas[confianca] = certas + erradas + notas.count("duvida")
        precisao[confianca] = certas / (certas + erradas) if certas + erradas else None
    return {"total": len(contadas), "com_foto": com_foto,
            "cobertura": com_foto / len(contadas) if contadas else 0,
            "revisadas": revisadas, "precisao": precisao}
