// dim_regiao: estado (UF) -> macro-região, as mesmas 3 do Python (27 estados). Desative "Habilitar carga".
let
    Linhas = {
        {"SP", "Sudeste"}, {"RJ", "Sudeste"}, {"MG", "Sudeste"}, {"ES", "Sudeste"},
        {"PR", "Sul e Centro-Oeste"}, {"SC", "Sul e Centro-Oeste"}, {"RS", "Sul e Centro-Oeste"},
        {"MT", "Sul e Centro-Oeste"}, {"MS", "Sul e Centro-Oeste"}, {"GO", "Sul e Centro-Oeste"},
        {"DF", "Sul e Centro-Oeste"},
        {"AC", "Norte e Nordeste"}, {"AP", "Norte e Nordeste"}, {"AM", "Norte e Nordeste"},
        {"PA", "Norte e Nordeste"}, {"RO", "Norte e Nordeste"}, {"RR", "Norte e Nordeste"},
        {"TO", "Norte e Nordeste"}, {"AL", "Norte e Nordeste"}, {"BA", "Norte e Nordeste"},
        {"CE", "Norte e Nordeste"}, {"MA", "Norte e Nordeste"}, {"PB", "Norte e Nordeste"},
        {"PE", "Norte e Nordeste"}, {"PI", "Norte e Nordeste"}, {"RN", "Norte e Nordeste"},
        {"SE", "Norte e Nordeste"}
    },
    Tabela = #table(type table [uf = text, regiao = text], Linhas)
in
    Tabela
