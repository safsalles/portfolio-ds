import importlib.util
from pathlib import Path

from falsos import Resposta, SessaoFalsa

CAMINHO = Path(__file__).parent.parent / "exemplos" / "cosmeticos" / "obter.py"
spec = importlib.util.spec_from_file_location("obter_cosmeticos", CAMINHO)
obter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(obter)


def test_consulta_o_open_beauty_facts_e_grava_em_cosmeticos():
    pagina = {"products": [{"code": "7891037002647", "product_name": "Creme Dental",
                            "brands": "CloseUP", "quantity": "130g"}]}
    sessao = SessaoFalsa([Resposta(corpo=pagina), Resposta(corpo={"products": []})])
    linhas = obter.coletar(1000, sessao, esperar=lambda s: None)
    assert linhas == [{"EAN": "7891037002647", "NOME": "Creme Dental",
                       "TAMANHO": "130g", "MARCA": "CloseUP"}]
    assert sessao.chamadas[0][0] == "https://world.openbeautyfacts.org/api/v2/search"
    assert obter.DESTINO.name == "cosmeticos.csv"
