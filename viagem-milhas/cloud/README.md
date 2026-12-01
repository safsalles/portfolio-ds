# Avisos no Telegram (rodando no GitHub)

O verificador roda todo dia no GitHub Actions, com o computador desligado, e manda mensagem **só quando vale a pena olhar**:

- a passagem caiu o percentual configurado ou ficou abaixo do valor-alvo;
- um blog anunciou desconto ou bônus na **compra** de milhas de um dos seus programas (com a conta de se compensa);
- resumo semanal;
- a coleta falhou dois dias seguidos.

## Configurar (uma vez)

1. **Robô do Telegram:** no Telegram, fale com `@BotFather`, envie `/newbot`, escolha nome e usuário. Ele devolve um **token**. Não o cole em arquivo, conversa ou repositório.
2. **Chat id:** mande qualquer mensagem para o seu robô. Depois abra no navegador `https://api.telegram.org/bot<TOKEN>/getUpdates` e anote o número em `chat.id`.
3. **Repositório privado:** crie um repositório **privado** chamado `verificador-privado`, com:
   - `config.toml` (o seu);
   - a pasta `data/` (o seu histórico, se quiser levá-lo);
   - `.github/workflows/verificador.yml` (copie de `cloud/verificador.yml`).
4. **Segredos:** no repositório privado, em *Settings → Secrets and variables → Actions*, cadastre `SERPAPI_KEY`, `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID`.
5. **Teste:** aba *Actions → Verificador de voos → Run workflow*, marque **test**. A mensagem "Verificador: teste de aviso" deve chegar no celular.
6. Rode mais uma vez sem **test** e confira o commit "dados do dia".

## No computador

Clone o repositório privado **ao lado** da pasta do projeto (`..\verificador-privado`). Ao abrir a interface, `scripts\sync.ps1` baixa o histórico gravado na nuvem e envia a sua configuração e as anotações de milhas. O que você salvar com a interface aberta é enviado na próxima abertura (ou rodando `scripts\sync.ps1`).

Cada arquivo tem um dono, para um lado não apagar o outro:

| Dono | Arquivos |
|---|---|
| Nuvem | `data/history.csv`, `data/snapshots/`, `data/seen_promos.json`, `data/cloud_state.json` |
| Seu computador | `config.toml`, `data/milhas_programas.csv`, `data/milhas_historico.csv`, `data/outras_fontes.csv` |

Com a nuvem ligada, desligue a tarefa local para não gastar a cota da SerpApi duas vezes:

```powershell
Disable-ScheduledTask -TaskName VerificadorPassagens
```

## Limites

- Uma promoção que nenhum dos blogs configurados noticiar passa sem aviso.
- A conta usa a quantidade de milhas da última leitura anotada (a mensagem mostra a data) e não inclui taxas.
- O GitHub pode atrasar o horário agendado.
