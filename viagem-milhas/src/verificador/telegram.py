"""Envio de mensagens pela API de bots do Telegram. O token nunca aparece em log nem em erro."""
import requests

LIMIT = 4096  # tamanho maximo de uma mensagem do Telegram


def send(token: str, chat_id: str, text: str, post=requests.post) -> bool:
    try:
        reply = post(f"https://api.telegram.org/bot{token}/sendMessage",
                     json={"chat_id": chat_id, "text": text[:LIMIT]}, timeout=30)
    except Exception as exc:  # so o nome: a mensagem do erro carrega a URL com o token
        print(f"Telegram: falha no envio ({type(exc).__name__})")
        return False
    if reply.status_code != 200:
        print(f"Telegram: falha no envio (HTTP {reply.status_code})")
        return False
    return True
