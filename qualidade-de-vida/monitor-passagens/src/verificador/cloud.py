"""Rotina da nuvem: coleta os precos e manda no Telegram so o que merece atencao.

Uso:  python -m verificador.cloud [--test]
"""
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

from verificador import telegram
from verificador.calculator import estimated_bag_cost
from verificador.collector import CollectorError, fetch_airline, fetch_gateway, fetch_offers
from verificador.config import Config, load_config
from verificador.history import latest_ok, read_rows
from verificador.links import one_way_link, round_trip_link, trip_link
from verificador.message import describe_offer
from verificador.percent_promos import base_price, estimate, find_percent_promos, last_miles
from verificador.programas import history_path, load_price_history
from verificador.promos import fetch_feed, load_seen
from verificador.rules import cheapest_compliant
from verificador.run_daily import run
from verificador.ui_helpers import format_brl

PRICE = "Verificador: preço da passagem"
FORWARDED = (PRICE, "Promoção de milhas")  # o resto do run_daily vira regra propria aqui
SECRETS = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID")
_NAMES = {"Tap Air Portugal": "TAP", "TAP Air Portugal": "TAP"}
RANKING = 5  # quantas opcoes aparecem na lista das mais baratas


def _load_state(path: str) -> dict:
    state = {"sent_promos": {}, "summary_day": "", "failure_notified": False, "pending": []}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            state.update(json.load(f))
    return state


def _save_state(path: str, state: dict) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def _day(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}"


def _cash(cfg: Config) -> float | None:
    best = latest_ok(cfg.paths.history)
    return None if best is None else best.total_price_brl + estimated_bag_cost(cfg.baggage)


def _promo_message(cfg: Config, promo, today: str) -> str:
    data = os.path.dirname(cfg.paths.history) or "data"
    lines = [f"Promoção de milhas: {promo.program}, {promo.percent:g}% de {promo.kind}", promo.title, promo.link]
    rows = load_price_history(history_path(os.path.join(data, "milhas_programas.csv")))
    base = base_price(rows, promo.program, today)
    miles = last_miles(os.path.join(data, "outras_fontes.csv"), promo.program)
    cash = _cash(cfg)
    missing = []
    if base is None:
        missing.append("o preço base do milheiro")
    else:
        lines.append(f"Milheiro estimado: {format_brl(estimate(base, promo))} (base {format_brl(base)})")
    if miles is None:
        missing.append("a quantidade de milhas da sua viagem nesse programa")
    if cash is None:
        missing.append("um preço em dinheiro válido")
    if missing:
        lines.append("Não dá para comparar: falta " + ", ".join(missing) + ".")
    else:
        cost = miles[0] / 1000 * estimate(base, promo)
        amount = f"{miles[0]:,}".replace(",", ".")
        lines.append(f"{amount} milhas (anotadas em {_day(miles[1])}) = {format_brl(cost)} sem taxas, "
                     f"contra {format_brl(cash)} em dinheiro.")
        lines.append("Compensa: entre no site para confirmar (precisa de login)." if cost < cash
                     else "Não compensa para a sua viagem.")
    return "\n".join(lines)


def _summary(cfg: Config, state: dict, today: str) -> str:
    week_ago = (date.fromisoformat(today) - timedelta(days=7)).isoformat()
    best = latest_ok(cfg.paths.history)
    lines = ["Resumo do dia"]
    if best is None:
        lines.append("Ainda não há preço válido dentro das suas regras.")
    else:
        lines.append(f"Melhor passagem dentro das regras: {format_brl(best.total_price_brl)} ({_day(best.date)}, {best.airlines})")
        old = [r for r in read_rows(cfg.paths.history)
               if r["status"] == "ok" and r["total_price_brl"] and r["date"] <= week_ago]
        if old:
            before = float(max(old, key=lambda r: r["date"])["total_price_brl"])
            change = f"{(best.total_price_brl - before) / before * 100:+.1f}".replace(".", ",")
            lines.append(f"Variação na semana: {change}%")
    recent = sum(1 for day in state["sent_promos"].values() if day > week_ago)
    lines.append(f"Promoções de milhas avisadas na semana: {recent}")
    return "\n".join(lines)


def _why_outside(cfg: Config, offer) -> list[str]:
    return (_leg_reasons(cfg, "Ida", offer.outbound, cfg.rules.min_layover_minutes)
            + _leg_reasons(cfg, "Volta", offer.inbound, cfg.rules.return_min))


def _leg_reasons(cfg: Config, title: str, leg, minimum: int) -> list[str]:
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
            reasons.append(f"{title}: escala em {stop.airport} de {_hours(minutes)} "
                           f"(mínimo {_hours(minimum)})")
        elif r.max_layover_minutes is not None and minutes > r.max_layover_minutes:
            reasons.append(f"{title}: escala em {stop.airport} de {_hours(minutes)} "
                           f"(máximo {_hours(r.max_layover_minutes)})")
    return reasons


def _hours(minutes: int) -> str:
    return f"{minutes // 60}h{minutes % 60:02d}"


def _outside_rules(cfg: Config, offer) -> str:
    """Resumo do dia sem nenhum voo dentro das regras: avisa isso antes de mostrar o mais barato."""
    lines = ["⚠️ ATENÇÃO: FORA DAS SUAS REGRAS ⚠️",
             "Nenhum voo encontrado hoje cumpre suas regras. O preço abaixo é só o mais barato que apareceu.",
             "", "Por que não vale:", *(f"❌ {reason}" for reason in _why_outside(cfg, offer))]
    best = latest_ok(cfg.paths.history)
    if best is not None:
        lines += ["", f"Último preço dentro das regras: {format_brl(best.total_price_brl)} em {_day(best.date)}"]
    return "\n".join(lines) + "\n\n" + describe_offer(cfg, offer) + "\n\n⚠️ Este voo está FORA DAS SUAS REGRAS."


def _airlines(offer) -> str:
    names = dict.fromkeys(offer.outbound.airlines + offer.inbound.airlines)
    return " + ".join(_NAMES.get(n, n) for n in names)


def _link(text: str, url: str) -> str:
    return f"[🔗 {text}]({url})"  # telegram.send transforma em texto clicavel


def _gateway_block(cfg: Config, option) -> str:
    g, leg = cfg.gateway, option.leg
    stops = ", ".join(f"{s.airport} {'?' if s.minutes is None else _hours(s.minutes)}" for s in leg.layovers)
    lines = [f"✈️ INDO POR {g.name.upper()}: {format_brl(option.total_price_brl + g.extra_brl)}",
             "⚠️ PASSAGENS SEPARADAS",
             f"{leg.origin}-{leg.destination} ida e volta: {format_brl(option.total_price_brl)} "
             f"({' + '.join(_NAMES.get(n, n) for n in leg.airlines)}, ida {leg.departure[11:16] or '?'}, "
             f"{'escala ' + stops if stops else 'direto'})",
             f"Voos internos (estimativa): {format_brl(g.extra_brl)}{'. ' + g.note if g.note else ''}"]
    trip = (cfg.trip.adults, cfg.trip.cabin, cfg.trip.currency)
    links = [_link(f"ver {leg.origin}-{leg.destination} ida e volta", round_trip_link(leg, g.return_date, *trip))]
    links += [_link(f"ver {origin}-{city} {day[8:10]}/{day[5:7]}", one_way_link(origin, city, day, *trip))
              for origin, city, day in g.flights]
    return "\n".join(lines + [f"❌ {reason}" for reason in _leg_reasons(cfg, "Ida", leg, cfg.rules.min_layover_minutes)] + links)


def _ranking(cfg: Config, offers: list) -> str:
    """As mais baratas do dia, todas as companhias juntas; de cada combinacao de companhias, so a mais barata."""
    cheapest: dict[str, tuple] = {}
    for offer in sorted(offers, key=lambda o: (o.total_price_brl, len(_why_outside(cfg, o)))):
        cheapest.setdefault(_airlines(offer), offer)
    lines = [f"Mais baratas hoje (passagens, {cfg.trip.adults} pessoa{'s' if cfg.trip.adults > 1 else ''})"]
    for place, (names, offer) in enumerate(list(cheapest.items())[:RANKING], 1):
        reasons = _why_outside(cfg, offer)
        lines.append(f"{place}. {format_brl(offer.total_price_brl)} - {names} {'⚠️ FORA DAS REGRAS' if reasons else '✅'}")
        lines += [f"    ❌ {reason}" for reason in reasons]
        url = trip_link(offer.outbound, offer.inbound, cfg.trip.adults, cfg.trip.cabin, cfg.trip.currency)
        if url:
            lines.append("    " + _link("ver esta passagem", url))
    return "\n".join(lines)


def _prices(cfg: Config, offers: list, best, gateway) -> str:
    """Com rota alternativa, um preco para cada jeito de ir; sem ela, so a lista."""
    parts = [_ranking(cfg, offers)] if offers else []
    if cfg.gateway:
        price = "nenhum voo dentro das regras hoje" if best is None else f"{format_brl(best.total_price_brl)} ({_airlines(best)})"
        parts = ["\n".join([f"✈️ DO JEITO NORMAL: {price}", *parts])]
        if gateway is not None:
            parts.append(_gateway_block(cfg, gateway))
    return "\n\n".join(parts)


def run_cloud(cfg: Config, api_key: str, today: str, send_fn, fetch=fetch_offers, feed_fn=fetch_feed,
              airline_fn=fetch_airline, gateway_fn=fetch_gateway) -> int:
    state_path = os.path.join(os.path.dirname(cfg.paths.history) or "data", "cloud_state.json")
    state = _load_state(state_path)
    failed = False

    def deliver(text: str) -> bool:
        nonlocal failed
        ok = send_fn(text)
        failed = failed or not ok
        return ok

    state["pending"] = [text for text in state["pending"] if not deliver(text)]  # o que nao saiu da ultima vez

    def send_or_keep(text: str) -> None:
        if not deliver(text):
            state["pending"].append(text)

    price_lines: list[str] = []

    def notify(title: str, message: str, log_path: str) -> None:
        if title == PRICE:
            price_lines.append(message)  # queda e valor-alvo no mesmo dia saem numa mensagem so
        elif title in FORWARDED:
            send_or_keep(f"{title}\n{message}")

    offers: list = []
    missing = ""
    gateway = None

    def fetch_and_keep(config, key):
        nonlocal missing, gateway
        offers.extend(fetch(config, key))
        if config.watch_airline:
            try:
                offers.extend(airline_fn(config, key, config.watch_airline))  # disputa com as outras, mesma lista
            except CollectorError as exc:  # a consulta extra nao derruba a principal
                print(f"{config.watch_airline}: {exc}")
                missing += f"\n(não consegui consultar {config.watch_airline} hoje)"
        if config.gateway:
            try:
                gateway = gateway_fn(config, key)  # preco a parte: nao vira o melhor preco nem o historico
            except CollectorError as exc:
                print(f"{config.gateway.name}: {exc}")
                missing += f"\n(não consegui consultar a rota por {config.gateway.name} hoje)"
        return offers

    cache: dict[str, list] = {}

    def feed(url: str) -> list:
        if url not in cache:
            cache[url] = feed_fn(url)
        return cache[url]

    run(cfg, api_key, today, fetch=fetch_and_keep, notify_fn=notify, feed_fn=feed)

    rules = cfg.rules
    best, _ = cheapest_compliant(offers, rules.min_layover_minutes, rules.avoid_airports, rules.max_layover_minutes, rules.max_stops, rules.stopover_minutes, rules.return_min)
    extra = "\n\n" + _prices(cfg, offers, best, gateway) + missing if offers else ""
    details = extra if best is None else extra + "\n\n" + ("Detalhes do jeito normal\n\n" if cfg.gateway else "") + describe_offer(cfg, best)
    hello = f"{cfg.greeting}\n\n" if cfg.greeting else ""
    if price_lines:
        send_or_keep(hello + "\n".join([PRICE, *price_lines]) + details)

    entries = [e for found in cache.values() for e in found]
    already = load_seen(cfg.paths.seen_promos)  # ja avisadas pelo preco do milheiro
    for promo in find_percent_promos(entries, list(cfg.promos.max_milheiro)):
        if promo.link in state["sent_promos"] or promo.link in already:
            continue
        if deliver(_promo_message(cfg, promo, today)):
            state["sent_promos"][promo.link] = today

    status = {r["date"]: r["status"] for r in read_rows(cfg.paths.history)}
    yesterday = (date.fromisoformat(today) - timedelta(days=1)).isoformat()
    if status.get(today) == "ok":
        state["failure_notified"] = False
    elif status.get(today) == "error" and status.get(yesterday) == "error" and not state["failure_notified"]:
        state["failure_notified"] = deliver("Verificador: a coleta de preços falhou dois dias seguidos. "
                                            "Veja o registro da execução no GitHub.")

    if price_lines:
        state["summary_day"] = today  # o aviso de preco do dia ja traz os detalhes
    if status.get(today) == "ok" and state["summary_day"] != today and deliver((hello if _cash(cfg) is not None else "") + _summary(cfg, state, today) + details):
        state["summary_day"] = today  # resumo todo dia, uma vez so
    if status.get(today) == "empty" and offers and state["summary_day"] != today:
        cheapest = min(offers, key=lambda o: o.total_price_brl)
        if deliver(hello + _outside_rules(cfg, cheapest) + extra):
            state["summary_day"] = today

    _save_state(state_path, state)
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    test = "--test" in argv
    for name in SECRETS if test else ("SERPAPI_KEY", *SECRETS):
        if not os.environ.get(name):
            print(f"Falta a variável de ambiente {name}.")
            return 1
    token, chat = os.environ["TELEGRAM_BOT_TOKEN"], os.environ["TELEGRAM_CHAT_ID"]

    def send_fn(text: str) -> bool:
        return telegram.send(token, chat, text)

    if test:
        return 0 if send_fn("Verificador: teste de aviso") else 1
    os.chdir(Path(__file__).resolve().parents[2])
    return run_cloud(load_config("config.toml"), os.environ["SERPAPI_KEY"], date.today().isoformat(), send_fn)


if __name__ == "__main__":
    sys.exit(main())
