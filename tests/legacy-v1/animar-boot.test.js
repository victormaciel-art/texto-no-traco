// v1.7: Animar sem travar ("Recomeçar tudo") + arranque no tema destravado e
// theme-color do navegador + botão "Recomeçar" no editor Texto no Traço.
// node tests/animar-boot.test.js
// Carrega o script principal real de index.html num vm com DOM mínimo, relógio falso
// e MediaRecorder/canvas falsos. Segue o padrão de tests/vault.test.js (asserts
// contados, sem framework). O que só dá para confirmar no celular do Victor está
// anotado no fim do arquivo.
const assert = require('assert');
const fs = require('node:fs');
const vm = require('node:vm');

let n = 0;
const ok = (c, m) => { assert(c, m); n++; };

function mainSource() {
  const src = fs.readFileSync(__dirname + '/../index.html', 'utf8');
  const blocks = [...src.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((x) => x[1]);
  const main = blocks.find((b) => b.includes('function init()'));
  if (!main) throw new Error('script principal de index.html não encontrado');
  return main;
}
const MAIN = mainSource();

function makeClock() {
  let now = 1000;
  const timers = new Map(); let nextId = 1;
  return {
    now: () => now,
    setTimeout(fn, ms, ...args) { const id = nextId++; timers.set(id, { fn, at: now + (ms || 0), args }); return id; },
    clearTimeout(id) { timers.delete(id); },
    advance(ms) {
      const end = now + ms;
      for (;;) {
        let best = null;
        for (const [id, t] of timers) if (t.at <= end && (!best || t.at < best.t.at)) best = { id, t };
        if (!best) break;
        now = best.t.at; timers.delete(best.id);
        best.t.fn(...best.t.args);
      }
      now = end;
    },
  };
}

const CTX_METHODS = new Set(['save', 'restore', 'translate', 'rotate', 'scale', 'beginPath', 'moveTo', 'lineTo', 'bezierCurveTo', 'quadraticCurveTo', 'arc', 'arcTo', 'ellipse', 'closePath', 'stroke', 'fill', 'fillRect', 'clearRect', 'drawImage', 'clip', 'setLineDash', 'fillText', 'strokeText', 'setTransform', 'resetTransform', 'createPattern', 'createRadialGradient', 'putImageData']);
function makeCtx(ctl, el) {
  const target = {
    canvas: el,
    measureText(text) { return { width: (text || '').length * 10 }; },
    createLinearGradient() { return { addColorStop() {} }; },
    getImageData() { return { data: new Uint8ClampedArray(4) }; },
  };
  return new Proxy(target, {
    get(t, k) {
      if (typeof k === 'symbol') return t[k];
      if (ctl.throwNext) { ctl.throwNext = false; throw new Error('ctx-fake-throw'); }
      if (k in t) return t[k];
      if (CTX_METHODS.has(k)) return () => {};
      return undefined;
    },
    set(t, k, v) { t[k] = v; return true; },
  });
}

const DUMMY_PARENT = { hidden: false, style: {}, classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } }, setAttribute() {}, getAttribute() { return null; }, querySelector() { return null; }, appendChild(c) { return c; } };

class El {
  constructor(tag, env) {
    this.tagName = (tag || 'div').toUpperCase();
    this._env = env;
    this.children = {}; this.style = {}; this.dataset = {};
    this.value = ''; this.checked = false; this.textContent = ''; this.innerHTML = '';
    this.hidden = false; this.disabled = false; this.width = 0; this.height = 0;
    this.className = ''; this.removed = false; this.kids = [];
    this._attrs = {}; this._listeners = {};
    this.classList = {
      s: new Set(),
      add: function (...c) { c.forEach((x) => this.s.add(x)); },
      remove: function (...c) { c.forEach((x) => this.s.delete(x)); },
      toggle: function (c, force) {
        if (force === undefined) { if (this.s.has(c)) { this.s.delete(c); return false; } this.s.add(c); return true; }
        if (force) this.s.add(c); else this.s.delete(c); return !!force;
      },
      contains: function (c) { return this.s.has(c); },
    };
    this.parentElement = DUMMY_PARENT; // nunca null: o app lê .parentElement.hidden
  }
  setAttribute(k, v) { this._attrs[k] = String(v); }
  getAttribute(k) { return k in this._attrs ? this._attrs[k] : null; }
  appendChild(c) { if (c) { this.kids.push(c); c.parentElement = this; } return c; }
  addEventListener(t, f) { (this._listeners[t] = this._listeners[t] || []).push(f); }
  removeEventListener() {}
  querySelector(sel) { if (!this.children[sel]) this.children[sel] = new El(sel, this._env); return this.children[sel]; }
  querySelectorAll() { return []; }
  getContext() { if (!this._ctx) this._ctx = makeCtx(this._env.ctxCtl, this); return this._ctx; }
  captureStream() { return this._env.makeStream(); }
  getBoundingClientRect() { return { width: this.clientWidth || 0, height: this.clientHeight || 0, left: 0, top: 0 }; }
  get clientWidth() { return this._cw || 0; } set clientWidth(v) { this._cw = v; }
  get clientHeight() { return this._ch || 0; } set clientHeight(v) { this._ch = v; }
  remove() { this.removed = true; }
  focus() {} blur() {} select() {} scrollIntoView() {}
  click() { if (this.onclick) this.onclick(); }
}

function makeVault() {
  const handlers = {};
  let readyResolve = null;
  const readyPromise = new Promise((res) => { readyResolve = res; });
  const v = {
    unlocked: false,
    readyCalls: 0,
    ready() { v.readyCalls++; return readyPromise; },
    resolveReady(val) { readyResolve(val); },
    isUnlocked: () => v.unlocked,
    isLockable: (id) => id === 'viviomed',
    ensure: async () => v.unlocked,
    lock() { v.unlocked = false; },
    on(ev, f) { (handlers[ev] = handlers[ev] || []).push(f); },
    fire(ev) { (handlers[ev] || []).slice().forEach((f) => f()); },
    remembered: () => false,
  };
  return v;
}

// tema protegido falso: o bastante para o app aplicar e espelhar no gerador
const FAKE_THEME = {
  id: 'viviomed', name: 'VivioMed',
  state: { bgColor: '#0B3B4A', color: '#EAF6F3', accent: '#37C8A8', font: 'fraunces', mode: 'block', size: 88, spacing: -2.6, offset: 0, shadow: false, signature: false, sigCorner: 'br', lh: 0.96, blockW: 78, repeat: false, logoOn: true, handle: '@viviomed', layout: 'sobre', frame: false, bgStyle: 'plain', wdVariant: 'grafite' },
  variants: { grafite: { label: 'Grafite', bgColor: '#0B3B4A', color: '#EAF6F3', accent: '#37C8A8', logoMode: 'white', emAccent: true } },
  layouts: { sobre: { label: 'Sobre a foto' }, cartao: { label: 'Cartão' }, faixa: { label: 'Faixa' }, tipografico: { label: 'Tipográfico' } },
  meta: { handle: '@viviomed' },
  renderSlide() {},
};

function makeEnv(opts) {
  opts = opts || {};
  const clock = makeClock();
  const env = {
    clock, ctxCtl: { throwNext: false }, mrCtl: { throwOnStart: false },
    recorders: [], streams: [], canvases: [], blobN: 0,
  };
  env.makeStream = () => {
    const track = { stopped: false, stop() { this.stopped = true; } };
    const s = { getTracks() { return [track]; }, tracks: [track] };
    env.streams.push(s);
    return s;
  };
  const bySel = new Map();
  const elFor = (sel) => { if (!bySel.has(sel)) bySel.set(sel, new El(sel, env)); return bySel.get(sel); };
  const store = new Map();
  const ls = {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
  };
  class FakeImage {
    constructor() { this.naturalWidth = 320; this.naturalHeight = 320; this._src = ''; }
    set src(v) { this._src = v; if (this.onload) clock.setTimeout(() => this.onload(), 0); }
    get src() { return this._src; }
  }
  class FakeMediaRecorder {
    static isTypeSupported() { return true; }
    constructor(stream, mrOpts) {
      this.stream = stream; this.mimeType = (mrOpts && mrOpts.mimeType) || 'video/webm';
      this.state = 'inactive'; this.ondataavailable = null; this.onstop = null; this.onerror = null;
      env.recorders.push(this);
    }
    start() {
      if (env.mrCtl.throwOnStart) throw new Error('mr-start-fail');
      this.state = 'recording';
      if (this.ondataavailable) this.ondataavailable({ data: new Blob(['x'], { type: this.mimeType }) });
    }
    stop() {
      if (this.state === 'inactive') return;
      this.state = 'inactive';
      clock.setTimeout(() => { if (this.onstop) this.onstop(); }, 0);
    }
  }
  const rafQ = []; let rafId = 1;
  const documentStub = {
    title: 'WebDiet posts · texto no traço',
    head: new El('head', env),
    body: new El('body', env),
    documentElement: new El('html', env),
    fonts: { load: async () => ({}), ready: Promise.resolve() },
    activeElement: null,
    createElement(tag) { const el = new El(tag, env); if (tag === 'canvas') env.canvases.push(el); return el; },
    getElementById(id) { return elFor('#' + id); },
    querySelector(sel) { return elFor(sel); },
    querySelectorAll() { return []; },
    addEventListener() {},
  };
  const sb = {
    console, Blob, File, TextEncoder, TextDecoder, atob, btoa,
    setTimeout: (fn, ms, ...a) => clock.setTimeout(fn, ms, ...a),
    clearTimeout: (id) => clock.clearTimeout(id),
    requestAnimationFrame: (fn) => { const id = rafId++; rafQ.push({ id, fn }); return id; },
    cancelAnimationFrame: (id) => { const i = rafQ.findIndex((x) => x.id === id); if (i >= 0) rafQ.splice(i, 1); },
    performance: { now: () => clock.now() },
    navigator: {},
    document: documentStub,
    localStorage: ls,
    confirm: (msg) => { env.confirmMsg = msg; return env.confirmAnswer !== false; },
    Image: FakeImage,
    MediaRecorder: FakeMediaRecorder,
    URL: { createObjectURL: () => 'blob:fake-' + (++env.blobN), revokeObjectURL: () => {} },
    innerHeight: 800,
    addEventListener() {},
    scrollTo() {},
    dispatchEvent() {},
  };
  sb.window = sb;
  if (opts.vault) sb.TNTVault = opts.vault;
  if (opts.wd) sb.WD = opts.wd;
  vm.createContext(sb);
  // o <script> do <head>: primeira pintura espera o destrave (rede de 4 s de segurança)
  documentStub.documentElement.classList.add('bootwait');
  clock.setTimeout(() => { documentStub.documentElement.classList.remove('bootwait'); }, 4000);
  vm.runInContext(MAIN, sb, { filename: 'index.html' });
  const settle = async () => { for (let i = 0; i < 5; i++) await new Promise((r) => setImmediate(r)); };
  const pumpFrames = (count, stepMs) => {
    for (let i = 0; i < count; i++) {
      clock.advance(stepMs || 50);
      const q = rafQ.splice(0, rafQ.length);
      for (const { fn } of q) fn(clock.now());
    }
  };
  const drive = async (ms, stepMs) => {
    const steps = Math.ceil(ms / (stepMs || 50));
    for (let i = 0; i < steps; i++) { pumpFrames(1, stepMs || 50); await settle(); }
    clock.advance(10); await settle();
  };
  return {
    sb, env, clock,
    bySel: (sel) => elFor(sel),
    settle, pumpFrames, drive,
    click(sel) { elFor(sel).click(); },
    toastText() { return elFor('#toast').textContent; },
    metaThemeColor() { return elFor('meta[name="theme-color"]').getAttribute('content'); },
    bootwait() { return documentStub.documentElement.classList.contains('bootwait'); },
  };
}

function setupAnim(e) {
  const st = e.sb.__tnt.state;
  st.mode = 'block'; st.text = 'o tempo é o desenho'; st.dur = 4; st.animMode = 'letter';
}

// ---------------- Trabalho A: Animar sem travar ----------------
async function testA() {
  // A1: gravação normal completa e abre o modal; o botão de emergência nunca é desativado
  {
    const e = makeEnv();
    setupAnim(e);
    e.click('#bRec'); await e.settle();
    const rc = e.env.canvases[e.env.canvases.length - 1]; // canvas de gravação (antes dos quadros)
    e.pumpFrames(1, 50); await e.settle();
    ok(e.bySel('#bRec').disabled === true, 'A1: durante a gravação, Gravar fica desativado');
    ok(e.bySel('#bResetAnim').disabled === false, 'A1: durante a gravação, Recomeçar tudo continua ativo');
    ok(e.bySel('#rec').classList.contains('on'), 'A1: overlay gravando… visível');
    await e.drive(4500);
    ok(e.bySel('#sheet').classList.contains('on'), 'A1: modal final abre ao fim da gravação');
    ok(e.bySel('#pv').kids.length === 1, 'A1: vídeo no modal');
    ok(e.bySel('#bRec').disabled === false, 'A1: botões liberados ao fim');
    ok(!e.bySel('#rec').classList.contains('on'), 'A1: overlay some ao fim');
    ok(e.env.streams[0].tracks[0].stopped === true, 'A1: track da stream parada');
    ok(rc.removed === true, 'A1: canvas de gravação removido');
  }
  // A2: exceção no desenho durante a gravação destrava a tela (antes: ficava presa)
  {
    const e = makeEnv();
    setupAnim(e);
    e.click('#bRec'); await e.settle();
    e.pumpFrames(2, 50); await e.settle();
    e.env.ctxCtl.throwNext = true;
    e.pumpFrames(1, 50); await e.settle();
    await e.drive(100);
    ok(/falhou/.test(e.toastText()), 'A2: exceção no desenho → toast de falha, não silêncio');
    ok(e.bySel('#bRec').disabled === false, 'A2: botões liberados após o erro');
    ok(!e.bySel('#rec').classList.contains('on'), 'A2: overlay some após o erro');
    ok(e.env.streams[0].tracks[0].stopped === true, 'A2: track parada após o erro');
  }
  // A3: rAF parado (aba em segundo plano) — o watchdog destrava sozinho
  {
    const e = makeEnv();
    setupAnim(e);
    e.click('#bRec'); await e.settle();
    e.clock.advance(13000); await e.settle(); // duração 4 s + watchdog 8 s, sem rodar nenhum quadro
    e.clock.advance(10); await e.settle();
    ok(/segundo plano/.test(e.toastText()), 'A3: watchdog avisa que a aba ficou em segundo plano');
    ok(e.bySel('#bRec').disabled === false, 'A3: botões liberados pelo watchdog');
    ok(!e.bySel('#rec').classList.contains('on'), 'A3: overlay some pelo watchdog');
    ok(e.env.streams[0].tracks[0].stopped === true, 'A3: track parada pelo watchdog');
  }
  // A4: rec.start() falha — limpa e avisa (antes: UI travada com recording setado)
  {
    const e = makeEnv();
    e.env.mrCtl.throwOnStart = true;
    setupAnim(e);
    e.click('#bRec'); await e.settle();
    ok(/Não consegui iniciar/.test(e.toastText()), 'A4: start falhou → toast');
    ok(e.bySel('#bRec').disabled === false, 'A4: botões liberados após falha no start');
    ok(!e.bySel('#rec').classList.contains('on'), 'A4: overlay some após falha no start');
    ok(e.env.streams[0].tracks[0].stopped === true, 'A4: track parada após falha no start');
  }
  // A5: erro do gravador (onerror) termina a gravação com aviso
  {
    const e = makeEnv();
    setupAnim(e);
    e.click('#bRec'); await e.settle();
    e.pumpFrames(1, 50); await e.settle();
    e.env.recorders[0].onerror(new Error('fake'));
    await e.drive(100);
    ok(/falhou/.test(e.toastText()), 'A5: onerror → toast de falha');
    ok(e.bySel('#bRec').disabled === false, 'A5: botões liberados após onerror');
    ok(!e.bySel('#rec').classList.contains('on'), 'A5: overlay some após onerror');
  }
  // A6: "Recomeçar tudo" funciona mesmo com a gravação travada (sem quadro, sem relógio)
  {
    const e = makeEnv();
    setupAnim(e);
    e.click('#bRec'); await e.settle();
    const rc = e.env.canvases[e.env.canvases.length - 1]; // canvas de gravação
    // simula o travamento: nenhum quadro roda, o relógio não avança (watchdog não dispara)
    e.click('#bResetAnim'); await e.settle();
    ok(e.toastText() === 'animação reiniciada', 'A6: Recomeçar tudo avisa que reiniciou');
    ok(e.bySel('#bRec').disabled === false, 'A6: botões liberados pelo Recomeçar tudo');
    ok(e.bySel('#bPrev').disabled === false, 'A6: Pré-visualizar liberado pelo Recomeçar tudo');
    ok(!e.bySel('#rec').classList.contains('on'), 'A6: overlay some com o Recomeçar tudo');
    ok(e.bySel('#recTxt').textContent === 'gravando…', 'A6: texto do overlay volta ao início');
    ok(e.env.streams[0].tracks[0].stopped === true, 'A6: track parada pelo Recomeçar tudo');
    ok(rc.removed === true, 'A6: canvas removido pelo Recomeçar tudo');
    // e não aparece um segundo aviso depois, quando o relógio andar
    e.clock.advance(5000); await e.settle();
    ok(e.toastText() === 'animação reiniciada', 'A6: nenhum aviso duplicado depois');
  }
  // A7: pré-visualização com erro para e avisa
  {
    const e = makeEnv();
    setupAnim(e);
    e.click('#bPrev'); await e.settle();
    ok(e.bySel('#bPrev').textContent === '■ Parar', 'A7: preview em curso');
    e.env.ctxCtl.throwNext = true;
    e.pumpFrames(1, 50); await e.settle();
    ok(e.bySel('#bPrev').textContent === '▶ Pré-visualizar', 'A7: botão volta após o erro');
    ok(/pré-visualização falhou/.test(e.toastText()), 'A7: toast de falha do preview');
  }
  // A8: cancelar durante a gravação libera a tela
  {
    const e = makeEnv();
    setupAnim(e);
    e.click('#bRec'); await e.settle();
    e.pumpFrames(1, 50); await e.settle();
    e.click('#recCancel');
    e.clock.advance(10); await e.settle();
    ok(/cancelada/.test(e.toastText()), 'A8: cancelar → toast de cancelada');
    ok(e.bySel('#bRec').disabled === false, 'A8: botões liberados ao cancelar');
    ok(!e.bySel('#rec').classList.contains('on'), 'A8: overlay some ao cancelar');
    ok(e.env.streams[0].tracks[0].stopped === true, 'A8: track parada ao cancelar');
  }
  // A9: "Recomeçar tudo" para uma pré-visualização em curso
  {
    const e = makeEnv();
    setupAnim(e);
    e.click('#bPrev'); await e.settle();
    ok(e.bySel('#bPrev').textContent === '■ Parar', 'A9: preview em curso');
    e.click('#bResetAnim'); await e.settle();
    ok(e.bySel('#bPrev').textContent === '▶ Pré-visualizar', 'A9: Recomeçar tudo para o preview');
    ok(e.toastText() === 'animação reiniciada', 'A9: Recomeçar tudo avisa');
  }
  // A10: fechar o modal final sempre destrava (closeSheet à prova de falha)
  {
    const e = makeEnv();
    setupAnim(e);
    e.click('#bRec'); await e.settle();
    await e.drive(4500);
    ok(e.bySel('#sheet').classList.contains('on'), 'A10: modal aberto');
    e.click('#sClose'); await e.settle();
    ok(!e.bySel('#sheet').classList.contains('on'), 'A10: Fechar fecha o modal');
    ok(e.bySel('#bRec').disabled === false, 'A10: botões liberados após fechar');
  }
}

// ---------------- Trabalho B: arranque + theme-color ----------------
async function testB() {
  // B1: destravado por chave lembrada — nasce em VivioMed, sem flash de WebDiet
  {
    const vault = makeVault();
    const e = makeEnv({ vault });
    ok(e.bootwait() === true, 'B1: corpo escondido até o destrave decidir');
    ok(e.sb.TNT.chromeName() === 'WebDiet', 'B1: antes do destrave, ainda WebDiet');
    e.sb.TNT.registerTheme(FAKE_THEME);
    vault.unlocked = true;
    vault.fire('unlock');
    vault.resolveReady(true);
    await e.settle();
    ok(e.sb.TNT.chromeName() === 'VivioMed', 'B1: depois do destrave, VivioMed');
    ok(e.bootwait() === false, 'B1: corpo revelado após o destrave');
    ok(e.metaThemeColor() === '#0B3B4A', 'B1: theme-color = bgColor do tema protegido');
    ok(e.sb.document.documentElement.style.colorScheme === 'dark', 'B1: color-scheme escuro com o tema');
  }
  // B2: trancado — abre em WebDiet na hora, theme-color grafite
  {
    const vault = makeVault();
    const e = makeEnv({ vault });
    vault.resolveReady(false);
    await e.settle();
    ok(e.sb.TNT.chromeName() === 'WebDiet', 'B2: trancado abre em WebDiet');
    ok(e.bootwait() === false, 'B2: corpo revelado');
    ok(e.metaThemeColor() === '#343839', 'B2: theme-color grafite WebDiet');
    ok(e.sb.document.documentElement.style.colorScheme === 'dark', 'B2: color-scheme escuro (grafite)');
  }
  // B3: cofre lento — fallback em 1,5 s para WebDiet, sem travar a abertura
  {
    const vault = makeVault();
    const e = makeEnv({ vault });
    e.clock.advance(1500); await e.settle(); // ready nunca resolve
    ok(e.bootwait() === false, 'B3: fallback revela a página');
    ok(e.sb.TNT.chromeName() === 'WebDiet', 'B3: fallback abre em WebDiet');
    ok(e.metaThemeColor() === '#343839', 'B3: fallback com theme-color grafite');
  }
  // B4: Nanquim não muda a barra do navegador (a marca continua WebDiet)
  {
    const vault = makeVault();
    const e = makeEnv({ vault });
    vault.resolveReady(false);
    await e.settle();
    e.sb.__tnt.applyTheme('nanquim');
    ok(e.metaThemeColor() === '#343839', 'B4: Nanquim → theme-color continua grafite');
  }
  // B5: gerador — theme-color segue o swatch ativo
  {
    const vault = makeVault();
    const e = makeEnv({ vault });
    vault.resolveReady(false);
    await e.settle();
    e.sb.WD = { SW: { grafite: { bg: '#343839' }, lima: { bg: '#DBE826' }, verde: { bg: '#0F6C53' }, claro: { bg: '#FFEFE5' } }, themes: {} };
    e.sb.TNTGen = { state: () => ({ type: 'cartao', spec: { swatch: 'lima' } }) };
    e.bySel('#view-gen').hidden = false;
    e.sb.TNT.applyBrowserTheme();
    ok(e.metaThemeColor() === '#DBE826', 'B5: gerador com swatch lima → theme-color lima');
    e.sb.TNTGen = { state: () => ({ type: 'cartao', spec: { swatch: 'verde' } }) };
    e.sb.TNT.applyBrowserTheme();
    ok(e.metaThemeColor() === '#0F6C53', 'B5: gerador com swatch verde → theme-color verde');
  }
  // B6: link sem tema próprio vira VivioMed quando o destrave chega (nada manual)
  {
    const vault = makeVault();
    const e = makeEnv({ vault });
    e.sb.TNT.importTexto({ text: 'o tempo é o desenho', variant: 'grafite', layout: 'sobre', format: 'story' });
    ok(e.sb.TNT.chromeName() === 'WebDiet', 'B6: link sem tema abre em WebDiet enquanto trancado');
    e.sb.TNT.registerTheme(FAKE_THEME);
    vault.unlocked = true;
    vault.fire('unlock');
    await e.settle();
    ok(e.sb.TNT.chromeName() === 'VivioMed', 'B6: destrave depois do link → vira VivioMed sozinho');
    ok(e.metaThemeColor() === '#0B3B4A', 'B6: theme-color acompanha');
  }
}

// ---------------- "Recomeçar" no editor Texto no Traço ----------------
function setupTextoProject(e, opts) {
  const st = e.sb.__tnt.state;
  st.text = (opts && opts.text !== undefined) ? opts.text : 'minha frase';
  st.strokes = [{ raw: [{ x: 10, y: 10 }, { x: 50, y: 50 }, { x: 90, y: 10 }], path: null, shift: 0, auto: false, am: null }];
  st.mode = 'block';
}
const bakOf = (e) => { const s = e.sb.localStorage.getItem('tnt.project.v1.bak'); return s ? JSON.parse(s) : null; };
const curOf = (e) => { const s = e.sb.localStorage.getItem('tnt.project.v1'); return s ? JSON.parse(s) : null; };

async function testRestart() {
  // R1: Recomeçar zera o projeto e guarda a versão anterior (trancado → WebDiet)
  {
    const vault = makeVault();
    const e = makeEnv({ vault });
    vault.resolveReady(false);
    await e.settle();
    setupTextoProject(e);
    e.click('#bRestart'); await e.settle();
    ok(/Recomeçar do zero/.test(e.env.confirmMsg || ''), 'R1: pede confirmação antes de recomeçar');
    const bak = bakOf(e);
    ok(bak && bak.text === 'minha frase', 'R1: versão anterior guardada com a frase');
    ok(bak && bak.strokes.length === 1, 'R1: versão anterior guardada com o traço');
    const st = e.sb.__tnt.state;
    ok(st.text === '' && st.strokes.length === 0, 'R1: frase e traço zerados');
    ok(st.theme === 'webdiet', 'R1: trancado recomeça em WebDiet');
    ok(e.sb.TNT.chromeName() === 'WebDiet', 'R1: topo continua WebDiet');
    const cur = curOf(e);
    ok(cur && cur.text === '' && cur.strokes.length === 0, 'R1: projeto novo guardado');
    ok(/Recomeçado/.test(e.toastText()), 'R1: avisa que recomeçou e guardou a anterior');
  }
  // R2: destravado → recomeça em VivioMed (o Recomeçar decide sozinho, sem passo manual)
  {
    const vault = makeVault();
    const e = makeEnv({ vault });
    e.sb.TNT.registerTheme(FAKE_THEME);
    vault.unlocked = true;
    vault.fire('unlock');
    vault.resolveReady(true);
    await e.settle();
    ok(e.sb.TNT.chromeName() === 'VivioMed', 'R2: destravado abre em VivioMed');
    e.sb.__tnt.applyTheme('webdiet'); // volta para WebDiet de propósito, com conteúdo, para o Recomeçar decidir
    setupTextoProject(e);
    e.click('#bRestart'); await e.settle();
    ok(e.sb.__tnt.state.theme === 'viviomed', 'R2: destravado recomeça em VivioMed');
    ok(e.sb.TNT.chromeName() === 'VivioMed', 'R2: topo vira VivioMed');
    ok(e.metaThemeColor() === '#0B3B4A', 'R2: theme-color acompanha');
    const bak = bakOf(e);
    ok(bak && bak.text === 'minha frase', 'R2: versão anterior guardada também destravado');
  }
  // R3: trancado recomeça em WebDiet; o destrave que chega depois vira VivioMed sozinho
  {
    const vault = makeVault();
    const e = makeEnv({ vault });
    vault.resolveReady(false);
    await e.settle();
    setupTextoProject(e);
    e.click('#bRestart'); await e.settle();
    ok(e.sb.__tnt.state.theme === 'webdiet', 'R3: trancado recomeça em WebDiet');
    e.sb.TNT.registerTheme(FAKE_THEME);
    vault.unlocked = true;
    vault.fire('unlock');
    await e.settle();
    ok(e.sb.__tnt.state.theme === 'viviomed', 'R3: destrave depois do recomeço → vira VivioMed sozinho');
    ok(e.sb.TNT.chromeName() === 'VivioMed', 'R3: topo acompanha o destrave tardio');
  }
  // R4: Recomeçar para uma gravação em curso e libera a tela (sem abrir o modal depois)
  {
    const e = makeEnv();
    setupAnim(e);
    e.click('#bRec'); await e.settle();
    e.pumpFrames(1, 50); await e.settle();
    ok(e.bySel('#bRestart').disabled === false, 'R4: Recomeçar nunca é desativado na gravação');
    ok(e.bySel('#bRec').disabled === true, 'R4: gravando antes do Recomeçar');
    e.click('#bRestart'); await e.settle();
    ok(e.bySel('#bRec').disabled === false, 'R4: botões liberados pelo Recomeçar');
    ok(!e.bySel('#rec').classList.contains('on'), 'R4: overlay some com o Recomeçar');
    ok(e.env.streams[0].tracks[0].stopped === true, 'R4: track parada pelo Recomeçar');
    ok(e.sb.__tnt.state.text === '', 'R4: projeto zerado mesmo com gravação em curso');
    e.clock.advance(5000); await e.settle();
    ok(!e.bySel('#sheet').classList.contains('on'), 'R4: modal não abre depois do recomeço');
    ok(/Recomeçado/.test(e.toastText()), 'R4: aviso é o do recomeço, não o da animação');
  }
  // R5: cancelar na confirmação não muda nada
  {
    const vault = makeVault();
    const e = makeEnv({ vault });
    vault.resolveReady(false);
    await e.settle();
    setupTextoProject(e);
    e.env.confirmAnswer = false;
    e.click('#bRestart'); await e.settle();
    ok(e.sb.__tnt.state.text === 'minha frase', 'R5: cancelar não muda a frase');
    ok(e.sb.__tnt.state.strokes.length === 1, 'R5: cancelar não muda o traço');
    ok(bakOf(e) === null, 'R5: cancelar não guarda versão anterior');
    ok(e.sb.__tnt.state.theme === 'webdiet', 'R5: cancelar não muda o tema');
  }
  // R5b: cancelar durante a gravação mantém a gravação em curso
  {
    const e = makeEnv();
    setupAnim(e);
    e.click('#bRec'); await e.settle();
    e.pumpFrames(1, 50); await e.settle();
    e.env.confirmAnswer = false;
    e.click('#bRestart'); await e.settle();
    ok(e.bySel('#bRec').disabled === true, 'R5b: cancelar mantém a gravação');
    ok(e.bySel('#rec').classList.contains('on'), 'R5b: overlay continua após cancelar');
    ok(e.sb.__tnt.state.text === 'o tempo é o desenho', 'R5b: cancelar não zera o projeto');
  }
  // R6: projeto já novo, sem conteúdo — não há o que guardar, só avisa projeto novo
  {
    const vault = makeVault();
    const e = makeEnv({ vault });
    vault.resolveReady(false);
    await e.settle();
    e.click('#bRestart'); await e.settle();
    ok(bakOf(e) === null, 'R6: sem conteúdo não há o que guardar');
    ok(e.toastText() === 'Projeto novo', 'R6: sem conteúdo, só avisa projeto novo');
    ok(e.sb.__tnt.state.theme === 'webdiet', 'R6: continua WebDiet');
  }
}

(async () => {
  await testA();
  await testB();
  await testRestart();
  console.log('animar-boot tests OK (' + n + ' checks)');
})().catch((err) => { console.error(err); process.exit(1); });

// O que só dá para confirmar no celular do Victor:
// - O travamento real era rAF parado (aba em segundo plano / Safari) ou exceção no
//   desenho: o teste cobre os dois caminhos com fakes, mas o gatilho de verdade
//   (qual deles acontecia no iPhone dele) só aparece usando o app no celular.
// - MediaRecorder de verdade no Safari (MP4, onstop, erro de codec) e o modal final
//   com o vídeo real: o fake grava um Blob de 1 byte; o caminho feliz de verdade
//   (gravar, ver o vídeo no modal, compartilhar/salvar) precisa do teste no aparelho.
// - O início em VivioMed de verdade (senha real, pacote cifrado) e a barra do
//   navegador mudando de cor no Safari: o teste usa tema e cofre falsos.
