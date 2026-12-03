import importlib.util
from pathlib import Path

CAMINHO = Path(__file__).parent.parent / "exemplos" / "supermercado" / "obter_arquivo.py"
spec = importlib.util.spec_from_file_location("obter_arquivo", CAMINHO)
obter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(obter)

CABECALHO = "code\tproduct_name\tquantity\tbrands\tcountries_tags\tingredients_text\n"


def _linha(code="7891000100103", nome="Leite Moça", marca="Nestlé,Moça",
           paises="en:brazil", extra="leite"):
    return f"{code}\t{nome}\t395 g\t{marca}\t{paises}\t{extra}\n"


def test_fica_com_produto_brasileiro_completo():
    linhas = [CABECALHO, _linha(nome=" Leite  Moça ", paises="en:portugal,en:brazil")]
    assert list(obter.filtrar(linhas)) == [
        {"EAN": "7891000100103", "NOME": "Leite Moça", "TAMANHO": "395 g",
         "MARCA": "Nestlé"}]


def test_descarta_o_que_fica_fora_do_recorte():
    linhas = [CABECALHO,
              _linha(paises="en:france"),
              _linha(code="3017620422003"),   # código estrangeiro
              _linha(nome=""),
              _linha(marca="")]
    assert list(obter.filtrar(linhas)) == []


def test_aspas_e_campo_enorme_nao_juntam_linhas():
    linhas = [CABECALHO, _linha(extra='"' + "a" * 200_000), _linha(code="7900000000000")]
    assert [p["EAN"] for p in obter.filtrar(linhas)] == ["7891000100103", "7900000000000"]
