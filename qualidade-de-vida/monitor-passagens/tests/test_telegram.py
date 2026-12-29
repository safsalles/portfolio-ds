import requests

from verificador.telegram import send


class Reply:
    def __init__(self, status):
        self.status_code = status


def test_send_posts_to_the_bot_api():
    calls = []

    def post(url, **kwargs):
        calls.append((url, kwargs))
        return Reply(200)

    assert send("TOKEN123", "42", "oi", post=post) is True
    url, kwargs = calls[0]
    assert url == "https://api.telegram.org/botTOKEN123/sendMessage"
    assert kwargs["json"] == {"chat_id": "42", "text": "oi"}
    assert kwargs["timeout"]


def test_http_error_or_exception_returns_false_without_leaking_token(capsys):
    def boom(url, **kwargs):
        raise requests.ConnectionError(url)  # a mensagem do erro carrega a URL com o token

    assert send("TOKEN123", "42", "oi", post=lambda url, **k: Reply(401)) is False
    assert send("TOKEN123", "42", "oi", post=boom) is False
    out = capsys.readouterr()
    assert "TOKEN123" not in out.out + out.err
    assert "401" in out.out and "ConnectionError" in out.out


def test_long_text_is_cut_to_4096():
    sent = []

    def post(url, **kwargs):
        sent.append(kwargs["json"]["text"])
        return Reply(200)

    send("t", "1", "a" * 5000, post=post)
    assert len(sent[0]) == 4096


def test_links_become_clickable_text_with_utf16_positions():
    sent = []

    send("T", "42", "✈️ 😀 [🔗 ver](https://example.com/a?b=c_d-e) fim", post=lambda url, **k: sent.append(k["json"]) or Reply(200))

    body = sent[0]
    assert body["text"] == "✈️ 😀 🔗 ver fim"
    (entity,) = body["entities"]
    start, end = entity["offset"] * 2, (entity["offset"] + entity["length"]) * 2
    assert body["text"].encode("utf-16-le")[start:end].decode("utf-16-le") == "🔗 ver"
    assert entity["type"] == "text_link" and entity["url"] == "https://example.com/a?b=c_d-e"


def test_link_after_the_cut_is_dropped():
    sent = []

    send("T", "42", "a" * 4095 + "[ver](https://example.com)", post=lambda url, **k: sent.append(k["json"]) or Reply(200))

    assert len(sent[0]["text"]) == 4096 and "entities" not in sent[0]


def test_refused_links_do_not_lose_the_message():
    sent = []

    def post(url, **kwargs):
        sent.append(kwargs["json"])
        return Reply(400 if "entities" in kwargs["json"] else 200)

    assert send("T", "42", "preço [ver](https://example.com)", post=post) is True
    assert sent[-1] == {"chat_id": "42", "text": "preço ver"}


def test_silent_message_keeps_silent_even_when_the_links_are_refused():
    sent = []

    def post(url, **kwargs):
        sent.append(kwargs["json"])
        return Reply(400 if "entities" in kwargs["json"] else 200)

    assert send("T", "42", "[ver](https://example.com)", post=post, silent=True) is True
    assert [body["disable_notification"] for body in sent] == [True, True]
