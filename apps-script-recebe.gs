/**
 * Painel TOTVS RM — recebe as respostas do painel e grava numa planilha.
 *
 * COMO USAR (só uma vez):
 *   1. Abra https://sheets.new  (cria planilha nova)  -> dê o nome "Painel RM - respostas"
 *   2. Menu Extensões > Apps Script
 *   3. APAGUE o conteúdo padrão e cole TODO este arquivo
 *   4. Salve (Ctrl+S), nome do projeto: painel-rm
 *   5. Clique em "Implantar" > "Nova implantação"
 *        - Tipo: App da Web
 *        - Executar como: Eu (seu e-mail)
 *        - Quem tem acesso: Qualquer pessoa
 *   6. Autorize (vai pedir permissão de planilha — é seu próprio script)
 *   7. COPIE a URL que aparece (termina em /exec)
 *   8. Mande essa URL para o DATA
 *
 * Depois disso, cada resposta do painel cai sozinha na aba "Respostas".
 */

var ABA = 'Respostas';
var CABECALHO = ['Quando', 'De', 'Tema', 'Prioridade', 'Pergunta', 'Resposta', 'Origem'];

function getAba_() {
  var planilha = SpreadsheetApp.getActiveSpreadsheet();
  var aba = planilha.getSheetByName(ABA);
  if (!aba) {
    aba = planilha.insertSheet(ABA);
    aba.appendRow(CABECALHO);
    aba.getRange(1, 1, 1, CABECALHO.length)
        .setFontWeight('bold')
        .setBackground('#e8eaf6');
    aba.setFrozenRows(1);
    aba.setColumnWidth(1, 130);  // Quando
    aba.setColumnWidth(2, 90);   // De
    aba.setColumnWidth(3, 110);  // Tema
    aba.setColumnWidth(4, 80);   // Prioridade
    aba.setColumnWidth(5, 420);  // Pergunta
    aba.setColumnWidth(6, 520);  // Resposta
    aba.setColumnWidth(7, 90);   // Origem
  }
  return aba;
}

function resposta_(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

/** Recebe as respostas do painel. */
function doPost(e) {
  try {
    if (!e || !e.postData || !e.postData.contents) {
      return resposta_({ ok: false, erro: 'sem corpo na requisicao' });
    }

    var dados = JSON.parse(e.postData.contents);
    var lista = dados.respostas || [];
    if (!lista.length) {
      return resposta_({ ok: false, erro: 'nenhuma resposta no envio' });
    }

    var aba = getAba_();
    var agora = new Date();
    var linhas = [];

    for (var i = 0; i < lista.length; i++) {
      var r = lista[i];
      linhas.push([
        agora,
        dados.de || '',
        r.tema || '',
        r.prioridade || '',
        r.pergunta || '',
        r.resposta || '',
        dados.origem || 'painel'
      ]);
    }

    aba.getRange(aba.getLastRow() + 1, 1, linhas.length, CABECALHO.length)
       .setValues(linhas);

    return resposta_({ ok: true, gravadas: linhas.length, total: aba.getLastRow() - 1 });

  } catch (err) {
    return resposta_({ ok: false, erro: String(err) });
  }
}

/** GET serve para testar se o endpoint está vivo. */
function doGet(e) {
  try {
    var aba = getAba_();
    return resposta_({
      ok: true,
      mensagem: 'Painel RM ativo',
      planilha: SpreadsheetApp.getActiveSpreadsheet().getName(),
      linhas_gravadas: Math.max(0, aba.getLastRow() - 1),
      agora: new Date().toISOString()
    });
  } catch (err) {
    return resposta_({ ok: false, erro: String(err) });
  }
}
