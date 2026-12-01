// elasticidades: tabela gerada pelo Python (data\elasticidades.csv), 28 categorias.
// Relacionamento: fato_itens[categoria] (muitos) -> elasticidades[categoria] (um).
// As categorias que não foram estimadas ficam sem elasticidade (em branco), o que é o esperado.
let
    Fonte = Csv.Document(File.Contents(PastaDados & "elasticidades.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),
    Numeros = Table.TransformColumnTypes(Cabecalho, {
        {"elasticidade", type number}, {"erro_padrao", type number}, {"ic_inf", type number},
        {"ic_sup", type number}, {"produtos", Int64.Type}, {"observacoes", Int64.Type}}, "en-US"),
    // o Python grava True/False; vira verdadeiro/falso de verdade
    Booleano = Table.TransformColumns(Numeros,
        {{"significativa", each Text.Lower(_) = "true", type logical}})
in
    Booleano
