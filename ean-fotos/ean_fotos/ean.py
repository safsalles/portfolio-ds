"""Validação de códigos de barras (EAN-8, UPC-12, EAN-13, GTIN-14)."""
import re

TAMANHOS = (8, 12, 13, 14)
VAZIOS = {"", "-"}


def _digito_ok(codigo: str) -> bool:
    soma = sum(int(d) * (3 if i % 2 == 0 else 1)
               for i, d in enumerate(reversed(codigo[:-1])))
    return (10 - soma % 10) % 10 == int(codigo[-1])


def normalizar(valor: object) -> tuple[str | None, str | None]:
    """Devolve (ean, None) ou (None, motivo)."""
    if isinstance(valor, (int, float)) and not isinstance(valor, bool) \
            and float(valor).is_integer():
        texto = str(int(valor))
        # Planilha come o zero à esquerda de códigos guardados como número.
        if len(texto) == 11:
            texto = texto.zfill(12)
    else:
        texto = "" if valor is None else str(valor).strip()
    if texto in VAZIOS:
        return None, "vazio"
    if not re.fullmatch(r"[0-9]+", texto):
        return None, "nao_numerico"
    if len(texto) not in TAMANHOS:
        return None, "tamanho"
    if not _digito_ok(texto):
        return None, "digito_verificador"
    return texto, None


def aparece_em(ean: str, texto: str) -> bool:
    """O EAN está no texto, isolado de outros dígitos, com ou sem zeros à esquerda."""
    nucleo = ean.lstrip("0")
    return any(8 <= len(n) <= 14 and n.lstrip("0") == nucleo
               for n in re.findall(r"[0-9]+", texto))
