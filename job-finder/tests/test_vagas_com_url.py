from fontes import vagas_com


def test_termo_com_acento_vira_url_ascii(monkeypatch):
  pedidos = []
  monkeypatch.setattr(vagas_com, "baixar", lambda url, **k: pedidos.append(url))
  monkeypatch.setattr(vagas_com.time, "sleep", lambda s: None)
  vagas_com.buscar(["inteligência comercial"])
  assert pedidos == ["https://www.vagas.com.br/vagas-de-intelig%C3%AAncia-comercial"]
