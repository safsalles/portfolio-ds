import json
from dataclasses import replace

from verificador.cloud import run_cloud
from verificador.collector import CollectorError, LegOption, parse_leg_options
from verificador.config import Gateway, load_config
from verificador.message import describe_offer
from verificador.models import Flight, Layover, Leg, Offer
from verificador.setup import build_config_toml, merge_existing
from test_run_daily import make_cfg, no_feeds

OUT = Leg("GIG", "LIS", ("KLM",), (Layover("AMS", 420),), "2027-03-10 21:55", "2027-03-11 23:15")
BACK = Leg("MAD", "GIG", ("KLM", "Air France"), (Layover("AMS", 325), Layover("CDG", None)),
           "2027-03-22 06:00", "2027-03-22 19:45")
OFFER = Offer(20505.0, OUT, BACK, None)


def test_search_results_keep_departure_and_arrival_times():
    payload = json.load(open("tests/fixtures/serpapi_open_jaw.json", encoding="utf-8"))
    flights = payload["best_flights"][0]["flights"]

    leg = parse_leg_options(payload)[0].leg

    assert leg.departure == flights[0]["departure_airport"]["time"]
    assert leg.arrival == flights[-1]["arrival_airport"]["time"]


def test_message_describes_each_leg(tmp_path):
    text = describe_offer(make_cfg(tmp_path), OFFER)

    outbound, rest = text.split("\nVolta\n")
    assert outbound.splitlines() == [
        "Ida", "Empresa: KLM", "Data da ida: 10/03/2027", "Horário de ida: 21:55 (GIG)", "Escala: AMS (Países Baixos)",
        "Tempo de translado: 7h00", "Horário de chegada: 23:15 de 11/03 (LIS)"]
    for line in ("Empresa: KLM + Air France", "Data da volta: 22/03/2027", "Horário de volta: 06:00 (MAD)",
                 "Escala: AMS (Países Baixos), CDG (França)", "Tempo de translado: 5h25, não informado",
                 "Horário de chegada: 19:45 de 22/03 (GIG)"):
        assert line in rest


def test_message_shows_one_price_for_both_legs_and_the_bags(tmp_path):
    text = describe_offer(make_cfg(tmp_path), OFFER)

    assert "Preço para 2 pessoas (ida e volta juntas)" in text
    assert "Passagens: R$ 20.505,00" in text
    assert "Mala despachada (estimativa, 1 por trecho): R$ 1.200,00" in text
    assert "Total estimado: R$ 21.705,00" in text
    assert "4 malas de mão, 2 mochilas e 1 despachada" in text  # configuracao de teste: 2 malas de mao por pessoa


def test_message_without_times_or_stops_says_so(tmp_path):
    direct = Offer(100.0, Leg("GIG", "LIS", ("TAP",), ()), Leg("LIS", "GIG", ("TAP",), ()), None)

    text = describe_offer(make_cfg(tmp_path), direct)

    assert "Escala: voo direto" in text and "Horário de ida: não informado (GIG)" in text


def test_weekly_summary_and_price_alert_carry_the_details_once(tmp_path):
    cfg, sent = make_cfg(tmp_path), []
    send = lambda text: sent.append(text) or True
    back = Leg("MAD", "GIG", ("KLM",), (Layover("AMS", 325),), "2027-03-22 06:00", "2027-03-22 19:45")  # passa nas regras
    run_cloud(cfg, "k", "2026-11-30", send, fetch=lambda c, k: [Offer(30000.0, OUT, back, None)], feed_fn=no_feeds)
    assert "Resumo do dia" in sent[0] and "Horário de ida: 21:55 (GIG)" in sent[0]
    sent.clear()

    # queda de mais de 5% E abaixo do valor-alvo no mesmo dia: uma mensagem so, com os detalhes
    run_cloud(cfg, "k", "2026-12-01", send, fetch=lambda c, k: [Offer(17000.0, OUT, back, None)], feed_fn=no_feeds)

    (text,) = sent
    assert "Preço caiu" in text and "valor-alvo" in text and text.count("Horário de ida") == 1


def test_empty_search_sends_no_summary(tmp_path):
    cfg, sent = make_cfg(tmp_path), []

    run_cloud(cfg, "k", "2026-11-30", lambda t: sent.append(t) or True, fetch=lambda c, k: [], feed_fn=no_feeds)

    assert sent == []  # sem busca valida nao ha o que resumir


def test_message_shows_the_miles_quotes_of_each_program(tmp_path):
    cfg = make_cfg(tmp_path)
    (tmp_path / "outras_fontes.csv").write_text('date,source,price_brl,miles,taxes_brl,note\n2026-11-23,flying blue,,502000,3000.0,antiga\n2026-11-30,flying blue,,531000,,KLM ida AMS 7h00\n2026-11-30,tap,,400000,1500.0,TAP via LIS\n2026-11-30,klm-site,19153.0,,,sem milhas\n', encoding="utf-8")
    (tmp_path / "milhas_programas.csv").write_text('program,milheiro_brl,bonus_pct,miles,taxes_brl,balance,price_date\nflying blue,93.43,0,0,0,0,2026-11-30\n', encoding="utf-8")

    block = describe_offer(cfg, OFFER).split("Em milhas")[1]

    assert "Flying Blue: 531.000 milhas (anotado em 30/11)" in block
    assert "Comprando as milhas: R$ 49.611,33 sem taxas (milheiro a R$ 93,43 em 30/11)" in block
    assert "KLM ida AMS 7h00" in block and "antiga" not in block
    assert "TAP: 400.000 milhas + R$ 1.500,00 de taxas (anotado em 30/11)" in block
    assert "Livelo: sem cotação anotada" in block


def test_greeting_opens_the_price_messages_only(tmp_path):
    cfg, sent = replace(make_cfg(tmp_path), greeting="Oi, pessoa!"), []
    send = lambda text: sent.append(text) or True
    back = Leg("MAD", "GIG", ("KLM",), (Layover("AMS", 325),), "2027-03-22 06:00", "2027-03-22 19:45")

    run_cloud(cfg, "k", "2026-11-30", send, fetch=lambda c, k: [Offer(30000.0, OUT, back, None)], feed_fn=no_feeds)
    run_cloud(cfg, "k", "2026-12-01", send, fetch=lambda c, k: [Offer(17000.0, OUT, back, None)], feed_fn=no_feeds)

    assert len(sent) == 2
    assert sent[0].startswith("Oi, pessoa!\n\nResumo do dia")
    assert sent[1].startswith("Oi, pessoa!\n\nVerificador: preço da passagem")


def test_greeting_survives_saving_the_configuration(tmp_path):
    cfg = replace(make_cfg(tmp_path), greeting='Oi, "pessoa"!')
    values = {"outbound": ["GIG", "LIS", "2027-03-10"], "inbound": ["MAD", "GIG", "2027-03-22"], "adults": 2,
              "cabin": "economy", "currency": "BRL", "min_layover_minutes": 240, "max_layover_minutes": 0,
              "avoid_airports": [], "drop_pct": 5.0, "target_brl": 0.0, "carry_on": 1, "checked": 1,
              "checked_bag_fee_brl": 600.0}
    target = tmp_path / "config.toml"

    target.write_text(build_config_toml(merge_existing(values, cfg)), encoding="utf-8")

    assert load_config(str(target)).greeting == 'Oi, "pessoa"!'


def test_program_without_miles_for_the_whole_trip_shows_the_observation(tmp_path):
    (tmp_path / "outras_fontes.csv").write_text(
        "date,source,price_brl,miles,taxes_brl,note\n2026-12-01,tap,,,,ida sem voos em milhas\n", encoding="utf-8")

    block = describe_offer(make_cfg(tmp_path), OFFER).split("Em milhas")[1]

    assert "TAP: sem total para a viagem (visto em 01/12)\nObservação: ida sem voos em milhas" in block


def test_day_without_a_compliant_flight_says_so_clearly(tmp_path):
    cfg, sent = make_cfg(tmp_path), []
    short = Leg("MAD", "GIG", ("KLM",), (Layover("AMS", 90),), "2027-03-22 06:00", "2027-03-22 19:45")
    offers = [Offer(19000.0, OUT, short, None)]
    send = lambda text: sent.append(text) or True

    run_cloud(cfg, "k", "2026-12-16", send, fetch=lambda c, k: offers, feed_fn=no_feeds)
    run_cloud(cfg, "k", "2026-12-16", send, fetch=lambda c, k: offers, feed_fn=no_feeds)

    (text,) = sent
    assert text.startswith("⚠️ ATENÇÃO: FORA DAS SUAS REGRAS")
    assert "Volta: escala em AMS de 1h30 (mínimo" in text and "R$ 19.000,00" in text


GOOD_BACK = Leg("MAD", "GIG", ("KLM",), (Layover("AMS", 325),), "2027-03-22 06:00", "2027-03-22 19:45")
TAP_OUT = Leg("GIG", "LIS", ("TAP",), (Layover("OPO", 105),), "2027-03-10 23:00", "2027-03-11 23:15")


def watched_run(tmp_path, main, airline_fn):
    cfg, sent = replace(make_cfg(tmp_path), watch_airline="TP"), []
    run_cloud(cfg, "k", "2026-12-22", lambda t: sent.append(t) or True, fetch=lambda c, k: list(main),
              feed_fn=no_feeds, airline_fn=airline_fn)
    return sent


def test_watched_airline_outside_the_rules_is_shown_with_a_warning(tmp_path):
    (text,) = watched_run(tmp_path, [Offer(20000.0, OUT, GOOD_BACK, None)],
                          lambda c, k, a: [Offer(19000.0, TAP_OUT, GOOD_BACK, None)])

    assert "1. R$ 19.000,00 - TAP + KLM ⚠️ FORA DAS REGRAS" in text and "❌ Ida: escala em OPO de 1h45" in text
    assert "2. R$ 20.000,00 - KLM ✅" in text
    assert "Melhor passagem dentro das regras: R$ 20.000,00" in text  # fora das regras nao vira o melhor preco


def test_watched_airline_inside_the_rules_competes_for_the_best_price(tmp_path):
    (text,) = watched_run(tmp_path, [Offer(20000.0, OUT, GOOD_BACK, None)],
                          lambda c, k, a: [Offer(19000.0, OUT, GOOD_BACK, None)])

    assert "Melhor passagem dentro das regras: R$ 19.000,00" in text and "1. R$ 19.000,00 - KLM ✅" in text
    assert "2. " not in text  # mesma companhia: so a mais barata


def test_watched_airline_failure_keeps_the_main_price(tmp_path):
    def broken(c, k, a):
        raise CollectorError("HTTP 500")

    (text,) = watched_run(tmp_path, [Offer(20000.0, OUT, GOOD_BACK, None)], broken)

    assert "Melhor passagem dentro das regras: R$ 20.000,00" in text and "não consegui consultar TP hoje" in text


def test_ranking_also_appears_on_days_without_a_compliant_flight(tmp_path):
    (text,) = watched_run(tmp_path, [], lambda c, k, a: [Offer(19000.0, TAP_OUT, GOOD_BACK, None)])

    assert text.startswith("⚠️ ATENÇÃO") and "1. R$ 19.000,00 - TAP + KLM ⚠️" in text


def test_watched_airline_survives_saving_the_configuration(tmp_path):
    cfg = replace(make_cfg(tmp_path), watch_airline="TP")
    values = {"outbound": ["GIG", "LIS", "2027-03-10"], "inbound": ["MAD", "GIG", "2027-03-22"], "adults": 2,
              "cabin": "economy", "currency": "BRL", "min_layover_minutes": 240, "max_layover_minutes": 0,
              "avoid_airports": [], "drop_pct": 5.0, "target_brl": 0.0, "carry_on": 1, "checked": 1,
              "checked_bag_fee_brl": 600.0}
    target = tmp_path / "config.toml"

    target.write_text(build_config_toml(merge_existing(values, cfg)), encoding="utf-8")

    assert load_config(str(target)).watch_airline == "TP"


GATEWAY = Gateway("Roma", ("GIG", "FCO", "2027-03-10"), "2027-03-22", 2000.0, "nota de exemplo")
TO_ROME = LegOption(12000.0, Leg("GIG", "FCO", ("Copa",), (Layover("PTY", 300),), "2027-03-10 08:00", ""), None)


def gateway_run(tmp_path, gateway_fn):
    cfg, sent = replace(make_cfg(tmp_path), gateway=GATEWAY), []
    run_cloud(cfg, "k", "2026-12-22", lambda t: sent.append(t) or True, feed_fn=no_feeds, gateway_fn=gateway_fn,
              fetch=lambda c, k: [Offer(20000.0, OUT, GOOD_BACK, None)])
    return sent


def test_gateway_has_its_own_price_apart_from_the_normal_route(tmp_path):
    (text,) = gateway_run(tmp_path, lambda c, k: TO_ROME)

    normal, rest = text.split("✈️ INDO POR ROMA: R$ 14.000,00\n⚠️ PASSAGENS SEPARADAS")
    assert "✈️ DO JEITO NORMAL: R$ 20.000,00 (KLM)" in normal and "1. R$ 20.000,00 - KLM ✅" in normal
    assert "GIG-FCO ida e volta: R$ 12.000,00 (Copa, ida 08:00, escala PTY 5h00)" in rest
    assert "Voos internos (estimativa): R$ 2.000,00. nota de exemplo" in text
    assert "Melhor passagem dentro das regras: R$ 20.000,00" in text


def test_gateway_failure_keeps_the_main_price(tmp_path):
    def broken(c, k):
        raise CollectorError("HTTP 500")

    (text,) = gateway_run(tmp_path, broken)

    assert "1. R$ 20.000,00 - KLM ✅" in text and "não consegui consultar a rota por Roma hoje" in text


def test_gateway_survives_saving_the_configuration(tmp_path):
    cfg = replace(make_cfg(tmp_path), gateway=GATEWAY)
    values = {"outbound": ["GIG", "LIS", "2027-03-10"], "inbound": ["MAD", "GIG", "2027-03-22"], "adults": 2,
              "cabin": "economy", "currency": "BRL", "min_layover_minutes": 240, "max_layover_minutes": 0,
              "avoid_airports": [], "drop_pct": 5.0, "target_brl": 0.0, "carry_on": 1, "checked": 1,
              "checked_bag_fee_brl": 600.0}
    target = tmp_path / "config.toml"

    target.write_text(build_config_toml(merge_existing(values, cfg)), encoding="utf-8")

    assert load_config(str(target)).gateway == GATEWAY


def test_checked_bag_only_on_the_way_back_is_charged_once(tmp_path):
    cfg = make_cfg(tmp_path)
    cfg = replace(cfg, baggage=replace(cfg.baggage, return_only=True))

    text = describe_offer(cfg, OFFER)

    assert "Mala despachada (estimativa, 1 só na volta): R$ 600,00" in text
    assert "Total estimado: R$ 21.105,00" in text and "1 despachada só na volta" in text


def test_checked_bag_only_on_the_way_back_survives_saving_the_configuration(tmp_path):
    cfg = make_cfg(tmp_path)
    cfg = replace(cfg, baggage=replace(cfg.baggage, return_only=True))
    values = {"outbound": ["GIG", "LIS", "2027-03-10"], "inbound": ["MAD", "GIG", "2027-03-22"], "adults": 2,
              "cabin": "economy", "currency": "BRL", "min_layover_minutes": 240, "max_layover_minutes": 0,
              "avoid_airports": [], "drop_pct": 5.0, "target_brl": 0.0, "carry_on": 1, "checked": 1,
              "checked_bag_fee_brl": 600.0}
    target = tmp_path / "config.toml"

    target.write_text(build_config_toml(merge_existing(values, cfg)), encoding="utf-8")

    assert load_config(str(target)).baggage.return_only is True


def test_short_return_layover_is_accepted_when_the_return_has_no_minimum(tmp_path):
    cfg, sent = make_cfg(tmp_path), []
    cfg = replace(cfg, rules=replace(cfg.rules, return_min_layover_minutes=0))
    short = Leg("MAD", "GIG", ("KLM",), (Layover("AMS", 90),), "2027-03-22 06:00", "2027-03-22 19:45")

    run_cloud(cfg, "k", "2026-12-23", lambda t: sent.append(t) or True, feed_fn=no_feeds,
              fetch=lambda c, k: [Offer(19000.0, OUT, short, None)])

    assert "1. R$ 19.000,00 - KLM ✅" in sent[0] and "Melhor passagem dentro das regras: R$ 19.000,00" in sent[0]


def test_return_minimum_survives_saving_the_configuration(tmp_path):
    cfg = make_cfg(tmp_path)
    cfg = replace(cfg, rules=replace(cfg.rules, return_min_layover_minutes=0))
    values = {"outbound": ["GIG", "LIS", "2027-03-10"], "inbound": ["MAD", "GIG", "2027-03-22"], "adults": 2,
              "cabin": "economy", "currency": "BRL", "min_layover_minutes": 240, "max_layover_minutes": 0,
              "avoid_airports": [], "drop_pct": 5.0, "target_brl": 0.0, "carry_on": 1, "checked": 1,
              "checked_bag_fee_brl": 600.0}
    target = tmp_path / "config.toml"

    target.write_text(build_config_toml(merge_existing(values, cfg)), encoding="utf-8")

    assert load_config(str(target)).rules.return_min_layover_minutes == 0


def test_each_ticket_has_its_link(tmp_path):
    out = replace(OUT, flights=(Flight("GIG", "LIS", "2027-03-10", "KL", "706"),))
    back = replace(GOOD_BACK, flights=(Flight("MAD", "GIG", "2027-03-22", "KL", "705"),))
    cfg, sent = replace(make_cfg(tmp_path), gateway=replace(GATEWAY, flights=(("FCO", "LIS", "2027-03-11"),))), []

    run_cloud(cfg, "k", "2026-12-24", lambda t: sent.append(t) or True, feed_fn=no_feeds, gateway_fn=lambda c, k: TO_ROME,
              fetch=lambda c, k: [Offer(20000.0, out, back, None), Offer(21000.0, replace(OUT, airlines=("Copa",)), back, None)])

    assert sent[0].count("[🔗 ver esta passagem](https://www.google.com/travel/flights/booking?tfs=") == 1  # sem numero, sem link
    assert "[🔗 ver GIG-FCO ida e volta](https://www.google.com/travel/flights/search?tfs=" in sent[0]
    assert "[🔗 ver FCO-LIS 11/03](https://www.google.com/travel/flights/search?tfs=" in sent[0]
