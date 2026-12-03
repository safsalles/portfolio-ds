import importlib.util
from pathlib import Path

from falsos import Resposta, SessaoFalsa

CAMINHO = Path(__file__).parent.parent / "exemplos" / "supermercado" / "obter.py"
spec = importlib.util.spec_from_file_location("obter", CAMINHO)
obter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(obter)


def test_pede_so_texto_e_monta_linhas():
    pagina = {"products": [
        {"code": "7891000100103", "product_name": " Leite  Moça ",
         "brands": "Nestlé, Moça", "quantity": "395 g"},
        {"code": "96385074", "product_name": ""},
    ]}
    sessao = SessaoFalsa([Resposta(corpo=pagina), Resposta(corpo={"products": []})])
    linhas = obter.coletar(500, sessao, esperar=lambda s: None)
    assert linhas == [{"EAN": "7891000100103", "NOME": "Leite Moça",
                       "TAMANHO": "395 g", "MARCA": "Nestlé"}]
    url, kwargs = sessao.chamadas[0]
    assert url == "https://world.openfoodfacts.org/api/v2/search"
    assert kwargs["params"]["fields"] == "code,product_name,brands,quantity"
    assert kwargs["params"]["countries_tags_en"] == "brazil"
    assert kwargs["headers"]["User-Agent"] == "ean-fotos/0.1"


def test_respeita_o_maximo():
    produtos = [{"code": str(i), "product_name": "x"} for i in range(100)]
    sessao = SessaoFalsa([Resposta(corpo={"products": produtos})])
    assert len(obter.coletar(30, sessao, esperar=lambda s: None)) == 30
