# Cosméticos e higiene (Open Beauty Facts)

Fonte: [Open Beauty Facts](https://world.openbeautyfacts.org/data), base colaborativa sob
a licença ODbL. O script pede só código, nome, marca e tamanho dos produtos marcados como
Brasil, sem fotos, e grava em `dados/cosmeticos.csv` (393 linhas em 30/11/2026).

```
python exemplos/cosmeticos/obter.py
python -m ean_fotos rodar --config exemplos/cosmeticos/config.toml
```

O que esperar da base:

- Há produtos de fora do Brasil marcados como Brasil e itens que não são cosméticos.
- Nomes às vezes são vagos (só a marca ou a linha) e o tamanho pode faltar ou estar
  errado, o que impede conferir a foto.

O resultado do teste está no [README principal](../../README.md#cosméticos-60-produtos).
