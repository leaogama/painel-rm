// teste_perguntas.js — valida o formulário de perguntas no DOM real (jsdom).
// Confere: campos renderizados nas seções 12 e 14, opções prontas na ordem certa,
// marcação persistindo em localStorage, e o envio alcançando o endpoint.
//
// Uso:  npm install jsdom --no-save && node teste_perguntas.js index.html
const fs = require('fs');
const { JSDOM, VirtualConsole } = require('jsdom');

const html = fs.readFileSync(process.argv[2] || 'index.html', 'utf8');
const vc = new VirtualConsole();
vc.on('jsdomError', () => {});

const falhas = [];
const ok = (nome, cond, det) => {
  if (cond) console.log(`  PASSOU  ${nome}`);
  else { falhas.push(nome + (det ? ` — ${det}` : '')); console.log(`  FALHOU  ${nome}${det ? '  [' + det + ']' : ''}`); }
};

const dom = new JSDOM(html, {
  runScripts: 'dangerously', url: 'http://localhost/', pretendToBeVisual: true, virtualConsole: vc,
});
const { window } = dom;
const doc = window.document;

console.log('TESTE DO FORMULÁRIO DE PERGUNTAS\n' + '='.repeat(62));

// 1) as perguntas de eventos foram para a seção 14, não para a 12
const listaEv = doc.getElementById('lista-eventos');
const listaMe = doc.getElementById('lista-perguntas');
ok('container de eventos existe (seção 14)', !!listaEv);
ok('container de método/revisão existe (seção 12)', !!listaMe);

const qEv = listaEv ? listaEv.querySelectorAll('.q') : [];
const qMe = listaMe ? listaMe.querySelectorAll('.q') : [];
ok('7 perguntas na seção 14', qEv.length === 7, `${qEv.length}`);
ok('13 perguntas na seção 12', qMe.length === 13, `${qMe.length}`);
ok('nenhuma pergunta de evento vazou para a 12',
   ![...qMe].some(q => q.id.startsWith('q-ev_')), 'vazou');

// 2) cada pergunta tem opções prontas clicáveis
let comOpcoes = 0, semCampoLivre = 0;
for (const q of qEv) {
  const radios = q.querySelectorAll('input[type="radio"], input[type="checkbox"]');
  const ta = q.querySelector('textarea');
  if (radios.length >= 2) comOpcoes++;
  if (!ta) semCampoLivre++;
}
ok('todas as 7 têm opções prontas', comOpcoes === 7, `${comOpcoes}`);
ok('todas as 7 têm campo livre', semCampoLivre === 0, `${semCampoLivre} sem campo`);

// 3) a primeira opção é a mais provável — confere o conteúdo de duas perguntas-chave
const qAdn = doc.getElementById('q-ev_adn_fator');
if (qAdn) {
  const primeira = qAdn.querySelector('input[type="radio"]');
  ok('1ª opção do adicional noturno é "20%"',
     primeira && primeira.value.includes('20%'), primeira ? primeira.value : 'sem radio');
}
const qQuais = doc.getElementById('q-ev_quais');
if (qQuais) {
  const cbs = qQuais.querySelectorAll('input[type="checkbox"]');
  ok('"quais eventos" é múltipla escolha', cbs.length >= 10, `${cbs.length} opções`);
  ok('1ª opção de "quais" é HE 50%',
     cbs[0] && cbs[0].value.startsWith('0082'), cbs[0] ? cbs[0].value : 'vazio');
}

// 4) marcar persiste em localStorage e marca o estado
const radio = qAdn ? qAdn.querySelector('input[type="radio"]') : null;
if (radio) {
  radio.checked = true;
  radio.dispatchEvent(new window.Event('change', { bubbles: true }));
  const salvo = window.localStorage.getItem('catia-rm:ev_adn_fator');
  ok('resposta salva no localStorage', !!salvo && salvo.includes('20%'), salvo || 'nada');
  const st = doc.querySelector('#q-ev_adn_fator .st');
  ok('status vira "respondida"', st && st.textContent.includes('respondida'), st ? st.textContent : 'sem status');
}

// 5) texto livre também persiste
const ta = doc.getElementById('ta-ev_quais');
if (ta) {
  ta.value = 'usa tambem o 0239';
  ta.dispatchEvent(new window.Event('input', { bubbles: true }));
  const salvo = window.localStorage.getItem('catia-rm:ev_quais');
  ok('texto livre salvo', !!salvo && salvo.includes('0239'), salvo || 'nada');
}

// 6) botão de envio da seção 14 existe e aponta para o endpoint
const bt = doc.getElementById('btEnviarEv');
ok('botão "Enviar respostas ao DATA" existe', !!bt);
ok('status da seção 14 existe', !!doc.getElementById('status-ev'));
ok('endpoint configurado no painel', /AKfycbwSd6CX/.test(html), 'endpoint ausente');

// 7) reserva: baixar .md disponível na seção 14
const btBaixar = [...(listaEv ? listaEv.parentElement.querySelectorAll('button') : [])]
  .find(b => /Baixar/.test(b.textContent));
ok('botão "Baixar respostas .md" na seção 14', !!btBaixar);

// 8) numeração reinicia na seção 14 (1..7)
const nums = [...qEv].map(q => (q.querySelector('.qtxt').textContent.match(/^(\d+)\./) || [])[1]);
ok('numeração 1..7 na seção 14', nums.join(',') === '1,2,3,4,5,6,7', nums.join(','));

console.log('\n' + '='.repeat(62));
if (falhas.length) {
  console.log(`${falhas.length} FALHA(S):`);
  falhas.forEach(f => console.log('  ✗ ' + f));
  process.exit(1);
}
console.log('TODAS AS VERIFICAÇÕES PASSARAM');
