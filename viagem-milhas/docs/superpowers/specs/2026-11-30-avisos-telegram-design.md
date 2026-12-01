# Avisos no Telegram (desenho curto)

## Intenção
O verificador deve **avisar quando vale a pena agir**, sem a pessoa precisar lembrar de abrir, pedir uma leitura ou logar nos sites.

## Objetivos
- Mensagem no celular (Telegram) quando houver algo acionável, com o veredito já calculado.
- Funcionar com o computador desligado.
- Pedir login só quando uma promoção parecer compensar.

## Não objetivos e anti-objetivos
- Não automatizar login, compra ou reserva.
- Não mandar mensagem todo dia sem novidade (virar ruído é fracassar).
- Não publicar dados da viagem nem chaves no repositório público.

## Abordagens consideradas
| Abordagem | Troca | Decisão |
|---|---|---|
| Nuvem (GitHub Actions, repositório privado) + Telegram | exige configurar segredos uma vez; funciona com o PC desligado | **proposta** |
| Tarefa do Windows + Telegram | mais simples; só avisa com o PC ligado | descartada |
| WhatsApp (CallMeBot ou Meta) | não oficial ou configuração longa | descartada: escolhido Telegram |
| Rotina diária com login nos sites | sessões expiram; continua exigindo login | descartada |

## Quando avisa
1. **Passagem:** a melhor oferta dentro das regras caiu o percentual configurado, ou cruzou o valor-alvo (regras atuais de `alerts.py`).
2. **Promoção de milhas:** um blog configurado publica desconto ou bônus em % na compra de um programa acompanhado. A mensagem traz o milheiro estimado (preço base × desconto, ou ÷ bônus) e a comparação com o dinheiro, usando a última quantidade de milhas anotada e a data dela. Cada link avisa uma vez. Quando parecer compensar, a mensagem pede para entrar no site e confirmar.
3. **Resumo semanal** (segunda): melhor preço, variação na semana, promoções vistas. Prova que o robô está vivo.
4. **Falha:** coleta com erro em 2 dias seguidos.

## Partes
- `notify`: envio pela API de bots do Telegram (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`); sem essas variáveis, mantém o aviso local atual.
- Detector de promoção em %: texto com nome do programa + "compra" + "desconto"/"bônus" + número com %.
- Preço base por programa: o maior preço do histórico de milhas nos últimos 90 dias (para não aplicar desconto sobre preço já promocional).
- Fluxo diário no GitHub Actions: roda a coleta, avisa e grava `data/` no próprio repositório privado.
- Verificador local: ao abrir, baixa os dados do repositório privado; a tarefa das 08:00 é desligada para não gastar a cota duas vezes.

## Restrições
- Segredos (`SERPAPI_KEY`, token e chat do Telegram) são digitados pela própria pessoa nas configurações do repositório; nunca vão para arquivo ou conversa.
- A promoção só é detectada se um dos blogs a noticiar. Preço ao vivo atrás de login continua manual.
- Cota gratuita da SerpApi: uma coleta por dia.

## A cargo de quem constrói
Texto das mensagens, formato do estado do resumo semanal e detalhes do fluxo do Actions.

## Pronto quando
Uma execução manual do fluxo entrega uma mensagem de teste no Telegram; testes cobrem cada regra de aviso; a pessoa recebe o resumo sem abrir o programa.
