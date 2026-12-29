import json
from dataclasses import replace
from pathlib import Path

import pytest

from verificador.collector import CollectorError, fetch_airline, fetch_gateway, fetch_offers, fetch_other_day, parse_leg_options
from verificador.config import Baggage, Gateway, load_config
from verificador.models import Flight, Layover

FIXTURES = Path(__file__).parent / "fixtures"
CONFIG = "tests/fixtures/config_test.toml"
LEG1 = json.loads((FIXTURES / "serpapi_open_jaw.json").read_text(encoding="utf-8"))
LEG2 = json.loads((FIXTURES / "serpapi_open_jaw_leg2.json").read_text(encoding="utf-8"))


class FakeResp:
    def __init__(self, payload, status=200):
        self.status_code = status
        self._payload = payload
        self.text = json.dumps(payload)

    def json(self):
        return self._payload


def make_get(first=LEG1, second=LEG2, status=200):
    calls = []

    def get(url, params, timeout):
        calls.append(dict(params))
        payload = second if "departure_token" in params else first
        return FakeResp(payload, status)

    return get, calls


def test_parse_outbound_options_from_fixture():
    options = parse_leg_options(LEG1)

    assert len(options) == 9
    first = options[0]
    assert first.total_price_brl == 19400
    assert first.leg.origin == "GIG" and first.leg.destination == "LIS"
    assert first.leg.airlines == ("KLM",)
    assert first.leg.layovers == (Layover("AMS", 420),)
    assert first.departure_token


def test_parse_inbound_options_from_fixture():
    options = parse_leg_options(LEG2)

    assert len(options) == 4
    assert options[0].leg.origin == "MAD" and options[0].leg.destination == "GIG"
    assert options[0].total_price_brl == 19400
    assert options[0].leg.layovers == (Layover("AMS", 140),)
    assert options[0].departure_token is None


def test_parse_empty_payload_returns_empty_list():
    assert parse_leg_options({}) == []


def test_missing_layover_duration_becomes_none():
    payload = json.loads(json.dumps(LEG2))
    del payload["other_flights"][0]["layovers"][0]["duration"]

    assert parse_leg_options(payload)[0].leg.layovers[0].minutes is None


def test_fetch_expands_only_cheapest_compliant_outbounds():
    cfg = load_config(CONFIG)
    get, calls = make_get()

    offers = fetch_offers(cfg, "chave-falsa", max_expand=2, get=get)

    expansions = [c for c in calls if "departure_token" in c]
    assert len(calls) == 3 and len(expansions) == 2
    outbound = parse_leg_options(LEG1)
    reprovada_cdg_85 = next(o for o in outbound if o.leg.layovers and o.leg.layovers[0].minutes == 85)
    assert reprovada_cdg_85.departure_token not in [c["departure_token"] for c in expansions]
    assert len(offers) == 8  # 2 idas x 4 voltas
    assert all(o.outbound.origin == "GIG" and o.inbound.origin == "MAD" for o in offers)
    assert {o.outbound.layovers[0].airport for o in offers} <= {"AMS", "FCO"}


def test_fetch_sends_trip_from_config_and_key_as_param():
    cfg = load_config(CONFIG)
    get, calls = make_get()

    fetch_offers(cfg, "chave-falsa", max_expand=1, get=get)

    first = calls[0]
    assert first["api_key"] == "chave-falsa"
    assert first["adults"] == "2" and first["currency"] == "BRL" and first["type"] == "3"
    legs = json.loads(first["multi_city_json"])
    assert legs[0] == {"departure_id": "GIG", "arrival_id": "LIS", "date": "2027-03-10"}
    assert legs[1] == {"departure_id": "MAD", "arrival_id": "GIG", "date": "2027-03-22"}


def test_fetch_raises_on_api_error_field():
    cfg = load_config(CONFIG)
    get, _ = make_get(first={"error": "Your account has run out of searches."})

    with pytest.raises(CollectorError, match="run out of searches"):
        fetch_offers(cfg, "chave-falsa", get=get)


def test_fetch_raises_on_http_error():
    cfg = load_config(CONFIG)
    get, _ = make_get(first={}, status=429)

    with pytest.raises(CollectorError, match="429"):
        fetch_offers(cfg, "chave-falsa", get=get)


def test_fetch_no_results_error_is_empty_list():
    cfg = load_config(CONFIG)
    get, _ = make_get(first={"error": "Google Flights hasn't returned any results for this query."})

    assert fetch_offers(cfg, "chave-falsa", get=get) == []




def test_fetch_sends_carry_on_bags_only_when_opted_in():
    cfg = replace(load_config(CONFIG), baggage=Baggage(2, 1, 600.0, send_to_api=True))
    get, calls = make_get()

    fetch_offers(cfg, "chave-falsa", max_expand=1, get=get)

    assert calls[0]["bags"] == "2"


def test_fetch_does_not_send_bags_by_default():
    # O filtro de malas da API esconde ofertas validas (testado ao vivo), entao fica desligado por padrao.
    cfg = load_config(CONFIG)
    get, calls = make_get()

    fetch_offers(cfg, "chave-falsa", max_expand=1, get=get)

    assert "bags" not in calls[0]


def test_fetch_omits_bags_when_opted_in_but_no_carry_on():
    cfg = replace(load_config(CONFIG), baggage=Baggage(0, 1, 600.0, send_to_api=True))
    get, calls = make_get()

    fetch_offers(cfg, "chave-falsa", max_expand=1, get=get)

    assert "bags" not in calls[0]

def test_fetch_asks_the_api_for_layovers_inside_the_rules():
    cfg = load_config(CONFIG)
    cfg = replace(cfg, rules=replace(cfg.rules, min_layover_minutes=240, max_layover_minutes=420,
                                     stopover_minutes=(1440, 2160)))
    get, calls = make_get()

    fetch_offers(cfg, "chave-falsa", max_expand=1, get=get)

    assert calls[0]["layover_duration"] == "240,2160"  # cobre a escala curta e a parada longa


def test_airline_search_skips_the_layover_filter_and_expands_one_outbound():
    cfg = load_config(CONFIG)
    get, calls = make_get()

    offers = fetch_airline(cfg, "chave-falsa", "TP", get=get)

    assert len(calls) == 2 and len(offers) == 4
    assert all(c["include_airlines"] == "TP" and "layover_duration" not in c for c in calls)


def test_airline_search_without_flights_returns_empty():
    get, calls = make_get(first={})

    assert fetch_airline(load_config(CONFIG), "chave-falsa", "TP", get=get) == [] and len(calls) == 1


def test_gateway_search_is_one_round_trip_query():
    cfg = replace(load_config(CONFIG), gateway=Gateway("Roma", ("GIG", "FCO", "2027-03-10"), "2027-03-22", (("trem", 2000.0),)))
    get, calls = make_get()

    option = fetch_gateway(cfg, "chave-falsa", get=get)

    assert len(calls) == 1 and option.total_price_brl > 0
    sent = calls[0]
    assert (sent["type"], sent["departure_id"], sent["arrival_id"]) == ("1", "GIG", "FCO")
    assert sent["return_date"] == "2027-03-22" and "multi_city_json" not in sent and "layover_duration" not in sent


def test_fetch_drops_the_layover_filter_when_the_return_has_no_minimum():
    cfg = load_config(CONFIG)
    cfg = replace(cfg, rules=replace(cfg.rules, min_layover_minutes=240, return_min_layover_minutes=0))
    get, calls = make_get()

    fetch_offers(cfg, "chave-falsa", max_expand=1, get=get)

    assert all("layover_duration" not in c for c in calls)  # o filtro da API esconderia as voltas curtas


def test_flight_numbers_are_kept_only_when_all_are_known():
    def flight(number):
        return {"departure_airport": {"id": "GIG", "time": "2027-03-10 21:55"}, "arrival_airport": {"id": "LIS", "time": ""},
                "airline": "KLM", **({"flight_number": number} if number else {})}

    whole, partial = parse_leg_options({"best_flights": [{"flights": [flight("KL 706")], "price": 1},
                                                         {"flights": [flight("KL 706"), flight(None)], "price": 1}]})

    assert whole.leg.flights == (Flight("GIG", "LIS", "2027-03-10", "KL", "706"),)
    assert partial.leg.flights == ()


def test_watched_airline_is_expanded_even_outside_the_rules():
    cfg = replace(load_config(CONFIG), watch_airline="TP")
    first = json.loads(json.dumps(LEG1))
    late = first["other_flights"][-1]
    late["price"], late["departure_token"] = 99999, "ficha-tap"
    for f in late["flights"]:
        f["flight_number"] = "TP 100"
    get, calls = make_get(first=first)

    fetch_offers(cfg, "chave-falsa", max_expand=1, get=get)

    assert len(calls) == 3 and calls[-1]["departure_token"] == "ficha-tap"


def test_other_day_changes_only_the_outbound_date():
    cfg = replace(load_config(CONFIG), watch_airline="TP", other_outbound_date="2027-03-11")
    get, calls = make_get()

    assert fetch_other_day(cfg, "chave-falsa", get=get)

    out, back = json.loads(calls[0]["multi_city_json"])
    assert len(calls) == 2 and out["date"] == "2027-03-11" and back["date"] == cfg.trip.inbound[2]
