"""Tabelas do painel (uma aba do xlsx por gráfico), em português ou inglês, e os números das frases.

Tudo sai de data/processado (custo_por_setor*.csv, rais_*.csv, renda_pnadc.csv) e de data/paises/horas_anuais.csv.
Os números dos estudos externos (página Conferência) ficam em ESTUDOS, com a fonte ao lado.
"""
import pandas as pd

from src import custo, perfil, ramos

SETORES = {  # código VD4010: (PT, EN)
    "01": ("Agricultura", "Agriculture"), "02": ("Indústria", "Industry"), "03": ("Construção", "Construction"),
    "04": ("Comércio", "Retail and wholesale"), "05": ("Transporte", "Transport"),
    "06": ("Alojamento e alimentação", "Lodging and food"), "07": ("Finanças, TI e serviços às empresas", "Finance, IT and business services"),
    "08": ("Administração pública", "Public administration"), "09": ("Educação e saúde", "Education and health"),
    "10": ("Outros serviços", "Other services"), "11": ("Serviços domésticos", "Domestic services")}
DIVISOES = {  # divisão CNAE 2.0: (PT, EN), nomes curtos
    "01": ("Agricultura e pecuária", "Crops and livestock"), "02": ("Produção florestal", "Forestry"),
    "03": ("Pesca e aquicultura", "Fishing and aquaculture"), "05": ("Carvão mineral", "Coal mining"),
    "06": ("Petróleo e gás", "Oil and gas"), "07": ("Minerais metálicos", "Metal ore mining"),
    "08": ("Pedreiras e outros minerais", "Quarrying and other mining"), "09": ("Apoio à extração", "Mining support"),
    "10": ("Alimentos", "Food products"), "11": ("Bebidas", "Beverages"), "12": ("Fumo", "Tobacco"),
    "13": ("Têxteis", "Textiles"), "14": ("Vestuário", "Clothing"), "15": ("Couro e calçados", "Leather and footwear"),
    "16": ("Madeira", "Wood products"), "17": ("Papel e celulose", "Paper and pulp"), "18": ("Gráficas", "Printing"),
    "19": ("Combustíveis", "Fuels"), "20": ("Químicos", "Chemicals"), "21": ("Farmacêuticos", "Pharmaceuticals"),
    "22": ("Borracha e plástico", "Rubber and plastics"), "23": ("Cimento, vidro e cerâmica", "Cement, glass, ceramics"),
    "24": ("Metalurgia", "Basic metals"), "25": ("Produtos de metal", "Metal products"),
    "26": ("Eletrônicos", "Electronics"), "27": ("Material elétrico", "Electrical equipment"),
    "28": ("Máquinas", "Machinery"), "29": ("Veículos", "Motor vehicles"),
    "30": ("Outros veículos (aviões, navios)", "Other transport equipment"), "31": ("Móveis", "Furniture"),
    "32": ("Produtos diversos", "Other manufacturing"), "33": ("Manutenção de máquinas", "Machinery repair"),
    "35": ("Eletricidade e gás", "Electricity and gas"), "36": ("Água", "Water supply"), "37": ("Esgoto", "Sewerage"),
    "38": ("Resíduos e reciclagem", "Waste and recycling"), "39": ("Descontaminação", "Remediation"),
    "41": ("Edifícios", "Buildings"), "42": ("Infraestrutura", "Civil engineering"),
    "43": ("Serviços de obra (acabamento etc.)", "Specialised construction"),
    "45": ("Veículos e peças", "Vehicles and parts"), "46": ("Atacado", "Wholesale"), "47": ("Varejo", "Retail"),
    "49": ("Transporte terrestre", "Land transport"), "50": ("Transporte aquaviário", "Water transport"),
    "51": ("Transporte aéreo", "Air transport"), "52": ("Armazéns e apoio", "Warehousing and support"),
    "53": ("Correio e entregas", "Postal and courier"), "55": ("Hotéis", "Accommodation"),
    "56": ("Restaurantes e bares", "Restaurants and bars"), "58": ("Edição", "Publishing"),
    "59": ("Cinema e música", "Film and music"), "60": ("Rádio e TV", "Radio and TV"),
    "61": ("Telecomunicações", "Telecoms"), "62": ("TI", "IT services"), "63": ("Serviços de informação", "Information services"),
    "64": ("Bancos", "Banking"), "65": ("Seguros e previdência", "Insurance and pensions"),
    "66": ("Corretoras e auxiliares", "Financial auxiliaries"), "68": ("Imobiliárias", "Real estate"),
    "69": ("Jurídico e contabilidade", "Legal and accounting"), "70": ("Sedes e consultoria", "Head offices, consulting"),
    "71": ("Arquitetura e engenharia", "Architecture, engineering"), "72": ("Pesquisa", "Research"),
    "73": ("Publicidade", "Advertising"), "74": ("Outros serviços técnicos", "Other professional services"),
    "75": ("Veterinária", "Veterinary"), "77": ("Aluguel de bens", "Rental and leasing"),
    "78": ("Agências de emprego", "Employment agencies"), "79": ("Turismo (agências)", "Travel agencies"),
    "80": ("Vigilância", "Security"), "81": ("Limpeza e conservação", "Cleaning and facilities"),
    "82": ("Escritório e call center", "Office support, call centres"), "84": ("Administração pública", "Public administration"),
    "85": ("Educação", "Education"), "86": ("Saúde", "Health care"), "87": ("Casas de repouso", "Residential care"),
    "88": ("Assistência social", "Social work"), "90": ("Artes e espetáculos", "Arts"), "91": ("Museus e bibliotecas", "Museums and libraries"),
    "92": ("Loterias e apostas", "Gambling and betting"), "93": ("Esportes e academias", "Sports and gyms"),
    "94": ("Associações", "Membership organisations"), "95": ("Reparos (computadores, objetos)", "Repairs (computers, goods)"),
    "96": ("Salões, lavanderias e outros", "Salons, laundries and other"), "97": ("Serviços domésticos", "Domestic services"),
    "99": ("Organismos internacionais", "International organisations")}
RAMOS_POR_SETOR = 14   # ramos com mais vínculos mostrados por setor (mais a linha do setor inteiro)
FORA_DO_RANKING = {"08"}   # no privado são pouquíssimas pessoas; continua nos totais
ESTADOS = {
    "RO": "Rondônia", "AC": "Acre", "AM": "Amazonas", "RR": "Roraima", "PA": "Pará", "AP": "Amapá", "TO": "Tocantins",
    "MA": "Maranhão", "PI": "Piauí", "CE": "Ceará", "RN": "Rio Grande do Norte", "PB": "Paraíba", "PE": "Pernambuco",
    "AL": "Alagoas", "SE": "Sergipe", "BA": "Bahia", "MG": "Minas Gerais", "ES": "Espírito Santo",
    "RJ": "Rio de Janeiro", "SP": "São Paulo", "PR": "Paraná", "SC": "Santa Catarina", "RS": "Rio Grande do Sul",
    "MS": "Mato Grosso do Sul", "MT": "Mato Grosso", "GO": "Goiás", "DF": "Distrito Federal"}
ROTULOS = {  # dimensão: {chave: (PT, EN)}, na ordem em que aparecem
    "escolaridade": {"ate_fundamental": ("Fundamental incompleto", "Incomplete primary"),
                     "fundamental": ("Fundamental completo", "Primary"), "medio": ("Médio completo", "High school"),
                     "superior": ("Superior completo", "College degree")},
    "raca": {"parda": ("Parda", "Mixed (parda)"), "preta": ("Preta", "Black"), "branca": ("Branca", "White"),
             "amarela": ("Amarela", "Asian"), "indigena": ("Indígena", "Indigenous")},
    "sexo": {"homens": ("Homens", "Men"), "mulheres": ("Mulheres", "Women")},
    "faixa_sm": {"ate1.5": ("Até 1,5 salário mínimo", "Up to 1.5 minimum wages"), "1.5-2": ("1,5 a 2", "1.5 to 2"),
                 "2-3": ("2 a 3", "2 to 3"), "3-5": ("3 a 5", "3 to 5"), "5-10": ("5 a 10", "5 to 10"),
                 "10+": ("Mais de 10", "Over 10")},
    "horas": {"ate30": ("30h ou menos", "30h or less"), "31-36": ("31 a 36h", "31 to 36h"),
              "37-40": ("37 a 40h", "37 to 40h"), "41-43": ("41 a 43h", "41 to 43h"), "44": ("44h", "44h")},
    "tamanho": {k: (k, k) for k in perfil.TAMANHO.values()},
    "simples": {"simples": ("Simples Nacional", "Simples (small-firm regime)"),
                "geral": ("Demais empresas", "Other firms")}}
BLOCOS = {"escolaridade": ("Escolaridade", "Education"), "raca": ("Raça ou cor", "Race or colour"),
          "sexo": ("Sexo", "Sex")}
SETORES_SEXO = ("04", "02", "06", "09")   # os maiores com muita mulher e muito homem
PAISES = {"BRA": ("Brasil", "Brazil"), "USA": ("Estados Unidos", "United States"), "DEU": ("Alemanha", "Germany")}
# Estudos externos: números como publicados (conferidos em 2026-12; ver specs/2026-12-10-escala-5x2-folha.md)
ESTUDOS = {
    "cni": (178.2, 267.2),         # CNI, Agência de Notícias da Indústria, 23/02/2026: R$ bi por ano
    "fecomercio": 158.4,           # FecomercioSP: R$ bi por ano, RAIS 2024
    "ipea": (0.0784, 0.0776),      # Ipea, nota técnica fev/2026: +7,84% no custo da hora; nosso: tests/test_vs_ipea.py
    "dieese": 0.75,                # Dieese, Boletim Emprego em Pauta 32 (RAIS 2024): CLT acima de 40h (o nosso sai da RAIS 2025)
    "cesit40": (0.355, 0.355),     # Unicamp/Cesit, nov/2024 (PNAD 4T2024): ocupados com 40h; nosso mesmo trimestre
    "cesit44": (0.207, 0.208),     # idem, com 44h
}
PIB_2025_BI = 12738.6   # IBGE, Contas Nacionais Trimestrais (3/03/2026), valores correntes
TIPOS = {"lei": ("Lei", "Law"), "governo": ("Pesquisa, governo", "Research, government"),
         "patronal": ("Entidade patronal", "Employers' group"), "sindical": ("Centrais sindicais", "Trade unions"),
         "universidade": ("Pesquisa, universidade", "Research, university"), "fgv": ("Blog de pesquisa, FGV", "Research blog, FGV"),
         "dados": ("Base de dados", "Database")}
LINKS = [  # (PT, EN, ano, url, quem fez)
    ("Emenda Constitucional 141 (Planalto)", "Constitutional Amendment 141", 2026,
     "https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/emc141.htm", "lei"),
    ("Ipea: elementos empíricos para o debate", "Ipea: empirical evidence for the debate", 2026,
     "https://www.gov.br/planalto/pt-br/acompanhe-o-planalto/central-de-conteudo/textos/"
     "nt-jornada-e-escala-versaolimpaformatadav_09_02-1.pdf/@@download/file", "governo"),
    ("CNI: custo de até R$ 267 bi por ano", "CNI: cost of up to R$ 267 bn a year", 2026,
     "https://noticias.portaldaindustria.com.br/noticias/economia/"
     "reducao-da-jornada-de-trabalho-pode-aumentar-custo-empresarial-em-ate-r-267-bilhoes-ao-ano/", "patronal"),
    ("CNI: perda de R$ 76,9 bi no PIB", "CNI: R$ 76.9 bn lost in GDP", 2026,
     "https://noticias.portaldaindustria.com.br/noticias/institucional/"
     "reducao-da-jornada-de-trabalho-ameaca-perda-de-r-76-bilhoes-ao-pib-alerta-cni/", "patronal"),
    ("FecomercioSP: R$ 158 bi às empresas", "FecomercioSP: R$ 158 bn to firms", 2026,
     "https://www.fecomercio.com.br/noticia/reducao-de-jornada-de-trabalho-para-40-horas-custaria-r-158-bilhoes-as-empresas",
     "patronal"),
    ("Dieese: Emprego em Pauta nº 32", "Dieese: Emprego em Pauta no. 32", 2026,
     "https://www.dieese.org.br/boletimempregoempauta/2026/boletimEmpregoPauta32.pdf", "sindical"),
    ("Unicamp/Cesit: nota sobre a escala 6x1", "Unicamp/Cesit: note on the 6x1 schedule", 2024,
     "https://pesquisa.ie.unicamp.br/wp-content/uploads/sites/62/2024/11/NotaCesit.pdf", "universidade"),
    ("FGV Ibre: impacto imediato do fim da 6x1", "FGV Ibre: immediate impact of ending 6x1", 2026,
     "https://blogdoibre.fgv.br/posts/o-impacto-economico-imediato-do-fim-da-escala-de-trabalho-6x1", "fgv"),
    ("Penn World Table, via Our World in Data", "Penn World Table, via Our World in Data", 2025,
     "https://ourworldindata.org/working-hours", "dados"),
]


def _faixa_ordem(dim):
    return {k: i for i, k in enumerate(ROTULOS[dim], 1)}


def preparar(L, raiz):
    """Devolve ({aba: DataFrame}, info) — info tem os números usados nos títulos e textos."""
    dados = raiz / "data" / "processado"
    p = custo.ler_premissas(raiz / "config" / "premissas.yaml")
    linhas = custo.ler_csv(dados / "custo_por_setor.csv")
    rais = custo.ler_csv(dados / "rais_2025.csv")
    tabela = custo.ler_csv(raiz / "config" / "setores_cnae.csv")
    perf = custo.ler_csv(dados / "rais_perfil_2025.csv")
    renda = custo.ler_csv(dados / "renda_pnadc.csv")
    setor_de = {l["cnae_divisao"]: l["setor_vd4010"] for l in tabela}
    ac = {"42": custo.acrescimos(p, p["jornada_fase1_h"]), "40": custo.acrescimos(p, p["jornada_nova_h"])}
    t, S = L.t, lambda c: SETORES[c][L.en]
    abas, info = {}, {"ac": ac}

    # ---------- Setores
    formas = {"contratar": t("Contratando", "Hiring"), "hora_extra": t("Hora extra", "Overtime")}
    linhas_s = []
    for h in ("42", "40"):
        fs = [l for l in linhas if l["jornada_h"] == h]
        for chave, forma in formas.items():
            rank = sorted((l for l in fs if l["setor"] not in FORA_DO_RANKING), key=lambda l: -float(l[f"pct_{chave}"]))
            top2 = {l["setor"] for l in rank[:2]}
            for l in fs:
                linhas_s.append({
                    "setor": S(l["setor"]), "fase": f"{h}h", "forma": forma, "pct": float(l[f"pct_{chave}"]),
                    "extra_bi": float(l[f"extra_{chave}"]) / 1e9, "folha_bi": float(l["folha_atual"]) / 1e9,
                    "vagas_mi": float(l["com_44h_ou_mais"]) * ac[h]["contratar"] / 1e6,
                    "destaque": "sim" if l["setor"] in top2 else "nao",
                    "no_ranking": "nao" if l["setor"] in FORA_DO_RANKING else "sim",
                    "cenario": f"{h}h · {forma.lower()}", "ordem_cenario": (0 if h == "42" else 2) + (chave == "hora_extra")})
    abas["setores"] = pd.DataFrame(linhas_s)

    def total(arquivo, h, chave):
        fs = [l for l in custo.ler_csv(dados / arquivo) if l["jornada_h"] == h]
        x = sum(float(l[f"extra_{chave}"]) for l in fs)
        return x / 1e9, x / sum(float(l["folha_atual"]) for l in fs)
    info["total"] = {(h, c): total("custo_por_setor.csv", h, c) for h in ("42", "40") for c in formas}
    info["piso"] = total("custo_por_setor_pnad.csv", "40", "contratar")[0]
    info["teto"] = total("custo_por_setor_vinculos.csv", "40", "contratar")[0]
    info["vinculos_ano"] = tuple(total("custo_por_setor_vinculos.csv", "40", c)[0] * 12 for c in formas)
    base = [l for l in linhas if l["jornada_h"] == "40"]
    extra40 = sum(float(l["extra_contratar"]) for l in base)
    maior = max(base, key=lambda l: float(l["extra_contratar"]))
    info["maior_rs"] = (S(maior["setor"]), float(maior["extra_contratar"]) / extra40)
    a = ac["40"]["contratar"]
    folha = {l["setor"]: float(l["pct_contratar"]) / a for l in base}
    info["ordem"] = sorted((l["setor"] for l in base if l["setor"] not in FORA_DO_RANKING), key=lambda c: -folha[c])
    info["vagas_mi"] = sum(float(l["com_44h_ou_mais"]) for l in base) * a / 1e6
    info["pessoas44_mi"] = sum(float(l["com_44h_ou_mais"]) for l in base) / 1e6

    # ---------- Seu setor
    pessoas = {l["setor"]: float(l["com_44h_ou_mais"]) / float(l["empregados"]) for l in base}
    media_p = sum(float(l["com_44h_ou_mais"]) for l in base) / sum(float(l["empregados"]) for l in base)
    media_f = extra40 / sum(float(l["folha_atual"]) for l in base) / a
    comp = []
    for l in base:
        c = l["setor"]
        for o, medida, valor, media in (
                (1, t("Pessoas com contrato de 44h", "People on 44h contracts"), pessoas[c], media_p),
                (2, t("Fatia da folha que vai para elas", "Share of payroll paid to them"), folha[c], media_f)):
            for q, quem, v in ((1, t("Neste setor", "This sector"), valor), (2, t("Média geral", "Overall average"), media)):
                comp.append({"setor": S(c), "medida": medida, "quem": quem, "valor": v, "ordem_medida": o,
                             "ordem_quem": q})
    abas["composicao"] = pd.DataFrame(comp)
    abas["indicadores"] = pd.DataFrame([{
        "setor": S(l["setor"]), "pct40": float(l["pct_contratar"]), "pessoas44": pessoas[l["setor"]],
        "extra40": float(l["extra_contratar"]) / 1e9, "no_ranking": "nao" if l["setor"] in FORA_DO_RANKING else "sim",
        "conta": f"{L.pct(folha[l['setor']], 0)} × {L.pct(a, 0)} = {L.pct(float(l['pct_contratar']))}"}
        for l in base])
    sal = custo.salarios(rais, tabela, p)
    dom = custo.salarios_pnadc(renda, "03", 1.0)
    sal_set = []
    for l in base:
        c = l["setor"]
        if c not in (dom if c == custo.DOMESTICOS else sal):
            continue
        (s44, _, _), (smenos, _, _) = (dom if c == custo.DOMESTICOS else sal)[c]
        for o, g, v in ((1, t("Contrato de 44h", "44h contract"), s44), (2, t("Abaixo de 44h", "Below 44h"), smenos)):
            sal_set.append({"setor": S(c), "grupo": g, "ordem": o, "salario": v})
    abas["salarios_setor"] = pd.DataFrame(sal_set)

    # ---------- Quem faz 44h
    nac = perfil.resumo(perf, "sexo", p, grupo=lambda l, v: "br")["br"]
    info["nacional"] = nac
    quem = []
    for ob, (dim, bloco) in enumerate(BLOCOS.items(), 1):
        r = perfil.resumo(perf, dim, p)
        for o, (chave, nomes) in enumerate(ROTULOS[dim].items(), 1):
            g = r[chave]
            quem.append({"bloco": bloco[L.en], "grupo": nomes[L.en], "ordem_bloco": ob, "ordem": o, "pct44": g["pct_44h"],
                         "salh44": g["salario_44h"] / (g["horas_44h"] * 5),
                         "salh_menos": g["salario_menos"] / (g["horas_menos"] * 5) if g["horas_menos"] else 0.0})
    q = pd.DataFrame(quem)
    q["destaque"] = (q["pct44"] == q["pct44"].max()).map({True: "sim", False: "nao"})
    abas["quem"] = q
    r = perfil.resumo(perf, "faixa_sm", p)
    fx = pd.DataFrame([{"grupo": n[L.en], "ordem": o, "pct44": r[k]["pct_44h"]}
                       for o, (k, n) in enumerate(ROTULOS["faixa_sm"].items(), 1)])
    fx["destaque"] = (fx["pct44"] == fx["pct44"].max()).map({True: "sim", False: "nao"})
    abas["faixa"] = fx
    r = perfil.resumo(perf, "sexo", p, grupo=lambda l, v: (setor_de.get(l["cnae_divisao"]), v))
    sx = []
    for o, c in enumerate((None,) + SETORES_SEXO):
        for sexo, nomes in ROTULOS["sexo"].items():
            if c is None:
                g = perfil.resumo(perf, "sexo", p)[sexo]
            else:
                g = r[(c, sexo)]
            sx.append({"setor": t("Todos os setores", "All sectors") if c is None else S(c), "ordem": o,
                       "sexo": nomes[L.en], "pct44": g["pct_44h"]})
    abas["sexo_setor"] = pd.DataFrame(sx)
    info["horas_livres"] = (p["jornada_atual_h"] - p["jornada_nova_h"]) * 52

    # ---------- Porte (o Brasil todo e cada setor; domésticos não estão na RAIS)
    todos = t("Todos os setores", "All sectors")
    setores_porte = [c for c in info["ordem"] if c != custo.DOMESTICOS]
    info["setores_porte"] = [todos] + [S(c) for c in setores_porte]
    r = perfil.resumo(perf, "tamanho", p)
    por_setor = perfil.resumo(perf, "tamanho", p, grupo=lambda l, v: (v, setor_de.get(l["cnae_divisao"])))
    peso = {}
    for (tam, c), g in por_setor.items():
        peso[c] = peso.get(c, 0.0) + g["custo"]
    extra_total = sum(g["extra"] for g in r.values())
    obs = t("Observado", "Observed")
    porte, fatia = [], []
    for o, k in enumerate(ROTULOS["tamanho"], 1):
        celulas = {c: g for (tam, c), g in por_setor.items() if tam == k}
        w = sum(peso[c] for c in celulas)
        ajustado = sum(peso[c] / w * g["pct_aumento"] for c, g in celulas.items())
        for serie, v in ((obs, r[k]["pct_aumento"]),
                         (t("Com o mesmo mix de setores do Brasil", "With Brazil's sector mix"), ajustado)):
            porte.append({"setor": todos, "grupo": k, "ordem": o, "serie": serie, "valor": v})
        fatia.append({"setor": todos, "grupo": k, "ordem": o, "fatia": r[k]["extra"] / extra_total})
        for c in setores_porte:
            if (k, c) in por_setor:
                g = por_setor[(k, c)]
                extra_c = sum(h["extra"] for (tam, cc), h in por_setor.items() if cc == c)
                porte.append({"setor": S(c), "grupo": k, "ordem": o, "serie": obs, "valor": g["pct_aumento"]})
                fatia.append({"setor": S(c), "grupo": k, "ordem": o, "fatia": g["extra"] / extra_c})
    abas["porte"] = pd.DataFrame(porte)
    abas["porte_fatia"] = pd.DataFrame(fatia)
    info["porte"] = {k: (r[k]["pct_aumento"]) for k in ("1-4", "1000+")}
    info["porte_ajustado"] = {row["grupo"]: row["valor"] for row in porte
                              if row["setor"] == todos and row["serie"] != obs}
    info["porte_setor"] = {c: (por_setor[("1-4", c)]["pct_aumento"], por_setor[("1000+", c)]["pct_aumento"])
                           for c in setores_porte if ("1-4", c) in por_setor and ("1000+", c) in por_setor}
    r = perfil.resumo(perf, "simples", p)
    rs_ = perfil.resumo(perf, "simples", p, grupo=lambda l, v: (setor_de.get(l["cnae_divisao"]), v))
    simples = []
    for om, (medida, campo) in enumerate(((t("Têm contrato de 44h", "On 44h contracts"), "pct_44h"),
                                          (t("Aumento da folha", "Payroll increase"), "pct_aumento")), 1):
        for o, (k, n) in enumerate(ROTULOS["simples"].items(), 1):
            simples.append({"setor": todos, "medida": medida, "ordem_medida": om, "grupo": n[L.en], "ordem": o,
                            "valor": r[k][campo]})
            for c in setores_porte:
                if (c, k) in rs_:
                    simples.append({"setor": S(c), "medida": medida, "ordem_medida": om, "grupo": n[L.en], "ordem": o,
                                    "valor": rs_[(c, k)][campo]})
    abas["simples"] = pd.DataFrame(simples)

    # ---------- Seu ramo (divisões CNAE; vínculos da RAIS e movimentos do CAGED)
    dv = ramos.por_divisao(rais, p)
    cg = ramos.caged_mensal(custo.ler_csv(dados / "caged_202509-202608.csv"), setor_de)
    meses = sorted({m for _, m in cg})
    nomes_mes = t("jan fev mar abr mai jun jul ago set out nov dez", "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec").split()
    rotulo_mes = {m: f"{nomes_mes[int(m[4:]) - 1]} {m[2:4]}" for m in meses}
    info["caged"] = (rotulo_mes[meses[0]], rotulo_mes[meses[-1]])
    inteiro = t("Todo o setor", "Whole sector")
    r_aum, r_hor, r_cg, r_kpi = [], [], [], []
    info["ramos"] = {}
    for c in info["ordem"]:
        if c == custo.DOMESTICOS:
            continue
        chaves = [d for d in dv if setor_de.get(d) == c]
        maiores = sorted(chaves, key=lambda d: -dv[d]["vinculos"])[:RAMOS_POR_SETOR]
        info["ramos"][c] = {d: dv[d]["pct_aumento"] for d in maiores}
        linhas_r = [(inteiro, ramos.somar(dv, chaves), "setor")]
        linhas_r += [(DIVISOES[d][L.en], dv[d], "ramo") for d in sorted(maiores, key=lambda d: -dv[d]["pct_aumento"])]
        for o, (nome, g, tipo) in enumerate(linhas_r):
            r_aum.append({"setor": S(c), "ramo": nome, "ordem": o, "pct": g["pct_aumento"], "tipo": tipo,
                          "vinculos_mil": g["vinculos"] / 1e3})
            for of, (k, rot) in enumerate(ROTULOS["horas"].items(), 1):
                r_hor.append({"setor": S(c), "ramo": nome, "ordem": o, "faixa": rot[L.en], "ordem_faixa": of,
                              "parcela": g["faixas"][k] / g["vinculos"]})
        for o, m in enumerate(meses, 1):
            adm, des = cg.get((c, m), (0, 0))
            for mov, v in ((t("Contratações", "Hires"), adm), (t("Desligamentos", "Separations"), des)):
                r_cg.append({"setor": S(c), "mes": rotulo_mes[m], "ordem": o, "movimento": mov, "mil": v / 1e3})
        adm12 = sum(cg.get((c, m), (0, 0))[0] for m in meses)
        des12 = sum(cg.get((c, m), (0, 0))[1] for m in meses)
        vagas = next(float(l["com_44h_ou_mais"]) for l in base if l["setor"] == c) * a
        estoque = sum(dv[d]["vinculos"] for d in chaves)
        r_kpi.append({"setor": S(c), "adm_mes_mil": adm12 / len(meses) / 1e3, "rotatividade": des12 / estoque,
                      "vagas_mil": vagas / 1e3, "semanas": vagas / (adm12 / 52)})
    abas["ramo_aumento"] = pd.DataFrame(r_aum)
    abas["ramo_horas"] = pd.DataFrame(r_hor)
    abas["ramo_caged"] = pd.DataFrame(r_cg)
    abas["ramo_kpi"] = pd.DataFrame(r_kpi)
    info["ramo_kpi"] = {row["setor"]: row for row in r_kpi}

    # ---------- Mapas
    r = perfil.resumo(perf, "uf", p)
    extra_uf = sum(g["extra"] for g in r.values())
    abas["estados"] = pd.DataFrame([{"pais": "BR", "uf": ESTADOS[s], "sigla": s, "aumento": g["pct_aumento"],
                                     "fatia": g["extra"] / extra_uf, "extra_mi": g["extra"] / 1e6,
                                     "destaque": "sim" if s == "SP" else "nao"} for s, g in r.items()])
    info["sp"] = (r["SP"]["extra"] / extra_uf, r["SP"]["pct_aumento"])
    h = custo.ler_csv(raiz / "data" / "paises" / "horas_anuais.csv")
    ano = max(x["year"] for x in h)
    mapa = [x for x in h if x["year"] == ano and x["code"] and not x["code"].startswith("OWID")]
    abas["paises_mapa"] = pd.DataFrame([{"geo": x["entity"], "horas": float(x["working_hours_omm"])} for x in mapa])
    serie = [x for x in h if x["code"] in PAISES and int(x["year"]) >= 1950]
    abas["paises_serie"] = pd.DataFrame([{"pais": PAISES[x["code"]][L.en], "ano": int(x["year"]),
                                          "horas": float(x["working_hours_omm"])} for x in serie])
    br = {int(x["year"]): float(x["working_hours_omm"]) for x in serie if x["code"] == "BRA"}
    info["paises"] = {"ano": int(ano), "br": br[int(ano)], "br_inicio": (min(br), br[min(br)]),
                      "n": len(mapa)}

    # ---------- Sua empresa
    regimes = {"geral": t("Demais empresas", "Other firms"), "simples": "Simples Nacional",
               "simples_anexo_iv": t("Simples, anexo IV (obras, limpeza, vigilância)",
                                     "Simples, annex IV (building, cleaning, security)"),
               "domestico": t("Empregador doméstico", "Household employer")}
    info["regimes"] = regimes
    info["mult"] = {k: custo.multiplicador(p, k) for k in regimes}
    info["limite_art8"] = p["teto_rgps"] * p["multiplo_teto_isencao"]
    info["peso_hora_extra"] = ac["40"]["hora_extra"] / ac["40"]["contratar"]
    abas["empresa_linha"] = pd.DataFrame([
        {"jornada": f"{h}h", "ordem": o, "modo": formas[c], "nova": int(h),
         "peso_modo": ac["40"][c] / ac["40"]["contratar"]}
        for o, h in enumerate(("44", "42", "40"), 1) for c in formas])
    prov = custo.provisoes(p)
    conta = []
    for o, (nome, f) in enumerate((
            (t("Salários", "Wages"), lambda k: 1.0),
            (t("13º e férias", "13th salary and vacation"), lambda k: prov - 1),
            (t("Encargos", "Payroll taxes"), lambda k: info["mult"][k] - prov),
            (t("A mais nas 40h", "Extra at 40h"), lambda k: info["mult"][k])), 1):  # vezes o acréscimo, no Tableau
        conta.append({"componente": nome, "ordem": o, "destaque": "sim" if o == 4 else "nao",
                      **{f"c_{k}": f(k) for k in regimes}})
    abas["empresa_conta"] = pd.DataFrame(conta)
    abas["empresa_opcao"] = pd.DataFrame([
        {"opcao": t("Contratar pessoas inteiras", "Hire whole people"), "ordem": 1},
        {"opcao": t("Pagar hora extra", "Pay overtime"), "ordem": 2}])
    comp_e = [{"tipo": "empresa", "rotulo": t("Sua empresa", "Your firm"), "setor": "", "pct": 0.0, "ordem": 1},
              {"tipo": "brasil", "rotulo": "Brasil" if not L.en else "Brazil", "setor": "",
               "pct": info["total"][("40", "contratar")][1], "ordem": 3}]
    comp_e += [{"tipo": "setor", "rotulo": S(l["setor"]), "setor": S(l["setor"]), "pct": float(l["pct_contratar"]),
                "ordem": 2} for l in base]
    abas["empresa_comp"] = pd.DataFrame(comp_e)
    abas["empresa"] = pd.DataFrame([{"um": 1}])

    # ---------- Extra ou contratar
    info["beneficios"] = int(p["beneficios_por_pessoa"])
    info["limite_extra"] = int(p["limite_extra_semana"])
    info["limites"] = {"42h": 42, "40h": 40}
    abas["virada"] = pd.DataFrame({"hora": range(1, 43)})
    abas["virada_opcao"] = pd.DataFrame([{"chave": k, "saida": nome, "ordem": o} for o, (k, nome) in enumerate((
        ("tudo", t("Contratar para todas as horas", "Hire for all the hours")),
        ("parte", t("Contratar menos e completar com extra", "Hire fewer, top up with overtime")),
        ("mesma", t("Manter a equipe e fazer extra", "Keep the team, work overtime")),
        ("corte", t("Cortar gente e fazer extra", "Cut people, work overtime")),
        ("corte_dobro", t("Cortar o dobro e fazer extra", "Cut twice as many, work overtime"))), 1)])

    # ---------- Conferência
    nosso = tuple(info["total"][("40", c)][0] * 12 for c in formas)
    faixas = [
        (t("Nosso cálculo", "Our estimate"), *nosso, "sim"),
        (t("Nosso, contando vínculos", "Ours, counting job links"), *info["vinculos_ano"], "nao"),
        ("CNI", *ESTUDOS["cni"], "nao"),
        (t("FecomercioSP (RAIS 2024)", "FecomercioSP (RAIS 2024)"), ESTUDOS["fecomercio"], ESTUDOS["fecomercio"], "nao")]
    abas["conf_faixas"] = pd.DataFrame([
        {"estudo": e, "ordem": o, "minimo": mn, "largura": max(mx - mn, 1.5), "nosso": n,
         "faixa": L.num(mn, 0) if mx == mn else f"{L.num(mn, 0)} {t('a', 'to')} {L.num(mx, 0)}"}
        for o, (e, mn, mx, n) in enumerate(faixas, 1)])
    validos = [l for l in rais if custo.vinculo_valido(l)]
    acima40 = sum(int(l["vinculos"]) for l in validos if int(l["horas_contratuais"]) > 40)
    info["dieese_nosso"] = acima40 / sum(int(l["vinculos"]) for l in validos)
    estudos = dict(ESTUDOS, dieese=(ESTUDOS["dieese"], info["dieese_nosso"]))
    pontos = []
    for o, (chave, rot) in enumerate((
            ("ipea", t("Ipea: custo da hora do celetista", "Ipea: hourly cost of formal jobs")),
            ("dieese", t("Dieese: contratos acima de 40h", "Dieese: contracts above 40h")),
            ("cesit40", t("Unicamp/Cesit: fazem 40h", "Unicamp/Cesit: work 40h")),
            ("cesit44", t("Unicamp/Cesit: fazem 44h", "Unicamp/Cesit: work 44h"))), 1):
        for quem, v in zip((t("Estudo", "Study"), t("Nosso", "Ours")), estudos[chave]):
            pontos.append({"indicador": rot, "ordem": o, "quem": quem, "valor": v})
    abas["conf_pontos"] = pd.DataFrame(pontos)
    abas["links"] = pd.DataFrame([{"estudo": pt if not L.en else en, "ano": str(ano_), "url": url, "ordem": o,
                                   "abrir": t("abrir ↗", "open ↗"), "quem": TIPOS[tipo][L.en]}
                                  for o, (pt, en, ano_, url, tipo) in enumerate(LINKS, 1)])
    info["nosso_ano"] = nosso
    info["rs_setor"] = sorted(((S(l["setor"]), float(l["extra_contratar"]) / extra40) for l in base), key=lambda x: -x[1])
    return abas, info

