import pytest

from verificador.percent_promos import PercentPromo, base_price, estimate, find_percent_promos, last_miles

PROGRAMS = ["flying blue", "tap", "livelo", "smiles"]


def entry(title, summary="", link="L"):
    return {"title": title, "summary": summary, "link": link}


def test_finds_discount_and_bonus_purchases():
    found = find_percent_promos([
        entry("Flying Blue: compre milhas com 45% de desconto", link="a"),
        entry("Smiles: compra de milhas com até 300% de bônus", "a partir de 200% de bônus", link="b"),
    ], PROGRAMS)

    assert [(p.program, p.kind, p.percent, p.link) for p in found] == [
        ("flying blue", "desconto", 45.0, "a"), ("smiles", "bônus", 300.0, "b")]


@pytest.mark.parametrize("title", [
    "Livelo: transfira pontos para a TAP com 100% de bônus",
    "Livelo: compre e transfira com 100% de bônus",
    "Smiles: 80% de desconto em hotéis",
    "LATAM Pass: compra de milhas com 50% de desconto",
    "Smiles: compre milhas hoje",
    "Smiles: compre passagens com 50% de desconto",
    "Livelo: compre e ganhe pontos com 20% de desconto na loja",
])
def test_ignores_what_is_not_a_purchase_promo(title):
    assert find_percent_promos([entry(title)], PROGRAMS) == []


def test_base_price_is_the_highest_of_the_last_90_days():
    rows = [{"date": "2026-08-01", "program": "flying blue", "milheiro_brl": 300.0},
            {"date": "2026-11-25", "program": "flying blue", "milheiro_brl": 179.65},
            {"date": "2026-11-30", "program": "flying blue", "milheiro_brl": 93.43}]

    assert base_price(rows, "flying blue", "2026-11-30") == 179.65
    assert base_price(rows, "tap", "2026-11-30") is None


def test_estimate_applies_discount_or_bonus():
    assert estimate(179.65, PercentPromo("flying blue", "desconto", 45.0, "", "")) == pytest.approx(98.8075)
    assert estimate(80.0, PercentPromo("smiles", "bônus", 100.0, "", "")) == pytest.approx(40.0)


def test_last_miles_takes_the_latest_row_with_miles(tmp_path):
    path = tmp_path / "outras.csv"
    path.write_text("date,source,total_brl,miles,taxes_brl,note\n"
                    "2026-11-23,flying blue,,502000,,x\n"
                    "2026-11-30,flying blue,,531000,,y\n"
                    "2026-12-01,flying blue,20000,,,so dinheiro\n", encoding="utf-8")

    assert last_miles(str(path), "flying blue") == (531000, "2026-11-30")
    assert last_miles(str(path), "tap") is None
    assert last_miles(str(tmp_path / "nao.csv"), "tap") is None
