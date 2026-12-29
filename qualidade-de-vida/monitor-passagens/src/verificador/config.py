import tomllib
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Trip:
    outbound: tuple[str, str, str]  # origem, destino, data (AAAA-MM-DD)
    inbound: tuple[str, str, str]
    adults: int
    cabin: str
    currency: str


@dataclass(frozen=True)
class Rules:
    min_layover_minutes: int
    avoid_airports: frozenset[str]  # aeroportos onde voce NAO aceita fazer escala (opcional)
    max_layover_minutes: int | None = None  # escala maxima aceita; None = sem limite
    max_stops: int | None = None  # paradas aceitas por trecho; None = sem limite
    stopover_minutes: tuple[int, int] | None = None  # parada longa tambem aceita (de, ate)
    return_min_layover_minutes: int | None = None  # minimo so da volta; None = o mesmo da ida, 0 = sem minimo

    @property
    def return_min(self) -> int:
        return self.min_layover_minutes if self.return_min_layover_minutes is None else self.return_min_layover_minutes


@dataclass(frozen=True)
class Alerts:
    drop_pct: float
    target_brl: float


@dataclass(frozen=True)
class Promos:
    feeds: tuple[str, ...]
    keywords: tuple[str, ...]
    max_milheiro: dict[str, float]


@dataclass(frozen=True)
class Paths:
    history: str
    seen_promos: str
    alerts_log: str
    snapshots: str = "data/snapshots"  # consultas salvas (todas as ofertas de cada consulta)


@dataclass(frozen=True)
class Baggage:
    carry_on: int  # malas de mao POR PESSOA
    checked: int  # malas despachadas no total, por trecho
    checked_bag_fee_brl: float  # preco estimado de UMA mala despachada, por trecho
    send_to_api: bool = False  # enviar a mala de mao ao Google Voos (filtra ofertas; desligado por padrao)
    return_only: bool = False  # mala despachada so na volta (ex.: comprada no destino)


@dataclass(frozen=True)
class Gateway:
    """Rota alternativa: ida e volta ate outra cidade, com os voos internos comprados a parte (opcional; +1 busca)."""
    name: str
    outbound: tuple[str, str, str]  # origem, cidade de entrada, data
    return_date: str
    extras: tuple[tuple[str, float], ...]  # o que se compra a parte, para todas as pessoas: (descricao, R$)
    note: str = ""
    flights: tuple[tuple[str, str, str], ...] = ()  # voos internos (origem, destino, data), para os links


@dataclass(frozen=True)
class Config:
    trip: Trip
    rules: Rules
    alerts: Alerts
    promos: Promos
    paths: Paths
    baggage: Baggage = Baggage(0, 0, 0.0)
    greeting: str = ""  # frase que abre os avisos de preco (opcional)
    watch_airline: str = ""  # codigo IATA de uma companhia para aparecer sempre (opcional; +1 busca, ou +2 se a geral a esconder)
    other_outbound_date: str = ""  # outro dia de ida, com a mesma volta, em bloco a parte (opcional; +2 buscas)
    gateway: Gateway | None = None


def load_config(path: str = "config.toml") -> Config:
    with open(path, "rb") as f:
        raw = tomllib.loads(f.read().decode("utf-8-sig"))  # aceita UTF-8 com BOM (Bloco de Notas, PowerShell 5)
    t, r, a, p, d = raw["trip"], raw["rules"], raw["alerts"], raw["promos"], raw["paths"]
    b = raw.get("baggage", {})
    m = raw.get("message", {})
    g = raw.get("gateway")
    return Config(
        trip=Trip(
            outbound=tuple(t["outbound"]),
            inbound=tuple(t["inbound"]),
            adults=t["adults"],
            cabin=t["cabin"],
            currency=t["currency"],
        ),
        rules=Rules(
            min_layover_minutes=r["min_layover_minutes"],
            avoid_airports=frozenset(r.get("avoid_airports", [])),
            max_layover_minutes=int(r.get("max_layover_minutes", 0)) or None,  # 0 ou ausente = sem limite
            max_stops=int(r.get("max_stops", 0)) or None,
            stopover_minutes=tuple(r["stopover_minutes"]) if r.get("stopover_minutes") else None,
            return_min_layover_minutes=r.get("return_min_layover_minutes"),
        ),
        alerts=Alerts(drop_pct=float(a["drop_pct"]), target_brl=float(a["target_brl"])),
        promos=Promos(
            feeds=tuple(p["feeds"]),
            keywords=tuple(p["keywords"]),
            max_milheiro={k: float(v) for k, v in p["max_milheiro"].items()},
        ),
        paths=Paths(
            history=d["history"],
            seen_promos=d["seen_promos"],
            alerts_log=d["alerts_log"],
            snapshots=d.get("snapshots", "data/snapshots"),
        ),
        baggage=Baggage(
            carry_on=int(b.get("carry_on", 0)),
            checked=int(b.get("checked", 0)),
            checked_bag_fee_brl=float(b.get("checked_bag_fee_brl", 0.0)),
            send_to_api=bool(b.get("send_to_api", False)),
            return_only=bool(b.get("checked_return_only", False)),
        ),
        greeting=str(m.get("greeting", "")),
        watch_airline=str(raw.get("search", {}).get("watch_airline", "")).strip().upper(),
        other_outbound_date=str(raw.get("search", {}).get("other_outbound_date", "")),
        gateway=None if not g else Gateway(
            name=str(g["name"]),
            outbound=tuple(g["outbound"]),
            return_date=str(g["return_date"]),
            extras=tuple((str(name), float(value)) for name, value in g["extras"]),
            note=str(g.get("note", "")),
            flights=tuple(tuple(f) for f in g.get("flights", [])),
        ),
    )


def other_day(cfg: Config) -> Config:
    """A mesma viagem com a ida no outro dia."""
    trip = replace(cfg.trip, outbound=(*cfg.trip.outbound[:2], cfg.other_outbound_date))
    return replace(cfg, trip=trip, watch_airline="", other_outbound_date="")
