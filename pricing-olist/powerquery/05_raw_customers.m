// raw_customers: um registro por pedido-cliente (99.441 linhas). Desative "Habilitar carga".
let
    Fonte = Csv.Document(File.Contents(PastaDados & "raw\olist_customers_dataset.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),
    Colunas = Table.SelectColumns(Cabecalho, {"customer_id", "customer_state"})
in
    Colunas
