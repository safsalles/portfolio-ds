"""Promocoes de COMPRA de milhas anunciadas em porcentagem (desconto ou bonus) e a conta de quanto sairia o milheiro."""
import csv
import os
import re
from dataclasses import dataclass
from datetime import date, timedelta

_PERCENT = re.compile(r"(\d{1,3})\s*%\s*(?:de\s+)?(desconto|bônus|bonus)", re.IGNORECASE)
_BUY = re.compile(r"\b(?:compra|compras|comprar|compre)\s+(?:(?:de|bonificada|suas|seus)\s+){0,2}(?:milhas|pontos)\b", re.IGNORECASE)  # compra DE MILHAS, nao de passagem ou produto


@dataclass(frozen=True)
class PercentPromo:
    program: str
    kind: str  # "desconto" | "bônus"
    percent: float
    title: str
    link: str


def find_percent_promos(entries: list[dict], programs: list[str]) -> list[PercentPromo]:
    """So entra quem tem o programa e a compra de milhas/pontos no TITULO; transferencia tem outra conta e fica de fora."""
    found: list[PercentPromo] = []
    for e in entries:
        title = e.get("title", "")
        lowered = title.lower()
        if "transf" in lowered or not _BUY.search(lowered):
            continue
        program = next((p for p in programs if re.search(rf"\b{re.escape(p)}\b", lowered)), None)
        matches = _PERCENT.findall(f"{title}. {e.get('summary', '')}")
        if program is None or not matches:
            continue
        number, kind = max(matches, key=lambda m: int(m[0]))
        kind = "desconto" if kind.lower() == "desconto" else "bônus"
        if kind == "desconto" and int(number) >= 100:
            continue
        found.append(PercentPromo(program, kind, float(number), title, e.get("link", "")))
    return found


def base_price(rows: list[dict], program: str, today: str, days: int = 90) -> float | None:
    """Maior preco recente: aplicar o desconto sobre um preco ja promocional daria um valor falso."""
    since = (date.fromisoformat(today) - timedelta(days=days)).isoformat()
    prices = [r["milheiro_brl"] for r in rows if r["program"] == program and since <= r["date"] <= today]
    return max(prices) if prices else None


def estimate(base: float, promo: PercentPromo) -> float:
    if promo.kind == "desconto":
        return base * (1 - promo.percent / 100)
    return base / (1 + promo.percent / 100)


def last_miles(other_sources_csv: str, program: str) -> tuple[int, str] | None:
    """Ultima quantidade de milhas anotada para a viagem naquele programa: (milhas, data)."""
    if not os.path.exists(other_sources_csv):
        return None
    with open(other_sources_csv, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["source"].strip().lower() == program and r.get("miles")]
    if not rows:
        return None
    latest = sorted(rows, key=lambda r: r["date"])[-1]
    return int(float(latest["miles"])), latest["date"]
