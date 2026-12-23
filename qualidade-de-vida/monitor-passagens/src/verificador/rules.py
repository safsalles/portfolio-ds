from verificador.models import Layover, Leg, Offer


def _layover_ok(
    layover: Layover,
    min_minutes: int,
    avoid_airports: frozenset[str],
    max_minutes: int | None = None,
    stopover: tuple[int, int] | None = None,
) -> bool:
    if layover.airport in avoid_airports:
        return False
    minutes = layover.minutes
    if minutes is None:
        return False
    if stopover is not None and stopover[0] <= minutes <= stopover[1]:
        return True  # parada longa o bastante para conhecer o lugar
    if minutes < min_minutes:
        return False
    return max_minutes is None or minutes <= max_minutes


def leg_is_compliant(
    leg: Leg,
    min_layover_minutes: int,
    avoid_airports: frozenset[str],
    max_layover_minutes: int | None = None,
    max_stops: int | None = None,
    stopover_minutes: tuple[int, int] | None = None,
) -> bool:
    if max_stops is not None and len(leg.layovers) > max_stops:
        return False
    # o minimo e para a imigracao, feita so na primeira conexao do trecho; nas demais nao ha minimo
    return all(
        _layover_ok(l, min_layover_minutes if i == 0 else 0, avoid_airports, max_layover_minutes, stopover_minutes)
        for i, l in enumerate(leg.layovers)
    )


def is_compliant(
    offer: Offer,
    min_layover_minutes: int,
    avoid_airports: frozenset[str],
    max_layover_minutes: int | None = None,
    max_stops: int | None = None,
    stopover_minutes: tuple[int, int] | None = None,
    return_min_layover_minutes: int | None = None,  # None = o mesmo minimo da ida
) -> bool:
    rules = (avoid_airports, max_layover_minutes, max_stops, stopover_minutes)
    back = min_layover_minutes if return_min_layover_minutes is None else return_min_layover_minutes
    return leg_is_compliant(offer.outbound, min_layover_minutes, *rules) and leg_is_compliant(offer.inbound, back, *rules)


def _has_unknown_duration(offer: Offer) -> bool:
    return any(l.minutes is None for l in offer.outbound.layovers + offer.inbound.layovers)


def cheapest_compliant(
    offers: list[Offer],
    min_layover_minutes: int,
    avoid_airports: frozenset[str],
    max_layover_minutes: int | None = None,
    max_stops: int | None = None,
    stopover_minutes: tuple[int, int] | None = None,
    return_min_layover_minutes: int | None = None,  # None = o mesmo minimo da ida
) -> tuple[Offer | None, int]:
    def ok(o: Offer) -> bool:
        return is_compliant(o, min_layover_minutes, avoid_airports, max_layover_minutes, max_stops, stopover_minutes,
                            return_min_layover_minutes)

    passing = [o for o in offers if ok(o)]
    discarded_unknown = sum(1 for o in offers if _has_unknown_duration(o) and not ok(o))
    best = min(passing, key=lambda o: o.total_price_brl, default=None)
    return best, discarded_unknown
