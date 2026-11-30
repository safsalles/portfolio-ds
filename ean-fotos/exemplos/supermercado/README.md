# Exemplo: supermercado

Produtos vendidos no Brasil, vindos do [Open Food Facts](https://world.openfoodfacts.org),
sob a licença [ODbL](https://opendatacommons.org/licenses/odbl/1-0/). São pedidos só o
código, o nome, a marca e a quantidade; nenhuma foto.

Rodar de dentro de `ean-fotos/`:

```
python exemplos/supermercado/obter.py
python -m ean_fotos rodar --config exemplos/supermercado/config.toml
```

O primeiro comando grava até 500 produtos em `dados/supermercado.csv`, que não vai para o git.
