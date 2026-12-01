// fato_itens: um registro por item vendido, já filtrado e enriquecido. É a tabela principal do modelo.
// Regras (as mesmas do Python, ver data\ACHADOS.md):
//   - fora pedidos cancelados e indisponíveis;
//   - só compras de 2017-01 a 2018-08 (o resto tem volume irrisório);
//   - receita = preço do item, sem frete;
//   - categoria em inglês; sem tradução mantém o nome original; sem categoria vira "sem_categoria".
// Resultado esperado: 111.752 linhas, 97.905 pedidos, receita total 13.449.529,68.
let
    PedidosValidos = Table.SelectRows(raw_orders,
        each [order_status] <> "canceled" and [order_status] <> "unavailable"),
    NaJanela = Table.SelectRows(PedidosValidos,
        each let d = DateTime.Date([order_purchase_timestamp])
             in d >= #date(2017, 1, 1) and d <= #date(2018, 8, 31)),
    ComMes = Table.AddColumn(NaJanela, "mes",
        each Date.ToText(DateTime.Date([order_purchase_timestamp]), "yyyy-MM", "en-US"), type text),
    Pedidos = Table.SelectColumns(ComMes, {"order_id", "customer_id", "mes"}),

    // as chaves são únicas em orders, products, categorias e customers, então os joins não duplicam itens
    J1 = Table.NestedJoin(raw_items, {"order_id"}, Pedidos, {"order_id"}, "ped", JoinKind.Inner),
    E1 = Table.ExpandTableColumn(J1, "ped", {"customer_id", "mes"}),
    J2 = Table.NestedJoin(E1, {"product_id"}, raw_products, {"product_id"}, "prod", JoinKind.LeftOuter),
    E2 = Table.ExpandTableColumn(J2, "prod", {"product_category_name"}),
    J3 = Table.NestedJoin(E2, {"product_category_name"}, raw_categorias, {"product_category_name"},
        "cat", JoinKind.LeftOuter),
    E3 = Table.ExpandTableColumn(J3, "cat", {"product_category_name_english"}),
    J4 = Table.NestedJoin(E3, {"customer_id"}, raw_customers, {"customer_id"}, "cli", JoinKind.LeftOuter),
    E4 = Table.ExpandTableColumn(J4, "cli", {"customer_state"}),
    J5 = Table.NestedJoin(E4, {"customer_state"}, dim_regiao, {"uf"}, "reg", JoinKind.LeftOuter),
    E5 = Table.ExpandTableColumn(J5, "reg", {"regiao"}),

    Categoria = Table.AddColumn(E5, "categoria",
        each if [product_category_name_english] <> null then [product_category_name_english]
             else if [product_category_name] <> null then [product_category_name]
             else "sem_categoria", type text),
    Renomeadas = Table.RenameColumns(Categoria, {{"price", "receita"}, {"freight_value", "frete"}}),
    FretePct = Table.AddColumn(Renomeadas, "frete_pct_preco", each [frete] / [receita], type number),
    Final = Table.SelectColumns(FretePct,
        {"order_id", "product_id", "categoria", "mes", "regiao", "receita", "frete", "frete_pct_preco"})
in
    Final
