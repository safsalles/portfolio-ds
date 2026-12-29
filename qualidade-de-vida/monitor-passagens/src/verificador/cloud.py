"""Rotina da nuvem: coleta os precos e manda no Telegram so o que merece atencao.

Uso:  python -m verificador.cloud [--test]
"""
import json
import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from verificador import telegram
from verificador.calculator import estimated_bag_cost
from verificador.collector import CollectorError, fetch_airline, fetch_gateway, fetch_offers, fetch_other_day, flies
from verificador.config import Config, load_config
from verificador.history import latest_ok, read_rows
from verificador.message import pick_other_day, price_message
from verificador.percent_promos import base_price, estimate, find_percent_promos, last_miles
from verificador.programas import history_path, load_price_history
from verificador.promos import fetch_feed, load_seen
from verificador.rules import cheapest_compliant
from verificador.run_daily import run
from verificador.ui_helpers import format_brl

PRICE = "Verificador: preço da passagem"  # titulo que o run_daily usa
FORWARDED = (PRICE, "Promoção de milhas")  # o resto do run_daily vira regra propria aqui
QUIET_UNTIL = 8  # antes desta hora (de quem recebe) as mensagens chegam sem som
SECRETS = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID")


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


def _week(cfg: Config, state: dict, today: str) -> str:
    week_ago = (date.fromisoformat(today) - timedelta(days=7)).isoformat()
    best = latest_ok(cfg.paths.history)
    lines = []
    if best is not None and best.date != today:
        lines.append(f"Último preço dentro das regras: {format_brl(best.total_price_brl)} em {_day(best.date)} (só passagens)")
    old = [r for r in read_rows(cfg.paths.history)
           if r["status"] == "ok" and r["total_price_brl"] and r["date"] <= week_ago]
    if best is not None and best.date == today and old:
        before = float(max(old, key=lambda r: r["date"])["total_price_brl"])
        change = f"{(best.total_price_brl - before) / before * 100:+.1f}".replace(".", ",")
        lines.append(f"Variação das passagens na semana: {change}%")
    recent = sum(1 for day in state["sent_promos"].values() if day > week_ago)
    lines.append(f"Promoções de milhas avisadas na semana: {recent}")
    return "\n".join(lines)


def run_cloud(cfg: Config, api_key: str, today: str, send_fn, fetch=fetch_offers, feed_fn=fetch_feed,
              airline_fn=fetch_airline, gateway_fn=fetch_gateway, other_day_fn=fetch_other_day) -> int:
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
    other_offers: list = []

    def fetch_and_keep(config, key):
        nonlocal missing, gateway
        offers.extend(fetch(config, key))
        if config.watch_airline and not any(flies(o.outbound, config.watch_airline) for o in offers):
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
        if config.other_outbound_date:
            day = _day(config.other_outbound_date)
            try:
                other_offers.extend(other_day_fn(config, key))  # preco a parte, como a rota alternativa
                missing += "" if other_offers else f"\n(nenhum voo dentro das regras saindo em {day})"
            except CollectorError as exc:
                print(f"ida em {day}: {exc}")
                missing += f"\n(não consegui consultar a ida em {day} hoje)"
        return offers

    cache: dict[str, list] = {}

    def feed(url: str) -> list:
        if url not in cache:
            cache[url] = feed_fn(url)
        return cache[url]

    run(cfg, api_key, today, fetch=fetch_and_keep, notify_fn=notify, feed_fn=feed)

    rules = cfg.rules
    best, _ = cheapest_compliant(offers, rules.min_layover_minutes, rules.avoid_airports, rules.max_layover_minutes, rules.max_stops, rules.stopover_minutes, rules.return_min)
    hello = f"{cfg.greeting}\n\n" if cfg.greeting else ""

    def price_text() -> str:
        return hello + price_message(cfg, offers, best, gateway, price_lines, (_week(cfg, state, today) + missing).strip(), other_offers)

    if other_offers:  # guarda o preco de cada dia, para acompanhar depois
        state.setdefault("other_day_prices", {})[today] = pick_other_day(cfg, other_offers).total_price_brl
    if price_lines:
        send_or_keep(price_text())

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
    if status.get(today) in ("ok", "empty") and offers and state["summary_day"] != today and deliver(price_text()):
        state["summary_day"] = today  # uma mensagem de preco todo dia, uma vez so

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
        return telegram.send(token, chat, text, silent=datetime.now().hour < QUIET_UNTIL)

    if test:
        return 0 if send_fn("Verificador: teste de aviso") else 1
    os.chdir(Path(__file__).resolve().parents[2])
    return run_cloud(load_config("config.toml"), os.environ["SERPAPI_KEY"], date.today().isoformat(), send_fn)


if __name__ == "__main__":
    sys.exit(main())
