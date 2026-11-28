// Teste da lógica pura do receptor universal (sem Apps Script, sem rede).
const fs = require('fs');
const path = process.argv[2];
const src = fs.readFileSync(path, 'utf8');

// Carrega o .gs num escopo e expõe as funções puras.
const sandbox = {};
const carregar = new Function('exports', src + '\n; exports.planeja_ = planeja_; exports.normalizaOrigem_ = normalizaOrigem_; exports.titulo_ = titulo_; exports.ABA_PADRAO = ABA_PADRAO;');
carregar(sandbox);
const { planeja_, normalizaOrigem_, titulo_ } = sandbox;

let falhas = 0;
function ok(nome, cond, detalhe) {
  if (cond) { console.log(`  PASSOU  ${nome}`); }
  else { falhas++; console.log(`  FALHOU  ${nome}${detalhe ? ' -> ' + detalhe : ''}`); }
}

console.log('=== 1) COMPATIBILIDADE: formato do painel RM atual ===');
const pRm = planeja_({
  de: 'Catia', origem: 'painel-rm',
  respostas: [{ tema: 'S-1010', prioridade: 'alta', pergunta: 'P?', resposta: 'R!' }],
  __agora: 'AGORA'
}, []);
console.log('  colunas:', JSON.stringify(pRm.colunas));
ok('cabecalho identico ao antigo',
   JSON.stringify(pRm.colunas) === JSON.stringify(['Quando','De','Tema','Prioridade','Pergunta','Resposta','Origem']),
   JSON.stringify(pRm.colunas));
ok('1 linha gerada', pRm.linhas.length === 1);
ok('valores posicionados', pRm.linhas[0][2] === 'S-1010' && pRm.linhas[0][5] === 'R!');
ok('sem coluna nova em aba vazia? (todas sao novas)', pRm.novas.length === 7);

console.log('\n=== 2) OUTRO PAINEL, campos totalmente diferentes ===');
const pOutro = planeja_({
  de: 'Catia', origem: 'cadastro-clientes',
  respostas: [{ campo: 'nome', valor: 'Fulano' }, { campo: 'email', valor: 'f@x.com' }],
  __agora: 'AGORA'
}, []);
console.log('  colunas:', JSON.stringify(pOutro.colunas));
ok('campos viram colunas (nada perdido)',
   pOutro.colunas.indexOf('Campo') >= 0 && pOutro.colunas.indexOf('Valor') >= 0);
ok('valor "Fulano" preservado', pOutro.linhas[0].indexOf('Fulano') >= 0);
ok('2 linhas', pOutro.linhas.length === 2);

console.log('\n=== 3) COLUNA NOVA aparece depois (nao pode descartar) ===');
const pNovo = planeja_({
  origem: 'painel-rm',
  respostas: [{ tema: 'X', anexo: 'arq.pdf' }],
  __agora: 'AGORA'
}, ['Quando','De','Tema','Origem']);
console.log('  colunas:', JSON.stringify(pNovo.colunas));
console.log('  novas   :', JSON.stringify(pNovo.novas));
ok('Anexo entrou como coluna', pNovo.colunas.indexOf('Anexo') >= 0);
ok('reportou coluna nova', pNovo.novas.indexOf('Anexo') >= 0);
ok('nao reportou o que ja existia', pNovo.novas.indexOf('Quando') < 0);

console.log('\n=== 4) RECUSAS EXPLICITAS (nada de ok:true falso) ===');
const casos = [
  ['respostas ausente', { origem: 'x' }],
  ['respostas nao e lista', { respostas: 'oi' }],
  ['lista vazia', { respostas: [] }],
  ['item nao e objeto', { respostas: ['texto'] }],
  ['item e lista', { respostas: [[]] }],
  ['so campos reservados', { respostas: [{ de: 'a', origem: 'b' }] }],
  ['payload nulo', null],
];
casos.forEach(([nome, pl]) => {
  const r = planeja_(pl, []);
  ok(`${nome} -> erro`, !!r.erro, r.erro || 'aceitou!');
  if (r.erro) console.log(`            mensagem: "${r.erro}"`);
});

console.log('\n=== 5) ORDEM declarada em "colunas" e respeitada ===');
const pOrd = planeja_({
  origem: 'x',
  colunas: ['resposta', 'tema'],
  respostas: [{ tema: 'T', pergunta: 'P', resposta: 'R' }],
  __agora: 'AGORA'
}, []);
console.log('  colunas:', JSON.stringify(pOrd.colunas));
ok('Resposta antes de Tema', pOrd.colunas.indexOf('Resposta') < pOrd.colunas.indexOf('Tema'));
ok('Pergunta (nao declarada) vem depois, mas vem',
   pOrd.colunas.indexOf('Pergunta') > pOrd.colunas.indexOf('Tema'));

console.log('\n=== 6) ORIGEM vira nome de aba seguro ===');
[
  ['Painel/RM:2026', 'sem / e :'],
  ['  espacos  demais  ', 'colapsa espacos'],
  ['', 'vazio -> padrao'],
  [null, 'null -> padrao'],
  ['x'.repeat(150), 'truncado'],
].forEach(([entrada, nome]) => {
  const r = normalizaOrigem_(entrada);
  const proibido = /[\[\]\*\/\\\?\:]/.test(r);
  ok(`${nome}`, !proibido && r.length > 0 && r.length <= 100, `"${r}"`);
  console.log(`            "${String(entrada).substring(0,20)}" -> "${r.substring(0,30)}"`);
});

console.log('\n=== 7) VALORES dificeis preservados ===');
const dificil = 'linha1\nlinha2 "aspas" \'apostrofo\' =SOMA(A1) 中文';
const pDif = planeja_({ origem: 'x', respostas: [{ obs: dificil }], __agora: 'AGORA' }, []);
ok('texto multilinha intacto', pDif.linhas[0][2] === dificil);
ok('nada de injecao de formula (=SOMA preservado como texto)',
   String(pDif.linhas[0][2]).indexOf('=SOMA') >= 0);

console.log('\n=== 8) titulo_ de chaves ===');
[['nome_completo','Nome Completo'],['email','Email'],['jaMaiusculo','JaMaiusculo']]
  .forEach(([entrada, esperado]) => {
    const r = titulo_(entrada);
    ok(`"${entrada}" -> "${esperado}"`, r === esperado, r);
  });

console.log('\n' + (falhas === 0 ? '>>> TODOS OS TESTES PASSARAM' : `>>> ${falhas} FALHA(S)`));
process.exit(falhas === 0 ? 0 : 1);
