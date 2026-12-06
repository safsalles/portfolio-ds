"""Confere um .twb contra o esquema XSD que vem dentro do Tableau Public, antes de abrir no Tableau.

Uso: python validar_twb.py arquivo.twb   (precisa de lxml)
Sai com código 1 se houver erro. Pega os mesmos erros que o Tableau mostra ao abrir ("value 'x' not in enumeration",
elemento fora de ordem etc.), sem o ciclo lento de abrir o Tableau.

O esquema fica em bin/res/tablangres.rcc. Ele tem blocos <!--?IF recurso --> ... <!--?ELSE --> ... <!--?END -->:
vale o ramo IF quando o recurso está no manifesto do próprio .twb (document-format-change-manifest), como o Tableau faz.
"""
import re
import sys
import tempfile
from pathlib import Path

from lxml import etree

RCC = Path(r"C:/Program Files/Tableau/Tableau Public 2026.3/bin/res/tablangres.rcc")
PASTA = Path(tempfile.gettempdir()) / "tableau_xsd"
NS_USER = b"http://www.tableausoftware.com/xml/user"
NS_XML = b"http://www.w3.org/XML/1998/namespace"


def esquemas():
    d = RCC.read_bytes()
    fins = [m.end() for m in re.finditer(rb"</xs:schema>", d)]
    return [d[a:min(x for x in fins if x > a)] for a in (m.start() for m in re.finditer(rb"<xs:schema", d))]


def condicional(g, recursos):
    """Resolve os blocos ?IF/?ELSE/?END (podem ser aninhados; '!' nega)."""
    tok = re.compile(rb"<!--\s*\?(IF|ELSE|END)\s*(!?)(\w*)\s*-->")
    out, pilha, pos, ativo = [], [], 0, True   # pilha: (ativo do pai, condição do bloco)
    for m in tok.finditer(g):
        if ativo:
            out.append(g[pos:m.start()])
        tipo, neg, nome = m.group(1), m.group(2), m.group(3).decode()
        if tipo == b"IF":
            cond = (nome in recursos) != bool(neg)
            pilha.append((ativo, cond))
            ativo = ativo and cond
        elif tipo == b"ELSE":
            pai, cond = pilha[-1]
            ativo = pai and not cond
        else:
            ativo, _ = pilha.pop()
        pos = m.end()
    out.append(g[pos:])
    return b"".join(out)


def validar(twb):
    doc = etree.parse(str(twb))
    manifesto = doc.getroot().find("document-format-change-manifest")
    recursos = {el.tag for el in manifesto} if manifesto is not None else set()
    segs = esquemas()
    alvo = lambda ns: next(s for s in segs if b'targetNamespace="' + ns + b'"' in s[:600])
    # esquema da pasta de trabalho: o maior que define <workbook> (os menores são de versões antigas)
    wb = max((s for s in segs if b'name="workbook"' in s), key=len)
    PASTA.mkdir(exist_ok=True)
    (PASTA / "user.xsd").write_bytes(b'<?xml version="1.0"?>' + alvo(NS_USER))
    (PASTA / "xmlns.xsd").write_bytes(b'<?xml version="1.0"?>' + alvo(NS_XML))
    g = condicional(wb, recursos)
    for ns, arq in ((NS_USER, b"user.xsd"), (NS_XML, b"xmlns.xsd")):
        g = re.sub(rb'<xs:import namespace="' + re.escape(ns) + rb'"[^>]*/>',
                   b'<xs:import namespace="' + ns + b'" schemaLocation="' + arq + b'"/>', g)
    (PASTA / "workbook.xsd").write_bytes(b'<?xml version="1.0"?>' + g)
    esquema = etree.XMLSchema(etree.parse(str(PASTA / "workbook.xsd")))
    esquema.validate(doc)
    return list(esquema.error_log)


if __name__ == "__main__":
    erros = validar(sys.argv[1])
    for er in erros[:25]:
        print(f"linha {er.line}: {er.message[:240]}")
    print(f"{len(erros)} erro(s)")
    sys.exit(1 if erros else 0)
