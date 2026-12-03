# Exemplo principal: remédios sem receita

Mesma planilha da CMED/Anvisa do [exemplo de medicamentos](../medicamentos/README.md),
filtrada para as linhas marcadas como "Tarja Sem Tarja". Esses produtos podem ter a
embalagem fotografada nas lojas.

1. Baixe a planilha mais recente (XLSX) em
   <https://www.gov.br/anvisa/pt-br/assuntos/medicamentos/cmed/precos> e salve como
   `dados/cmed.xlsx`.
2. De dentro de `ean-fotos/`:

```
python -m ean_fotos rodar --config exemplos/sem-receita/config.toml
```

Resultado do teste e limites: veja o [README principal](../../README.md).
