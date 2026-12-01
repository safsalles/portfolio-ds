// raw_categorias: tradução das categorias para inglês (71 linhas). Desative "Habilitar carga".
// Duas categorias do cadastro não têm tradução (pc_gamer e portateis_cozinha_e_preparadores_de_alimentos);
// elas mantêm o nome original, igual ao que o Python faz, para os totais baterem.
let
    Fonte = Csv.Document(File.Contents(PastaDados & "raw\product_category_name_translation.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true])
in
    Cabecalho
