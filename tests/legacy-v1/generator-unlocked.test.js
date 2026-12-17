// v1.7: projeto novo (salvo e intocado conta) abre no tema protegido destravado no cartão/carrossel. node tests/generator-unlocked.test.js
// Carrega o gerador-ui.js de verdade num vm com DOM mínimo, cofre falso e tema falso em WD.themes.
// Também testa o espelhamento defensivo de TNT.registerTheme (index.html) para o WD.
// O relógio é falso (setTimeout não dispara): o draw() nunca roda; o teste cobre open()/applyUnlockedToNew().
const assert = require('assert');
const fs = require('node:fs');
const vm = require('node:vm');
const SRC = fs.readFileSync(__dirname + '/../gerador-ui.js', 'utf8');
const HTML_SRC = fs.readFileSync(__dirname + '/../index.html', 'utf8');
let n = 0; const ok = (c, m) => { assert(c, m); n++; };

class El {
  constructor(tag) { this.tagName = tag; this.children = {}; this.handlers = {}; this.style = {}; this.value = ''; this.checked = false; this.textContent = ''; this.innerHTML = ''; this.hidden = false; this.disabled = false; this.width = 0; this.height = 0; }
  setAttribute() {} getAttribute() { return null; }
  appendChild(c) { return c; }
  addEventListener(t, f) { (this.handlers[t] = this.handlers[t] || []).push(f); }
  removeEventListener() {}
  querySelector(sel) { if (!this.children[sel]) this.children[sel] = new El(sel); return this.children[sel]; }
  querySelectorAll() { return []; }
  get classList() { return { add() {}, remove() {}, toggle() {} }; }
  getContext() { return { drawImage() {}, fillRect() {}, clearRect() {}, getImageData: () => ({ data: new Uint8Array(0) }), putImageData() {}, save() {}, restore() {}, translate() {}, scale() {}, beginPath() {}, closePath() {}, moveTo() {}, lineTo() {}, arcTo() {}, arc() {}, fill() {}, stroke() {}, clip() {}, fillText() {}, measureText: () => ({ width: 0 }), createLinearGradient: () => ({ addColorStop() {} }) }; }
  getBoundingClientRect() { return { width: 0, height: 0 }; }
  toDataURL() { return ''; }
  scrollIntoView() {} select() {} remove() {} focus() {}
  click() { if (this.onclick) this.onclick(); }
}

function makeVault() {
  const handlers = {};
  const v = {
    unlocked: false,
    isUnlocked: () => v.unlocked,
    isLockable: (id) => id === 'viviomed',
    ensure: async () => v.unlocked,
    lock: () => { v.unlocked = false; v.fire('lock'); },
    on: (ev, f) => { (handlers[ev] = handlers[ev] || []).push(f); },
    fire: (ev) => { (handlers[ev] || []).slice().forEach((f) => f()); },
  };
  return v;
}

const FAKE_THEME = {
  id: 'viviomed', name: 'VivioMed',
  meta: {
    handle: '@viviomed',
    layouts: [{ v: 'cartao', label: 'Cartão' }, { v: 'sobre', label: 'Sobre a foto' }, { v: 'faixa', label: 'Faixa' }, { v: 'tipografico', label: 'Tipográfico' }],
    swatches: [{ v: 'grafite', label: 'Grafite' }, { v: 'lima', label: 'Lima' }, { v: 'verde', label: 'Verde' }, { v: 'claro', label: 'Claro' }],
    miolo: [{ v: 'claro', label: 'Claro' }, { v: 'igual', label: 'Igual' }, { v: 'grafite', label: 'Grafite' }, { v: 'verde', label: 'Verde' }],
    defaults: {},
  },
  renderSlide: async () => ({ canvas: { width: 1080, height: 1350 } }),
};

function makeEnv({ unlocked, seedStore }) {
  const store = new Map();
  if (seedStore) store.set('tnt.gen.v1', JSON.stringify(seedStore));
  const ls = { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) };
  const vault = makeVault(); vault.unlocked = !!unlocked;
  const chromeCalls = [];
  const els = new Map();
  const bySel = (s) => { if (!els.has(s)) els.set(s, new El(s)); return els.get(s); };
  const sb = {
    console, localStorage: ls,
    setTimeout: () => 0, clearTimeout: () => {}, // relógio falso: draw() nunca roda
    confirm: () => true, scrollTo() {}, addEventListener() {},
    TNT: { VERSION: 'v1.7', toast: () => {}, setChrome: (id, name) => chromeCalls.push([id, name]) },
    TNTVault: vault,
    document: {
      querySelector: (s) => bySel(s),
      querySelectorAll: () => [],
      getElementById: (id) => bySel('#' + id),
      createElement: (tag) => new El(tag),
      activeElement: null, title: '',
      addEventListener() {}, head: new El('head'), body: new El('body'),
    },
  };
  sb.window = sb;
  vm.createContext(sb);
  vm.runInContext(SRC, sb, { filename: 'gerador-ui.js' });
  // WD só depois do load: se existisse antes, o Shell.init rodaria a rota; o gerador lê window.WD na hora de usar
  sb.WD = { VERSION: 'v1.7', themes: { viviomed: FAKE_THEME }, loadFonts: async () => true, renderSlide: FAKE_THEME.renderSlide, renderAll: async () => [] };
  return { Gen: sb.TNTGen, vault, chromeCalls, ls };
}

// defaults de referência (de um ambiente limpo)
const e0 = makeEnv({ unlocked: false });
const dCartao = e0.Gen.defaults('cartao');
const dCarrossel = e0.Gen.defaults('carrossel');

// (a) cartão sem spec salvo, cofre destravado
let e = makeEnv({ unlocked: true });
e.Gen.open('cartao');
ok(e.Gen.state().spec.tema === 'viviomed', '(a) cartão novo sem spec: abre em viviomed');
ok(e.Gen.state().spec.handle === '@viviomed', '(a) cartão novo: arroba do tema');
ok(e.chromeCalls.some(([id]) => id === 'viviomed'), '(a) cartão novo: chrome segue o tema');

// (b) cartão com spec salvo intocado, cofre destravado
e = makeEnv({ unlocked: true, seedStore: { cartao: { tipo: 'cartao', v: 'v1.7', spec: dCartao } } });
e.Gen.open('cartao');
ok(e.Gen.state().spec.tema === 'viviomed', '(b) cartão salvo intocado: abre em viviomed');
ok(e.Gen.state().spec.handle === '@viviomed', '(b) cartão salvo intocado: arroba do tema');

// (b2) mesmo com tema 'webdiet' explícito no spec salvo
const dWeb = Object.assign({}, dCartao, { tema: 'webdiet' });
e = makeEnv({ unlocked: true, seedStore: { cartao: { tipo: 'cartao', v: 'v1.7', spec: dWeb } } });
e.Gen.open('cartao');
ok(e.Gen.state().spec.tema === 'viviomed', '(b2) cartão salvo intocado com tema webdiet: abre em viviomed');

// (c) cartão com spec salvo EDITADO mantém o tema dele
const dEdit = JSON.parse(JSON.stringify(dCartao)); dEdit.capa.headline = 'Minha manchete';
e = makeEnv({ unlocked: true, seedStore: { cartao: { tipo: 'cartao', v: 'v1.7', spec: dEdit } } });
e.Gen.open('cartao');
ok(e.Gen.state().spec.tema == null, '(c) cartão editado: mantém o tema dele (sem tema)');
ok(e.Gen.state().spec.handle === '@webdiet.com.br', '(c) cartão editado: mantém a arroba dele');

// (c2) editado com tema webdiet explícito também mantém
const dEditWeb = JSON.parse(JSON.stringify(dEdit)); dEditWeb.tema = 'webdiet';
e = makeEnv({ unlocked: true, seedStore: { cartao: { tipo: 'cartao', v: 'v1.7', spec: dEditWeb } } });
e.Gen.open('cartao');
ok(e.Gen.state().spec.tema === 'webdiet', '(c2) cartão editado com tema webdiet: mantém webdiet');

// (d) cofre trancado: tudo fica WebDiet
e = makeEnv({ unlocked: false, seedStore: { cartao: { tipo: 'cartao', v: 'v1.7', spec: dCartao } } });
e.Gen.open('cartao');
ok(e.Gen.state().spec.tema == null, '(d) trancado + salvo intocado: fica WebDiet');
ok(e.Gen.state().spec.handle === '@webdiet.com.br', '(d) trancado: arroba WebDiet');
e = makeEnv({ unlocked: false });
e.Gen.open('cartao');
ok(e.Gen.state().spec.tema == null, '(d) trancado + sem spec: fica WebDiet');

// (e) carrossel: novo / salvo intocado / editado / trancado
e = makeEnv({ unlocked: true });
e.Gen.open('carrossel');
ok(e.Gen.state().spec.tema === 'viviomed', '(e) carrossel novo sem spec: abre em viviomed');
ok(e.Gen.state().spec.handle === '@viviomed', '(e) carrossel novo: arroba do tema');
e = makeEnv({ unlocked: true, seedStore: { carrossel: { tipo: 'carrossel', v: 'v1.7', spec: dCarrossel } } });
e.Gen.open('carrossel');
ok(e.Gen.state().spec.tema === 'viviomed', '(e) carrossel salvo intocado: abre em viviomed');
const dCarEdit = JSON.parse(JSON.stringify(dCarrossel)); dCarEdit.capa.headline = 'Outra manchete';
e = makeEnv({ unlocked: true, seedStore: { carrossel: { tipo: 'carrossel', v: 'v1.7', spec: dCarEdit } } });
e.Gen.open('carrossel');
ok(e.Gen.state().spec.tema == null, '(e) carrossel editado: mantém o tema dele');
e = makeEnv({ unlocked: false, seedStore: { carrossel: { tipo: 'carrossel', v: 'v1.7', spec: dCarrossel } } });
e.Gen.open('carrossel');
ok(e.Gen.state().spec.tema == null, '(e) carrossel trancado: fica WebDiet');

// (f) destrave chega DEPOIS de abrir (evento unlock) com projeto intocado
e = makeEnv({ unlocked: false, seedStore: { cartao: { tipo: 'cartao', v: 'v1.7', spec: dCartao } } });
e.Gen.open('cartao');
ok(e.Gen.state().spec.tema == null, '(f) antes do destrave: WebDiet');
e.vault.unlocked = true; e.vault.fire('unlock');
ok(e.Gen.state().spec.tema === 'viviomed', '(f) destrave depois de abrir: projeto intocado vira viviomed');
ok(e.Gen.state().spec.handle === '@viviomed', '(f) destrave depois de abrir: arroba do tema');

// (g) destrave depois de abrir com projeto EDITADO não troca
e = makeEnv({ unlocked: false, seedStore: { cartao: { tipo: 'cartao', v: 'v1.7', spec: dEdit } } });
e.Gen.open('cartao');
e.vault.unlocked = true; e.vault.fire('unlock');
ok(e.Gen.state().spec.tema == null, '(g) destrave depois de abrir: projeto editado não troca');

// (h) espelhamento de TNT.registerTheme (index.html) para o WD — testa a função real, extraída do arquivo
function extractRegisterTheme(src) {
  const start = src.indexOf('function registerTheme(X) {');
  assert(start >= 0, 'registerTheme encontrada no index.html');
  const lines = src.slice(start).split('\n');
  let end = -1;
  for (let i = 1; i < lines.length; i++) { if (lines[i] === '}') { end = i; break; } }
  assert(end > 0, 'fim de registerTheme encontrado');
  return lines.slice(0, end + 1).join('\n');
}
const REG_SRC = extractRegisterTheme(HTML_SRC);
function runRegisterTheme(X, wd) {
  const sb = { console, EXT: {}, FONTS: [], buildFontUI: () => {}, vaultUI: () => {}, syncUI: () => {}, __X: X };
  if (wd) sb.WD = wd;
  sb.window = sb;
  vm.createContext(sb);
  vm.runInContext(REG_SRC + '\nregisterTheme(__X);', sb, { filename: 'registerTheme' });
  return sb.EXT;
}
const reg1 = {}; const wd1 = { registerTheme: (id, impl) => { reg1[id] = impl; } };
const X1 = { id: 'viviomed', name: 'VivioMed', renderSlide: () => {}, meta: { handle: '@viviomed' } };
const EXT1 = runRegisterTheme(X1, wd1);
ok(EXT1.viviomed === X1, '(h1) registerTheme com renderSlide+meta registra no EXT');
ok(reg1.viviomed === X1, '(h1) registerTheme com renderSlide+meta espelha no WD');
const reg2 = {}; const wd2 = { registerTheme: (id, impl) => { reg2[id] = impl; } };
const X2 = { id: 'viviomed', name: 'VivioMed', state: {} };
const EXT2 = runRegisterTheme(X2, wd2);
ok(EXT2.viviomed === X2, '(h2) registerTheme sem renderSlide registra no EXT');
ok(!reg2.viviomed, '(h2) registerTheme sem renderSlide não espelha no WD');
const X3 = { id: 'viviomed', name: 'VivioMed', renderSlide: () => {}, meta: {} };
const EXT3 = runRegisterTheme(X3, null);
ok(EXT3.viviomed === X3, '(h3) registerTheme sem WD não quebra');

console.log('generator-unlocked tests OK (' + n + ' checks)');
