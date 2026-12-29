from datetime import datetime

import pytest

from verificador.cloud import main, run_cloud
from verificador.collector import CollectorError
from verificador.history import HistoryRecord, upsert_record
from test_run_daily import make_cfg, no_feeds, offer

MONDAY, TUESDAY, WEDNESDAY = "2026-11-30", "2026-12-01", "2026-12-02"
PROMO = {"title": "Flying Blue: compre milhas com 45% de desconto", "summary": "", "link": "http://p"}


class Bot:
    def __init__(self, ok=True):
        self.ok, self.texts = ok, []

    def __call__(self, text):
        self.texts.append(text)
        return self.ok

    def about(self, word):
        return [t for t in self.texts if word in t]


def promo_feed(url):
    return [PROMO]


def go(cfg, bot, today, price=20000.0, feed=no_feeds, fetch=None):
    return run_cloud(cfg, "k", today, bot, fetch=fetch or (lambda c, k: [offer(price)]), feed_fn=feed)


def failing(cfg, key):
    raise CollectorError("sem rede")


def reference_data(tmp_path, miles=531000, base=179.65):
    (tmp_path / "milhas_historico.csv").write_text(
        f"date,program,milheiro_brl,obs\n2026-11-25,flying blue,{base},\n", encoding="utf-8")
    (tmp_path / "outras_fontes.csv").write_text(
        f"date,source,price_brl,miles,taxes_brl,note\n2026-11-29,flying blue,,{miles},,x\n", encoding="utf-8")


def test_percent_promo_message_brings_the_verdict(tmp_path):
    cfg, bot = make_cfg(tmp_path), Bot()
    reference_data(tmp_path)

    assert go(cfg, bot, MONDAY, feed=promo_feed) == 0

    (text,) = bot.about("45% de desconto")
    assert "R$ 98,81" in text and "R$ 52.466,78" in text and "29/11" in text and "Não compensa" in text
    assert "R$ 21.200,00" in text  # dinheiro: 20.000 + 1 mala de R$ 600 por trecho


def test_worthwhile_promo_asks_to_confirm_with_login(tmp_path):
    cfg, bot = make_cfg(tmp_path), Bot()
    reference_data(tmp_path, miles=100000)

    go(cfg, bot, MONDAY, feed=promo_feed)

    (text,) = bot.about("45% de desconto")
    assert "Compensa:" in text and "Não compensa" not in text and "precisa de login" in text


def test_missing_reference_data_is_said_instead_of_guessed(tmp_path):
    cfg, bot = make_cfg(tmp_path), Bot()

    go(cfg, bot, MONDAY, feed=promo_feed)

    (text,) = bot.about("45% de desconto")
    assert "falta" in text and "Compensa:" not in text and "Não compensa" not in text


def test_nothing_is_repeated_on_a_second_run_the_same_day(tmp_path):
    cfg, bot = make_cfg(tmp_path), Bot()
    go(cfg, bot, MONDAY, feed=promo_feed)
    n = len(bot.texts)

    go(cfg, bot, MONDAY, price=15000.0, feed=promo_feed)

    assert len(bot.texts) == n


def test_failed_send_stays_pending_and_returns_1(tmp_path):
    cfg = make_cfg(tmp_path)
    assert go(cfg, Bot(ok=False), MONDAY, feed=promo_feed) == 1

    bot = Bot()
    assert go(cfg, bot, MONDAY, feed=promo_feed) == 0

    assert len(bot.about("45% de desconto")) == 1 and len(bot.about("💰 TOTAL")) == 1


def test_price_drop_is_resent_if_it_failed(tmp_path):
    cfg = make_cfg(tmp_path)
    go(cfg, Bot(), MONDAY, price=30000.0)

    assert go(cfg, Bot(ok=False), TUESDAY, price=20000.0) == 1
    bot = Bot()
    go(cfg, bot, TUESDAY, price=20000.0)

    assert len(bot.about("Preço caiu")) == 1


def test_one_bad_day_or_empty_search_sends_nothing(tmp_path):
    cfg, bot = make_cfg(tmp_path), Bot()
    go(cfg, bot, MONDAY)
    bot.texts.clear()

    assert go(cfg, bot, TUESDAY, fetch=failing) == 0
    assert go(cfg, bot, "2026-12-03", fetch=lambda c, k: []) == 0

    assert bot.texts == []


def test_two_failed_days_send_one_message_until_it_recovers(tmp_path):
    cfg, bot = make_cfg(tmp_path), Bot()
    go(cfg, bot, MONDAY)
    for day in (TUESDAY, WEDNESDAY, "2026-12-03"):
        go(cfg, bot, day, fetch=failing)
    assert len(bot.about("falhou")) == 1

    go(cfg, bot, "2026-12-04")
    for day in ("2026-12-05", "2026-12-06"):
        go(cfg, bot, day, fetch=failing)
    assert len(bot.about("falhou")) == 2


def test_daily_summary_goes_once_per_day(tmp_path):
    cfg, bot = make_cfg(tmp_path), Bot()
    upsert_record(cfg.paths.history, HistoryRecord("2026-11-23", 22000.0, "KLM", "", None, "ok"))

    go(cfg, bot, TUESDAY, price=21000.0)
    go(cfg, bot, TUESDAY, price=21000.0)
    go(cfg, bot, WEDNESDAY, price=21000.0)

    first, second = bot.about("💰 TOTAL")
    assert "💰 TOTAL: R$ 22.200,00 para" in first and "• Passagens: R$ 21.000,00" in first and "-4,5%" in first and "Promoções" in first
    assert len(bot.about("💰 TOTAL")) == 2


def test_first_summary_omits_the_variation_without_old_data(tmp_path):
    cfg, bot = make_cfg(tmp_path), Bot()

    go(cfg, bot, MONDAY)

    (text,) = bot.about("💰 TOTAL")
    assert "%" not in text


@pytest.mark.parametrize("missing", ["SERPAPI_KEY", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"])
def test_main_names_the_missing_variable(monkeypatch, capsys, missing):
    for name in ("SERPAPI_KEY", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
        monkeypatch.setenv(name, "x")
    monkeypatch.delenv(missing)

    assert main([]) == 1
    assert missing in capsys.readouterr().out


@pytest.mark.parametrize("hour, silent", [(4, True), (11, False)])
def test_main_test_mode_sends_only_the_test_message(monkeypatch, hour, silent):
    class Clock(datetime):
        @classmethod
        def now(cls):
            return cls(2026, 12, 29, hour)

    sent = []
    monkeypatch.setattr("verificador.cloud.datetime", Clock)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    monkeypatch.delenv("SERPAPI_KEY", raising=False)
    monkeypatch.setattr("verificador.telegram.send", lambda token, chat, text, silent: sent.append((text, silent)) or True)

    assert main(["--test"]) == 0
    assert sent == [("Verificador: teste de aviso", silent)]
