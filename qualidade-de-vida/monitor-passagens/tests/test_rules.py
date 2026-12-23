from verificador.models import Layover, Leg, Offer
from verificador.rules import cheapest_compliant, is_compliant, leg_is_compliant

BR = frozenset({"GIG", "GRU", "VCP", "CGH", "SDU"})


def make_offer(price, out_layovers=(), in_layovers=()):
    outbound = Leg("GIG", "LIS", ("KLM",), tuple(Layover(a, m) for a, m in out_layovers))
    inbound = Leg("MAD", "GIG", ("KLM",), tuple(Layover(a, m) for a, m in in_layovers))
    return Offer(price, outbound, inbound, "Light")


def test_rejects_layover_under_240():
    assert is_compliant(make_offer(19152, [("AMS", 239)]), 240, BR) is False
    assert is_compliant(make_offer(19152, [("AMS", 240)]), 240, BR) is True


def test_rejects_brazil_layover_in_any_leg():
    assert is_compliant(make_offer(17243, in_layovers=[("GRU", 600)]), 240, BR) is False
    assert is_compliant(make_offer(17243, out_layovers=[("GRU", 600)]), 240, BR) is False


def test_rejects_unknown_duration():
    assert is_compliant(make_offer(19152, [("AMS", None)]), 240, BR) is False


def test_no_layovers_is_compliant():
    assert is_compliant(make_offer(19152), 240, BR) is True


def test_cheapest_compliant_picks_lowest_price_among_passing():
    failing_cheapest = make_offer(17243, in_layovers=[("GRU", 130)])
    best = make_offer(19152, [("AMS", 420)], [("AMS", 325)])
    pricier = make_offer(20000, [("AMS", 420)], [("AMS", 325)])

    offer, discarded = cheapest_compliant([pricier, failing_cheapest, best], 240, BR)

    assert offer == best
    assert discarded == 0


def test_cheapest_compliant_counts_unknown_duration_discards():
    unknown = make_offer(15000, [("AMS", None)])
    ok = make_offer(19152, [("AMS", 420)])

    offer, discarded = cheapest_compliant([unknown, ok], 240, BR)

    assert offer == ok
    assert discarded == 1


def test_returns_none_when_all_fail():
    offer, discarded = cheapest_compliant([make_offer(17243, [("GRU", 100)])], 240, BR)

    assert offer is None
    assert discarded == 0


def test_leg_is_compliant_checks_only_that_leg():
    leg_ok = Leg("GIG", "LIS", ("KLM",), (Layover("AMS", 420),))
    leg_short = Leg("MAD", "GIG", ("KLM",), (Layover("AMS", 140),))
    leg_brazil = Leg("MAD", "GIG", ("TK",), (Layover("GRU", 600),))

    assert leg_is_compliant(leg_ok, 240, BR) is True
    assert leg_is_compliant(leg_short, 240, BR) is False
    assert leg_is_compliant(leg_brazil, 240, BR) is False



def test_rejects_layover_over_the_maximum():
    assert is_compliant(make_offer(19152, [("AMS", 481)]), 240, BR, 480) is False
    assert is_compliant(make_offer(19152, [("AMS", 480)]), 240, BR, 480) is True


def test_no_maximum_means_no_limit():
    assert is_compliant(make_offer(19152, [("AMS", 2000)]), 240, BR) is True
    assert is_compliant(make_offer(19152, [("AMS", 2000)]), 240, BR, None) is True


def test_maximum_applies_to_the_return_leg_too():
    assert is_compliant(make_offer(19152, [("AMS", 420)], [("FRA", 900)]), 240, BR, 600) is False


def test_cheapest_compliant_respects_the_maximum():
    long_but_cheap = make_offer(17000, [("AMS", 900)])
    ok = make_offer(19152, [("AMS", 420)])

    offer, _ = cheapest_compliant([long_but_cheap, ok], 240, BR, 600)

    assert offer == ok


def test_leg_is_compliant_respects_the_maximum():
    leg = Leg("GIG", "LIS", ("KLM",), (Layover("AMS", 700),))

    assert leg_is_compliant(leg, 240, BR, 600) is False
    assert leg_is_compliant(leg, 240, BR, 720) is True


def test_minimum_layover_applies_only_to_the_first_connection():
    later_short = Leg("MAD", "GIG", ("X",), (Layover("LIS", 250), Layover("REC", 80)), "", "")
    first_short = Leg("MAD", "GIG", ("X",), (Layover("LIS", 80), Layover("REC", 250)), "", "")

    assert leg_is_compliant(later_short, 240, frozenset(), 420, 2)
    assert not leg_is_compliant(first_short, 240, frozenset(), 420, 2)


def test_return_can_have_its_own_minimum_layover():
    short_return = make_offer(1000, out_layovers=[("AMS", 420)], in_layovers=[("AMS", 90)])
    short_outbound = make_offer(900, out_layovers=[("AMS", 90)], in_layovers=[("AMS", 420)])

    assert not is_compliant(short_return, 240, frozenset())
    assert is_compliant(short_return, 240, frozenset(), return_min_layover_minutes=0)
    best, _ = cheapest_compliant([short_return, short_outbound], 240, frozenset(), return_min_layover_minutes=0)
    assert best is short_return
