// raw_products: um registro por produto (32.951 linhas; 610 sem categoria). Desative "Habilitar carga".
let
    Fonte = Csv.Document(File.Contents(PastaDados & "raw\olist_products_dataset.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),
    Colunas = Table.SelectColumns(Cabecalho, {"product_id", "product_category_name"}),
    // categoria vazia vira null, para o tratamento "sem_categoria" funcionar na consulta final
    SemVazio = Table.ReplaceValue(Colunas, "", null, Replacer.ReplaceValue, {"product_category_name"})
in
    SemVazio
