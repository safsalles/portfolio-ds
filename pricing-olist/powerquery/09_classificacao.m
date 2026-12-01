// classificacao: tabela gerada pelo Python (data\classificacao_produtos.csv), 76.200 linhas.
// Cada produto aparece até 4 vezes, uma por recorte (Geral e as 3 macro-regiões). Não ligue esta tabela
// à fato por product_id: use o segmentador de "recorte" para escolher qual classificação mostrar.
let
    Fonte = Csv.Document(File.Contents(PastaDados & "classificacao_produtos.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Cabecalho, {
        {"receita", type number}, {"pedidos", Int64.Type}, {"meses_venda", Int64.Type},
        {"corte_meses", type number}, {"prioridade", type number}, {"elasticidade", type number}},
        "en-US")
in
    Tipos
