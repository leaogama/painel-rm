// Harness 2: injeta os dados REAIS do RM_EXEMPLO no programa e roda o motor de cálculo.
const fs = require('fs');

const html = fs.readFileSync(process.argv[2], 'utf8');
const js = html.match(/<script>([\s\S]*?)<\/script>/)[1];

// ---- stubs ----
const fakeEl = () => new Proxy({
  value: '', textContent: '', innerHTML: '', checked: false,
  classList: { add(){}, remove(){}, toggle(){}, contains(){return false} },
  style: {}, dataset: {}, addEventListener(){}, click(){}, focus(){}, select(){},
  appendChild(){}, getBoundingClientRect(){return {top:0}}, scrollIntoView(){},
  closest(){return null}, querySelector(){return fakeEl()}, querySelectorAll(){return []},
}, { get(t,p){ return p in t ? t[p] : undefined; }, set(t,p,v){ t[p]=v; return true; } });

const criados = {};
global.document = {
  querySelector(s){ if(!criados[s]) criados[s]=fakeEl(); return criados[s]; },
  querySelectorAll(){ return []; },
  createElement(){ return fakeEl(); },
  addEventListener(){},
  documentElement:{ dataset:{} },
  getElementById(id){ return this.querySelector('#'+id); },
};
global.window = global;
global.localStorage = { _d:{}, getItem(k){return this._d[k]??null}, setItem(k,v){this._d[k]=String(v)}, removeItem(k){delete this._d[k]} };
global.matchMedia = () => ({ matches:false, addEventListener(){} });
global.navigator = { clipboard:{ writeText: async()=>{} } };
global.URL = { createObjectURL:()=> 'blob:x', revokeObjectURL(){} };
global.Blob = class {};
global.confirm = () => true;
global.alert = () => {};
global.print = () => {};
global.scrollTo = () => {};
global.window.scrollTo = () => {};
global.setTimeout = fn => { try{ fn(); }catch(e){} return 0; };
global.clearTimeout = () => {};

new Function(js + `
;globalThis.__api = { calcular, E: () => E, setE: x => { E = x; }, padrao, calcLinha, calcDsr };
`)();

const api = globalThis.__api;
const E = api.E();

// ---- dados REAIS extraídos do RM_EXEMPLO (PFFINANC + AMOVFUNDIA 2026/12) ----
const linhas = [
  { id:1, chapa:'00002', nome:'JOAO DA SILVA JORDAM',       salario:'1.355,29', jornA:'220', jornB:'', jornCad:'220', tipo:'HE50',  hA:'10', hB:'10', hT:'20', rm:'189,21' },
  { id:2, chapa:'00005', nome:'ALESSANDRA LOPES DE ABREU',  salario:'1.734,66', jornA:'220', jornB:'', jornCad:'220', tipo:'HE100', hA:'8',  hB:'4',  hT:'12', rm:'198,25' },
  { id:3, chapa:'00006', nome:'FERNANDO HENRIQUE VALLE KURTEN', salario:'800,39', jornA:'220', jornB:'', jornCad:'220', tipo:'ADN', hA:'40', hB:'40', hT:'80', rm:'58,21' },
  { id:4, chapa:'00007', nome:'JOAQUIM FARIAS DAMASCENO',   salario:'497,00', jornA:'220', jornB:'', jornCad:'220', tipo:'ATRASO', hA:'1,5', hB:'0', hT:'1,5', rm:'3,39' },
];

E.cfg.divA = 220;
E.cfg.divB = 210;
E.cfg.dataMud = '2026-12-16';
E.cfg.tol = 0.02;
E.cfg.comp = '2026-12';
E.cfg.feriados = '25';
E.cfg.sabado = true;
E.cfg.metodo = 'mes';
E.cfg.arred = '';
E.eventos = [
  { tipo:'HE50',   desc:'Hora extra 50%',   fator:1.5, dsr:true,  nat:'P', codA:'0082', codB:'0082' },
  { tipo:'HE100',  desc:'Hora extra 100%',  fator:2,   dsr:true,  nat:'P', codA:'0083', codB:'0083' },
  { tipo:'ADN',    desc:'Adicional noturno',fator:0.2, dsr:true,  nat:'P', codA:'0155', codB:'0155' },
  { tipo:'ATRASO', desc:'Atraso em horas',  fator:1,   dsr:false, nat:'D', codA:'0163', codB:'0163' },
];
E.linhas = linhas;
E.dsr = {};

const res = api.calcular();

console.log('=== MOTOR DE CÁLCULO x DADOS REAIS DO RM ===\n');
let ok = 0, bad = 0, pend = 0;
for (const r of res) {
  const st = r.status === 'ok' ? 'OK  ' : r.status === 'bad' ? 'DIVERGE' : 'PEND';
  if (r.status === 'ok') ok++; else if (r.status === 'bad') bad++; else pend++;
  console.log(`${st}  ${r.chapa} ${String(r.desc).padEnd(18)} esp=${r.esp}  rm=${r.rm}  dif=${r.dif}`);
  if (r.diag) console.log(`         diag: ${r.diag}`);
  if (r.avisos && r.avisos.length) console.log(`         avisos: ${r.avisos.join(' | ')}`);
  if (r.status === 'pend') console.log(`         msg: ${r.msg}`);
}
console.log(`\nRESUMO: ${ok} OK · ${bad} divergentes · ${pend} pendentes (de ${res.length})`);
