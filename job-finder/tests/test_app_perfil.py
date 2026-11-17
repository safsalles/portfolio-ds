import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import perfil  # noqa: E402


def test_padrao_tem_tres_modelos_desligados_sem_cargos():
  p = perfil.perfil_padrao()
  for modelo in ("remoto", "hibrido", "presencial"):
    assert p[modelo]["ativo"] is False
    assert p[modelo]["cargos"] == []
  assert p["hibrido"]["max_dias_escritorio"] == 2
  assert p["ferramentas"] == [] and p["empresas_evitar"] == []


def test_salvar_e_carregar_ida_e_volta(tmp_path):
  caminho = str(tmp_path / "perfil.json")
  p = perfil.perfil_padrao()
  p["remoto"].update(ativo=True, cargos=["UI Designer"])
  perfil.salvar(p, caminho)
  lido, aviso = perfil.carregar(caminho)
  assert lido == p and aviso is None


def test_arquivo_corrompido_volta_ao_padrao_com_aviso(tmp_path):
  caminho = tmp_path / "perfil.json"
  caminho.write_text("{ não é json", encoding="utf-8")
  lido, aviso = perfil.carregar(str(caminho))
  assert lido == perfil.perfil_padrao()
  assert aviso


def test_arquivo_ausente_volta_ao_padrao_sem_aviso(tmp_path):
  lido, aviso = perfil.carregar(str(tmp_path / "nao_existe.json"))
  assert lido == perfil.perfil_padrao() and aviso is None


def test_validar_modelo_ativo_sem_cargos_aponta_o_modelo():
  p = perfil.perfil_padrao()
  p["remoto"]["ativo"] = True
  problemas = perfil.validar(p)
  assert any("remoto" in x.lower() and "cargo" in x.lower() for x in problemas)


def test_validar_hibrido_ativo_sem_cidades_aponta():
  p = perfil.perfil_padrao()
  p["hibrido"].update(ativo=True, cargos=["Designer"])
  assert any("híbrido" in x.lower() and "cidade" in x.lower() for x in perfil.validar(p))


def test_validar_nenhum_modelo_ativo_aponta():
  assert perfil.validar(perfil.perfil_padrao())


def test_modelos_ativos_na_ordem_remoto_hibrido_presencial():
  p = perfil.perfil_padrao()
  p["presencial"]["ativo"] = True
  p["remoto"]["ativo"] = True
  assert perfil.modelos_ativos(p) == ["remoto", "presencial"]


def test_perfil_antigo_sem_campos_novos_e_completado(tmp_path):
  caminho = tmp_path / "perfil.json"
  caminho.write_text(json.dumps({"remoto": {"ativo": True, "cargos": ["X"]}}), encoding="utf-8")
  lido, _ = perfil.carregar(str(caminho))
  assert lido["remoto"]["palavras_excluir"] == [] and lido["hibrido"]["max_dias_escritorio"] == 2
