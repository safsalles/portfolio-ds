"""Mensagem de preco do dia, para o celular: o total na primeira linha e, embaixo, do que ele e feito."""
import os
from datetime import date

from verificador.calculator import estimated_bag_cost
from verificador.config import Config, other_day
from verificador.links import one_way_link, round_trip_link, trip_link
from verificador.models import Leg, Offer
from verificador.other_sources import load_checks
from verificador.places import country_of
from verificador.programas import load_inputs
from verificador.ui_helpers import format_brl

_UNKNOWN = "não informado"
_NAMES = {"tap": "TAP"}  # os outros ficam com iniciais maiusculas
_AIRLINES = {"Tap Air Portugal": "TAP", "TAP Air Portugal": "TAP"}
_WEEKDAYS = ("SEGUNDA", "TERÇA", "QUARTA", "QUINTA", "SEXTA", "SÁBADO", "DOMINGO")
OTHERS = 4  # quantas outras opcoes aparecem no fim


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


def _names(airlines) -> str:
    return " + ".join(_AIRLINES.get(n, n) for n in dict.fromkeys(airlines))


def _link(text: str, url: str) -> str:
    return f"[🔗 {text}]({url})"  # telegram.send transforma em texto clicavel


def _trip(cfg: Config) -> tuple:
    return cfg.trip.adults, cfg.trip.cabin, cfg.trip.currency


def _total_line(cfg: Config, total: float) -> str:
    return f"💰 TOTAL: {format_brl(total)} para {cfg.trip.adults} pessoa{'s' if cfg.trip.adults > 1 else ''}"


def _bag_line(cfg: Config) -> list[str]:
    bags = cfg.baggage
    if not bags.checked:
        return []
    when = "só na volta" if bags.return_only else "por trecho"
    return [f"• Mala despachada (estimativa, {bags.checked} {when}): {format_brl(estimated_bag_cost(bags))}"]


def why_outside(cfg: Config, offer: Offer) -> list[str]:
    return (_leg_reasons(cfg, "Ida", offer.outbound, cfg.rules.min_layover_minutes)
            + _leg_reasons(cfg, "Volta", offer.inbound, cfg.rules.return_min))


def _leg_reasons(cfg: Config, title: str, leg: Leg, minimum: int) -> list[str]:
    r, reasons = cfg.rules, []
    if r.max_stops is not None and len(leg.layovers) > r.max_stops:
        reasons.append(f"{title}: {len(leg.layovers)} paradas (máximo {r.max_stops})")
    for i, stop in enumerate(leg.layovers):
        minutes = stop.minutes
        if stop.airport in r.avoid_airports:
            reasons.append(f"{title}: escala em {stop.airport}, aeroporto que você evita")
        elif minutes is None:
            reasons.append(f"{title}: escala em {stop.airport} com duração não informada")
        elif r.stopover_minutes and r.stopover_minutes[0] <= minutes <= r.stopover_minutes[1]:
            continue
        elif i == 0 and minutes < minimum:
            reasons.append(f"{title}: escala em {stop.airport} de {_duration(minutes)} (mínimo {_duration(minimum)})")
        elif r.max_layover_minutes is not None and minutes > r.max_layover_minutes:
            reasons.append(f"{title}: escala em {stop.airport} de {_duration(minutes)} "
                           f"(máximo {_duration(r.max_layover_minutes)})")
    return reasons


def _offer_link(cfg: Config, offer: Offer) -> list[str]:
    url = trip_link(offer.outbound, offer.inbound, *_trip(cfg))
    return [_link("ver esta passagem", url)] if url else []


def describe_offer(cfg: Config, offer: Offer, notes: list[str] = ()) -> str:
    """O total primeiro; depois se vale pelas regras, do que o total e feito e os voos."""
    reasons = why_outside(cfg, offer)
    who = f"{_names(offer.outbound.airlines + offer.inbound.airlines)}, ida e volta"
    head = [_total_line(cfg, offer.total_price_brl + estimated_bag_cost(cfg.baggage))]
    if reasons:
        head += ["⚠️ ATENÇÃO: FORA DAS SUAS REGRAS ⚠️", "Nenhum voo de hoje cumpre suas regras. Este é só o mais barato.",
                 who, *(f"❌ {reason}" for reason in reasons)]
    else:
        head.append(f"{who} ✅ dentro das regras")
    head += _offer_link(cfg, offer)
    parts = ["O que entra nesse total:", f"• Passagens: {format_brl(offer.total_price_brl)}", *_bag_line(cfg),
             "Mala de mão: confira na tarifa se está incluída."]
    return "\n\n".join(filter(None, [
        "\n".join(head),
        "\n".join(parts),
        "\n".join(notes),
        _leg_block("Ida", "Data da ida", "Horário de ida", offer.outbound, cfg.trip.outbound[2]),
        _leg_block("Volta", "Data da volta", "Horário de volta", offer.inbound, cfg.trip.inbound[2]),
    ]))


def _leg_line(title: str, leg: Leg) -> str:
    stops = ", ".join(f"{s.airport} {_duration(s.minutes)}" for s in leg.layovers)
    times = [f"{_short(t)} {t[11:16]}" if t else _UNKNOWN for t in (leg.departure, leg.arrival)]
    return f"{title}: {leg.origin} {times[0]} → {leg.destination} {times[1]} ({'escala ' + stops if stops else 'direto'})"


def pick_other_day(cfg: Config, offers: list[Offer]) -> Offer:
    trip = other_day(cfg)
    return min(offers, key=lambda o: (bool(why_outside(trip, o)), o.total_price_brl))


def _other_day_block(cfg: Config, offers: list[Offer], shown: Offer) -> str:
    """O mais barato com a ida no outro dia, comparado com a passagem principal."""
    trip = other_day(cfg)
    offer = pick_other_day(cfg, offers)
    reasons = why_outside(trip, offer)
    day, bag = cfg.other_outbound_date, estimated_bag_cost(cfg.baggage)
    difference = offer.total_price_brl - shown.total_price_brl
    compared = f"{format_brl(abs(difference))} mais {'caro' if difference > 0 else 'barato'}" if difference else "Mesmo preço"
    return "\n".join([
        f"OUTRO DIA: SAINDO {_WEEKDAYS[date.fromisoformat(day).weekday()]}, {_short(day)}",
        _total_line(cfg, offer.total_price_brl + bag),
        f"{_names(offer.outbound.airlines + offer.inbound.airlines)}, ida e volta "
        + ("⚠️ FORA DAS REGRAS" if reasons else "✅ dentro das regras"),
        *(f"❌ {reason}" for reason in reasons),
        f"{compared} que saindo em {_short(cfg.trip.outbound[2])}",
        *_offer_link(trip, offer),
        "", "O que entra nesse total:", f"• Passagens: {format_brl(offer.total_price_brl)}", *_bag_line(cfg),
        "", _leg_line("Ida", offer.outbound), _leg_line("Volta", offer.inbound),
    ])


def _gateway_block(cfg: Config, option) -> str:
    g, leg = cfg.gateway, option.leg
    total = option.total_price_brl + sum(value for _, value in g.extras) + estimated_bag_cost(cfg.baggage)
    stops = ", ".join(f"{s.airport} {_duration(s.minutes)}" for s in leg.layovers)
    lines = [f"OUTRO JEITO: INDO POR {g.name.upper()}", _total_line(cfg, total),
             "⚠️ PASSAGENS SEPARADAS: se um voo atrasar, ninguém garante o seguinte",
             *(f"❌ {reason}" for reason in _leg_reasons(cfg, "Ida", leg, cfg.rules.min_layover_minutes)),
             "", "O que entra nesse total:",
             f"• {leg.origin}-{leg.destination} ida e volta: {format_brl(option.total_price_brl)} "
             f"({_names(leg.airlines)}, ida {leg.departure[11:16] or '?'}, {'escala ' + stops if stops else 'direto'})",
             *_bag_line(cfg), *(f"• {name}: {format_brl(value)}" for name, value in g.extras)]
    if g.note:
        lines.append(g.note)
    lines.append(_link(f"ver {leg.origin}-{leg.destination} ida e volta", round_trip_link(leg, g.return_date, *_trip(cfg))))
    lines += [_link(f"ver {origin}-{city} {_short(day)}", one_way_link(origin, city, day, *_trip(cfg)))
              for origin, city, day in g.flights]
    return "\n".join(lines)


def _others(cfg: Config, offers: list[Offer], shown: Offer) -> str:
    """As outras mais baratas, com o mesmo total (passagens + mala); de cada combinacao de companhias, so a mais barata."""
    def names(offer: Offer) -> str:
        return _names(offer.outbound.airlines + offer.inbound.airlines)

    cheapest: dict[str, Offer] = {}
    for offer in sorted(offers, key=lambda o: (o.total_price_brl, len(why_outside(cfg, o)))):
        cheapest.setdefault(names(offer), offer)
    if cheapest.get(names(shown)) == shown:
        del cheapest[names(shown)]
    lines = []
    for company, offer in list(cheapest.items())[:OTHERS]:
        reasons = why_outside(cfg, offer)
        total = offer.total_price_brl + estimated_bag_cost(cfg.baggage)
        lines.append(f"{format_brl(total)} - {company} {'⚠️ FORA DAS REGRAS' if reasons else '✅'}")
        lines += [f"    ❌ {reason}" for reason in reasons]
        lines += ["    " + link for link in _offer_link(cfg, offer)]
    return "\n".join(["Outras opções hoje (total, já com a mala)", *lines]) if lines else ""


def price_message(cfg: Config, offers: list[Offer], best: Offer | None, gateway=None, notes: list[str] = (),
                  ending: str = "", other_offers: list[Offer] = ()) -> str:
    """A mensagem inteira do dia. `best` None = nenhum voo cumpre as regras, entao mostra o mais barato com o aviso."""
    shown = best or min(offers, key=lambda o: o.total_price_brl)
    return "\n\n".join(filter(None, [
        describe_offer(cfg, shown, notes),
        _other_day_block(cfg, other_offers, shown) if other_offers else "",
        _gateway_block(cfg, gateway) if gateway is not None else "",
        _others(cfg, offers, shown),
        _miles_block(cfg),
        ending,
    ]))
