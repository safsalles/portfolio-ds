import base64
from urllib.parse import parse_qs, urlparse

from verificador.links import one_way_link, round_trip_link, trip_link
from verificador.models import Flight, Leg

OUT = Leg("GIG", "LIS", ("KLM",), (), "2027-03-10 21:55", "", (Flight("GIG", "LIS", "2027-03-10", "KL", "706"),))
BACK = Leg("MAD", "GIG", ("KLM",), (), "2027-03-22 06:00", "", (Flight("MAD", "GIG", "2027-03-22", "KL", "705"),))


def tfs(url):
    value = parse_qs(urlparse(url).query)["tfs"][0]
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def test_trip_link_carries_both_chosen_flights():
    url = trip_link(OUT, BACK, 2, "economy", "BRL")

    assert url.startswith("https://www.google.com/travel/flights/booking?tfs=") and url.endswith("&curr=BRL")
    # mesmo formato que o Google Voos gera: data, voo escolhido, origem e destino de cada trecho
    out = (b"\x1a\x3f\x12\x0a2027-03-10\x22\x1f\x0a\x03GIG\x12\x0a2027-03-10\x1a\x03LIS\x2a\x02KL\x32\x03706"
           b"\x6a\x07\x08\x01\x12\x03GIG\x72\x07\x08\x01\x12\x03LIS")
    assert out in tfs(url)
    assert b"KL\x32\x03705" in tfs(url)
    assert tfs(url).endswith(b"\x40\x01\x40\x01\x48\x01\x70\x01\x98\x01\x03")  # 2 adultos, economica, varias cidades


def test_trip_link_needs_every_flight_number():
    assert trip_link(OUT, Leg("MAD", "GIG", ("KLM",), (), "2027-03-22 06:00"), 2, "economy", "BRL") is None


def test_search_links():
    back = tfs(round_trip_link(OUT, "2027-03-22", 1, "economy", "BRL"))
    assert b"KL\x32\x03706" in back and b"2027-03-22" in back and back.endswith(b"\x98\x01\x01")
    one = tfs(one_way_link("FCO", "LIS", "2027-03-11", 1, "economy", "BRL"))
    assert b"2027-03-11" in one and one.endswith(b"\x98\x01\x02")
