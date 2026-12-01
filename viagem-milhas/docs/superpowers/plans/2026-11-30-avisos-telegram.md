# Avisos no Telegram — plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Mandar no Telegram, a partir da nuvem, só os avisos acionáveis sobre a passagem e as promoções de milhas.

**Architecture:** Um repositório **privado** guarda `config.toml`, `data/` e o fluxo do GitHub Actions; o fluxo baixa o código do repositório público, copia config e dados para dentro dele, roda `python -m verificador.cloud` e grava `data/` de volta no privado. O verificador local sincroniza com o privado.

**Tech Stack:** Python (stdlib, requests, feedparser), pytest, GitHub Actions, Telegram Bot API.

**Spec:** `docs/superpowers/specs/2026-11-30-avisos-telegram-design.md`

## Global Constraints
- Segredos `SERPAPI_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`: digitados pela pessoa nas configurações do repositório; nunca em arquivo, log, mensagem de erro ou conversa.
- Nenhum dado da viagem no repositório público.
- Sem novidade, sem mensagem (exceto o resumo semanal).
- Uma coleta por dia.
- Textos em português; dinheiro com `format_brl`.
- Testes: `.venv/Scripts/python.exe -m pytest -q`, sem rede.
- Commit local ao fim de cada tarefa só se a pessoa autorizar; publicar sempre pergunta antes. Há mudanças não commitadas (painel, histórico de milhas): fazem parte da base.

## Review Focus
1. Telegram fora do ar ou token errado: não derruba a coleta, não vaza o token, a promoção continua pendente (Tarefas 1 e 3).
2. Texto com "transferência com 100% de bônus" ou "até 80% de desconto em hotéis": não vira promoção de compra (Tarefa 2).
3. Rodar duas vezes no mesmo dia: nenhuma mensagem repetida (Tarefa 3).
4. Sem preço base ou sem quantidade de milhas anotada: avisa a promoção e diz o que falta, sem inventar conta (Tarefas 2 e 3).
5. Sincronização sobrescrevendo dado do outro lado: cada arquivo tem um só dono (Tarefa 4).

---

### Task 1: Envio pelo Telegram
**Files:** Create `src/verificador/telegram.py`; Test `tests/test_telegram.py`
**Interfaces:** Produces `send(token: str, chat_id: str, text: str, post=requests.post) -> bool`

- [ ] Testes: `test_send_posts_to_the_bot_api` (URL `https://api.telegram.org/bot<token>/sendMessage`, `json={"chat_id": chat_id, "text": text}`, `timeout` presente, retorna `True`); `test_http_error_or_exception_returns_false_without_leaking_token` (status 401 e `ConnectionError` → `False`; `capsys` não contém o token); `test_long_text_is_cut_to_4096` (`len(enviado) == 4096`).
- [ ] Rodar: falha por módulo inexistente.
- [ ] Implementar; em falha, imprimir só o código de status ou o nome da exceção.
- [ ] Rodar: passa.

### Task 2: Detector de promoção em % e estimativa
**Files:** Create `src/verificador/percent_promos.py`; Test `tests/test_percent_promos.py`
**Interfaces:**
- Consumes: entradas `{"title","summary","link"}` de `promos.fetch_feed`; linhas de `programas.load_price_history`.
- Produces: `PercentPromo(program: str, kind: str, percent: float, title: str, link: str)` (`kind` ∈ `"desconto"`, `"bônus"`); `find_percent_promos(entries: list[dict], programs: list[str]) -> list[PercentPromo]`; `base_price(rows: list[dict], program: str, today: str, days: int = 90) -> float | None`; `estimate(base: float, promo: PercentPromo) -> float`; `last_miles(other_sources_csv: str, program: str) -> tuple[int, str] | None` (milhas, data).

- [ ] Testes de detecção: "Flying Blue: compre milhas com 45% de desconto" → (`flying blue`, `desconto`, 45.0); "Smiles: compra de milhas com até 300% de bônus" → (`smiles`, `bônus`, 300.0); vários percentuais → o maior; sem retorno para "Livelo: transfira pontos para a TAP com 100% de bônus", "Smiles: 80% de desconto em hotéis" e programa fora da lista.
- [ ] Regra: programa e `compr` (compra/compre/comprar) no **título**; `%` seguido de `de desconto|de bônus` no título ou resumo; título com `transf` é ignorado.
- [ ] Testes de conta: `base_price` devolve o maior valor dentro de 90 dias (179.65 entre 179.65 e 93.43), ignora linha de 100 dias atrás, `None` sem linhas; `estimate(179.65, desconto 45) == approx(98.8075)`; `estimate(80, bônus 100) == 40`; `last_miles` pega a linha mais recente com `miles` preenchido, `None` se arquivo não existe.
- [ ] Rodar falhando, implementar, rodar passando.

### Task 3: Rotina da nuvem e regras de aviso
**Files:** Create `src/verificador/cloud.py`; Test `tests/test_cloud.py`
**Interfaces:**
- Consumes: `run_daily.run(cfg, api_key, today, fetch, notify_fn, feed_fn, source)`, `telegram.send`, Tarefa 2, `history.latest_ok`, `calculator.estimated_bag_cost`.
- Produces: `run_cloud(cfg, api_key: str, today: str, send_fn: Callable[[str], bool], fetch=fetch_offers, feed_fn=fetch_feed) -> int`; `main(argv: list[str] | None = None) -> int` (`--test` manda só "Verificador: teste de aviso" e não coleta). Estado em `<pasta do history>/cloud_state.json`: `sent_promos`, `summary_week`, `failure_notified`.

- [ ] Repasse do `run`: mensagens com título `"Verificador: preço da passagem"` e `"Promoção de milhas"` vão para `send_fn`; títulos de falha e "nenhuma oferta" não.
- [ ] Testes de promoção: com preço base e milhas, o texto contém milheiro estimado, custo das milhas, dinheiro (último ok + malas), data das milhas e "Compensa" ou "Não compensa"; quando compensa contém "precisa de login"; sem base ou sem milhas contém "falta"; `send_fn` devolvendo `False` → link não entra em `sent_promos`, retorno 1; segunda execução com envio ok → nenhuma mensagem nova.
- [ ] Testes do resumo: enviado na primeira execução de cada semana ISO (inclusive terça, se segunda falhou), uma vez só; contém melhor preço atual, variação contra o ok de 7 dias antes ou mais antigo (omitida se não houver) e quantidade de promoções vistas.
- [ ] Testes de falha: `error` só hoje → nada; ontem e hoje → uma mensagem; terceiro dia → nenhuma nova; um `ok` zera a marca.
- [ ] Teste: rodar duas vezes no mesmo dia → segunda não envia nada.
- [ ] `main`: sem `TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID`/`SERPAPI_KEY` imprime o nome da variável que falta e retorna 1.
- [ ] Rodar falhando, implementar, rodar a suíte inteira passando.

### Task 4: Sincronização local
**Files:** Create `src/verificador/sync.py`, `scripts/sync.ps1`; Modify `scripts/app.ps1`; Test `tests/test_sync.py`
**Interfaces:** Produces `pull(private_dir: str, project_dir: str) -> list[str]` e `push_files(project_dir: str, private_dir: str) -> list[str]` (nomes copiados). Donos: nuvem = `data/history.csv`, `data/snapshots/`, `data/seen_promos.json`, `data/cloud_state.json`; local = `config.toml`, `data/milhas_programas.csv`, `data/milhas_historico.csv`, `data/outras_fontes.csv`.

- [ ] Testes: `pull` copia só os da nuvem e não toca nos locais; `push_files` o inverso; arquivo ausente na origem não apaga o do destino.
- [ ] Implementar; `sync.ps1` faz `git pull`, `pull`, `push_files`, commit e `git push` na pasta `..\verificador-privado` (se não existir, sai em silêncio). `app.ps1` chama `sync.ps1` ao abrir; falha de rede só avisa e abre a interface.
- [ ] Rodar a suíte passando.

### Task 5: Fluxo do GitHub e documentação
**Files:** Create `cloud/verificador.yml` (modelo), `cloud/README.md`; Modify `README.md`, `README.en.md`
**Interfaces:** Consumes `python -m verificador.cloud [--test]`.

- [ ] Modelo: `schedule: cron "0 11 * * *"` (08:00 de Brasília; o GitHub pode atrasar) e `workflow_dispatch` com entrada booleana `test`; `permissions: contents: write`; checkout do privado e de `safsalles/portfolio-ds` em `code/`; Python 3.12; `pip install -r code/viagem-milhas/requirements.txt`; copiar `config.toml` e `data/`; rodar com `PYTHONPATH=src` e os três segredos em `env`; copiar `data/` de volta e commitar **mesmo se a execução falhar** (`if: always()`), só quando houver mudança.
- [ ] Guia: criar o bot no BotFather, descobrir o chat id, criar o repositório privado, cadastrar os três segredos, rodar o teste.
- [ ] Conferir: `grep` no diff por token/chave/dado pessoal vazio; suíte passando.

### Task 6: Ligar de verdade (com a pessoa)
- [ ] Perguntar e publicar o código no `portfolio-ds` (fluxo de clone limpo).
- [ ] Perguntar e criar o repositório privado; subir `config.toml`, `data/`, o fluxo.
- [ ] A pessoa cria o bot e cadastra os segredos.
- [ ] Rodar o fluxo com `test` e a pessoa confirma a mensagem no celular; rodar sem `test` e conferir o commit de `data/`.
- [ ] Perguntar e desligar a tarefa local `VerificadorPassagens`.
