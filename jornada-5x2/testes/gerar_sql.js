// Harness: executa o JS do programa de conferência fora do navegador (stubs de DOM)
// e imprime o SQL gerado, para testar contra o RM real.
const fs = require('fs');

const arquivo = process.argv[2];
const html = fs.readFileSync(arquivo, 'utf8');
const js = html.match(/<script>([\s\S]*?)<\/script>/)[1];

// ---- stubs mínimos de DOM ----
const fakeEl = () => new Proxy({
  value: '', textContent: '', innerHTML: '', checked: false,
  classList: { add(){}, remove(){}, toggle(){}, contains(){return false} },
  style: {}, dataset: {},
  addEventListener(){}, removeEventListener(){}, click(){}, focus(){}, select(){},
  appendChild(){}, getBoundingClientRect(){return {top:0,left:0}},
  scrollIntoView(){}, closest(){return null},
  querySelector(){return fakeEl()}, querySelectorAll(){return []},
}, {
  get(t, p) {
    if (p in t) return t[p];
    if (typeof p === 'string') return undefined;
    return undefined;
  },
  set(t, p, v) { t[p] = v; return true; },
});

const criados = {};
global.document = {
  querySelector(sel) {
    if (!criados[sel]) criados[sel] = fakeEl();
    return criados[sel];
  },
  querySelectorAll() { return []; },
  createElement() { return fakeEl(); },
  addEventListener() {},
  documentElement: { dataset: {} },
  getElementById(id) { return this.querySelector('#' + id); },
};
global.window = global;
global.localStorage = {
  _d: {},
  getItem(k) { return this._d[k] ?? null; },
  setItem(k, v) { this._d[k] = String(v); },
  removeItem(k) { delete this._d[k]; },
};
global.matchMedia = () => ({ matches: false, addEventListener(){} });
global.navigator = { clipboard: { writeText: async () => {} } };
global.URL = { createObjectURL: () => 'blob:x', revokeObjectURL(){} };
global.Blob = class {};
global.confirm = () => true;
global.alert = () => {};
global.print = () => {};
global.scrollTo = () => {};
global.window.scrollTo = () => {};
global.setTimeout = (fn) => { try { fn(); } catch(e){} return 0; };
global.clearTimeout = () => {};

// ---- executa o programa ----
const sandbox = { montaSql: null, E: null, mapaEventos: null };
const expor = `
;globalThis.__api = { montaSql, mapaEventos, E: () => E, setE: (x) => { E = x; }, padrao, irPara, calcular };
`;
try {
  new Function(js + expor)();
} catch (e) {
  console.log('ERRO ao executar o programa:', e.message);
  process.exit(1);
}

const api = globalThis.__api;

// ---- configura para o cenário RM_EXEMPLO ----
const E = api.E();
E.cfg.alvo = 'ssms';
E.cfg.colig = 1;
E.cfg.comp = '2026-12';
E.cfg.periodo = 1;
E.cfg.dataMud = '2026-12-16';
E.cfg.divA = 220;
E.cfg.divB = 210;
E.cfg.ptoIni = '2026-12-01';
E.cfg.ptoFim = '2026-12-31';
E.cfg.feriados = '25';
E.cfg.sabado = true;

// eventos: usa os CODEVENTO que existem no seed
E.eventos = [
  { tipo: 'HE50',  desc: 'Hora extra 50%',  fator: 1.5, dsr: true,  nat: 'P', codA: '0082', codB: '0082' },
  { tipo: 'HE100', desc: 'Hora extra 100%', fator: 2.0, dsr: true,  nat: 'P', codA: '0083', codB: '0083' },
  { tipo: 'ADN',   desc: 'Adicional noturno', fator: 0.2, dsr: true, nat: 'P', codA: '0155', codB: '0155' },
  { tipo: 'ATRASO',desc: 'Atraso em horas', fator: 1.0, dsr: false, nat: 'D', codA: '0163', codB: '0163' },
];

const sql = api.montaSql();
console.log('=== SQL GERADO PELO PROGRAMA (' + sql.length + ' bytes) ===');
console.log(sql);
