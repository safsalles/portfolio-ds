// raw_orders: um registro por pedido (99.441 linhas). Desative "Habilitar carga" nesta consulta.
let
    Fonte = Csv.Document(File.Contents(PastaDados & "raw\olist_orders_dataset.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),
    Colunas = Table.SelectColumns(Cabecalho,
        {"order_id", "customer_id", "order_status", "order_purchase_timestamp"}),
    // cultura en-US: o CSV usa ponto decimal e data ISO, independente do idioma do seu Windows
    Tipos = Table.TransformColumnTypes(Colunas,
        {{"order_purchase_timestamp", type datetime}}, "en-US")
in
    Tipos
