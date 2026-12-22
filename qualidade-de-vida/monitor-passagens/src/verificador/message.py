"""Texto detalhado de uma oferta, para os avisos no celular."""
import os

from verificador.calculator import estimated_bag_cost
from verificador.config import Config
from verificador.models import Leg, Offer
from verificador.other_sources import load_checks
from verificador.places import country_of
from verificador.programas import load_inputs
from verificador.ui_helpers import format_brl

_UNKNOWN = "não informado"
_NAMES = {"tap": "TAP"}  # os outros ficam com iniciais maiusculas


def _date(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def _short(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}"


def _duration(minutes: int | None) -> str:
    return _UNKNOWN if minutes is None else f"{minutes // 60}h{minutes % 60:02d}"


def _airport(code: str) -> str:
    country = country_of(code)
    return f"{code} ({country})" if country else code


def _leg_block(title: str, day_label: str, time_label: str, leg: Leg, day: str) -> str:
    departure = leg.departure[11:16] or _UNKNOWN  # formato da busca: "AAAA-MM-DD HH:MM"
    if leg.arrival:
        arrival = f"{leg.arrival[11:16]} de {leg.arrival[8:10]}/{leg.arrival[5:7]}"
    else:
        arrival = _UNKNOWN
    lines = [
        title,
        f"Empresa: {' + '.join(leg.airlines)}",
        f"{day_label}: {_date(day)}",
        f"{time_label}: {departure} ({leg.origin})",
    ]
    if leg.layovers:
        lines.append("Escala: " + ", ".join(_airport(l.airport) for l in leg.layovers))
        lines.append("Tempo de translado: " + ", ".join(_duration(l.minutes) for l in leg.layovers))
    else:
        lines.append("Escala: voo direto")
    lines.append(f"Horário de chegada: {arrival} ({leg.destination})")
    return "\n".join(lines)


def _miles_block(cfg: Config) -> str:
    """Ultima cotacao em milhas anotada para cada programa (precisa de login, entao nao vem da busca)."""
    data = os.path.dirname(cfg.paths.history) or "data"
    checks = [c for c in load_checks(os.path.join(data, "outras_fontes.csv"))
              if c.miles or (c.price_brl is None and c.note)]  # leitura em dinheiro nao e cotacao em milhas
    programs = list(cfg.promos.max_milheiro)
    panel = load_inputs(os.path.join(data, "milhas_programas.csv"), programs)
    blocks = [f"Em milhas (viagem toda, {cfg.trip.adults} pessoa{'s' if cfg.trip.adults > 1 else ''})"]
    for item in panel:
        name = _NAMES.get(item.program, item.program.title())
        price = ""
        if item.milheiro_brl > 0:
            seen = f" em {_short(item.price_date)}" if item.price_date else ""
            price = f"milheiro a {format_brl(item.milheiro_brl)}{seen}"
        found = [c for c in checks if c.source.strip().lower() == item.program]
        if not found:
            blocks.append(f"{name}: sem cotação anotada" + (f" ({price})" if price else ""))
            continue
        last = sorted(found, key=lambda c: c.date)[-1]  # empate de data: vale a ultima gravada
        if not last.miles:
            blocks.append(f"{name}: sem total para a viagem (visto em {_short(last.date)})\nObservação: {last.note}")
            continue
        taxes = f" + {format_brl(last.taxes_brl)} de taxas" if last.taxes_brl else ""
        amount = f"{last.miles:,}".replace(",", ".")
        lines = [f"{name}: {amount} milhas{taxes} (anotado em {_short(last.date)})"]
        if price:
            cost = last.miles / 1000 * item.milheiro_brl + (last.taxes_brl or 0)
            lines.append(f"Comprando as milhas: {format_brl(cost)} {'com' if last.taxes_brl else 'sem'} taxas ({price})")
        if last.note:
            lines.append(f"Voos cotados: {last.note}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def describe_offer(cfg: Config, offer: Offer) -> str:
    adults, bags = cfg.trip.adults, cfg.baggage
    extra = estimated_bag_cost(bags)
    price = [
        f"Preço para {adults} pessoa{'s' if adults > 1 else ''} (ida e volta juntas)",
        f"Passagens: {format_brl(offer.total_price_brl)}",
    ]
    when = "só na volta" if bags.return_only else "por trecho"
    if bags.checked:
        price.append(f"Mala despachada (estimativa, {bags.checked} {when}): {format_brl(extra)}")
    price.append(f"Total estimado: {format_brl(offer.total_price_brl + extra)}")
    price.append(f"Bagagem considerada: {bags.carry_on * adults} malas de mão, {adults} mochilas e "
                 f"{bags.checked} despachada{' só na volta' if bags.return_only and bags.checked else ''}. Confira na tarifa se a mala de mão está incluída.")
    return "\n\n".join([
        _leg_block("Ida", "Data da ida", "Horário de ida", offer.outbound, cfg.trip.outbound[2]),
        _leg_block("Volta", "Data da volta", "Horário de volta", offer.inbound, cfg.trip.inbound[2]),
        "\n".join(price),
        _miles_block(cfg),
    ])
