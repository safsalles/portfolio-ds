# portfolio-ds

*Read in: [Português](README.md)*

A portfolio of new and older projects that apply Data Science and automation techniques to solve problems.

## Projects

| Project | What it does | Technologies |
| --- | --- | --- |
| [Job Finder](job-finder/README.en.md) | Searches 8 sources every day (Remotar, Gupy, LinkedIn, Glassdoor, InfoJobs, Vagas.com, football data companies and Jobs In Football), sorts jobs by category (data, BI, AI automation, supply and revenue, administrative, football) and emails them with football and favorite companies first, résumé affinity and new jobs flagged, without repeating jobs already answered or closed; also has a double-click app (`.exe`, no Python needed) where anyone sets job titles and filters per work model (remote, hybrid, on-site) and sees the jobs on a local page | Python, Playwright, APIs, SMTP, pytest |
| [mem-ga](mem-ga/README.en.md) | The Multiple Choice Method as a package for Python ([PyPI](https://pypi.org/project/memga/)), R ([R-universe](https://safsalles.r-universe.dev/memga)) and MATLAB ([File Exchange](https://www.mathworks.com/matlabcentral/fileexchange/185196-memga-multiple-choice-method-for-selecting-sets-of-alternatives)), with two scoring rules, exhaustive search and a genetic algorithm, two fictional examples and a [DOI](https://doi.org/10.5281/zenodo.24062574) | Python, R, MATLAB, genetic algorithm |
| [football-analytics](football-analytics/README.en.md) | Lineup (MEM-GA) and signings (GA-MEM) with 2017 Brazilian Championship data, from my master's dissertation, using mem-ga | Python, NumPy, genetic algorithm |
| [Résumé Generator](gerador-curriculos/README.en.md) | Generates PDF résumés in 3 languages and role-specific versions from a single database of my career, with validation and automatic checks | Python, YAML, python-docx, pytest, Claude Code |
