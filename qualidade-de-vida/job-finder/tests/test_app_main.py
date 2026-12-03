import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import main as principal  # noqa: E402


class ServidorFalso:
  server_port = 8766

  def __init__(self):
    self.fechado = False

  def serve_forever(self):
    raise KeyboardInterrupt

  def server_close(self):
    self.fechado = True


def test_main_cria_pasta_e_sobe_servidor(tmp_path):
  pasta = tmp_path / "dados"
  abertas, falso = [], ServidorFalso()
  principal.main(pasta=str(pasta), abrir=abertas.append, criar=lambda p: falso)
  assert pasta.is_dir()
  assert abertas == ["http://127.0.0.1:8766"]
  assert falso.fechado


def test_main_explica_quando_nao_acha_porta(tmp_path, capsys):
  def sem_porta(pasta):
    raise OSError("sem porta")

  principal.main(pasta=str(tmp_path), abrir=lambda url: None, criar=sem_porta)
  assert "não consegui" in capsys.readouterr().out.lower()
