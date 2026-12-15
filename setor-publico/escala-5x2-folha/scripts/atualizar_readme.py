"""Reescreve o bloco de resultados do README.md e do README.en.md a partir dos dados processados.

O bloco fica entre os marcadores RESULTADOS:INICIO e RESULTADOS:FIM; o resto do README é texto fixo.
tests/test_readme.py confere que o bloco gravado é igual ao que este script gera hoje.
Uso: py scripts/atualizar_readme.py
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PORTFOLIO = RAIZ.parents[1]
sys.path[:0] = [str(RAIZ / "tableau"), str(PORTFOLIO / "auxiliar" / "padrao-paineis" / "tableau"), str(RAIZ)]
import dados as D  # noqa: E402
from src import custo  # noqa: E402
from gerar_tableau import Idioma  # noqa: E402

BEGIN, END = "<!-- RESULTADOS:INICIO -->", "<!-- RESULTADOS:FIM -->"
ARQUIVOS = {"pt": RAIZ / "README.md", "en": RAIZ / "README.en.md"}


def render(cod: str) -> str:
    L = Idioma(cod)
    t, N, P = L.t, L.num, L.pct
    abas, info = D.preparar(L, RAIZ)
    c42, he42 = info["total"][("42", "contratar")], info["total"][("42", "hora_extra")]
    c40, he40 = info["total"][("40", "contratar")], info["total"][("40", "hora_extra")]
    ano = info["nosso_ano"]
    nac = info["nacional"]
    h44, hm = nac["salario_44h"] / (nac["horas_44h"] * 5), nac["salario_menos"] / (nac["horas_menos"] * 5)
    r07 = info["ramos"]["07"]
    baixo, alto = min(r07, key=r07.get), max(r07, key=r07.get)
    com = info["ramo_kpi"][L.setor("04")]
    sp_fatia, sp_pct = info["sp"]
    pi = info["paises"]
    pib = ano[0] / D.PIB_2025_BI
    prem = custo.ler_premissas(RAIZ / "config" / "premissas.yaml")
    sal, benef = 2800, info["beneficios"]   # o exemplo que abre a página "Extra ou contratar"
    cob = lambda n, nova: custo.cobertura(n, 44, nova, sal * info["mult"]["geral"], benef, info["peso_hora_extra"],
                                          info["limite_extra"])
    e42, e40 = cob(10, 42), cob(10, 40)
    k42, k40 = e42["cenarios"], e40["cenarios"]
    assert e42["melhor"] == 10 and e40["melhor"] == 11   # o texto abaixo depende disso
    minusc = lambda s: s[0].lower() + s[1:]
    linhas = [
        t("| | 42h (dez/2026) | 40h (dez/2027) |", "| | 42h (Dec 2026) | 40h (Dec 2027) |"),
        "|---|---:|---:|",
        t(f"| Contratando: R$ bi a mais por mês | {N(c42[0])} ({P(c42[1])} da folha) | {N(c40[0])} ({P(c40[1])} da folha) |",
          f"| Hiring: extra R$ bn per month | {N(c42[0])} ({P(c42[1])} of payroll) | {N(c40[0])} ({P(c40[1])} of payroll) |"),
        t(f"| Hora extra: R$ bi a mais por mês | {N(he42[0])} ({P(he42[1])} da folha) | {N(he40[0])} ({P(he40[1])} da folha) |",
          f"| Overtime: extra R$ bn per month | {N(he42[0])} ({P(he42[1])} of payroll) | {N(he40[0])} ({P(he40[1])} of payroll) |"),
        "",
        t(f"- **Por ano, nas 40h:** de R$ {N(ano[0], 0)} bi (contratando) a R$ {N(ano[1], 0)} bi (hora extra); contratando, "
          f"{P(pib)} do PIB de 2025. A CNI estima R$ {N(D.ESTUDOS['cni'][0], 0)} a {N(D.ESTUDOS['cni'][1], 0)} bi.",
          f"- **Per year, at 40h:** from R$ {N(ano[0], 0)} bn (hiring) to R$ {N(ano[1], 0)} bn (overtime); hiring, "
          f"{P(pib)} of 2025 GDP. CNI estimates R$ {N(D.ESTUDOS['cni'][0], 0)} to {N(D.ESTUDOS['cni'][1], 0)} bn."),
        t(f"- **Quem é afetado:** {N(info['pessoas44_mi'])} milhões de pessoas com contrato de 44h "
          f"({P(nac['pct_44h'], 0)} dos vínculos CLT privados). Teto mecânico de vagas nas 40h: {N(info['vagas_mi'])} milhões.",
          f"- **Who is affected:** {N(info['pessoas44_mi'])} million people on 44h contracts "
          f"({P(nac['pct_44h'], 0)} of private formal jobs). Mechanical ceiling of jobs at 40h: {N(info['vagas_mi'])} million."),
        t(f"- **Salário por hora:** R$ {N(h44, 2)} no contrato de 44h, contra R$ {N(hm, 2)} nos contratos menores.",
          f"- **Hourly pay:** R$ {N(h44, 2)} on 44h contracts, against R$ {N(hm, 2)} on shorter ones."),
        t(f"- **Porte:** {P(info['porte']['1-4'])} de aumento no estabelecimento com 1 a 4 empregados, "
          f"{P(info['porte']['1000+'])} no de 1.000 ou mais.",
          f"- **Firm size:** {P(info['porte']['1-4'])} increase in workplaces with 1 to 4 employees, "
          f"{P(info['porte']['1000+'])} in those with 1,000 or more."),
        t(f"- **Ramo:** em {minusc(L.setor('07'))}, de {P(r07[baixo])} "
          f"({D.DIVISOES[baixo][0].lower()}) a {P(r07[alto])} ({D.DIVISOES[alto][0].lower()}). No comércio, as vagas "
          f"para as 40h equivalem a {N(com['semanas'], 0)} semanas de contratações normais (CAGED).",
          f"- **Industry:** in {minusc(L.setor('07'))}, from {P(r07[baixo])} "
          f"({D.DIVISOES[baixo][1].lower()}) to {P(r07[alto])} ({D.DIVISOES[alto][1].lower()}). In retail and "
          f"wholesale, the jobs needed for 40h equal {N(com['semanas'], 0)} weeks of normal hiring (CAGED)."),
        t(f"- **Estados:** São Paulo concentra {P(sp_fatia, 0)} dos reais, mas tem dos menores aumentos ({P(sp_pct)}).",
          f"- **States:** São Paulo holds {P(sp_fatia, 0)} of the reais, but has one of the lowest increases ({P(sp_pct)})."),
        t(f"- **Mundo:** o Brasil trabalhou {N(pi['br'], 0)} horas por pessoa em {pi['ano']}, contra "
          f"{N(pi['br_inicio'][1], 0)} em {pi['br_inicio'][0]} (Penn World Table).",
          f"- **World:** Brazil worked {N(pi['br'], 0)} hours per worker in {pi['ano']}, against "
          f"{N(pi['br_inicio'][1], 0)} in {pi['br_inicio'][0]} (Penn World Table)."),
        t(f"- **Hora extra ou contratar** (exemplo: 10 pessoas com 44h, salário de R$ {N(sal, 0)} e R$ {N(benef, 0)} de "
          f"benefícios cada): nas 42h faltam {e42['falta']} horas por semana. Só hora extra custa R$ "
          f"{N(k42['mesma']['custo'], 0)} a mais por mês; contratar uma pessoa, R$ {N(k42['tudo']['custo'], 0)}; cortar uma e "
          f"fazer mais extra, R$ {N(k42['corte']['custo'], 0)}. A hora extra ganha em equipes de até {e42['equipe_maxima']} "
          f"pessoas. Nas 40h a conta vira: até {e40['equipe_maxima']} pessoas, e para essas 10 contratar custa R$ "
          f"{N(k40['tudo']['custo'], 0)}, contra R$ {N(k40['mesma']['custo'], 0)} de hora extra.",
          f"- **Overtime or hire** (example: 10 people on 44h, salary of R$ {N(sal, 0)} and R$ {N(benef, 0)} in benefits "
          f"each): at 42h, {e42['falta']} weekly hours are missing. Overtime alone costs an extra R$ "
          f"{N(k42['mesma']['custo'], 0)} a month; hiring one person, R$ {N(k42['tudo']['custo'], 0)}; cutting one and working "
          f"more overtime, R$ {N(k42['corte']['custo'], 0)}. Overtime wins in teams of up to {e42['equipe_maxima']} people. "
          f"At 40h it flips: up to {e40['equipe_maxima']} people, and for these 10 hiring costs R$ "
          f"{N(k40['tudo']['custo'], 0)}, against R$ {N(k40['mesma']['custo'], 0)} of overtime."),
        "",
        t("| Setor | Aumento em 40h, contratando | R$ bi a mais por mês | Aumento com hora extra |",
          "| Sector | Increase at 40h, hiring | Extra R$ bn per month | Increase with overtime |"),
        "|---|---:|---:|---:|",
    ]
    s = abas["setores"]
    s = s[(s["fase"] == "40h") & (s["no_ranking"] == "sim")]
    contr, he = t("Contratando", "Hiring"), t("Hora extra", "Overtime")
    sc = s[s["forma"] == contr].set_index("setor")
    sh = s[s["forma"] == he].set_index("setor")
    for setor in sc.sort_values("pct", ascending=False).index:
        linhas.append(f"| {setor} | {P(sc.loc[setor, 'pct'])} | {N(sc.loc[setor, 'extra_bi'], 2)} | "
                      f"{P(sh.loc[setor, 'pct'])} |")
    linhas += ["", t("Conferência com estudos, no mesmo indicador:", "Checked against studies, same indicator:"), "",
               t("| Indicador | Estudo | Nosso |", "| Indicator | Study | Ours |"), "|---|---:|---:|"]
    cp = abas["conf_pontos"].pivot(index=["ordem", "indicador"], columns="quem", values="valor").reset_index()
    est, nos = t("Estudo", "Study"), t("Nosso", "Ours")
    for _, r in cp.sort_values("ordem").iterrows():
        casas = 2 if r[est] < 0.1 else 1
        linhas.append(f"| {r['indicador']} | {P(r[est], casas)} | {P(r[nos], casas)} |")
    return "\n".join(linhas)


def main():
    for cod, arq in ARQUIVOS.items():
        texto = arq.read_text(encoding="utf-8")
        antes, resto = texto.split(BEGIN)
        _, depois = resto.split(END)
        arq.write_text(f"{antes}{BEGIN}\n{render(cod)}\n{END}{depois}", encoding="utf-8", newline="\n")
        print("atualizado:", arq.name)


if __name__ == "__main__":
    main()
