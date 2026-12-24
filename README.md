<img src="assets/banner-pt.svg" width="100%" alt="portfolio-ds">

*Leia em: [English](README.en.md)* · [![Testes](https://github.com/safsalles/portfolio-ds/actions/workflows/testes.yml/badge.svg)](https://github.com/safsalles/portfolio-ds/actions/workflows/testes.yml)

Cada projeto parte de uma pergunta de negócio e termina em uma resposta que você confere: um script refaz tudo do zero e os testes conferem os números dos READMEs.

## Destaques

<p align="center">
  <a href="setor-publico/escala-5x2-folha/"><img src="assets/6x1-pt.png" width="100%" alt="6x1"></a>
  <a href="varejo/open-to-buy/"><img src="assets/otb-pt.png" width="100%" alt="otb"></a>
  <a href="futebol-analytics/escalacao-e-contratacoes/"><img src="assets/futebol-pt.png" width="100%" alt="futebol"></a>
</p>

## Mais projetos

<p align="center">
  <a href="marketing/radar-de-tendencias/"><img src="assets/radar-pt.png" width="100%" alt="radar"></a>
  <a href="educacao/plataforma-de-estudos/"><img src="assets/estudos-pt.png" width="100%" alt="estudos"></a>
  <a href="varejo/pricing-olist/"><img src="assets/preco-pt.png" width="100%" alt="preco"></a>
  <a href="varejo/gestao-estoque-varejo/"><img src="assets/ruptura-pt.png" width="100%" alt="ruptura"></a>
  <a href="varejo/thelook-bigquery-ml/"><img src="assets/clientes-pt.png" width="100%" alt="clientes"></a>
  <a href="operacoes/dimensionamento-equipe/"><img src="assets/atendentes-pt.png" width="100%" alt="atendentes"></a>
  <a href="futebol-analytics/eficiencia-dea/"><img src="assets/dea-pt.png" width="100%" alt="dea"></a>
  <a href="setor-publico/votacao-camara-kmeans/"><img src="assets/camara-pt.png" width="100%" alt="camara"></a>
</p>

**Painel que se atualiza todo dia:** [Radar de Tendências](https://safsalles.github.io/trendzord/)

**Jogo no ar:** [Plataforma de Estudos Gamificada](https://safsalles.github.io/torre-concurso-iff/)

**Painéis ao vivo no Tableau:** [Fim da 6x1](https://public.tableau.com/app/profile/sergio.salles/viz/VascoPoltica-Quantocustaofimdaescala6x1/Setores) · [Open to buy](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMercados-Quantocompraropentobuy/Resumo) · [Preço](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMercados-Preoereceitanoe-commerce/Incio) · [Clientes](https://public.tableau.com/app/profile/sergio.salles/viz/VascoModa-Clientesrecompraedemanda/Incio) · [Jogadores](https://public.tableau.com/app/profile/sergio.salles/viz/VascoScout-EficinciadejogadoreseclubesDEA/Incio)

O pricing tem também um painel Power BI de 6 páginas.

## Método, ferramentas e utilidades

### Método de Formação de Grupos

| Projeto | O que faz | Tecnologias | Dados |
| --- | --- | --- | --- |
| [Método de Formação de Grupos (memga)](metodo-formacao-grupos/) | O Método de Escolha Múltipla como pacote para Python ([PyPI](https://pypi.org/project/memga/)), R ([R-universe](https://safsalles.r-universe.dev/memga)) e MATLAB ([File Exchange](https://www.mathworks.com/matlabcentral/fileexchange/185196-memga-multiple-choice-method-for-selecting-sets-of-alternatives)), com duas regras de nota, busca exaustiva e algoritmo genético, dois exemplos fictícios e [DOI](https://doi.org/10.5281/zenodo.24062574) | Python, R, MATLAB, algoritmo genético | Exemplos fictícios |

### Auxiliar

| Projeto | O que faz | Tecnologias | Dados |
| --- | --- | --- | --- |
| [Identidade visual dos painéis](auxiliar/marca-vasco/) | Sistema de marca das empresas fictícias usadas nos painéis: logo, banner, cores e tema do Power BI gerados por script a partir do ramo e do símbolo | Python, Pillow, Power BI (tema), pytest | Fictício |

### Qualidade de vida

| Projeto | O que faz | Tecnologias | Dados |
| --- | --- | --- | --- |
| [Buscador de vagas](qualidade-de-vida/job-finder/) | Programa de duplo clique para Windows (sem instalar Python) que busca vagas em 8 fontes (LinkedIn, Gupy, Glassdoor, InfoJobs, Vagas.com, Remotar, Sólides e GeekHunter); cada pessoa configura cargos e filtros por modelo (remoto, híbrido, presencial) e vê as vagas numa página local, com histórico de candidaturas | Python, Playwright, PyInstaller, pytest | Vagas reais, uso pessoal |
| [Monitor de passagens e milhas](qualidade-de-vida/monitor-passagens/) | Acompanha todo dia o preço da viagem que você configura (destinos, datas, passageiros, bagagem e escala mínima), inclusive com volta de outra cidade; guarda o histórico, avisa quando o preço cai ou aparece promoção de milhas e compara dinheiro e milhas; tem interface no navegador que guarda cada consulta para rever no dia seguinte | Python, SerpApi, Streamlit, pytest, Agendador do Windows | Preços reais, viagem de exemplo |
| [Gerador de currículos em 3 idiomas](qualidade-de-vida/gerador-curriculos/) | Gera currículos em PDF em 3 idiomas e versões por área a partir de uma base única da minha carreira, com validação e conferência automática | Python, YAML, python-docx, pytest | Dados pessoais |
