# Plataforma de Estudos Gamificada

*Leia em: [English](README.en.md)*

**Como manter alguém estudando um edital longo até o dia da prova?** A Plataforma de Estudos Gamificada transforma o conteúdo de um concurso numa torre: cada andar é uma matéria, cada janela é um assunto, e a prova fica no topo. A pessoa lê, pratica, revisa na data certa e vê o próprio avanço subir.

**[Abrir o jogo](https://safsalles.github.io/torre-concurso-iff/)** · **[Ver o código](https://github.com/safsalles/torre-concurso-iff)**

> O projeto está no ar com o nome **Torre do concurso**, feito para um concurso público real, e tem repositório próprio. Esta página só o apresenta.

![Tela inicial: a torre com as matérias à esquerda e o menu de estudo à direita](docs/inicio-pt.png)

*Os prints usam um progresso de exemplo e nomes genéricos de cargo.*

## O conteúdo

| O que tem | Quanto |
| --- | --- |
| Assuntos do edital | 136 |
| Questões comentadas | 1.556 |
| Dessas, vindas de provas anteriores da mesma banca | 462, de 21 provas |
| Leituras com checagem no fim | 124 |

Toda questão explica por que cada uma das 5 alternativas está certa ou errada e mostra se é de prova anterior ou inédita.

## Errar também ensina

A correção não diz só qual era a certa: explica o erro que a pessoa cometeu, resume a regra em palavras simples e leva de volta ao trecho da leitura.

![Correção de uma questão: a alternativa marcada, a certa e o motivo de cada uma](docs/correcao-pt.png)

## O que faz a pessoa voltar

- **Revisão espaçada:** cada leitura volta depois de 1, 3, 7, 15, 30 e 60 dias. Quem erra a checagem recomeça do primeiro intervalo.
- **Avanço visível:** a janela muda de cor conforme o assunto é lido, praticado e dominado, e o personagem sobe a torre junto.
- **Dominar exige tempo:** não basta acertar no mesmo dia. São 3 questões diferentes certas em cada assunto e uma revisão aprovada pelo menos 7 dias depois da leitura.
- **Três dificuldades:** de 5 minutos por questão e 4 erros permitidos até 3 minutos e meio e nenhum erro.
- **Prova completa:** simulado de 60 questões, com 15 de Português, 15 de Legislação e 30 específicas.

![Estudo por assunto: o que revisar hoje e a situação de cada assunto](docs/por_assunto-pt.png)

## Como funciona por dentro

- **Site estático**, em JavaScript puro, publicado no GitHub Pages. Funciona no celular e no computador.
- **Regras separadas da tela:** partida, pontos, revisão e sincronização ficam em arquivos próprios, sem depender da interface.
- **Sem cadastro:** o progresso fica no navegador. Quem quiser usar mais de um aparelho cola uma chave pessoal, e a sincronização passa pelo Supabase, sem nome nem e-mail.
- **Junção sem perda:** se os dois aparelhos avançaram separados, fica o melhor de cada um.

## Limites

- O conteúdo é de um edital só. Para outro concurso, a estrutura serve, mas as questões e leituras precisam ser refeitas.
- As questões inéditas e as leituras foram escritas com apoio de inteligência artificial e revisadas. Ainda pode haver erro, por isso cada questão tem o botão **Contestar**, que a tira da conta.
- Algumas questões de provas anteriores foram adaptadas, e a adaptação aparece na própria questão.
- Não há medição de resultado: o projeto não mostra que quem joga vai melhor na prova.
- É um projeto pessoal de estudo, sem vínculo com o órgão do concurso nem com a banca.

**Tecnologias:** JavaScript, HTML, CSS, Canvas, Supabase (PostgreSQL), GitHub Pages.
