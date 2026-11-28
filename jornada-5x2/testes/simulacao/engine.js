// engine.js — expõe o MOTOR REAL do app da Cátia via JSON (stdin/stdout).
// Não reimplementa nada: extrai as funções puras do HTML publicado.
//
// Entrada (stdin, JSON):
//   {"acao":"sql",      "cfg":{...}, "eventos":[...]}
//   {"acao":"calcular", "cfg":{...}, "eventos":[...], "linhas":[...], "dsr":{...}}
//   {"acao":"calendario","cfg":{...}}
// Saída (stdout, JSON): {"ok":true, "sql":"..."} | {"ok":true,"resultado":[...]}
const fs = require('fs');

const html = fs.readFileSync(process.argv[2], 'utf8');
const js = html.match(/<script>([\s\S]*?)<\/script>/)[1];

// ---------- stubs de DOM ----------
const fakeEl = () => new Proxy({
  value:'', textContent:'', innerHTML:'', checked:false,
  classList:{add(){},remove(){},toggle(){},contains(){return false}},
  style:{}, dataset:{}, addEventListener(){}, click(){}, focus(){}, select(){},
  appendChild(){}, getBoundingClientRect(){return {top:0}}, scrollIntoView(){},
  closest(){return null}, querySelector(){return fakeEl()}, querySelectorAll(){return []},
}, { get(t,p){ return p in t ? t[p] : undefined }, set(t,p,v){ t[p]=v; return true } });

const criados = {};
global.document = {
  querySelector(s){ if(!criados[s]) criados[s]=fakeEl(); return criados[s] },
  querySelectorAll(){ return [] }, createElement(){ return fakeEl() },
  addEventListener(){}, documentElement:{dataset:{}},
  getElementById(id){ return this.querySelector('#'+id) },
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
global.scrollTo = () => {}; global.window.scrollTo = () => {};
global.setTimeout = fn => { try{ fn() }catch(e){} return 0 };
global.clearTimeout = () => {};

new Function(js + `
;globalThis.__api = {
    montaSql, mapaEventos, calcular, calendario,
    E: () => E,
    trocaE: x => { E = x; },
    padrao,
    calcLinha, calcDsr, vh,
};
`)();

const api = globalThis.__api;

function aplicarConfig(cfg, eventosOld) {
  const E = api.E();
  Object.assign(E.cfg, cfg || {});
  if (eventosOld) E.eventos = eventosOld;
  return E;
}

let bruto = '';
process.stdin.on('data', c => bruto += c);
process.stdin.on('end', () => {
  let req;
  try { req = JSON.parse(bruto); }
  catch (e) { console.log(JSON.stringify({ ok:false, erro:'JSON invalido: '+e.message })); return; }

  try {
    if (req.acao === 'sql') {
      const E = aplicarConfig(req.cfg, req.eventos);
      const sql = api.montaSql();
      const mapa = api.mapaEventos();
      console.log(JSON.stringify({ ok:true, sql,
        avisos: { grupos: mapa.grupos.length, separados: mapa.separados,
                  dsr: mapa.dsr, base: mapa.base, repetidos: mapa.repetidos } }));
      return;
    }

    if (req.acao === 'calcular') {
      const E = aplicarConfig(req.cfg, req.eventos);
      E.linhas = (req.linhas || []).map((l, i) => ({ ...l, id: l.id ?? (i + 1) }));
      E.dsr = req.dsr || {};
      const res = api.calcular();
      // limpa campos circulares (r.l aponta para a própria linha)
      const saida = res.map(r => ({
        chapa: r.chapa, nome: r.nome, tipo: r.tipo, desc: r.desc,
        isDsr: !!r.isDsr, status: r.status, msg: r.msg || null,
        sal: r.sal, ad: r.ad, jA: r.jA, jB: r.jB,
        vA: r.vA, vB: r.vB, hA: r.hA, hB: r.hB,
        brutoA: r.brutoA, brutoB: r.brutoB,
        esp: r.esp, rm: r.rm, dif: r.dif,
        diag: r.diag || null, avisos: r.avisos || [],
      }));
      console.log(JSON.stringify({ ok:true, resultado: saida }));
      return;
    }

    if (req.acao === 'calendario') {
      const c = api.calendario(req.cfg);
      console.log(JSON.stringify({ ok:true, calendario: c }));
      return;
    }

    console.log(JSON.stringify({ ok:false, erro:'acao desconhecida: '+req.acao }));
  } catch (e) {
    console.log(JSON.stringify({ ok:false, erro: e.message, pilha: (e.stack||'').split('\n').slice(0,3) }));
  }
});
