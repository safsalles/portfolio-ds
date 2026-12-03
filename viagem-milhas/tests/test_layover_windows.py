import pytest

from verificador.collector import fetch_offers
from verificador.config import load_config
from verificador.models import Layover, Leg, Offer
from verificador.places import country_of
from verificador.rules import cheapest_compliant, leg_is_compliant
from verificador.setup import build_config_toml, form_defaults, merge_existing, parse_form
from datetime import date

RULES = {"min_layover_minutes": 240, "avoid_airports": frozenset(), "max_layover_minutes": 420,
         "max_stops": 1, "stopover_minutes": (1440, 2160)}


def leg(*minutes):
    return Leg("GIG", "LIS", ("X",), tuple(Layover("AMS", m) for m in minutes))


@pytest.mark.parametrize("minutes, ok", [
    ((), True), ((240,), True), ((420,), True), ((239,), False), ((421,), False),
    ((835,), False), ((1439,), False), ((1440,), True), ((2160,), True), ((2161,), False),
    ((None,), False), ((300, 300), False), ((1500, 300), False),
])
def test_one_stop_short_or_long_enough_to_visit(minutes, ok):
    assert leg_is_compliant(leg(*minutes), **RULES) is ok


def test_without_the_new_rules_nothing_changes():
    assert leg_is_compliant(leg(835, 600), 240, frozenset())


def test_cheapest_respects_the_windows():
    offers = [Offer(100.0, leg(835), leg(300), None), Offer(200.0, leg(1500), leg(300), None)]

    best, _ = cheapest_compliant(offers, **RULES)

    assert best.total_price_brl == 200.0


def config_text(extra):
    text = open("tests/fixtures/config_test.toml", encoding="utf-8").read()
    return text.replace("min_layover_minutes = 240\n", "min_layover_minutes = 240\n" + extra, 1)


def test_config_reads_the_windows_and_defaults_to_off(tmp_path):
    path = tmp_path / "c.toml"
    path.write_text(config_text("max_stops = 1\nstopover_minutes = [1440, 2160]\n"), encoding="utf-8")

    rules = load_config(str(path)).rules
    default = load_config("tests/fixtures/config_test.toml").rules

    assert (rules.max_stops, rules.stopover_minutes) == (1, (1440, 2160))
    assert (default.max_stops, default.stopover_minutes) == (None, None)


def test_saving_the_form_keeps_the_new_rules(tmp_path):
    path = tmp_path / "c.toml"
    path.write_text(config_text("max_stops = 1\nstopover_minutes = [1440, 2160]\n"), encoding="utf-8")
    cfg = load_config(str(path))
    values, errors = parse_form(form_defaults(cfg), date(2026, 12, 1))
    assert not errors

    path.write_text(build_config_toml(merge_existing(values, cfg)), encoding="utf-8")

    assert load_config(str(path)).rules == cfg.rules


def test_search_asks_for_at_most_one_stop(tmp_path):
    path = tmp_path / "c.toml"
    path.write_text(config_text("max_stops = 1\n"), encoding="utf-8")
    seen = []

    class Reply:
        status_code = 200

        def json(self):
            return {}

    def get(url, params, timeout):
        seen.append(params)
        return Reply()

    fetch_offers(load_config(str(path)), "k", get=get)

    assert seen[0]["stops"] == "2"  # na SerpApi, 2 = no maximo uma parada


@pytest.mark.parametrize("code, name", [("AMS", "Países Baixos"), ("CDG", "França"), ("LIS", "Portugal"),
                                        ("GRU", "Brasil"), ("ZZZ", "")])
def test_country_of_an_airport(code, name):
    assert country_of(code) == name
