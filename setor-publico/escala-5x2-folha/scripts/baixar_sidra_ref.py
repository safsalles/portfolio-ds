"""Baixa do SIDRA (API do IBGE) a tabela 5434 - pessoas ocupadas por grupamento de
atividade no trabalho principal (PNAD Contínua, trimestre fixo) - e grava como fixture
dos testes. Os testes comparam o agregado dos microdados com este arquivo, sem rede.
Uso: py baixar_sidra_ref.py [periodo] [saida.json]   (padrão: 202504)
"""
import json
import sys
import urllib.request

periodo = sys.argv[1] if len(sys.argv) > 1 else "202504"
saida = sys.argv[2] if len(sys.argv) > 2 else f"tests/fixtures/sidra_5434_{periodo}.json"
url = (f"https://servicodados.ibge.gov.br/api/v3/agregados/5434/periodos/{periodo}"
       "/variaveis/4090?localidades=N1[all]&classificacao=888[all]")
dados = json.load(urllib.request.urlopen(url, timeout=60))
with open(saida, "w", encoding="utf-8") as f:
    json.dump({"url": url, "dados": dados}, f, ensure_ascii=False, indent=1)
print("gravado", saida)
