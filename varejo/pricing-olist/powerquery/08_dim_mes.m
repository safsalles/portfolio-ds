// dim_mes: os 20 meses da janela (2017-01 a 2018-08), com índice para comparar com o mês anterior.
// Relacionamento: fato_itens[mes] (muitos) -> dim_mes[mes] (um).
let
    Inicio = #date(2017, 1, 1),
    Datas = List.Transform({0 .. 19}, each Date.AddMonths(Inicio, _)),
    Tabela = Table.FromList(Datas, Splitter.SplitByNothing(), {"data_mes"}, null, ExtraValues.Error),
    Tipo = Table.TransformColumnTypes(Tabela, {{"data_mes", type date}}),
    Mes = Table.AddColumn(Tipo, "mes", each Date.ToText([data_mes], "yyyy-MM", "en-US"), type text),
    Indice = Table.AddIndexColumn(Mes, "indice", 1, 1, Int64.Type)
in
    Indice
