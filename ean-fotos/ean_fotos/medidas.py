"""Leitura e comparação de dosagem, peso, volume e quantidade em textos livres."""
import re
import unicodedata

NUM = r"(?:[1-9]\d{0,2}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)"
MASSA = {"mcg": 0.001, "ug": 0.001, "mg": 1, "g": 1000, "kg": 1_000_000}
VOLUME = {"ml": 1, "l": 1000}
UNIDADE = r"(?:mcg|ug|ui|mg|kg|g|ml|l)(?![a-z])"
ITENS = (r"(?:comprimidos?|comp|cprs?|com|capsulas?|caps?|drageas?|unidades?|unid|und|un"
         r"|saches?|ampolas?|amp)(?![a-z])")


def simplificar(texto: str) -> str:
    """Minúsculas e sem acentos."""
    texto = (texto or "").replace("µ", "u").replace("μ", "u")
    sem = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in sem if not unicodedata.combining(c)).lower()


def _numero(texto: str) -> float:
    if re.fullmatch(r"[1-9]\d{0,2}(?:\.\d{3})+(?:,\d+)?", texto):
        texto = texto.replace(".", "")
    return float(texto.replace(",", "."))


def extrair(texto: str) -> dict[str, set[float]]:
    """Grandezas: massa (mg), volume (ml), concentracao (mg/ml), ui, ui_ml e unidades."""
    achados: dict[str, set[float]] = {}
    resto = simplificar(texto)

    def guardar(grandeza, valor):
        achados.setdefault(grandeza, set()).add(round(valor, 4))

    def consumir(padrao, tratar):
        nonlocal resto

        def troca(m):
            tratar(m)
            return " | "

        resto = re.sub(padrao, troca, resto)

    # "(80 + 12,5) MG": a unidade vale para cada dose da combinação.
    def distribuir(m):
        sufixo = m[2].replace(" ", "")
        return " ".join(f"{n} {sufixo}" for n in re.findall(NUM, m[1]))

    resto = re.sub(rf"\(\s*({NUM}(?:\s*\+\s*{NUM})+)\s*\)\s*"
                   rf"((?:mcg|ug|ui|mg|g)(?:\s*/\s*(?:ml|g))?)(?![a-z])", distribuir, resto)

    # "2 x 500 ml": o primeiro número é a quantidade de itens.
    consumir(rf"(?<![\d.,])(\d+)\s*x\s*(?={NUM}\s*{UNIDADE})",
             lambda m: guardar("unidades", float(m[1])))
    consumir(rf"({NUM})\s*(mcg|ug|mg|g)\s*/\s*ml(?![a-z])",
             lambda m: guardar("concentracao", _numero(m[1]) * MASSA[m[2]]))
    consumir(rf"({NUM})\s*(mcg|ug|mg|g)\s*/\s*g(?![a-z])",
             lambda m: guardar("concentracao_g", _numero(m[1]) * MASSA[m[2]]))
    consumir(rf"({NUM})\s*(?:ui|u)\s*/\s*ml(?![a-z])",
             lambda m: guardar("ui_ml", _numero(m[1])))

    def medida(m):
        valor, unidade = _numero(m[1]), m[2]
        if unidade == "ui":
            guardar("ui", valor)
        elif unidade in MASSA:
            guardar("massa", valor * MASSA[unidade])
        else:
            guardar("volume", valor * VOLUME[unidade])

    consumir(rf"({NUM})\s*({UNIDADE})", medida)
    consumir(rf"(?<![\d.,])(\d+)\s*{ITENS}", lambda m: guardar("unidades", float(m[1])))
    consumir(r"(?<![a-z])(?:x|c/)\s*(\d+)(?![\d.,])",
             lambda m: guardar("unidades", float(m[1])))
    return achados


def comparar(produto: dict, candidato: dict) -> str:
    """'diverge', 'bate', 'incompleta' ou 'sem_medida' (produto sem medidas)."""
    if any(not candidato[g] <= produto[g] for g in produto.keys() & candidato.keys()):
        return "diverge"
    # Várias unidades para um produto que não informa quantidade: pode ser um pacote.
    if "unidades" not in produto and any(n > 1 for n in candidato.get("unidades", ())):
        return "incompleta"
    if not produto:
        return "sem_medida"
    return "bate" if produto.keys() <= candidato.keys() else "incompleta"
