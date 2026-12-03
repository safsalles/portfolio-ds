# Buscador de vagas

*Leia em: [English](README.en.md)*

Um programa para Windows que busca vagas de emprego em vários sites e mostra o resultado numa página aberta no próprio computador. Não precisa instalar Python, criar conta nem pagar hospedagem: a pessoa dá dois cliques no `JobFinder.exe`, diz o que procura e aperta **Atualizar**.

## Como funciona

- **Três modelos de trabalho, cada um com a sua configuração:** Remoto, Híbrido e Presencial. Cada um tem a própria lista de cargos, palavras a evitar e, quando faz sentido, cidades e o máximo de dias no escritório (híbrido). Dá para ligar só os que interessam.
- **Resultados em abas**, com o selo 🆕 nas vagas novas e os botões "Já me candidatei", "Descartar" e "Nunca mais essa empresa". A aba **Candidaturas** guarda o histórico.
- **Os dados ficam no computador da pessoa**, em `%APPDATA%\JobFinder` (perfil, última busca e o que ela marcou). Nada vai para servidor.
- **Fontes:** LinkedIn (sem login), Gupy, Glassdoor, InfoJobs, Vagas.com, Remotar, Sólides e GeekHunter (este puxa para tecnologia e pode vir vazio em outras áreas). Se uma fonte não responde ou não traz nada, a tela avisa e as outras seguem. Cidades digitadas são buscadas na Gupy, no LinkedIn e no GeekHunter.
- **Filtros:** o cargo precisa ter todas as palavras no título (aceita plural); vagas encerradas saem (Gupy e LinkedIn ainda listam as fechadas); a mesma vaga repetida com outro número no título (`[Job-123]`, `REF#123`) conta uma vez; vagas sem modelo informado têm a descrição lida para descobrir se são remotas, híbridas ou presenciais; e, no híbrido, dá para ligar "descartar vagas que não dizem quantos dias no escritório". Um quadro mostra por que algumas vagas ficaram de fora.
- **Sugestões:** ao digitar um cargo, o programa sugere termos parecidos.

## Limites

- Só Windows; o antivírus pode avisar porque o `.exe` não é assinado.
- Não envia e-mail nem roda sozinho: o botão **Atualizar** faz a busca na hora.
- O Chromium vai junto (algumas fontes precisam), então a pasta é grande.
- Sites mudam: se uma fonte muda o layout ou a API, ela para de trazer vagas até o código ser atualizado. As outras continuam.

## Como usar

Sem montar o `.exe` (precisa de Python):

```bash
pip install -r requirements.txt
playwright install chromium
python -m app.main
```

Para montar o `.exe`: `powershell ./build_exe.ps1`, dentro de `job-finder/`. O resultado é `dist/JobFinder/JobFinder.exe`; entregue a pasta `JobFinder` inteira.

`app/perfil_exemplo.json` mostra um perfil completo, como exemplo.

## Estrutura

| Pasta/arquivo | O que faz |
|---|---|
| `app/main.py` | Abre o servidor local e o navegador |
| `app/servidor.py` | Páginas e API da tela |
| `app/coleta.py` | Busca nas fontes, tira repetidas e encerradas |
| `app/filtro.py` | Aplica o perfil a cada vaga |
| `app/perfil.py`, `app/estado.py` | Perfil e o que a pessoa marcou |
| `app/local.py` | Leitura do modelo de trabalho e dos dias de escritório |
| `app/web/` | A página |
| `fontes/` | Um módulo por site de vagas |
| `tests/` | Testes |

Testes: `python -m pytest tests`.
