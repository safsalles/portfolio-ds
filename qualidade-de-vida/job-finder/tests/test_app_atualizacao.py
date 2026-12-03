"""O que o bot pessoal aprendeu e serve a qualquer pessoa, agora no app."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import coleta, filtro, perfil  # noqa: E402


def vaga(titulo, empresa="Acme", modelo="remoto", link=None, local="Brasil", descricao=""):
  return {"titulo": titulo, "empresa": empresa, "link": link or f"https://x/{titulo}/{empresa}",
          "local": local, "modelo": modelo, "descricao": descricao, "fonte": "Falsa"}


def perfil_remoto():
  p = perfil.perfil_padrao()
  p["remoto"].update(ativo=True, cargos=["Designer"])
  return p


def perfil_hibrido(**extra):
  p = perfil.perfil_padrao()
  p["hibrido"].update(ativo=True, cargos=["Designer"], cidades=["Rio de Janeiro"], **extra)
  return p


# --- vagas encerradas ---

def test_vaga_encerrada_sai_e_conta_nos_cortes():
  fontes = {"F": lambda t, c, m, b: [vaga("Designer A", link="https://x/aberta"),
                                     vaga("Designer B", link="https://x/fechada")]}
  res = coleta.coletar(
      perfil_remoto(), fontes=fontes, completar=lambda lista, progresso: None,
      tirar_encerradas=lambda lista, progresso: [v for v in lista if "fechada" not in v["link"]])
  assert [v["titulo"] for v in res["vagas"]["remoto"]] == ["Designer A"]
  assert res["cortes"]["vaga encerrada"] == 1


def test_checagem_de_encerradas_que_falha_mantem_as_vagas():
  def quebrada(lista, progresso):
    raise RuntimeError("sem rede")

  res = coleta.coletar(perfil_remoto(), fontes={"F": lambda t, c, m, b: [vaga("Designer A")]},
                       completar=lambda lista, progresso: None, tirar_encerradas=quebrada)
  assert [v["titulo"] for v in res["vagas"]["remoto"]] == ["Designer A"]


# --- vagas repetidas ---

def test_mesma_vaga_com_numero_no_titulo_e_unica():
  fontes = {"F": lambda t, c, m, b: [vaga("Designer UI [Job-123]", link="https://x/1"),
                                     vaga("Designer UI", link="https://y/2"),
                                     vaga("Designer UI REF#4567", empresa="ACME Ltda", link="https://z/3")]}
  res = coleta.coletar(perfil_remoto(), fontes=fontes, completar=lambda lista, progresso: None)
  assert len(res["vagas"]["remoto"]) == 1


def test_vagas_diferentes_da_mesma_empresa_continuam_separadas():
  fontes = {"F": lambda t, c, m, b: [vaga("Designer UI", link="https://x/1"),
                                     vaga("Designer Gráfico", link="https://x/2")]}
  res = coleta.coletar(perfil_remoto(), fontes=fontes, completar=lambda lista, progresso: None)
  assert len(res["vagas"]["remoto"]) == 2


# --- híbrida sem dias informados ---

def test_padrao_nao_exige_dias_e_perfil_antigo_continua_valendo():
  assert perfil.perfil_padrao()["hibrido"]["exige_dias"] is False
  antigo = {"hibrido": {"ativo": True, "cargos": ["X"], "cidades": ["Y"]}}
  assert perfil._completar(antigo)["hibrido"]["exige_dias"] is False


def test_hibrida_sem_dias_e_cortada_quando_a_pessoa_pede():
  sem_dias = vaga("Designer", modelo="hibrido", local="Rio de Janeiro, RJ", descricao="Vaga híbrida.")
  com_dias = vaga("Designer Sênior", modelo="hibrido", local="Rio de Janeiro, RJ",
                  descricao="Híbrido, 2 dias por semana no escritório.", link="https://x/2")
  por_modelo, cortes = filtro.filtrar([sem_dias, com_dias], perfil_hibrido(exige_dias=True))
  assert [v["titulo"] for v in por_modelo["hibrido"]] == ["Designer Sênior"]
  assert cortes["dias não informados"] == 1


def test_hibrida_sem_dias_fica_quando_a_pessoa_nao_pede():
  sem_dias = vaga("Designer", modelo="hibrido", local="Rio de Janeiro, RJ", descricao="Vaga híbrida.")
  por_modelo, _ = filtro.filtrar([sem_dias], perfil_hibrido(exige_dias=False))
  assert len(por_modelo["hibrido"]) == 1


# --- fontes novas ---

def test_fontes_reais_incluem_solides_e_geekhunter():
  assert {"Sólides", "GeekHunter"} <= set(coleta.fontes_reais())


def test_solides_so_no_remoto_e_com_slug(monkeypatch):
  vistos = []
  monkeypatch.setattr(coleta.solides, "buscar", lambda termos: vistos.append(termos) or [])
  fonte = coleta.fontes_reais()["Sólides"]
  assert fonte(["UI Designer"], [], ["hibrido"], None) is None
  fonte(["UI Designer", "Designer Gráfico"], [], ["remoto"], None)
  assert vistos == [["ui-designer", "designer-grafico"]]


def test_geekhunter_busca_remoto_e_as_cidades(monkeypatch):
  chamadas = []
  monkeypatch.setattr(coleta.geekhunter, "buscar", lambda termos: chamadas.append(("remoto", termos)) or [])
  monkeypatch.setattr(coleta.geekhunter, "buscar_cidade",
                      lambda cidade, termos: chamadas.append((cidade, termos)) or [])
  coleta.fontes_reais()["GeekHunter"](["Designer"], ["Macaé"], ["remoto", "presencial"], None)
  assert chamadas == [("remoto", ["Designer"]), ("Macaé", ["Designer"])]
  chamadas.clear()
  coleta.fontes_reais()["GeekHunter"](["Designer"], ["Macaé"], ["presencial"], None)
  assert chamadas == [("Macaé", ["Designer"])]
