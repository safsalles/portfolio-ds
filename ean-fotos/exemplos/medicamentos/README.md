# Exemplo: medicamentos

Lista de preços de medicamentos da CMED/Anvisa, publicada em
<https://www.gov.br/anvisa/pt-br/assuntos/medicamentos/cmed/precos>.

1. Baixe a planilha mais recente (XLSX) e salve como `dados/cmed.xlsx`.
2. Confira em `config.toml` os nomes das colunas e quantas linhas há antes do cabeçalho.
3. De dentro de `ean-fotos/`:

```
python -m ean_fotos rodar --config exemplos/medicamentos/config.toml
```

Atenção: em genéricos o nome do produto é o da substância, então uma foto de confiança
média pode ser de outro laboratório. Confira na revisão.
