"""Links do Google Voos ja com os voos escolhidos. Montados aqui, sem gastar consulta da API."""
import base64

from verificador.models import Leg

_CABIN = {"economy": 1, "premium_economy": 2, "business": 3, "first": 4}
ROUND_TRIP, ONE_WAY, MULTI_CITY = 1, 2, 3


def _varint(n: int) -> bytes:
    out = b""
    while n > 127:
        out, n = out + bytes([n & 127 | 128]), n >> 7
    return out + bytes([n])


def _field(number: int, value: int | str | bytes) -> bytes:
    """Um campo no formato protobuf, que e o do parametro `tfs` do Google Voos."""
    if isinstance(value, int):
        return _varint(number << 3) + _varint(value)
    data = value.encode() if isinstance(value, str) else value
    return _varint(number << 3 | 2) + _varint(len(data)) + data


def _place(code: str) -> bytes:
    return _field(1, 1) + _field(2, code)


def _segment(origin: str, destination: str, day: str, flights=()) -> bytes:
    chosen = b"".join(_field(4, _field(1, f.origin) + _field(2, f.date) + _field(3, f.destination)
                             + _field(5, f.airline) + _field(6, f.number)) for f in flights)
    return _field(3, _field(2, day) + chosen + _field(13, _place(origin)) + _field(14, _place(destination)))


def _url(page: str, segments: bytes, kind: int, adults: int, cabin: str, currency: str) -> str:
    data = (_field(1, 28) + _field(2, 2) + segments + _field(8, 1) * adults + _field(9, _CABIN.get(cabin, 1))
            + _field(14, 1) + _field(19, kind))
    tfs = base64.urlsafe_b64encode(data).decode().rstrip("=")
    return f"https://www.google.com/travel/flights/{page}?tfs={tfs}&hl=pt-BR&gl=br&curr={currency}"


def trip_link(outbound: Leg, inbound: Leg, adults: int, cabin: str, currency: str) -> str | None:
    """Pagina de compra com ida e volta escolhidas; None quando falta o numero de algum voo."""
    if not outbound.flights or not inbound.flights:
        return None
    segments = b"".join(_segment(l.origin, l.destination, l.departure[:10], l.flights) for l in (outbound, inbound))
    return _url("booking", segments, MULTI_CITY, adults, cabin, currency)


def round_trip_link(outbound: Leg, return_date: str, adults: int, cabin: str, currency: str) -> str:
    """Busca de ida e volta com a ida ja escolhida; a volta a pessoa escolhe na pagina."""
    segments = (_segment(outbound.origin, outbound.destination, outbound.departure[:10], outbound.flights)
                + _segment(outbound.destination, outbound.origin, return_date))
    return _url("search", segments, ROUND_TRIP, adults, cabin, currency)


def one_way_link(origin: str, destination: str, day: str, adults: int, cabin: str, currency: str) -> str:
    return _url("search", _segment(origin, destination, day), ONE_WAY, adults, cabin, currency)
