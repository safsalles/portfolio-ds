# Quanto custa o fim da escala 6x1

*Leia em: [English](README.en.md)*

**Pergunta:** a Emenda Constitucional 141/2026 reduz a jornada máxima de 44h para 42h em 16/12/2026 e para 40h em 16/12/2027, sem corte de salário. Quanto a folha das empresas sobe, e em quais setores?

**Resposta:** nas 40h, de R$ 13,3 bi por mês (6,5% da folha), contratando gente, a R$ 23,3 bi (11,3%), pagando hora extra. São 31,3 milhões de pessoas com contrato de 44h, 78% dos vínculos CLT privados.

[Abrir o painel](https://public.tableau.com/app/profile/sergio.salles/viz/VascoPoltica-Quantocustaofimdaescala6x1/Setores) · [Resultados](#resultados) · [Como o trabalho foi feito](#como-o-trabalho-foi-feito)

![Painel: custo por setor](docs/painel-setores.jpg)

**Ferramentas:** Python, Power BI e Tableau, com os mesmos números em português e inglês · **Dados:** RAIS, CAGED e PNAD Contínua, dezenas de GB processados arquivo a arquivo e conferidos contra estudos publicados

> [!NOTE]
> "Vasco Política" é uma empresa fictícia, usada só como marca dos painéis. Os dados são públicos e oficiais. É um simulador de cenários, não uma previsão: mostra o custo bruto da redução de horas antes de qualquer ajuste de produtividade, preço ou emprego.

## Como o trabalho foi feito

<!-- FLUXO:INICIO -->
<details>
<summary>Ver o fluxo do trabalho</summary>

```mermaid
flowchart TD
    classDef fonte fill:#1f3a5f,stroke:#7aa2d6,color:#ffffff
    classDef etapa fill:#2f2f2f,stroke:#9a9a9a,color:#ffffff
    classDef extra fill:#3d3d3d,stroke:#9a9a9a,stroke-dasharray:4 3,color:#e6e6e6

    LEI["EC 141/2026 (Planalto)<br/>Dá: 44h → 42h → 40h<br/>e quem fica fora (art. 8º)"]:::fonte
    RAIS["RAIS 2025 (MTE)<br/>Dá: horas de contrato e salário<br/>de cada vínculo, CNAE e porte"]:::fonte
    PNAD["PNAD Contínua (IBGE)<br/>7 trimestres, 2025 a 2026<br/>Dá: horas habituais, domésticos,<br/>escolaridade, raça e sexo"]:::fonte
    CAGED["Novo CAGED (MTE)<br/>set/2025 a ago/2026<br/>Dá: contratações de cada mês"]:::fonte
    PWT["Penn World Table (OWID)<br/>Dá: horas por ano<br/>em cada país"]:::fonte

    AGR["Agrega arquivo a arquivo<br/>dezenas de GB viram<br/>tabelas pequenas"]:::etapa
    Q44["Quem tem contrato de 44h<br/>por setor, ramo, porte e estado"]:::etapa
    ISE["Tira quem a emenda exclui<br/>diploma superior e salário<br/>de 2,5 tetos do INSS ou mais"]:::etapa
    DUAS["Duas formas de cobrir as horas<br/>contratar: hora 10% mais cara<br/>hora extra: 17,5% mais cara"]:::etapa
    ENC["Encargos por regime<br/>geral, Simples, rural, doméstico<br/>com 13º, férias e FGTS"]:::etapa
    CUS["Custo na folha<br/>por setor, ramo, porte e estado"]:::etapa
    ROT["Rotatividade<br/>vagas ÷ contratações normais"]:::etapa
    PAI["Painéis Tableau e Power BI<br/>português e inglês"]:::etapa

    OFI["Total oficial do MTE<br/>vínculos ativos em 31/12"]:::extra
    SID["SIDRA 5434 e dicionário do IBGE<br/>ocupados por setor, trimestre a trimestre"]:::extra
    RVP["RAIS × PNAD<br/>duas fontes independentes"]:::extra
    EST["Estudos publicados<br/>Ipea, Dieese, Unicamp/Cesit,<br/>CNI e FecomercioSP,<br/>no indicador de cada um"]:::extra
    TES["Testes<br/>todo número do README<br/>sai de um script"]:::extra

    RAIS --> AGR
    PNAD --> AGR
    CAGED --> AGR
    AGR --> Q44 --> ISE --> DUAS --> CUS
    LEI --> ISE
    LEI --> DUAS
    ENC --> CUS
    CUS --> ROT
    CUS --> PAI
    ROT --> PAI
    PWT --> PAI
    AGR -. "conferido com" .-> OFI
    AGR -. "conferido com" .-> SID
    Q44 -. "conferido com" .-> RVP
    CUS -. "conferido com" .-> EST
    PAI -. "conferido com" .-> TES
```

</details>
<!-- FLUXO:FIM -->

Azul: bases públicas. Cinza: etapas da conta. Tracejado: checagens.

**Por que essas escolhas:**
- **RAIS para as horas:** é o registro do contrato de cada vínculo formal, com CNAE e tamanho do estabelecimento. A PNAD entra para o que a RAIS não tem (domésticos e horas de fato trabalhadas) e como segunda fonte.
- **Duas formas de cobrir as horas:** a empresa pode contratar ou pagar hora extra; o resultado fica entre as duas, por isso o painel mostra as duas.
- **No indicador de cada estudo:** cada estudo mede uma coisa diferente (custo da hora, fatia de contratos, custo anual). A conferência refaz o número no mesmo recorte, em vez de comparar totais que não são comparáveis.

**Bases públicas:** [EC 141/2026](https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/emc141.htm) · [RAIS e Novo CAGED (MTE)](https://www.gov.br/trabalho-e-emprego/pt-br/acesso-a-informacao/acoes-e-programas/programas-projetos-acoes-obras-e-atividades/estatisticas-trabalho/microdados-rais-e-caged) · [PNAD Contínua (IBGE)](https://www.ibge.gov.br/estatisticas/sociais/trabalho/17270-pnad-continua.html) · [SIDRA, tabela 5434](https://sidra.ibge.gov.br/tabela/5434) · [Penn World Table, via Our World in Data](https://ourworldindata.org/grapher/annual-working-hours-per-worker)

| Checagem | Contra o quê |
|---|---|
| Vínculos ativos da RAIS em 31/12/2025 | [Sumário executivo da RAIS 2025 (MTE)](https://www.gov.br/trabalho-e-emprego/pt-br/acesso-a-informacao/acoes-e-programas/programas-projetos-acoes-obras-e-atividades/estatisticas-trabalho/rais/rais-2025/sumario-executivo_rais-2025.pdf) |
| Ocupados por setor na PNAD, em cada trimestre | [SIDRA, tabela 5434 (IBGE)](https://sidra.ibge.gov.br/tabela/5434) |
| Celetistas da RAIS × empregados com carteira da PNAD | As duas bases, entre si |
| CAGED: admissões menos desligamentos | O saldo de cada mês |
| Custo da hora do celetista | [Ipea, nota técnica](https://www.gov.br/planalto/pt-br/acompanhe-o-planalto/central-de-conteudo/textos/nt-jornada-e-escala-versaolimpaformatadav_09_02-1.pdf/@@download/file) |
| Fatia de contratos acima de 40h | [Dieese, Emprego em Pauta](https://www.dieese.org.br/boletimempregoempauta/2026/boletimEmpregoPauta32.pdf) |
| Quem faz 40h e 44h | [Unicamp/Cesit](https://pesquisa.ie.unicamp.br/wp-content/uploads/sites/62/2024/11/NotaCesit.pdf) |
| Custo por ano para as empresas | [CNI](https://noticias.portaldaindustria.com.br/noticias/economia/reducao-da-jornada-de-trabalho-pode-aumentar-custo-empresarial-em-ate-r-267-bilhoes-ao-ano/) · [CNI, efeito no PIB](https://noticias.portaldaindustria.com.br/noticias/institucional/reducao-da-jornada-de-trabalho-ameaca-perda-de-r-76-bilhoes-ao-pib-alerta-cni/) · [FecomercioSP](https://www.fecomercio.com.br/noticia/reducao-de-jornada-de-trabalho-para-40-horas-custaria-r-158-bilhoes-as-empresas) |
| Leitura complementar | [FGV Ibre](https://blogdoibre.fgv.br/posts/o-impacto-economico-imediato-do-fim-da-escala-de-trabalho-6x1) |

O resultado de cada conferência está em [Resultados](#resultados) e na página Conferência dos painéis.

## Resultados

Custo a mais por mês, privado com carteira mais domésticos, com encargos, 13º e férias:

<!-- RESULTADOS:INICIO -->
| | 42h (dez/2026) | 40h (dez/2027) |
|---|---:|---:|
| Contratando: R$ bi a mais por mês | 6,3 (3,1% da folha) | 13,3 (6,5% da folha) |
| Hora extra: R$ bi a mais por mês | 11,1 (5,4% da folha) | 23,3 (11,3% da folha) |

- **Por ano, nas 40h:** de R$ 160 bi (contratando) a R$ 279 bi (hora extra); contratando, 1,3% do PIB de 2025. A CNI estima R$ 178 a 267 bi.
- **Quem é afetado:** 31,3 milhões de pessoas com contrato de 44h (78% dos vínculos CLT privados). Teto mecânico de vagas nas 40h: 3,1 milhões.
- **Salário por hora:** R$ 14,31 no contrato de 44h, contra R$ 29,21 nos contratos menores.
- **Porte:** 8,4% de aumento no estabelecimento com 1 a 4 empregados, 4,5% no de 1.000 ou mais.
- **Ramo:** em finanças, TI e serviços às empresas, de 1,7% (bancos) a 8,6% (vigilância). No comércio, as vagas para as 40h equivalem a 8 semanas de contratações normais (CAGED).
- **Estados:** São Paulo concentra 34% dos reais, mas tem dos menores aumentos (5,8%).
- **Mundo:** o Brasil trabalhou 1.994 horas por pessoa em 2023, contra 2.364 em 1950 (Penn World Table).
- **Hora extra ou contratar** (exemplo: 10 pessoas com 44h, salário de R$ 2.800 e R$ 1.000 de benefícios cada): nas 42h faltam 20 horas por semana. Só hora extra custa R$ 3.521 a mais por mês; contratar uma pessoa, R$ 5.225; cortar uma e fazer mais extra, R$ 5.689. A hora extra ganha em equipes de até 14 pessoas. Nas 40h a conta vira: até 7 pessoas, e para essas 10 contratar custa R$ 5.225, contra R$ 7.394 de hora extra.

| Setor | Aumento em 40h, contratando | R$ bi a mais por mês | Aumento com hora extra |
|---|---:|---:|---:|
| Agricultura | 9,3% | 0,53 | 16,2% |
| Construção | 9,2% | 0,85 | 16,0% |
| Comércio | 8,6% | 3,42 | 15,1% |
| Alojamento e alimentação | 8,6% | 0,50 | 15,1% |
| Indústria | 7,0% | 3,80 | 12,2% |
| Transporte | 6,9% | 0,93 | 12,1% |
| Outros serviços | 5,1% | 0,22 | 8,9% |
| Finanças, TI e serviços às empresas | 4,6% | 2,13 | 8,1% |
| Serviços domésticos | 4,2% | 0,14 | 7,3% |
| Educação e saúde | 3,3% | 0,78 | 5,7% |

Conferência com estudos, no mesmo indicador:

| Indicador | Estudo | Nosso |
|---|---:|---:|
| Ipea: custo da hora do celetista | 7,84% | 7,76% |
| Dieese: contratos acima de 40h | 75,0% | 80,6% |
| Unicamp/Cesit: fazem 40h | 35,5% | 35,5% |
| Unicamp/Cesit: fazem 44h | 20,7% | 20,8% |
<!-- RESULTADOS:FIM -->

Todos os números acima saem de `scripts/atualizar_readme.py` e são conferidos por `tests/test_readme.py`.

## Como a conta é feita

1. **Quem tem contrato de 44h:** horas contratuais de cada vínculo ativo da RAIS 2025, por divisão da CNAE, natureza jurídica, Simples e porte. A PNAD Contínua (7 trimestres, 2025 a 2026) dá as horas habituais, os domésticos e o piso da estimativa.
2. **Duas formas de cobrir as horas que somem:** contratar mais gente (cada hora fica `44/40 − 1 = 10%` mais cara) ou pagar hora extra (50% mais o reflexo no descanso semanal: `10% × 1,5 × 7/6 = 17,5%`).
3. **Encargos por regime:** geral, Simples Nacional, Simples anexo IV, rural e doméstico, com 13º, férias e FGTS. As premissas estão em `config/premissas.yaml`.
4. **O que a emenda já tira da conta:** quem tem diploma superior e salário a partir de 2,5 tetos do INSS (art. 8º).
5. **Rotatividade:** o CAGED (setembro de 2025 a agosto de 2026) mostra quantas semanas de contratações normais equivalem às vagas para as 40h.
6. **Extra ou contratar:** a hora extra custa 1,75 vez a hora normal, mas não gera benefícios; cada contratado é uma pessoa inteira, com salário, encargos e benefícios. A conta (`cobertura`, em `src/custo.py`) compara todas as saídas, com até 10 horas extras por pessoa na semana (CLT, art. 59).
7. **Conferência:** com os números do Ipea, do Dieese, da Unicamp/Cesit, da CNI e da FecomercioSP, no mesmo indicador de cada estudo.

## Limites

- **Fora da conta:** a segunda folga semanal (art. 7º, XV), que vale também para quem já faz 40h ou menos. Também ficam de fora os custos de admissão, benefícios (só entram na página Extra ou contratar) e desoneração, e o reequilíbrio dos contratos com o poder público (art. 9º).
- **Sem efeitos de segunda ordem:** a conta não inclui produtividade, preço ou emprego. As vagas são um teto mecânico (horas que somem divididas por um contrato de 40h), não uma previsão de contratações.
- **Benefícios por pessoa:** vale o que a empresa paga de fato, já sem o que é descontado do funcionário (refeitório cobrado, parte do plano de saúde), e cada empresa tem a sua política. Os R$ 1.000 por mês são um ponto de partida, não uma estatística: [vale-alimentação médio de R$ 537 (Pluxee, 2025)](https://contadores.cnt.br/projetos/34/noticias/empresariais/2025/09/19/mesmo-recebendo-vale-alimentacao-custo-das-refeicoes-pesa-no-bolso-do-trabalhador-mostra-pesquisa.html) mais uma hipótese de cerca de R$ 460 de plano de saúde, para a qual não achamos média oficial. Troque pelo valor da empresa. Admissão, rescisão e adicional maior por convenção coletiva não entram.
- **Contrato de 44h não é o mesmo que escala 6x1:** a RAIS registra horas de contrato, não a escala de dias.
- **Porte:** é o tamanho do estabelecimento, não da empresa. As medidas do art. 5º para MEI, ME e EPP dependem de lei complementar e não entram.
- **Informais:** ficam fora, porque a emenda vale para quem tem carteira.

## Painéis

Tableau Public: [português](https://public.tableau.com/app/profile/sergio.salles/viz/VascoPoltica-Quantocustaofimdaescala6x1/Setores) · [inglês](https://public.tableau.com/app/profile/sergio.salles/viz/VascoPolitics-WhatendingBrazils6-dayweekcosts/Sectors)

Nove páginas, iguais nas duas ferramentas:

- **Setores:** ranking do aumento.
- **Seu setor:** de onde vem o aumento.
- **Seu ramo:** divisões da CNAE e rotatividade.
- **Quem faz 44h:** escolaridade, raça, sexo e salário.
- **Porte:** tamanho do estabelecimento.
- **Estados e países:** onde o aumento pesa e como o Brasil se compara.
- **Sua empresa:** simulador com pessoas, horas, salário e regime.
- **Extra ou contratar:** até que ponto vale a hora extra, quando contratar e o que acontece ao mudar o tamanho da equipe, com os benefícios de cada contratado.
- **Conferência:** comparação com estudos e links.

| | Português | Inglês |
|---|---|---|
| Tableau | `tableau/vasco-trabalho-jornada.twb` | `tableau/vasco-labour-hours.twb` |
| Power BI | `powerbi/vasco-trabalho-jornada.pbip` | `powerbi/vasco-labour-hours.pbip` |

![Extra ou contratar](docs/painel-extra-ou-contratar.jpg)

No Power BI, aponte o parâmetro `PastaDados` (Transformar dados > Parâmetros) para a pasta `powerbi/dados-pt` ou `powerbi/dados-en` deste projeto. No Tableau, os mapas usam a geografia embutida; no Power BI viraram barras, porque os mapas dele dependem de serviço externo.

## Como reproduzir

```
pip install -r requirements.txt
py src/rodar_tudo.py --baixar   # baixa e agrega PNAD Contínua, RAIS, CAGED, SIDRA e OWID (horas; ~10 GB de passagem)
py src/rodar_tudo.py            # refaz custo, painéis e README a partir de data/processado
py -m pytest -q
```

A pasta `data/` não é versionada. Sem ela, os testes que dependem dos dados são pulados com a instrução de como obtê-los.

## Fontes

- EC 141/2026 (Planalto); RAIS 2025 e Novo CAGED (Ministério do Trabalho e Emprego); PNAD Contínua e SIDRA, tabela 5434 (IBGE); Penn World Table via Our World in Data.
- Estudos usados na conferência: Ipea (nota técnica sobre jornada e escala), Dieese, Unicamp/Cesit, CNI, FecomercioSP. Os links estão na página Conferência dos painéis.
