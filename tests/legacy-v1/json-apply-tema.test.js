// v1.7: o JSON colado no "Avançado" abre o tipo certo sozinho, e o tema do link é respeitado.
// - gJsonApply lê o "tipo" do JSON: carrossel/cartão aplicam no gerador (trocando de tela se preciso);
//   texto vai para o editor Texto no Traço via TNT.importTexto.
// - importSpec: link com tema protegido destravado usa a arroba do tema (não carimba @webdiet.com.br
//   num post VivioMed); trancado, a arroba protegida fica retida (abre em WebDiet).
// - Fixture do Victor (carrossel de potássio oral / JAHA 2026): o spec veio com handle "@viviomed"
//   mas SEM o campo "tema" — e o app caiu em WebDiet. O teste prova os dois lados: sem "tema"
//   (e cofre trancado) o app não tem como saber que é VivioMed; com "tema":"viviomed", abre em VivioMed.
// node tests/json-apply-tema.test.js
const assert = require('assert');
const fs = require('node:fs');
const vm = require('node:vm');
const SRC = fs.readFileSync(__dirname + '/../gerador-ui.js', 'utf8');
const SPEC_SRC = fs.readFileSync(__dirname + '/../spec.js', 'utf8');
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

function makeEnv({ unlocked }) {
  const store = new Map();
  const ls = { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) };
  const vault = makeVault(); vault.unlocked = !!unlocked;
  const imported = [];
  const els = new Map();
  const bySel = (s) => { if (!els.has(s)) els.set(s, new El(s)); return els.get(s); };
  const sb = {
    console, localStorage: ls,
    setTimeout: () => 0, clearTimeout: () => {}, // relógio falso: draw() nunca roda
    confirm: () => true, scrollTo() {}, addEventListener() {},
    TNT: { VERSION: 'v1.7', toast: () => {}, setChrome: () => {}, importTexto: (opts) => { imported.push(opts); return { backedUp: false, photo: Promise.resolve(true) }; } },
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
  vm.runInContext(SPEC_SRC, sb, { filename: 'spec.js' });
  vm.runInContext(SRC, sb, { filename: 'gerador-ui.js' });
  // WD só depois do load: se existisse antes, o Shell.init rodaria a rota; o gerador lê window.WD na hora de usar.
  // O tema protegido só está registrado quando destravado (no app real, é o plugin destravado que registra).
  sb.WD = { VERSION: 'v1.7', themes: unlocked ? { viviomed: FAKE_THEME } : {}, loadFonts: async () => true, renderSlide: FAKE_THEME.renderSlide, renderAll: async () => [] };
  return { Gen: sb.TNTGen, vault, imported, el: bySel, sb };
}

// Fixture do Victor: carrossel de potássio oral / JAHA 2026, como o MCP emitiu —
// com handle "@viviomed" mas SEM o campo "tema" (chaves exatas do spec decodificado).
const FIXTURE_POTASSIO = {
  estilo: 'ofit', layout: 'sobre', swatch: 'grafite', miolo: 'claro', formato: 'post', textoModo: 'auto',
  handle: '@viviomed', credito: 'Foto: Wikimedia Commons, CC BY 2.0',
  foto: 'https://upload.wikimedia.org/wikipedia/commons/thumb/1/2f/Banana.jpg/1920px-Banana.jpg',
  capa: { tag: 'Estudo · JAHA 2026', headline: 'Potássio oral *protege* o coração?', sub: 'Revisão com adultos, potássio na dieta e suplemento', rodape: 'Arraste para o lado' },
  slides: [
    { tipo: 'texto', tag: 'O achado', titulo: 'Mais potássio, *menos* eventos', corpo: 'O estudo acompanhou adultos e comparou ingestão de potássio com eventos cardiovasculares.', foto: false },
    { tipo: 'fonte', tag: 'Fonte e limites', titulo: 'De onde vem *isso*', citacao: 'Autor et al. J Am Heart Assoc. 2026. doi:10.1161/JAHA.2026.000000', limites: ['Efeito estimado a partir de dados observacionais.'], cta: 'Salve e envie pra um colega' },
  ],
};

async function main() {
  // (a) gJsonApply: JSON de cartão colado na tela do carrossel troca de tela sozinho
  let e = makeEnv({ unlocked: true });
  e.Gen.open('carrossel');
  e.el('#gJson').value = JSON.stringify({ tipo: 'cartao', tema: 'viviomed', capa: { tag: 'Estudo · JAHA 2026', headline: 'Manchete do *cartão*', sub: 'Linha de apoio' } });
  e.el('#gJsonApply').click();
  ok(e.Gen.state().type === 'cartao', '(a) JSON de cartão: troca para a tela do cartão');
  ok(e.Gen.state().spec.capa.headline === 'Manchete do *cartão*', '(a) JSON de cartão: manchete aplicada');
  ok(e.Gen.state().spec.tema === 'viviomed', '(a) JSON de cartão: tema viviomed respeitado');
  ok(e.Gen.state().spec.handle === '@viviomed', '(a) JSON de cartão: arroba do tema, não a do WebDiet');

  // (b) gJsonApply: JSON de texto vai para o editor Texto no Traço
  e = makeEnv({ unlocked: true });
  e.Gen.open('carrossel');
  e.el('#gJson').value = JSON.stringify({ tipo: 'texto', text: 'o potássio protege o coração', theme: 'viviomed', mode: 'block', format: 'post' });
  e.el('#gJsonApply').click();
  ok(e.imported.length === 1, '(b) JSON de texto: importTexto chamado uma vez');
  ok(e.imported[0].text === 'o potássio protege o coração', '(b) JSON de texto: frase levada');
  ok(e.imported[0].theme === 'viviomed', '(b) JSON de texto: tema viviomed levado');

  // (c) gJsonApply: JSON de carrossel na própria tela continua funcionando (comportamento antigo)
  e = makeEnv({ unlocked: false });
  e.Gen.open('carrossel');
  e.el('#gJson').value = JSON.stringify({ tipo: 'carrossel', capa: { tag: 'Estudo · JAHA 2026', headline: 'Manchete do *carrossel*', sub: 'Linha de apoio' }, slides: [{ tipo: 'texto', tag: 'O achado', titulo: 'Título', corpo: 'Corpo' }] });
  e.el('#gJsonApply').click();
  ok(e.Gen.state().type === 'carrossel', '(c) JSON de carrossel: fica no carrossel');
  ok(e.Gen.state().spec.capa.headline === 'Manchete do *carrossel*', '(c) JSON de carrossel: manchete aplicada');

  // (F1) Fixture do Victor como veio (sem "tema"), cofre TRANCADO: cai em WebDiet.
  // É o bug que ele viu: sem o campo tema o app não tem como saber que é VivioMed — nem pedir a senha.
  e = makeEnv({ unlocked: false });
  await e.Gen.importSpec('carrossel', { ok: true, spec: JSON.parse(JSON.stringify(FIXTURE_POTASSIO)), foto: '' });
  e.Gen.open('carrossel');
  ok(e.Gen.state().spec.tema == null, '(F1) fixture sem tema + trancado: abre em WebDiet (reproduz o bug do Victor)');
  // (a arroba @viviomed continua no spec: sem tema, o app não sabe que ela é protegida — limitação conhecida, o campo tema é o que resolve)

  // (F1b) Mesmo fixture sem "tema", cofre DESTRAVADO: o caminho "sem tema próprio" aplica o tema destravado.
  e = makeEnv({ unlocked: true });
  await e.Gen.importSpec('carrossel', { ok: true, spec: JSON.parse(JSON.stringify(FIXTURE_POTASSIO)), foto: '' });
  e.Gen.open('carrossel');
  ok(e.Gen.state().spec.tema === 'viviomed', '(F1b) fixture sem tema + destravado: abre em VivioMed pelo caminho sem-tema');

  // (F2) Fixture + "tema":"viviomed", cofre DESTRAVADO: abre em VivioMed.
  e = makeEnv({ unlocked: true });
  const withTema = JSON.parse(JSON.stringify(FIXTURE_POTASSIO)); withTema.tema = 'viviomed';
  await e.Gen.importSpec('carrossel', { ok: true, spec: withTema, foto: '' });
  e.Gen.open('carrossel');
  ok(e.Gen.state().spec.tema === 'viviomed', '(F2) fixture com tema viviomed + destravado: abre em VivioMed');
  ok(e.Gen.state().spec.handle === '@viviomed', '(F2) fixture com tema viviomed: arroba do tema');

  // (F2b) Mesmo fixture + tema, mas com a arroba padrão do WebDiet (o caso do MCP): o import troca para a do tema.
  e = makeEnv({ unlocked: true });
  const withTemaWD = JSON.parse(JSON.stringify(FIXTURE_POTASSIO)); withTemaWD.tema = 'viviomed'; withTemaWD.handle = '@webdiet.com.br';
  await e.Gen.importSpec('carrossel', { ok: true, spec: withTemaWD, foto: '' });
  e.Gen.open('carrossel');
  ok(e.Gen.state().spec.tema === 'viviomed', '(F2b) tema viviomed + arroba WebDiet: abre em VivioMed');
  ok(e.Gen.state().spec.handle === '@viviomed', '(F2b) tema viviomed + arroba WebDiet: a arroba vira a do tema');

  // (F3) Fixture + "tema":"viviomed", cofre TRANCADO: a arroba protegida fica retida (abre em WebDiet; a senha é pedida na rota).
  e = makeEnv({ unlocked: false });
  await e.Gen.importSpec('carrossel', { ok: true, spec: withTema, foto: '' });
  e.Gen.open('carrossel');
  ok(e.Gen.state().spec.handle === '@webdiet.com.br', '(F3) tema viviomed + trancado: arroba protegida retida');

  console.log(`json-apply-tema tests OK (${n} checks)`);
}

main().catch((err) => { console.error(err); process.exit(1); });
