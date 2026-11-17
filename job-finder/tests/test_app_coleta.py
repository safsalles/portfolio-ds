import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import coleta, perfil  # noqa: E402


def vaga(titulo, modelo="remoto", link=None, local="Brasil", descricao=""):
  return {"titulo": titulo, "empresa": "Acme", "link": link or f"https://x/{titulo}",
          "local": local, "modelo": modelo, "descricao": descricao, "fonte": "Falsa"}


def perfil_remoto(**extra):
  p = perfil.perfil_padrao()
  p["remoto"].update(ativo=True, cargos=["Designer"])
  p.update(extra)
  return p


def test_perfil_invalido_levanta_sem_chamar_fontes():
  chamadas = []
  with pytest.raises(ValueError) as erro:
    coleta.coletar(perfil.perfil_padrao(), fontes={"F": lambda *a: chamadas.append(a) or []})
  assert "modelo" in str(erro.value).lower() and chamadas == []


def test_fonte_que_falha_nao_derruba_as_outras():
  def quebrada(termos, cidades, modelos, browser):
    raise RuntimeError("bloqueada")

  res = coleta.coletar(perfil_remoto(), fontes={
      "Ruim": quebrada, "Boa": lambda t, c, m, b: [vaga("Designer UI")]})
  assert [v["titulo"] for v in res["vagas"]["remoto"]] == ["Designer UI"]
  assert "bloqueada" in res["falhas"]["Ruim"] and "Boa" not in res["falhas"]


def test_termos_sao_a_uniao_dos_cargos_dos_modelos_ativos():
  p = perfil_remoto()
  p["presencial"].update(ativo=True, cargos=["Assistente"], cidades=["Macaé"])
  p["hibrido"].update(cargos=["Ignorado"])  # desligado: não entra
  vistos = {}

  def espia(termos, cidades, modelos, browser):
    vistos.update(termos=sorted(termos), cidades=cidades, modelos=modelos)
    return []

  coleta.coletar(p, fontes={"F": espia})
  assert vistos == {"termos": ["Assistente", "Designer"], "cidades": ["Macaé"],
                    "modelos": ["remoto", "presencial"]}


def test_remotar_so_com_remoto_ativo():
  fonte = coleta.fontes_reais()["Remotar"]
  assert fonte(["Designer"], [], ["hibrido"], None) is None


def test_duplicadas_sao_removidas():
  iguais = lambda t, c, m, b: [vaga("Designer UI", link="https://x/1"),  # noqa: E731
                               vaga("Designer UI", link="https://y/2")]
  res = coleta.coletar(perfil_remoto(), fontes={"F": iguais})
  assert len(res["vagas"]["remoto"]) == 1


def test_afinidade_e_preenchida():
  d = "Usamos Figma e Photoshop."
  res = coleta.coletar(perfil_remoto(ferramentas=["Figma", "Photoshop"]),
                       fontes={"F": lambda t, c, m, b: [vaga("Designer UI", descricao=d)]})
  assert res["vagas"]["remoto"][0]["afinidade"][0] == 100


def test_progresso_e_avisado_por_fonte():
  avisos = []
  coleta.coletar(perfil_remoto(), fontes={"A": lambda *a: [], "B": lambda *a: []},
                 progresso=avisos.append)
  assert any("A" in x for x in avisos) and any("B" in x for x in avisos)


def test_vaga_sem_modelo_e_resolvida_pela_descricao_antes_de_cortar():
  """LinkedIn não diz o modelo na lista: a descrição lida depois decide."""
  sem_modelo = vaga("Designer UI", modelo="", link="https://x/linkedin/1")

  def completar(lista, progresso):
    for v in lista:
      v["descricao"] = "Trabalho 100% remoto."

  res = coleta.coletar(perfil_remoto(), fontes={"F": lambda t, c, m, b: [sem_modelo]},
                       completar=completar)
  assert [v["titulo"] for v in res["vagas"]["remoto"]] == ["Designer UI"]
  assert "modelo não informado" not in res["cortes"]


def test_vaga_sem_modelo_de_outro_cargo_continua_cortada():
  outra = vaga("Contador", modelo="", link="https://x/linkedin/2")
  res = coleta.coletar(perfil_remoto(), fontes={"F": lambda t, c, m, b: [outra]},
                       completar=lambda lista, progresso: None)
  assert res["vagas"]["remoto"] == [] and res["cortes"]["modelo não informado"] == 1
