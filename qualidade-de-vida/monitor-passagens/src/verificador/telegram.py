"""Envio de mensagens pela API de bots do Telegram. O token nunca aparece em log nem em erro."""
import re

import requests

LIMIT = 4096  # tamanho maximo de uma mensagem do Telegram


_LINK = re.compile(r"\[([^\[\]\n]+)\]\((https?://[^\s()]+)\)")


def _body(chat_id: str, text: str) -> dict:
    """Troca cada [texto](endereco) por texto clicavel; o endereco nao conta no tamanho da mensagem."""
    def size(s: str) -> int:
        return len(s.encode("utf-16-le")) // 2  # o Telegram conta posicoes assim

    plain, last, entities = "", 0, []
    for found in _LINK.finditer(text):
        plain += text[last:found.start()]
        if len(plain) + len(found[1]) <= LIMIT:
            entities.append({"type": "text_link", "offset": size(plain), "length": size(found[1]), "url": found[2]})
        plain, last = plain + found[1], found.end()
    body = {"chat_id": chat_id, "text": (plain + text[last:])[:LIMIT]}
    return body | {"entities": entities, "link_preview_options": {"is_disabled": True}} if entities else body


def send(token: str, chat_id: str, text: str, post=requests.post, silent: bool = False) -> bool:
    """`silent`: a mensagem chega sem som nem vibracao."""
    quiet = {"disable_notification": True} if silent else {}
    body = _body(chat_id, text) | quiet
    try:
        reply = post(f"https://api.telegram.org/bot{token}/sendMessage",
                     json=body, timeout=30)
        if reply.status_code == 400 and "entities" in body:  # links recusados: melhor sem eles do que sem aviso
            reply = post(f"https://api.telegram.org/bot{token}/sendMessage",
                         json={"chat_id": chat_id, "text": body["text"]} | quiet, timeout=30)
    except Exception as exc:  # so o nome: a mensagem do erro carrega a URL com o token
        print(f"Telegram: falha no envio ({type(exc).__name__})")
        return False
    if reply.status_code != 200:
        print(f"Telegram: falha no envio (HTTP {reply.status_code})")
        return False
    return True
