// teste_navegacao.js — valida a navegação por tópicos no DOM real (jsdom).
// Sem navegador: monta o HTML, executa o script e simula cliques.
//
// Uso:  npm install jsdom --no-save && node teste_navegacao.js index.html
// Confere: 14 seções envolvidas, 1 visível por vez, hash na URL, filtro da
// tabela de eventos e os links do programa da Cátia.
const fs = require('fs');
const { JSDOM, VirtualConsole } = require('jsdom');

const html = fs.readFileSync(process.argv[2] || 'index.html', 'utf8');

const vc = new VirtualConsole();
vc.on('jsdomError', () => {});   // silencia erros internos do jsdom (CSS, recursos)

const falhas = [];
const ok = (nome, cond, det) => {
  if (cond) console.log(`  PASSOU  ${nome}`);
  else { falhas.push(nome + (det ? ` — ${det}` : '')); console.log(`  FALHOU  ${nome}${det ? '  [' + det + ']' : ''}`); }
};

const dom = new JSDOM(html, {
  runScripts: 'dangerously',
  url: 'http://localhost/',
  pretendToBeVisual: true,
  virtualConsole: vc,
});

const { window } = dom;
const doc = window.document;

console.log('TESTE DE NAVEGAÇÃO — painel-rm\n' + '='.repeat(60));

// 1) estrutura
const secoes = doc.querySelectorAll('.topico');
const botoes = doc.querySelectorAll('.nav-btn');
ok('14 seções envolvidas', secoes.length === 14, `${secoes.length}`);
ok('14 botões no menu', botoes.length === 14, `${botoes.length}`);
ok('cada seção tem data-t', [...secoes].every(s => s.dataset.t));

// 2) estado inicial: só uma visível
const visiveis = () => [...secoes].filter(s => s.classList.contains('on'));
ok('só 1 seção visível no início', visiveis().length === 1, `${visiveis().length}`);
ok('a inicial é a 1', visiveis()[0] && visiveis()[0].dataset.t === '1',
   visiveis()[0] ? visiveis()[0].dataset.t : 'nenhuma');

// 3) clicar em cada botão mostra só aquela seção
let todosOk = true;
const detalhe = [];
for (const b of botoes) {
  const n = b.dataset.t;
  window.abrirTopico(n);
  const v = visiveis();
  const alvo = doc.getElementById('t' + n);
  const passou = v.length === 1 && v[0] === alvo && b.classList.contains('on');
  if (!passou) { todosOk = false; detalhe.push(`t${n}: visiveis=${v.length}`); }
}
ok('clicar em cada tópico mostra só ele', todosOk, detalhe.slice(0, 3).join(' | '));

// 4) hash na URL
window.abrirTopico('14');
ok('hash vira #t14', window.location.hash === '#t14', window.location.hash);

// 5) abrir por hash direto (link compartilhado)
const dom2 = new JSDOM(html, { runScripts: 'dangerously', url: 'http://localhost/#t9', pretendToBeVisual: true,
  virtualConsole: new (require('jsdom').VirtualConsole)() });
const v2 = [...dom2.window.document.querySelectorAll('.topico')].filter(s => s.classList.contains('on'));
ok('abrir com #t9 mostra o tópico 9', v2.length === 1 && v2[0].dataset.t === '9',
   v2.length ? v2[0].dataset.t : 'nenhuma');

// 6) tabela de eventos + filtro
const linhas = doc.querySelectorAll('#tb-eventos tbody tr');
ok('tabela de eventos tem 31 linhas', linhas.length === 31, `${linhas.length}`);

const btJornada = doc.querySelector('.fbtn[data-f="jornada"]');
if (btJornada) {
  btJornada.dispatchEvent(new window.Event('click', { bubbles: true }));
  const vis = [...linhas].filter(t => !t.hidden);
  const todasTemJornada = vis.every(t => (t.dataset.g || '').includes('jornada'));
  ok('filtro "usam a jornada" mostra só elas', vis.length > 0 && todasTemJornada,
     `${vis.length} linhas`);

  const btTodos = doc.querySelector('.fbtn[data-f="todos"]');
  btTodos.dispatchEvent(new window.Event('click', { bubbles: true }));
  const visTodos = [...linhas].filter(t => !t.hidden);
  ok('filtro "todos" volta a mostrar 31', visTodos.length === 31, `${visTodos.length}`);
} else {
  ok('botão de filtro existe', false);
}

// 7) links do programa da Cátia
const links = [...doc.querySelectorAll('.nav-ext')].map(a => a.getAttribute('href'));
ok('link para o app 5x2', links.includes('jornada-5x2/'), links.join(','));
ok('link para o entenda', links.includes('jornada-5x2/entenda.html'), links.join(','));

// 8) conteúdo da seção 14 presente
const t14 = doc.getElementById('t14');
ok('seção 14 existe', !!t14);
if (t14) {
  const txt = t14.textContent;
  ok('14 cita adicional noturno 1,0', txt.includes('1,0') && txt.includes('0155'));
  ok('14 cita a regra do DSR', txt.includes('INCDSR'));
  ok('14 tem as perguntas', txt.includes('0155') && txt.includes('hora cheia'));
}

console.log('\n' + '='.repeat(60));
if (falhas.length) {
  console.log(`${falhas.length} FALHA(S):`);
  falhas.forEach(f => console.log('  ✗ ' + f));
  process.exit(1);
}
console.log('TODAS AS VERIFICAÇÕES PASSARAM');
