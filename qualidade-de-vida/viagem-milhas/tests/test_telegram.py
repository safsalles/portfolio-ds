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
