# Exemplo: supermercado

Produtos vendidos no Brasil, vindos do [Open Food Facts](https://world.openfoodfacts.org),
sob a licença [ODbL](https://opendatacommons.org/licenses/odbl/1-0/). São pedidos só o
código, o nome, a marca e a quantidade; nenhuma foto.

Rodar de dentro de `fotos-por-codigo-de-barras/`:

```
python exemplos/supermercado/obter_arquivo.py
python -m ean_fotos rodar --config exemplos/supermercado/config.toml
```

O primeiro comando lê a exportação completa (cerca de 1,5 GB de download, sem gravá-la
inteira) e salva em `dados/supermercado.csv`, que não vai para o git, os produtos do Brasil
com código 789 ou 790, nome e marca (19.582 em 30/11/2026).

`obter.py` é a alternativa leve, pela API de busca: grava até 500 produtos, sem o recorte
acima. Em 30/11/2026 a API respondia HTTP 503 e o teste publicado não a usou.

O resultado está no [README principal](../../README.md#supermercado-60-produtos).
