# Job Finder para todos: design

Data: 2026-11-17

## Intenção e por quê

Hoje o `job-finder` é um bot pessoal do Sérgio: filtros, categorias, notas de empresas e cidades fixos no código, envio por Gmail e agendamento por `.bat`. O objetivo é que outra pessoa use sem instalar Python e sem ninguém pagar hospedagem. A primeira usuária é a Giulia (designer, busca vagas de um jeito parecido com o do Sérgio). Depois, quem receber o programa.

## Objetivos

- Um programa de duplo clique para Windows (`.exe`), sem instalar nada.
- Cada pessoa configura o que busca dentro do programa.
- A busca é dividida em três modelos: **Remoto, Híbrido, Presencial**. Cada um pode ser ligado ou desligado.
- Cada modelo tem a sua própria configuração, incluindo a **lista de cargos** (ex.: "assistente administrativo" aceito no remoto, não no presencial em Campos nem no híbrido no RJ).
- Resultado dentro do programa, sem e-mail.

## Não objetivos

- Hospedagem, servidor ou conta de usuário.
- Mac e Linux na primeira versão.
- Fontes de futebol, filtros de PcD/minorias e regras de engenharia de dados: ficam só na configuração pessoal do Sérgio, fora do programa.
- Agendamento automático (primeira versão tem botão "Atualizar").
- Múltiplos perfis de busca por pessoa (decidido: a divisão é por modelo, não por perfil).

## Anti-objetivos (seria fracasso mesmo funcionando)

- A pessoa precisar editar arquivo de texto, YAML ou código.
- Dados dela saírem do computador dela.
- O motor do Sérgio quebrar: o uso pessoal dele deve continuar funcionando com a mesma configuração, agora como um perfil.

## Abordagens consideradas

- **A. `.exe` local (escolhida pelo Sérgio).** Roda no PC da pessoa; custo zero; IP residencial bloqueia menos; sem dados em servidor. Contras: só Windows, aviso de antivírus por falta de assinatura, arquivo grande (Playwright/Chromium), atualização por reenvio.
- B. GitHub Actions + Pages. Qualquer aparelho, mas exige conta GitHub, IPs de servidor são bloqueados por LinkedIn/Glassdoor e a página é pública.
- C. Site sem servidor. Inviável: o navegador bloqueia a leitura direta das fontes.

## Design

**Perfil de busca** (arquivo JSON na pasta de dados do usuário, editado só pela interface):

- `ferramentas`: lista usada para a afinidade (hoje vem de `competencias.yaml`).
- `empresas_evitar`, e notas de empresas opcionais.
- `remoto`, `hibrido`, `presencial`, cada um com: `ativo`, `cargos` (lista própria), `palavras_excluir`, e campos específicos:
  - remoto: aceita vaga que exige residência em outro país (sim/não);
  - híbrido: `cidades`, `max_dias_escritorio`;
  - presencial: `cidades`.

**Tela de perfil** (primeira abertura, editável depois): os três blocos acima mais ferramentas e empresas a evitar. Um assistente simples sugere cargos a partir de uma palavra ("designer").

**Tela de resultados:** abas Remoto / Híbrido / Presencial, botão "Atualizar", e os botões já existentes "Já me candidatei", "Descartar" e "Nunca mais essa empresa", gravados em arquivo local (substituem a leitura de respostas por IMAP).

**Motor:** reaproveita `fontes/`, `afinidade.py` e a lógica de duplicadas. `classificacao.py` deixa de ter categorias fixas: classifica a vaga pelo modelo (remoto/híbrido/presencial) e confere o título contra a lista de cargos daquele modelo. A regra "híbrido no RJ até 2 dias" vira `max_dias_escritorio`; o "Perto de casa" vira o bloco Presencial com cidades à escolha.

**Primeira versão, fontes:** LinkedIn (busca pública, sem login), Gupy, Glassdoor, InfoJobs, Vagas.com, Remotar. As de futebol e a Jobs In Football ficam fora.

**Empacotamento:** PyInstaller (ou equivalente) gerando um `.exe`; o Chromium do Playwright vai junto ou é baixado na primeira execução (decisão do construtor, avaliando tamanho e confiabilidade).

## Decisões do Sérgio

- Abordagem A (`.exe` local).
- Divisão por modelo, com cargos próprios por modelo, sem perfis múltiplos.
- Primeira usuária: Giulia (designer).

## Calls minhas (conferir)

- Sem e-mail e sem agendamento na primeira versão.
- Só Windows.
- Conjunto reduzido de fontes (acima).
- Interface como página local aberta pelo `.exe` (ou janela simples), a critério do construtor.
- O perfil pessoal do Sérgio vira o primeiro perfil carregado pelo motor novo, para provar que nada se perdeu.

## Deixado ao construtor

Biblioteca de interface, formato exato do arquivo de perfil, como o assistente sugere cargos, estratégia do Chromium e como lidar com o aviso do antivírus.
