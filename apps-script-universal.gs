/**
 * Receptor UNIVERSAL de painéis — grava qualquer formulário numa planilha.
 *
 * Substitui o apps-script-recebe.gs (que só entendia o formato do painel RM e,
 * pior, aceitava qualquer coisa respondendo ok:true — perdendo dado calado).
 *
 * O QUE ELE FAZ DE DIFERENTE
 *   - Aceita QUALQUER conjunto de campos. Cada chave do JSON vira uma coluna.
 *   - Cada "origem" vira uma ABA separada. Um script serve vários painéis.
 *   - Coluna nova que apareça depois é ACRESCENTADA, sem perder o histórico.
 *   - Formato inválido dá erro explícito. Nunca responde ok:true sem gravar.
 *
 * COMO USAR (uma vez):
 *   1. https://sheets.new  -> nomeie a planilha
 *   2. Extensões > Apps Script
 *   3. Apague o conteúdo padrão e cole TODO este arquivo
 *   4. Ctrl+S  (nome do projeto: receptor-paineis)
 *   5. Implantar > Nova implantação > tipo "App da Web"
 *        - Executar como: Eu
 *        - Quem tem acesso: Qualquer pessoa
 *   6. Autorize (Avançado > Acessar, quando avisar que não foi verificado)
 *   7. COPIE a URL que termina em /exec
 *
 * COMO CHAMAR (de qualquer painel, de qualquer linguagem):
 *
 *   POST na URL /exec, Content-Type: text/plain;charset=utf-8
 *   {
 *     "de": "Catia",                      // quem enviou (opcional)
 *     "origem": "painel-rm",              // nome da ABA (padrão: "Respostas")
 *     "colunas": ["tema","resposta"],     // opcional: ordem desejada
 *     "respostas": [                      // LISTA de objetos — quaisquer campos
 *       {"tema":"S-1010", "resposta":"..."},
 *       {"nome":"Fulano", "nota":9.5, "anexo":"x.pdf"}
 *     ]
 *   }
 *
 *   Resposta de sucesso:
 *   {"ok":true,"aba":"Painel Rm","gravadas":2,"total":2,
 *    "colunas":["Quando","De","Tema","Resposta","Origem"],
 *    "colunas_novas":["Tema","Resposta"]}
 *
 *   Resposta de erro (ok:false, e NADA foi gravado):
 *   {"ok":false,"erro":"..."}
 *
 *   GET na URL /exec           -> lista as abas e colunas de cada uma
 *   GET na URL /exec?origem=x  -> detalhe de uma aba
 */

var ABA_PADRAO = 'Respostas';
var COL_FIXA_INICIO = ['Quando', 'De'];
var COL_FIXA_FIM = ['Origem'];
// Campos de controle: não viram coluna de conteúdo
var RESERVADAS = { 'de': 1, 'origem': 1, 'colunas': 1, 'respostas': 1 };

/* ============================================================
 * LÓGICA PURA — testável fora do Apps Script (sem SpreadsheetApp)
 * ============================================================ */

/** Nome de aba válido: sem caracteres proibidos, máx 100, nunca vazio. */
function normalizaOrigem_(s) {
  var t = String(s == null ? '' : s).replace(/[\[\]\*\/\\\?\:]/g, ' ').trim();
  t = t.replace(/\s+/g, ' ');
  if (!t) return ABA_PADRAO;
  if (t.length > 100) t = t.substring(0, 100);
  return t;
}

/** chave_qualquer -> "Chave Qualquer" (mantém o cabeçalho legível). */
function titulo_(k) {
  var s = String(k).replace(/_/g, ' ').replace(/\s+/g, ' ').trim();
  return s.split(' ').map(function (p) {
    if (!p) return p;
    return p.charAt(0).toUpperCase() + p.slice(1);
  }).join(' ');
}

/**
 * Valida e planeja a gravação. Devolve {erro} OU
 * {colunas, novas, linhas:[[...]]} — nada toca na planilha.
 *
 * Regras:
 *  - `respostas` precisa ser lista não vazia de OBJETOS.
 *  - Toda chave (fora as reservadas) vira coluna.
 *  - `colunas` define a ordem; o que não estiver nela entra depois, preservando
 *    a ordem de aparição. Assim uma coluna nova nunca é descartada.
 */
function planeja_(payload, colunasExistentes) {
  if (!payload || typeof payload !== 'object') {
    return { erro: 'corpo vazio ou nao e um objeto JSON' };
  }
  var lista = payload.respostas;
  if (!lista || Object.prototype.toString.call(lista) !== '[object Array]') {
    return { erro: 'campo "respostas" ausente ou nao e uma lista' };
  }
  if (!lista.length) {
    return { erro: 'a lista "respostas" esta vazia' };
  }

  // 1) toda linha precisa ser objeto
  for (var i = 0; i < lista.length; i++) {
    var r = lista[i];
    if (!r || typeof r !== 'object' || Object.prototype.toString.call(r) === '[object Array]') {
      return { erro: 'item ' + (i + 1) + ' da lista nao e um objeto' };
    }
  }

  // 2) chaves: as declaradas em "colunas" primeiro, depois as que aparecerem
  var vistas = {};
  var chaves = [];
  var declaradas = payload.colunas;
  if (declaradas && Object.prototype.toString.call(declaradas) === '[object Array]') {
    for (var d = 0; d < declaradas.length; d++) {
      var kd = String(declaradas[d]);
      if (!RESERVADAS[kd.toLowerCase()] && !vistas[kd]) { vistas[kd] = 1; chaves.push(kd); }
    }
  }
  for (var j = 0; j < lista.length; j++) {
    for (var k in lista[j]) {
      if (!Object.prototype.hasOwnProperty.call(lista[j], k)) continue;
      if (RESERVADAS[k.toLowerCase()]) continue;
      if (vistas[k]) continue;
      vistas[k] = 1;
      chaves.push(k);
    }
  }
  if (!chaves.length) {
    return { erro: 'nenhum campo de conteudo nas respostas (so campos reservados)' };
  }

  // 3) cabeçalho completo: fixas + conteúdo + fixas
  var titulos = chaves.map(titulo_);
  var colunas = COL_FIXA_INICIO.concat(titulos).concat(COL_FIXA_FIM);

  // 4) o que é novo em relação ao que a aba já tem
  var jaTem = {};
  (colunasExistentes || []).forEach(function (c) { jaTem[String(c)] = 1; });
  var novas = colunas.filter(function (c) { return !jaTem[c]; });

  // 5) matriz de valores na ordem final
  var de = payload['de'] == null ? '' : String(payload['de']);
  var origem = payload.origem == null ? 'painel' : String(payload.origem);
  var agora = payload.__agora || new Date();
  var linhas = lista.map(function (r) {
    var linha = [agora, de];
    for (var c = 0; c < chaves.length; c++) {
      var v = r[chaves[c]];
      linha.push(v == null ? '' : v);
    }
    linha.push(origem);
    return linha;
  });

  // 6) colunas que precisam de formato TEXTO.
  // No Sheets, string começando com = + - @ vira FÓRMULA ao gravar. Um painel
  // que colete "=SOMA(A1)" viraria execução de fórmula na planilha. Marcamos a
  // coluna e o doPost aplica formato texto antes de gravar.
  var precisaTexto = [];
  for (var ci = 0; ci < chaves.length; ci++) {
    for (var li = 0; li < lista.length; li++) {
      var val = lista[li][chaves[ci]];
      if (typeof val === 'string' && /^[=+\-@\t\r]/.test(val)) {
        // +2 por causa das colunas fixas "Quando" e "De"
        precisaTexto.push(ci + 3);
        break;
      }
    }
  }

  return { colunas: colunas, novas: novas, linhas: linhas,
           chaves: chaves, precisaTexto: precisaTexto };
}

/* ============================================================
 * PARTE QUE TOCA A PLANILHA
 * ============================================================ */

function json_(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

/** Cabeçalho atual da aba (linha 1), ou [] se estiver vazia. */
function cabecalhoDe_(aba) {
  if (aba.getLastColumn() < 1 || aba.getLastRow() < 1) return [];
  var vals = aba.getRange(1, 1, 1, aba.getLastColumn()).getValues()[0];
  return vals.filter(function (v) { return String(v).trim() !== ''; })
             .map(function (v) { return String(v).trim(); });
}

/** Grava o cabeçalho e formata. */
function gravaCabecalho_(aba, colunas) {
  aba.getRange(1, 1, 1, colunas.length).setValues([colunas])
     .setFontWeight('bold')
     .setBackground('#e8eaf6');
  for (var i = 0; i < colunas.length; i++) {
    var largura = 90;
    if (colunas[i] === 'Quando') largura = 130;
    else if (colunas[i] === 'De') largura = 90;
    else if (colunas[i] === 'Origem') largura = 90;
    else largura = 260;
    aba.setColumnWidth(i + 1, largura);
  }
  aba.setFrozenRows(1);
}

function doPost(e) {
  try {
    if (!e || !e.postData || !e.postData.contents) {
      return json_({ ok: false, erro: 'sem corpo na requisicao' });
    }

    var payload;
    try {
      payload = JSON.parse(e.postData.contents);
    } catch (errJson) {
      return json_({ ok: false, erro: 'JSON invalido: ' + String(errJson) });
    }

    var nomeAba = normalizaOrigem_(payload.origem);
    var planilha = SpreadsheetApp.getActiveSpreadsheet();

    // IMPORTANTE: valida ANTES de criar a aba. Antes eu criava a aba primeiro e
    // só depois validava — então um payload inválido deixava uma aba vazia como
    // lixo. Quem tivesse a URL podia encher a planilha de abas vazias.
    var aba = planilha.getSheetByName(nomeAba);
    var existentes = aba ? cabecalhoDe_(aba) : [];
    var plano = planeja_(payload, existentes);

    if (plano.erro) {
      return json_({ ok: false, erro: plano.erro, aba: nomeAba, criou_aba: false });
    }

    if (!aba) {
      aba = planilha.insertSheet(nomeAba);
      aba.setFrozenRows(1);
    }

    // Cabeçalho: cria se vazio, ou complementa se surgiram colunas novas
    if (!existentes.length || plano.novas.length) {
      gravaCabecalho_(aba, plano.colunas);
    }

    var primeiraLivre = aba.getLastRow() + 1;
    if (aba.getLastRow() === 0) primeiraLivre = 2; // linha 1 é o cabeçalho

    // Colunas com risco de fórmula (começam com = + - @) recebem formato texto
    // ANTES da gravação, senão o Sheets executa o conteúdo como fórmula.
    if (plano.precisaTexto && plano.precisaTexto.length) {
      var ateLinha = primeiraLivre + plano.linhas.length - 1;
      for (var pt = 0; pt < plano.precisaTexto.length; pt++) {
        aba.getRange(2, plano.precisaTexto[pt], ateLinha - 1, 1).setNumberFormat('@');
      }
    }

    aba.getRange(primeiraLivre, 1, plano.linhas.length, plano.colunas.length)
       .setValues(plano.linhas);

    return json_({
      ok: true,
      aba: nomeAba,
      gravadas: plano.linhas.length,
      total: Math.max(0, aba.getLastRow() - 1),
      colunas: plano.colunas,
      colunas_novas: plano.novas,
      texto_forcado: plano.precisaTexto || []
    });

  } catch (err) {
    return json_({ ok: false, erro: String(err) });
  }
}

function doGet(e) {
  try {
    var planilha = SpreadsheetApp.getActiveSpreadsheet();
    var alvo = e && e.parameter ? e.parameter.origem : null;

    if (alvo) {
      var aba = planilha.getSheetByName(normalizaOrigem_(alvo));
      if (!aba) return json_({ ok: false, erro: 'aba nao encontrada: ' + alvo });
      return json_({
        ok: true,
        aba: aba.getName(),
        colunas: cabecalhoDe_(aba),
        linhas_gravadas: Math.max(0, aba.getLastRow() - 1)
      });
    }

    var abas = planilha.getSheets().map(function (a) {
      return {
        aba: a.getName(),
        colunas: cabecalhoDe_(a),
        linhas_gravadas: Math.max(0, a.getLastRow() - 1)
      };
    });

    return json_({
      ok: true,
      mensagem: 'Receptor universal de paineis ativo',
      planilha: planilha.getName(),
      abas: abas,
      agora: new Date().toISOString()
    });
  } catch (err) {
    return json_({ ok: false, erro: String(err) });
  }
}
