import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import filtro, perfil  # noqa: E402


def vaga(titulo="UI Designer", modelo="remoto", local="Brasil", empresa="Acme",
         descricao="", link=None):
  return {"titulo": titulo, "empresa": empresa, "local": local, "modelo": modelo,
          "descricao": descricao, "link": link or f"https://x/{titulo}-{modelo}"}


def perfil_com(**blocos):
  p = perfil.perfil_padrao()
  for modelo, campos in blocos.items():
    p[modelo].update(ativo=True, **campos)
  return p


def rodar(vagas, p):
  return filtro.filtrar(vagas, p)


def titulos(res, modelo):
  return [v["titulo"] for v in res[0][modelo]]


def test_cargo_casa_sem_acento_e_fora_de_ordem():
  p = perfil_com(remoto={"cargos": ["Designer Gráfico"]})
  res = rodar([vaga("Grafico Designer Pleno")], p)
  assert titulos(res, "remoto") == ["Grafico Designer Pleno"]
  assert res[0]["remoto"][0]["cargo_casado"] == "Designer Gráfico"


def test_cargo_nao_casa_por_pedaco_de_palavra():
  p = perfil_com(remoto={"cargos": ["UI"]})
  res = rodar([vaga("Equipe de Vendas")], p)
  assert titulos(res, "remoto") == [] and res[1]["cargo não casa"] == 1


def test_assistente_administrativo_so_passa_no_modelo_que_o_tem():
  p = perfil_com(remoto={"cargos": ["Assistente Administrativo"]},
                 presencial={"cargos": ["Designer"], "cidades": ["Campos dos Goytacazes"]})
  vagas = [vaga("Assistente Administrativo", "remoto"),
           vaga("Assistente Administrativo", "presencial", local="Campos dos Goytacazes, RJ")]
  res = rodar(vagas, p)
  assert titulos(res, "remoto") == ["Assistente Administrativo"]
  assert titulos(res, "presencial") == []


def test_palavra_excluida_corta():
  p = perfil_com(remoto={"cargos": ["Designer"], "palavras_excluir": ["estagio"]})
  res = rodar([vaga("Designer Estágio")], p)
  assert titulos(res, "remoto") == [] and res[1]["palavra excluída"] == 1


def test_empresa_evitar_corta():
  p = perfil_com(remoto={"cargos": ["Designer"]})
  p["empresas_evitar"] = ["Acme"]
  res = rodar([vaga("Designer", empresa="ACME Tecnologia Ltda")], p)
  assert titulos(res, "remoto") == [] and res[1]["empresa a evitar"] == 1


def test_hibrido_corta_tres_dias_e_mantem_dois():
  p = perfil_com(hibrido={"cargos": ["Designer"], "cidades": ["Rio de Janeiro"],
                          "max_dias_escritorio": 2})
  tres = vaga("Designer A", "hibrido", "Rio de Janeiro, RJ",
              descricao="Modelo híbrido, 3 dias por semana no escritório.")
  dois = vaga("Designer B", "hibrido", "Rio de Janeiro, RJ",
              descricao="Modelo híbrido, 2 dias por semana no escritório.")
  res = rodar([tres, dois], p)
  assert titulos(res, "hibrido") == ["Designer B"]
  assert res[0]["hibrido"][0]["dias_escritorio"] == 2
  assert res[1]["dias no escritório"] == 1


def test_hibrido_sem_dias_mantem_com_none():
  p = perfil_com(hibrido={"cargos": ["Designer"], "cidades": ["Rio de Janeiro"]})
  res = rodar([vaga("Designer", "hibrido", "Rio de Janeiro, RJ", descricao="Vaga híbrida.")], p)
  assert res[0]["hibrido"][0]["dias_escritorio"] is None


def test_presencial_so_nas_cidades_do_perfil():
  p = perfil_com(presencial={"cargos": ["Designer"], "cidades": ["Macaé"]})
  res = rodar([vaga("Designer", "presencial", "Macaé, RJ"),
               vaga("Designer", "presencial", "São Paulo, SP", link="https://x/2")], p)
  assert [v["local"] for v in res[0]["presencial"]] == ["Macaé, RJ"]
  assert res[1]["cidade"] == 1


def test_remoto_exterior_respeita_aceita_exterior():
  exige = vaga("Designer", "remoto", "Remote", descricao="Candidates must be based in the US.")
  p = perfil_com(remoto={"cargos": ["Designer"], "aceita_exterior": False})
  assert titulos(rodar([exige], p), "remoto") == []
  p["remoto"]["aceita_exterior"] = True
  assert titulos(rodar([exige], p), "remoto") == ["Designer"]


def test_modelo_desligado_corta():
  p = perfil_com(remoto={"cargos": ["Designer"]})
  res = rodar([vaga("Designer", "presencial", "Macaé")], p)
  assert res[0]["presencial"] == [] and res[1]["modelo desligado"] == 1


def test_modelo_nao_informado_corta_e_conta():
  p = perfil_com(remoto={"cargos": ["Designer"]})
  res = rodar([vaga("Designer", modelo="", descricao="Venha crescer conosco.")], p)
  assert titulos(res, "remoto") == [] and res[1]["modelo não informado"] == 1


def test_modelo_inferido_pela_descricao():
  p = perfil_com(remoto={"cargos": ["Designer"]})
  res = rodar([vaga("Designer", modelo="", descricao="Trabalho 100% remoto.")], p)
  assert res[0]["remoto"][0]["modelo"] == "remoto"
