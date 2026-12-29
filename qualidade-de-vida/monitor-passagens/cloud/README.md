# Avisos no Telegram (rodando no GitHub)

O verificador roda todo dia no GitHub Actions, com o computador desligado, e manda mensagem **só quando vale a pena olhar**:

- a passagem caiu o percentual configurado ou ficou abaixo do valor-alvo;
- um blog anunciou desconto ou bônus na **compra** de milhas de um dos seus programas (com a conta de se compensa);
- resumo diário; se nenhum voo cumprir as regras, ele sai mesmo assim, com um aviso destacado e o motivo;
- a coleta falhou dois dias seguidos.

## O que vai na mensagem de preço

- **Na primeira linha, o total** da passagem mais barata dentro das regras: passagens mais a estimativa da mala despachada. Embaixo, do que ele é feito.
- Ida e volta separadas: empresa, data, horários, escala (com o país), tempo de translado e chegada.
- Com `[gateway]` no `config.toml`, a rota alternativa em separado, também com o total primeiro e cada compra embaixo.
- Com `other_outbound_date`, o preço saindo em outro dia, também em separado e comparado com o principal.
- As outras opções mais baratas do dia, com o mesmo total e o aviso de quais estão fora das regras.
- Em cada passagem, um link do Google Voos com os voos já escolhidos, montado sem gastar busca. Nos voos internos, o link abre a pesquisa do dia.
- **Em milhas:** a última cotação anotada de cada programa em `data/outras_fontes.csv`, com a data. Os sites pedem login, então a nuvem não atualiza esses valores sozinha.

## Opções do `config.toml`

```toml
[rules]
min_layover_minutes = 240
max_layover_minutes = 420          # escala curta: de 4h a 7h
max_stops = 2                      # paradas por trecho; o mínimo de escala vale só na primeira
return_min_layover_minutes = 0     # mínimo só da volta (opcional; sem ele vale o mesmo da ida)
stopover_minutes = [1440, 2160]    # ou uma parada longa, de 24h a 36h

[search]                           # opcional
watch_airline = "TP"               # companhia que deve aparecer sempre (código IATA), +1 busca por dia (+2 se a geral a esconder)
other_outbound_date = "2027-03-11" # outro dia de ida, com a mesma volta, +2 buscas por dia

[gateway]                          # opcional: ida e volta até outra cidade + voos internos à parte, +1 busca por dia
name = "Roma"
outbound = ["GIG", "FCO", "2027-03-10"]
return_date = "2027-03-22"
extras = [["Trem Roma-Lisboa", 1500], ["Hotel, 1 noite", 500]]  # o que se compra à parte, em R$, para todos
note = "de quando são esses preços"
flights = [["FCO", "LIS", "2027-03-11"]]  # voos internos, para os links (opcional)

[message]                          # opcional
greeting = "Frase que abre os avisos de preço"
```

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
- O GitHub atrasa os horários agendados em horas. Por isso o modelo dispara de hora em hora: o primeiro disparo depois das 3h faz a busca (antes das 8h a mensagem chega sem som) e os outros param sem gastar consulta. O aviso ainda pode chegar mais tarde.
