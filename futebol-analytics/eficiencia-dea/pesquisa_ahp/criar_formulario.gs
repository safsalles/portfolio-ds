/**
 * Cria no Google Forms o questionário AHP: gols, assistências e defesa por posição.
 * Uso: em https://script.google.com crie um projeto, cole este código, salve e execute criarFormulario.
 *
 * Por que não há inconsistência: cada posição tem só duas comparações, as duas contra gols.
 * A terceira (assistências x defesa) é calculada a partir delas, então nunca se contradiz.
 */
function criarFormulario() {
  var form = FormApp.create("Como você pesaria gols, assistências e defesa?");
  form.setDescription(
    "Para cada posição, compare o que mais importa na hora de avaliar um jogador. São 12 respostas, cerca de 2 minutos.\n\n" +
    "Em cada linha, o 1º é sempre Gols e o 2º é o outro item. Exemplo: na linha \"Gols x Defesa\", " +
    "marcar \"2º bem mais (5x)\" quer dizer que a defesa vale 5 vezes mais que os gols.\n\n" +
    "Não pedimos nome nem e-mail. As respostas serão usadas apenas de forma agregada.");
  form.setCollectEmail(false);
  form.setProgressBar(true);

  var escala = ["1º muito mais (7x)", "1º bem mais (5x)", "1º um pouco mais (3x)", "Iguais",
                "2º um pouco mais (3x)", "2º bem mais (5x)", "2º muito mais (7x)"];
  ["Atacante", "Ponta", "Meia atacante", "Volante", "Lateral", "Zagueiro"].forEach(function (posicao) {
    form.addGridItem()
      .setTitle(posicao)
      .setHelpText("O que importa mais para um " + posicao.toLowerCase() + "?")
      .setRows(["Gols x Assistências", "Gols x Defesa"])
      .setColumns(escala)
      .setRequired(true);
  });

  form.addMultipleChoiceItem()
    .setTitle("Qual é a sua relação com futebol? (opcional)")
    .setChoiceValues(["Acompanho como torcedor", "Trabalho ou já trabalhei com futebol",
                      "Trabalho com dados ou análise", "Quase não acompanho"]);

  Logger.log("Link para responder: " + form.getPublishedUrl());
  Logger.log("Link para editar: " + form.getEditUrl());
}
