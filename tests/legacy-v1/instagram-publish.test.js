// v1.7: botão "Publicar no Instagram" no gerador (carrossel/cartão).
// Visível SÓ com o Instagram conectado (status do Worker). Ao tocar, envia as
// imagens exportadas + legenda ao Worker, mostra "Publicando…" e depois o link.
// Depois de publicar, vira "Publicado ✓" e não reenvia — o estado fica guardado
// na spec salva, então reabrir o post não republica por acidente.
// node tests/instagram-publish.test.js
const assert = require('assert');
const fs = require('node:fs');
const vm = require('node:vm');
const SRC = fs.readFileSync(__dirname + '/../gerador-ui.js', 'utf8');
let n = 0; const ok = (c, m) => { assert(c, m); n++; };

const ORIGIN = 'https://webdiet-mcp.vmartellacci.workers.dev';
const PERMALINK = 'https://www.instagram.com/p/ABC123xyz/';

class El {
  constructor(tag) { this.tagName = tag; this.children = {}; this.handlers = {}; this.style = {}; this.value = ''; this.checked = false; this.textContent = ''; this.innerHTML = ''; this.hidden = false; this.disabled = false; this.width = 0; this.height = 0; this.href = ''; this.src = ''; this.kids = []; }
  setAttribute() {} getAttribute() { return null; }
  appendChild(c) { this.kids.push(c); return c; }
  addEventListener(t, f) { (this.handlers[t] = this.handlers[t] || []).push(f); }
  removeEventListener() {}
  querySelector(sel) { if (!this.children[sel]) this.children[sel] = new El(sel); return this.children[sel]; }
  querySelectorAll() { return []; }
  get classList() { return { add() {}, remove() {}, toggle() {} }; }
  click() { if (this.onclick) this.onclick(); }
}

class FakeSignal {
  constructor() { this.aborted = false; this._ls = []; }
  addEventListener(t, f) { if (t === 'abort') this._ls.push(f); }
  _fire() { this.aborted = true; this._ls.slice().forEach((f) => f()); }
}
class FakeAbortController {
  constructor() { this.signal = new FakeSignal(); }
  abort() { this.signal._fire(); }
}

function makeEnv({ fetchImpl, slides = 2 }) {
  const store = new Map([['wd.mcp.convite', 'teste-chave-123456']]); // v1.8: aparelho com convite (a chave vai no cabeçalho)
  const ls = { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) };
  const els = new Map();
  const bySel = (s) => { if (!els.has(s)) els.set(s, new El(s)); return els.get(s); };
  const timers = [];
  const fetchCalls = [];
  let fetchFn = fetchImpl || (async () => { throw new TypeError('Failed to fetch'); });
  const fakeCanvas = { width: 1080, height: 1350, toBlob(cb) { cb(new Blob(['x'], { type: 'image/png' })); }, getContext: () => ({ drawImage() {} }) };
  const sb = {
    console, localStorage: ls, toast: () => {},
    setTimeout: (f) => { timers.push(f); return timers.length; },
    clearTimeout: () => {},
    AbortController: FakeAbortController,
    fetch: (u, o) => { fetchCalls.push([u, o]); return fetchFn(u, o); },
    btoa: (s) => Buffer.from(String(s), 'utf8').toString('base64'),
    confirm: () => true, scrollTo() {}, addEventListener() {},
    location: { hash: '', search: '', pathname: '/' },
    history: { replaceState() {} },
    FormData, Blob, File, URL, URLSearchParams,
    WD: {
      VERSION: '1.7', themes: {},
      loadFonts: async () => {},
      loadImage: async () => { throw new Error('sem foto'); },
      renderAll: async () => Array.from({ length: slides }, () => ({ canvas: fakeCanvas })),
      renderSlide: async () => ({ canvas: fakeCanvas, info: {} }),
    },
    WDSpec: { parseRoute: () => ({ type: null, hasLink: false }), typeOf: () => null, normalizeSpec: (t, s) => ({ ok: true, spec: s }), normalizeTexto: () => ({ ok: true, opts: {} }) },
    TNT: { VERSION: '1.7', toast: () => {}, setChrome: () => {}, applyBrowserTheme: () => {}, chromeName: () => 'WebDiet' },
    TNTVault: { unlocked: false, isUnlocked: () => false, isLockable: () => false, ensure: async () => false, on: () => {}, lock: () => {} },
    document: {
      querySelector: (s) => bySel(s), querySelectorAll: () => [],
      getElementById: (id) => bySel('#' + id), createElement: (tag) => new El(tag),
      activeElement: null, title: '', addEventListener() {}, head: new El('head'), body: new El('body'),
    },
  };
  sb.window = sb;
  vm.createContext(sb);
  vm.runInContext(SRC, sb, { filename: 'gerador-ui.js' });
  return { Gen: sb.TNTGen, Ig: sb.TNTIg, sb, els, bySel, timers, fetchCalls, ls, setFetch: (f) => { fetchFn = f; } };
}

const flush = async () => { for (let i = 0; i < 6; i++) await new Promise((r) => setImmediate(r)); };
const resp = (body, okStatus = true) => ({ status: okStatus ? 200 : 400, ok: okStatus, json: async () => body });
const connectedFetch = (publishImpl) => async (u) => {
  if (String(u).endsWith('/instagram/status')) return resp({ connected: true, username: 'viviomed', ig_user_id: '999' });
  if (String(u).endsWith('/instagram/feed')) return resp({ connected: true, profile: { username: 'viviomed' }, media: [] });
  if (String(u).endsWith('/instagram/publish')) return publishImpl(u);
  throw new Error('URL inesperada: ' + u);
};

(async () => {
  // (A) legenda e estado do botão (puros)
  let e = makeEnv({ fetchImpl: connectedFetch(async () => resp({ post_url: PERMALINK, media_id: 'MEDIA123' })) });
  const cap = e.Gen.publishCaption({ capa: { headline: 'A *força* importa', sub: 'Estudo com 120 adultos' }, handle: '@viviomed' });
  ok(cap === 'A força importa\nEstudo com 120 adultos\n@viviomed', 'A1 legenda: manchete sem *, subtítulo e arroba');
  ok(e.Gen.publishCaption({ capa: { headline: '', sub: '' }, handle: '' }) === '', 'A2 legenda vazia sem conteúdo');
  ok(e.Gen.publishCaption({ legenda: 'Legenda completa\n\ncom fonte e #hashtags', capa: { headline: 'Manchete', sub: 'Sub' }, handle: '@vivio.med' }) === 'Legenda completa\n\ncom fonte e #hashtags', 'A3 legenda completa da spec tem prioridade sobre manchete+sub');
  const S = e.Gen.publishButtonState;
  ok(S({ connected: false, published: false }) === 'hidden', 'A3 botão: escondido sem conexão');
  ok(S({ connected: true, published: false }) === 'ready', 'A4 botão: pronto quando conectado');
  ok(S({ connected: true, published: false, publishing: true }) === 'publishing', 'A5 botão: publicando');
  ok(S({ connected: true, published: true }) === 'again', 'A6 botão: publicar de novo quando já publicado');
  ok(S({ connected: false, published: true }) === 'hidden', 'A7 botão: escondido sem conexão, mesmo publicado');

  // (B) conectado: botão aparece, publica o carrossel (2 imagens + legenda) e vira Publicado ✓ com o link
  e = makeEnv({ fetchImpl: connectedFetch(async () => resp({ post_url: PERMALINK, media_id: 'MEDIA123' })) });
  e.Gen.open('carrossel');
  await flush();
  ok(e.bySel('#gPublish').hidden === false, 'B1 conectado: botão visível');
  ok(e.bySel('#gPublish').textContent === 'Publicar no Instagram', 'B2 conectado: texto do botão');
  e.Gen.state().spec.capa.headline = 'Manchete *teste*';
  e.Gen.state().spec.capa.sub = '';
  e.Gen.state().spec.handle = '';
  e.bySel('#gPublish').click();
  await flush();
  const pub = e.fetchCalls.filter(([u]) => String(u).endsWith('/instagram/publish'));
  ok(pub.length === 1, 'B3 publicar: 1 chamada ao Worker');
  ok(pub[0][1].method === 'POST', 'B4 publicar: POST');
  ok(pub[0][1].body.getAll('images').length === 2, 'B5 publicar: 2 imagens enviadas');
  ok(pub[0][1].body.get('caption') === 'Manchete teste', 'B6 publicar: legenda sem *');
  ok(e.bySel('#gPublish').textContent === 'Publicar de novo', 'B7 publicar: botão vira Publicar de novo');
  ok(e.bySel('#gPublish').disabled === false, 'B8 publicar: botão continua clicável');
  ok(e.bySel('#gPubResult').hidden === false, 'B9 publicar: link visível');
  const saved = JSON.parse(e.ls.getItem('tnt.gen.v1'));
  ok(saved.carrossel.spec.publicado && saved.carrossel.spec.publicado.post_url === PERMALINK, 'B10 publicar: estado guardado na spec salva');
  e.bySel('#gPublish').click(); // segundo toque, com confirmação, republica como post novo
  await flush();
  ok(e.fetchCalls.filter(([u]) => String(u).endsWith('/instagram/publish')).length === 2, 'B11 publicar: segundo toque confirmado republica');

  // (C) reabrir o post não republica: o botão já abre como Publicado ✓
  e.Gen.open('carrossel');
  await flush();
  ok(e.bySel('#gPublish').textContent === 'Publicar de novo', 'C1 reabrir: botão mostra Publicar de novo');
  ok(e.bySel('#gPublish').disabled === false, 'C2 reabrir: botão clicável');
  ok(e.fetchCalls.filter(([u]) => String(u).endsWith('/instagram/publish')).length === 2, 'C3 reabrir: nenhuma publicação automática');

  // (D) não conectado: botão escondido
  e = makeEnv({ fetchImpl: async (u) => {
    if (String(u).endsWith('/instagram/status')) return resp({ connected: false });
    throw new Error('URL inesperada: ' + u);
  } });
  e.Gen.open('cartao');
  await flush();
  ok(e.bySel('#gPublish').hidden === true, 'D1 não conectado: botão escondido');

  // (E) erro do Worker: mostra o erro em pt-BR e permite tentar de novo
  e = makeEnv({ fetchImpl: connectedFetch(async () => resp({ error: 'Instagram não conectado. Conecte a conta antes de publicar.' }, false)) });
  e.Gen.open('cartao');
  await flush();
  e.Gen.state().spec.capa.headline = 'Manchete';
  e.bySel('#gPublish').click();
  await flush();
  ok(e.bySel('#gPublish').disabled === false, 'E1 erro: botão volta a ficar ativo');
  ok(e.bySel('#gPublish').textContent === 'Publicar no Instagram', 'E2 erro: texto volta ao normal');
  ok(e.bySel('#gPubResult').hidden === false, 'E3 erro: mensagem visível');
  ok(e.bySel('#gPubResult').textContent.includes('Instagram não conectado'), 'E4 erro: mensagem em pt-BR');
  ok(!e.Gen.state().spec.publicado, 'E5 erro: nada marcado como publicado');

  console.log(`instagram-publish tests OK (${n} checks)`);
})().catch((e) => { console.error(e); process.exit(1); });
