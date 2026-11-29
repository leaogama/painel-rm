// extrair_sql.js — imprime o SQL que o app da Catia gera, para inspecao.
const fs = require('fs');
const html = fs.readFileSync(process.argv[2], 'utf8');
const js = html.match(/<script>([\s\S]*?)<\/script>/)[1];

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
global.location = { search:'', hash:'', href:'http://localhost/', pathname:'/', host:'localhost' };
global.document.body = fakeEl();
global.document.head = fakeEl();
global.document.documentElement = fakeEl();
global.getComputedStyle = () => ({ getPropertyValue: () => '' });
global.requestAnimationFrame = fn => { try{ fn() }catch(e){} return 0 };
global.performance = { now: () => 0 };
global.localStorage = { _d:{}, getItem(k){return this._d[k]??null}, setItem(k,v){this._d[k]=String(v)}, removeItem(k){delete this._d[k]} };
global.matchMedia = () => ({ matches:false, addEventListener(){} });
global.addEventListener = () => {};
global.removeEventListener = () => {};
global.dispatchEvent = () => true;
global.navigator = { clipboard:{ writeText: async()=>{} } };
global.URL = { createObjectURL:()=> 'blob:x', revokeObjectURL(){} };
global.Blob = class {};
global.confirm = () => true;
global.alert = () => {};
global.print = () => {};
global.scrollTo = () => {}; global.window.scrollTo = () => {};
global.setTimeout = fn => { try{ fn() }catch(e){} return 0 };
global.clearTimeout = () => {};

new Function(js + `;globalThis.__api = { montaSql, mapaEventos, E: () => E, exemplo };`)();
const api = globalThis.__api;

// Uso:
//   node extrair_sql.js <app.html>                 -> usa o exemplo embutido no app
//   node extrair_sql.js <app.html> <pedido.json>   -> aplica cfg/eventos/linhas do JSON
const reqPath = process.argv[3];
if (reqPath) {
  const req = JSON.parse(fs.readFileSync(reqPath, 'utf8'));
  if (req.cfg) Object.assign(api.E().cfg, req.cfg);
  if (req.eventos) api.E().eventos = req.eventos;
  if (req.linhas) api.E().linhas = req.linhas;
} else {
  api.exemplo();   // preenche com o cenário de exemplo que já existe no app
}
console.log(api.montaSql());
