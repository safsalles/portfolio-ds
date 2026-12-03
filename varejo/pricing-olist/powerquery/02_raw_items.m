// raw_items: um registro por item vendido (112.650 linhas). Desative "Habilitar carga".
let
    Fonte = Csv.Document(File.Contents(PastaDados & "raw\olist_order_items_dataset.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),
    Colunas = Table.SelectColumns(Cabecalho, {"order_id", "product_id", "price", "freight_value"}),
    // en-US é obrigatório: sem ele, num Windows em português "12.50" vira 1250 ou erro
    Tipos = Table.TransformColumnTypes(Colunas,
        {{"price", type number}, {"freight_value", type number}}, "en-US")
in
    Tipos
