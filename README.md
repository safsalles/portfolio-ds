# portfolio-ds

*Leia em: [English](README.en.md)*

Portfólio de projetos, novos e antigos, que aplicam técnicas de Data Science e automação para resolver problemas.

## Projetos

### Varejo

| Projeto | O que faz | Tecnologias |
| --- | --- | --- |
| [Preço e receita no e-commerce](varejo/pricing-olist/) | Com os dados públicos da Olist, mostra onde está a receita (região, curva ABC), estima a elasticidade-preço de 28 categorias, separa as que pedem vigilância de preço das que dispensam promoção e lista os produtos prioritários; painel Power BI de 6 páginas e uma previsão de demanda com resultado negativo declarado | Power BI, Power Query (M), DAX, Python, pandas, pytest |
| [Fotos de produtos pelo código de barras](varejo/fotos-por-codigo-de-barras/) | Para varejo, e-commerce e apps de CRM: parte de uma base com códigos de barras, procura a foto de cada produto na internet, dá um grau de confiança e separa o que precisa de revisão; testado em amostras de supermercado, cosméticos e remédios, com os acertos e os limites publicados | Python, API de busca de imagens (Serper), pytest, Claude Code |
| [Ruptura e venda perdida no varejo](varejo/gestao-estoque-varejo/) | Mostra o que falta nas lojas hoje, quanto isso custa em venda perdida e onde o estoque está fora do lugar; cada ruptura vira uma causa com área responsável, com transferências sugeridas entre lojas; painel Power BI de 9 páginas sobre vendas reais do M5 (Walmart) e estoque simulado | Python, numpy, Power BI, DAX, pytest |

### Operações e logística

| Projeto | O que faz | Tecnologias |
| --- | --- | --- |
| [Quantos atendentes contratar](operacoes/dimensionamento-equipe/) | Workforce Management: agrega 2 milhões de chamadas do NYC 311 por hora, prevê a demanda, calcula quantas pessoas atender (Erlang C), simula a fila com distribuições à escolha, ajustadas a tempos reais de atendimento (base do Technion), em um app que mostra o efeito de contratar ou demitir. Equipe e premissas fictícias | Python, PySpark, Databricks, séries temporais, Erlang C, simulação, Streamlit, pytest, Claude Code |

### Futebol Analytics

| Projeto | O que faz | Tecnologias |
| --- | --- | --- |
| [Escalação e contratações ideais](futebol-analytics/escalacao-e-contratacoes/) | Escalação (MEM-GA) e contratações (GA-MEM) com dados do Brasileirão 2017, a partir da minha dissertação de mestrado, usando o mem-ga | Python, NumPy, algoritmo genético |
| [Jogadores eficientes e baratos](futebol-analytics/eficiencia-dea/) | Mede a eficiência de 739 jogadores das Séries A e B de 2026 por posição, com pesos definidos por AHP, compara seis métodos e lista jogadores eficientes e baratos; revisita um artigo meu de 2018 | Python, DEA, AHP, TOPSIS, programação linear (SciPy), Matplotlib |

### Setor público

| Projeto | O que faz | Tecnologias |
| --- | --- | --- |
| [Como a Câmara realmente vota](setor-publico/votacao-camara-kmeans/) | Refaz o artigo do ENMC 2019: agrupa 498 deputados por 195 votações de 2016 e mostra que o voto se divide em 2 blocos, não em 25 partidos; árvore de decisão aponta a PEC 241 como votação-chave | Python, scikit-learn, k-means, árvore de decisão |

### Método de Formação de Grupos

| Projeto | O que faz | Tecnologias |
| --- | --- | --- |
| [Método de Formação de Grupos (memga)](metodo-formacao-grupos/) | O Método de Escolha Múltipla como pacote para Python ([PyPI](https://pypi.org/project/memga/)), R ([R-universe](https://safsalles.r-universe.dev/memga)) e MATLAB ([File Exchange](https://www.mathworks.com/matlabcentral/fileexchange/185196-memga-multiple-choice-method-for-selecting-sets-of-alternatives)), com duas regras de nota, busca exaustiva e algoritmo genético, dois exemplos fictícios e [DOI](https://doi.org/10.5281/zenodo.24062574) | Python, R, MATLAB, algoritmo genético |

### Auxiliar

| Projeto | O que faz | Tecnologias |
| --- | --- | --- |
| [Identidade visual dos painéis](auxiliar/marca-vasco/) | Sistema de marca das empresas fictícias usadas nos painéis: logo, banner, cores e tema do Power BI gerados por script a partir do ramo e do símbolo | Python, Pillow, Power BI (tema), pytest |

### Qualidade de vida

| Projeto | O que faz | Tecnologias |
| --- | --- | --- |
| [Buscador de vagas](qualidade-de-vida/job-finder/) | Programa de duplo clique para Windows (sem instalar Python) que busca vagas em 8 fontes (LinkedIn, Gupy, Glassdoor, InfoJobs, Vagas.com, Remotar, Sólides e GeekHunter); cada pessoa configura cargos e filtros por modelo (remoto, híbrido, presencial) e vê as vagas numa página local, com histórico de candidaturas | Python, Playwright, PyInstaller, pytest |
| [Monitor de passagens e milhas](qualidade-de-vida/monitor-passagens/) | Acompanha todo dia o preço da viagem que você configura (destinos, datas, passageiros, bagagem e escala mínima), inclusive com volta de outra cidade; guarda o histórico, avisa quando o preço cai ou aparece promoção de milhas e compara dinheiro e milhas; tem interface no navegador que guarda cada consulta para rever no dia seguinte | Python, SerpApi, Streamlit, pytest, Agendador do Windows, Claude Code |
| [Gerador de currículos em 3 idiomas](qualidade-de-vida/gerador-curriculos/) | Gera currículos em PDF em 3 idiomas e versões por área a partir de uma base única da minha carreira, com validação e conferência automática | Python, YAML, python-docx, pytest, Claude Code |
