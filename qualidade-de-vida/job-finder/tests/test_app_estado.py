import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import estado  # noqa: E402

HOJE = date(2026, 11, 17)


def vaga(titulo="UI Designer", empresa="Acme", link="https://x/1", modelo="remoto"):
  return {"titulo": titulo, "empresa": empresa, "link": link, "modelo": modelo}


def test_descartada_some_para_sempre():
  e = estado.carregar("/nao/existe.json")
  v = vaga()
  e = estado.marcar(e, v, "descartada", hoje=HOJE)
  assert estado.esconder([v], e, hoje=HOJE + timedelta(days=400)) == []


def test_candidatei_fica_30_dias_e_depois_some():
  e = estado.marcar({}, vaga(), "candidatei", hoje=HOJE)
  dentro = estado.esconder([vaga()], e, hoje=HOJE + timedelta(days=30))
  assert [v["candidatei_em"] for v in dentro] == ["2026-11-17"]
  assert estado.esconder([vaga()], e, hoje=HOJE + timedelta(days=31)) == []


def test_nunca_mais_empresa_some_todas_as_vagas_dela():
  e = estado.marcar({}, vaga(empresa="Acme Tecnologia Ltda"), "nunca_empresa", hoje=HOJE)
  outras = [vaga(titulo="Outro", empresa="ACME", link="https://x/2"),
            vaga(titulo="Outro", empresa="Beta", link="https://x/3")]
  assert [v["empresa"] for v in estado.esconder(outras, e, hoje=HOJE)] == ["Beta"]


def test_arquivo_corrompido_devolve_estado_vazio(tmp_path):
  caminho = tmp_path / "estado.json"
  caminho.write_text("{ quebrado", encoding="utf-8")
  assert estado.carregar(str(caminho)) == {}


def test_salvar_e_carregar_ida_e_volta(tmp_path):
  caminho = str(tmp_path / "estado.json")
  e = estado.marcar({}, vaga(), "descartada", hoje=HOJE)
  estado.salvar(e, caminho)
  assert estado.carregar(caminho) == e


def test_historico_guarda_candidaturas_de_sempre_mais_recentes_primeiro():
  e = estado.marcar({}, vaga(titulo="A", link="https://x/a"), "candidatei", hoje=HOJE)
  e = estado.marcar(e, vaga(titulo="B", link="https://x/b"), "candidatei",
                    hoje=HOJE + timedelta(days=60))
  h = estado.historico(e)
  assert [x["titulo"] for x in h] == ["B", "A"]
  assert set(h[0]) >= {"titulo", "empresa", "link", "modelo", "candidatei_em"}


def test_vaga_vista_na_coleta_anterior_nao_e_nova():
  e = {}
  estado.marcar_novas([vaga()], e, hoje=HOJE)
  vagas = estado.marcar_novas([vaga(), vaga(titulo="Nova", link="https://x/9")], e,
                              hoje=HOJE + timedelta(days=1))
  assert [v.get("nova", False) for v in vagas] == [False, True]


def test_primeira_coleta_nao_marca_nada_como_nova():
  vagas = estado.marcar_novas([vaga(), vaga(titulo="B", link="https://x/2")], {}, hoje=HOJE)
  assert not any(v.get("nova") for v in vagas)


def test_vaga_vista_ha_mais_de_120_dias_volta_como_nova():
  e = {}
  estado.marcar_novas([vaga()], e, hoje=HOJE)
  vagas = estado.marcar_novas([vaga()], e, hoje=HOJE + timedelta(days=121))
  assert vagas[0]["nova"] is True
