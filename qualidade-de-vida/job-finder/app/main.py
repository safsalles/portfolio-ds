"""Ponto de entrada do Job Finder: sobe o servidor local e abre a página."""
import os
import sys
import webbrowser

if getattr(sys, "frozen", False):
  # No .exe, o Chromium do Playwright vai dentro do pacote.
  os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")

from app import perfil, servidor  # noqa: E402


def main(pasta=None, abrir=webbrowser.open, criar=servidor.criar_servidor):
  pasta = pasta or perfil.PASTA_DADOS
  os.makedirs(pasta, exist_ok=True)
  try:
    srv = criar(pasta)
  except OSError as erro:
    print(f"Não consegui abrir o Job Finder: {erro}")
    return
  url = f"http://127.0.0.1:{srv.server_port}"
  print(f"Job Finder aberto em {url}")
  print("Seus dados ficam em:", pasta)
  print("Feche esta janela para sair.")
  abrir(url)
  try:
    srv.serve_forever()
  except KeyboardInterrupt:
    pass
  finally:
    srv.server_close()


if __name__ == "__main__":
  main()
