"""Textos dos cartões da capa, em português e inglês (usados por gerar_graficos.py)."""
# nome: ((título, número, linha1, linha2, dados) em pt, o mesmo em en)
CARTOES = {
    "6x1": (("Fim da escala 6x1", "R$ 13,3 bi", "a mais por mês na folha", "com a jornada de 40h", "dados públicos reais"),
            ("End of the 6-day week", "R$ 13.3 bn", "more payroll per month", "with a 40-hour week", "real public data")),
    "otb": (("Open to buy", "US$ 4,92 mi", "ainda por comprar", "nos próximos 3 meses", "vendas reais, estoque simulado"),
            ("Open to buy", "US$ 4.92 m", "still to be bought", "over the next 3 months", "real sales, simulated stock")),
    "futebol": (("Escalação no futebol", "10", "jogadores que se completam,", "não os 10 mais fortes", "Brasileirão 2017"),
                ("Football lineup", "10", "players who complement", "each other, not the top 10", "2017 Brazilian league")),
    "preco": (("Preço no e-commerce", "28", "categorias com a", "elasticidade-preço medida", "dados reais (Olist)"),
              ("E-commerce pricing", "28", "categories with measured", "price elasticity", "real data (Olist)")),
    "ruptura": (("Ruptura no varejo", "4,45%", "das posições zeradas, cada", "uma com causa e responsável", "vendas reais, estoque simulado"),
                ("Retail stockouts", "4.45%", "of store positions empty,", "each with a cause and owner", "real sales, simulated stock")),
    "clientes": (("Clientes com BigQuery ML", "2,74×", "mais recompra nos 10% que", "o modelo coloca no topo", "dados sintéticos"),
                 ("Customers with BigQuery ML", "2.74×", "more repurchase in the 10%", "the model ranks highest", "synthetic data")),
    "atendentes": (("Quantos atendentes", "2 mi", "de chamadas para dimensionar", "a equipe hora a hora", "chamadas reais, equipe fictícia"),
                   ("Call center staffing", "2 m", "calls used to size", "the team hour by hour", "real calls, fictional team")),
    "dea": (("Jogadores eficientes", "739", "jogadores avaliados para achar", "quem rende muito e custa pouco", "Séries A e B 2026"),
            ("Efficient players", "739", "players rated to find who", "delivers a lot and costs little", "2026 Series A and B")),
    "camara": (("Como a Câmara vota", "2", "blocos explicam o voto,", "não 25 partidos", "votações reais de 2016"),
               ("How Congress votes", "2", "blocs explain the votes,", "not 25 parties", "real 2016 votes")),
    "radar": (("Radar de Tendências", "100×", "o normal: o assunto que", "mais cresceu em 23/12/2026", "Google e Wikipédia"),
              ("Trend Radar", "100×", "its normal level: the topic", "that grew most on 23/12/2026", "Google and Wikipedia")),
}
