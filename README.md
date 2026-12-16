# portfolio-ds

*Leia em: [English](README.en.md)*

Analista de dados com mestrado, focado em varejo, operações e decisão com dados. Cada projeto parte de uma pergunta de negócio e termina em uma resposta que você confere: um script refaz tudo do zero e os testes conferem os números dos READMEs.

[![Testes](https://github.com/safsalles/portfolio-ds/actions/workflows/testes.yml/badge.svg)](https://github.com/safsalles/portfolio-ds/actions/workflows/testes.yml)

## Comece por aqui

| Projeto | A pergunta | A resposta | Dados |
| --- | --- | --- | --- |
| [Preço e receita no e-commerce](varejo/pricing-olist/) | Quais categorias perdem vendas se o preço subir, e quais dispensam promoção? | Elasticidade de 28 categorias, com intervalo de confiança, e a lista de produtos prioritários | Real (Olist) |
| [Ruptura e venda perdida no varejo](varejo/gestao-estoque-varejo/) | O que está faltando nas lojas, quanto isso custa e quem resolve? | Cada ruptura vira uma causa com área responsável e transferência sugerida entre lojas | Vendas reais, estoque simulado |
| [Quantos atendentes contratar](operacoes/dimensionamento-equipe/) | Quantas pessoas escalar em cada hora para atender as chamadas? | Previsão de demanda sobre 2 milhões de chamadas e dimensionamento por Erlang C (fila de espera), com simulador | Chamadas reais, equipe fictícia |

*Cada projeto abre com a pergunta e a resposta em uma página. A coluna "Dados" de cada tabela diz o que é real e o que é fictício.*

## Projetos

### Varejo

| Projeto | O que faz | Tecnologias | Dados |
| --- | --- | --- | --- |
| [Preço e receita no e-commerce](varejo/pricing-olist/) | Com os dados públicos da Olist, mostra onde está a receita (região, curva ABC), estima a elasticidade-preço de 28 categorias, separa as que pedem vigilância de preço das que dispensam promoção e lista os produtos prioritários; painel Power BI de 6 páginas, também no [Tableau Public](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMercados-Preoereceitanoe-commerce/Incio) ([inglês](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMarkets-Pricingandrevenueine-commerce/Home)), e uma previsão de demanda com resultado negativo declarado | Power BI, Power Query (M), DAX, Tableau, Python, pandas, pytest | Real (Olist) |
| [Fotos de produtos pelo código de barras](varejo/fotos-por-codigo-de-barras/) | Para varejo, e-commerce e apps de CRM: parte de uma base com códigos de barras, procura a foto de cada produto na internet, dá um grau de confiança e separa o que precisa de revisão; testado em amostras de supermercado, cosméticos e remédios, com os acertos e os limites publicados | Python, API de busca de imagens (Serper), pytest | Amostras reais |
| [Ruptura e venda perdida no varejo](varejo/gestao-estoque-varejo/) | Mostra o que falta nas lojas hoje, quanto isso custa em venda perdida e onde o estoque está fora do lugar; cada ruptura vira uma causa com área responsável, com transferências sugeridas entre lojas; painel de 9 páginas em Power BI e Tableau sobre vendas reais do M5 (Walmart) e estoque simulado | Python, numpy, Power BI, DAX, Tableau, pytest | Vendas reais, estoque simulado |
| [Quanto comprar: open to buy](varejo/open-to-buy/) | Prevê a demanda de 7 departamentos, estima a elasticidade-preço e calcula quanto comprar por mês, com cenários de preço; testa machine learning contra um método simples, que errou menos, e refaz a escolha todo mês com alerta de erro; painel de cinco páginas em Power BI e no [Tableau Public](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMercados-Quantocompraropentobuy/Resumo) ([inglês](https://public.tableau.com/app/profile/sergio.salles/viz/VascoMarkets-Howmuchtobuyopentobuy/Summary)) | Python, pandas, scikit-learn, séries temporais, Power BI, DAX, Tableau, pytest | Vendas e preços reais (M5, Walmart); estoque, custo e pedidos simulados |
| [Clientes e demanda com SQL e BigQuery ML](varejo/thelook-bigquery-ml/) | Só com SQL no BigQuery, separa os clientes de uma loja online em 4 segmentos RFM (k-means), aponta quem tem mais chance de comprar de novo em 90 dias (logística contra árvores com boosting, avaliadas por lift) e prevê a receita semanal por categoria (ARIMA_PLUS) contra um modelo ingênuo; [painel no Tableau Public](https://public.tableau.com/app/profile/sergio.salles/viz/VascoModa-Clientesrecompraedemanda/Incio) ([inglês](https://public.tableau.com/app/profile/sergio.salles/viz/VascoFashion-Customersrepurchaseanddemand/Home)) de cinco páginas gerado por script | SQL, BigQuery ML, Python, Tableau, pytest | Sintético (thelook, Google) |

### Operações e logística

| Projeto | O que faz | Tecnologias | Dados |
| --- | --- | --- | --- |
| [Quantos atendentes contratar](operacoes/dimensionamento-equipe/) | Workforce Management: agrega 2 milhões de chamadas do NYC 311 por hora, prevê a demanda, calcula quantas pessoas atender (Erlang C), simula a fila com distribuições à escolha, ajustadas a tempos reais de atendimento (base do Technion), em um app que mostra o efeito de contratar ou demitir. Equipe e premissas fictícias | Python, PySpark, Databricks, séries temporais, Erlang C, simulação, Streamlit, pytest | Chamadas reais, equipe fictícia |

### Futebol Analytics

| Projeto | O que faz | Tecnologias | Dados |
| --- | --- | --- | --- |
| [Escalação e contratações ideais](futebol-analytics/escalacao-e-contratacoes/) | Escalação (MEM-GA) e contratações (GA-MEM) com dados do Brasileirão 2017, a partir da minha dissertação de mestrado, usando o mem-ga | Python, NumPy, algoritmo genético | Real (Brasileirão 2017) |
| [Jogadores eficientes e baratos](futebol-analytics/eficiencia-dea/) | Mede a eficiência de 739 jogadores das Séries A e B de 2026 por posição, com pesos definidos por AHP, compara seis métodos e lista jogadores eficientes e baratos; revisita um artigo meu de 2018; painel no Power BI e no [Tableau Public](https://public.tableau.com/app/profile/sergio.salles/viz/VascoScout-EficinciadejogadoreseclubesDEA/Incio) ([inglês](https://public.tableau.com/app/profile/sergio.salles/viz/VascoScout-PlayerandclubefficiencyDEA/Home)) | Python, DEA, AHP, TOPSIS, programação linear (SciPy), Matplotlib, Power BI, Tableau | Real (Séries A e B 2026) |

### Setor público

| Projeto | O que faz | Tecnologias | Dados |
| --- | --- | --- | --- |
| [Como a Câmara realmente vota](setor-publico/votacao-camara-kmeans/) | Refaz o artigo do ENMC 2019: agrupa 498 deputados por 195 votações de 2016 e mostra que o voto se divide em 2 blocos, não em 25 partidos; árvore de decisão aponta a PEC 241 como votação-chave | Python, scikit-learn, k-means, árvore de decisão | Real (votações de 2016) |
| [Quanto custa o fim da escala 6x1](setor-publico/escala-5x2-folha/) | Mede quanto a folha sobe com a jornada de 44h para 40h (EC 141/2026), por setor, ramo, porte e estado, a partir de microdados da RAIS, do CAGED e da PNAD Contínua; confere com estudos do Ipea, Dieese, Unicamp e CNI. Painéis em Tableau e Power BI com simulador para a empresa | Python, pandas, microdados públicos, Tableau, Power BI, pytest | Dados públicos reais, marca fictícia |

### Método de Formação de Grupos

| Projeto | O que faz | Tecnologias | Dados |
| --- | --- | --- | --- |
| [Método de Formação de Grupos (memga)](metodo-formacao-grupos/) | O Método de Escolha Múltipla como pacote para Python ([PyPI](https://pypi.org/project/memga/)), R ([R-universe](https://safsalles.r-universe.dev/memga)) e MATLAB ([File Exchange](https://www.mathworks.com/matlabcentral/fileexchange/185196-memga-multiple-choice-method-for-selecting-sets-of-alternatives)), com duas regras de nota, busca exaustiva e algoritmo genético, dois exemplos fictícios e [DOI](https://doi.org/10.5281/zenodo.24062574) | Python, R, MATLAB, algoritmo genético | Exemplos fictícios |

## Outros projetos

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
