from dataclasses import dataclass


@dataclass(frozen=True)
class Layover:
    airport: str
    minutes: int | None  # None = a API nao informou a duracao


@dataclass(frozen=True)
class Flight:
    origin: str
    destination: str
    date: str  # "AAAA-MM-DD" da partida
    airline: str  # codigo de 2 letras
    number: str


@dataclass(frozen=True)
class Leg:
    origin: str
    destination: str
    airlines: tuple[str, ...]
    layovers: tuple[Layover, ...]
    departure: str = ""  # "AAAA-MM-DD HH:MM" local; vazio = nao informado
    arrival: str = ""
    flights: tuple[Flight, ...] = ()  # vazio = a API nao informou os numeros dos voos


@dataclass(frozen=True)
class Offer:
    total_price_brl: float
    outbound: Leg
    inbound: Leg
    fare: str | None
