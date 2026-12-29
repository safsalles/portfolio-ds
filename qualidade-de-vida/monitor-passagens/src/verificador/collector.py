import json
from dataclasses import dataclass

import requests

from verificador.config import Config, other_day
from verificador.models import Flight, Layover, Leg, Offer
from verificador.rules import leg_is_compliant

SEARCH_URL = "https://serpapi.com/search.json"
MAX_EXPAND = 2  # idas candidatas expandidas por dia (1 + 2 = ate 3 consultas/dia; a companhia vigiada soma 1)
_NO_RESULTS = "hasn't returned any results"
_TRAVEL_CLASS = {"economy": "1", "premium_economy": "2", "business": "3", "first": "4"}


class CollectorError(Exception):
    """Falha ao consultar a API (HTTP, cota, rede). Nunca inclui a chave."""


@dataclass(frozen=True)
class LegOption:
    total_price_brl: float
    leg: Leg
    departure_token: str | None


def _flights(items: list) -> tuple[Flight, ...]:
    """Os numeros dos voos, para montar o link; vazio se faltar algum."""
    found = []
    for f in items:
        code, _, number = f.get("flight_number", "").partition(" ")
        day = f["departure_airport"].get("time", "")[:10]
        if not (code and number and day):
            return ()
        found.append(Flight(f["departure_airport"]["id"], f["arrival_airport"]["id"], day, code, number))
    return tuple(found)


def parse_leg_options(payload: dict) -> list[LegOption]:
    options: list[LegOption] = []
    for group in ("best_flights", "other_flights"):
        for item in payload.get(group, []):
            flights = item.get("flights") or []
            if not flights or item.get("price") is None:
                continue
            airlines = tuple(dict.fromkeys(f.get("airline", "") for f in flights))
            layovers = tuple(Layover(l.get("id", "?"), l.get("duration")) for l in item.get("layovers", []))
            leg = Leg(
                flights[0]["departure_airport"]["id"],
                flights[-1]["arrival_airport"]["id"],
                airlines,
                layovers,
                flights[0]["departure_airport"].get("time", ""),
                flights[-1]["arrival_airport"].get("time", ""),
                _flights(flights),
            )
            options.append(LegOption(float(item["price"]), leg, item.get("departure_token")))
    return options


def _call(get, params: dict) -> dict:
    try:
        resp = get(SEARCH_URL, params=params, timeout=60)
    except requests.RequestException as exc:
        raise CollectorError(f"falha de rede ({type(exc).__name__})") from None
    if resp.status_code >= 400:
        raise CollectorError(f"HTTP {resp.status_code}")
    payload = resp.json()
    error = payload.get("error")
    if error:
        if _NO_RESULTS in error:
            return {}
        raise CollectorError(str(error))
    return payload


def _base_params(cfg: Config, api_key: str) -> dict:
    out_from, out_to, out_date = cfg.trip.outbound
    in_from, in_to, in_date = cfg.trip.inbound
    params = {
        "engine": "google_flights",
        "type": "3",
        "multi_city_json": json.dumps(
            [
                {"departure_id": out_from, "arrival_id": out_to, "date": out_date},
                {"departure_id": in_from, "arrival_id": in_to, "date": in_date},
            ]
        ),
        "adults": str(cfg.trip.adults),
        "currency": cfg.trip.currency,
        "hl": "pt",
        "gl": "br",
        "travel_class": _TRAVEL_CLASS.get(cfg.trip.cabin, "1"),
        "api_key": api_key,
    }
    if cfg.baggage.send_to_api and cfg.baggage.carry_on > 0:
        params["bags"] = str(cfg.baggage.carry_on)
    if cfg.rules.max_stops in (1, 2):  # a SerpApi conta assim: 2 = ate uma parada, 3 = ate duas
        params["stops"] = str(cfg.rules.max_stops + 1)
    return params


def _compliant(cfg: Config, leg: Leg) -> bool:
    r = cfg.rules
    return leg_is_compliant(leg, r.min_layover_minutes, r.avoid_airports, r.max_layover_minutes, r.max_stops, r.stopover_minutes)


def flies(leg: Leg, airline: str) -> bool:
    return bool(airline) and any(f.airline == airline for f in leg.flights)


def fetch_other_day(cfg: Config, api_key: str, get=requests.get) -> list[Offer]:
    """Ofertas com a ida no outro dia: so a ida mais barata dentro das regras (2 consultas)."""
    return fetch_offers(other_day(cfg), api_key, max_expand=1, get=get)


def fetch_airline(cfg: Config, api_key: str, airline: str, get=requests.get) -> list[Offer]:
    """Ofertas de uma companhia so, SEM o filtro de escala, para ela aparecer mesmo fora das regras (2 consultas)."""
    params = {**_base_params(cfg, api_key), "include_airlines": airline}
    options = [o for o in parse_leg_options(_call(get, params)) if o.departure_token]
    if not options:
        return []
    outbound = min(options, key=lambda o: (not _compliant(cfg, o.leg), o.total_price_brl))  # prefere ida nas regras
    payload = _call(get, {**params, "departure_token": outbound.departure_token})
    return [Offer(i.total_price_brl, outbound.leg, i.leg, None) for i in parse_leg_options(payload)]


def fetch_gateway(cfg: Config, api_key: str, get=requests.get) -> LegOption | None:
    """Ida e volta ate a cidade de entrada (1 consulta). O preco ja e o total; so a ida vem detalhada."""
    origin, city, day = cfg.gateway.outbound
    params = {k: v for k, v in _base_params(cfg, api_key).items() if k != "multi_city_json"}
    params |= {"type": "1", "departure_id": origin, "arrival_id": city, "outbound_date": day,
               "return_date": cfg.gateway.return_date}
    options = parse_leg_options(_call(get, params))
    return min(options, key=lambda o: (not _compliant(cfg, o.leg), o.total_price_brl), default=None)  # prefere ida nas regras


def fetch_offers(cfg: Config, api_key: str, max_expand: int = MAX_EXPAND, get=requests.get) -> list[Offer]:
    params = _base_params(cfg, api_key)
    if min(cfg.rules.min_layover_minutes, cfg.rules.return_min) > 0:  # a API aplica o filtro a ida e a volta juntas
        # sem este filtro o Google devolve so poucas voltas, quase todas com conexao curta, e esconde as validas
        upper = max(cfg.rules.max_layover_minutes or 2880, (cfg.rules.stopover_minutes or (0, 0))[1])
        params["layover_duration"] = f"{min(cfg.rules.min_layover_minutes, cfg.rules.return_min)},{upper}"
    outbound_options = parse_leg_options(_call(get, params))
    candidates = sorted(
        (
            o
            for o in outbound_options
            if o.departure_token and _compliant(cfg, o.leg)
        ),
        key=lambda o: o.total_price_brl,
    )[:max_expand]
    watched = [o for o in outbound_options if o.departure_token and flies(o.leg, cfg.watch_airline)]
    if watched:  # aparece mesmo fora das regras
        cheapest = min(watched, key=lambda o: (not _compliant(cfg, o.leg), o.total_price_brl))
        candidates += [cheapest] if cheapest not in candidates else []

    offers: list[Offer] = []
    for outbound in candidates:
        payload = _call(get, {**params, "departure_token": outbound.departure_token})
        for inbound in parse_leg_options(payload):
            offers.append(Offer(inbound.total_price_brl, outbound.leg, inbound.leg, None))
    return offers


