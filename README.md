# portfolio-ds

*Leia em: [English](README.en.md)*

Portfólio de projetos, novos e antigos, que aplicam técnicas de Data Science e automação para resolver problemas.

## Projetos

| Projeto | O que faz | Tecnologias |
| --- | --- | --- |
| [Job Finder](job-finder/) | Programa de duplo clique para Windows (sem instalar Python) que busca vagas em 8 fontes (LinkedIn, Gupy, Glassdoor, InfoJobs, Vagas.com, Remotar, Sólides e GeekHunter); cada pessoa configura cargos e filtros por modelo (remoto, híbrido, presencial) e vê as vagas numa página local, com histórico de candidaturas | Python, Playwright, PyInstaller, pytest |
| [mem-ga](mem-ga/) | O Método de Escolha Múltipla como pacote para Python ([PyPI](https://pypi.org/project/memga/)), R ([R-universe](https://safsalles.r-universe.dev/memga)) e MATLAB ([File Exchange](https://www.mathworks.com/matlabcentral/fileexchange/185196-memga-multiple-choice-method-for-selecting-sets-of-alternatives)), com duas regras de nota, busca exaustiva e algoritmo genético, dois exemplos fictícios e [DOI](https://doi.org/10.5281/zenodo.24062574) | Python, R, MATLAB, algoritmo genético |
| [football-analytics](football-analytics/) | Escalação (MEM-GA) e contratações (GA-MEM) com dados do Brasileirão 2017, a partir da minha dissertação de mestrado, usando o mem-ga | Python, NumPy, algoritmo genético |
| [Eficiência de Jogadores (DEA)](eficiencia-dea-brasileirao/) | Mede a eficiência de 739 jogadores das Séries A e B de 2026 por posição, com pesos definidos por AHP, compara seis métodos e lista jogadores eficientes e baratos; revisita um artigo meu de 2018 | Python, DEA, AHP, TOPSIS, programação linear (SciPy), Matplotlib |
| [Pricing e receita no e-commerce](pricing-olist/) | Com os dados públicos da Olist, mostra onde está a receita (região, curva ABC), estima a elasticidade-preço de 28 categorias, separa as que pedem vigilância de preço das que dispensam promoção e lista os produtos prioritários; painel Power BI de 6 páginas e uma previsão de demanda com resultado negativo declarado | Power BI, Power Query (M), DAX, Python, pandas, pytest |
| [Marca Vasco](marca-vasco/) | Sistema de marca das empresas fictícias usadas nos painéis: logo, banner, cores e tema do Power BI gerados por script a partir do ramo e do símbolo | Python, Pillow, Power BI (tema), pytest |
| [Gerador de Currículos](gerador-curriculos/) | Gera currículos em PDF em 3 idiomas e versões por área a partir de uma base única da minha carreira, com validação e conferência automática | Python, YAML, python-docx, pytest, Claude Code |
