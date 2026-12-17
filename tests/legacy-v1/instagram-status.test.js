// v1.7: tela Conectar Instagram — status lido do Worker /instagram/status.
// Conectado como @handle / não conectado / falha de rede (nunca "conectado" sem
// confirmação do servidor). O botão aponta para o Worker /instagram/connect.
// A base do Worker vem do endereço do MCP guardado no aparelho; sem ele, vale a
// origem pública do Worker. Nada de segredo no app.
// node tests/instagram-status.test.js
const assert = require('assert');
const fs = require('node:fs');
const vm = require('node:vm');
const SRC = fs.readFileSync(__dirname + '/../gerador-ui.js', 'utf8');
let n = 0; const ok = (c, m) => { assert(c, m); n++; };

const ORIGIN = 'https://webdiet-mcp.vmartellacci.workers.dev';
const KEY = 'teste-chave-123456';

class El {
  constructor(tag) { this.tagName = tag; this.children = {}; this.handlers = {}; this.style = {}; this.value = ''; this.checked = false; this.textContent = ''; this.innerHTML = ''; this.hidden = false; this.disabled = false; this.width = 0; this.height = 0; this.href = ''; }
  setAttribute() {} getAttribute() { return null; }
  appendChild(c) { return c; }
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

function makeEnv({ key = KEY, fetchImpl }) { // v1.8: o aparelho do Victor tem o convite; key: '' simula aparelho sem convite
  const store = new Map();
  if (key) store.set('wd.mcp.convite', key);
  const ls = { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) };
  const els = new Map();
  const bySel = (s) => { if (!els.has(s)) els.set(s, new El(s)); return els.get(s); };
  const timers = [];
  const fetchCalls = [];
  let fetchFn = fetchImpl || (async () => { throw new TypeError('Failed to fetch'); });
  const sb = {
    console, localStorage: ls, toast: () => {},
    setTimeout: (f) => { timers.push(f); return timers.length; },
    clearTimeout: () => {},
    AbortController: FakeAbortController,
    fetch: (u, o) => { fetchCalls.push([u, o]); return fetchFn(u, o); },
    btoa: (s) => Buffer.from(String(s), 'utf8').toString('base64'),
    confirm: () => true, scrollTo() {}, addEventListener() {},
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
  return { Ig: sb.TNTIg, sb, els, bySel, timers, fetchCalls, ls, setFetch: (f) => { fetchFn = f; } };
}

const flush = async () => { for (let i = 0; i < 3; i++) await new Promise((r) => setImmediate(r)); };
const statusResp = (body) => ({ status: 200, ok: true, json: async () => body });

(async () => {
  // (A) statusOf puro: conectado / não conectado / verificando / falha
  let e = makeEnv({});
  const S = e.Ig.statusOf, now = Date.now();
  ok(S({ connected: false, checking: false, failed: false, now }) === 'off', 'A1 não conectado: off');
  ok(S({ connected: true, username: 'viviomed', checking: false, failed: false, now }) === 'on', 'A2 conectado: on');
  ok(S({ connected: false, checking: true, failed: false, now }) === 'checking', 'A3 verificando: checking');
  ok(S({ connected: false, checking: false, failed: true, now }) === 'fail', 'A4 falha: fail');
  ok(S({ connected: false, checking: false, failed: false, now }) === 'off', 'A5 sem falha e sem conexão: off (não fail)');
  ok(S({ connected: true, canPublish: false, checking: false, failed: false, now }) === 'nopub', 'A6 conectado sem permissão de publicar: nopub');
  ok(S({ connected: true, canPublish: null, checking: false, failed: false, now }) === 'on', 'A7 permissão desconhecida: on (não inventa problema)');

  // (B) Worker diz conectado: abre a tela, verifica sozinho, mostra o @ e o selo Conectado
  e = makeEnv({ fetchImpl: async () => statusResp({ connected: true, username: 'viviomed', ig_user_id: '999' }) });
  e.Ig.render();
  ok(e.fetchCalls.length === 1, 'B1 conectado: verifica o status ao abrir');
  ok(e.fetchCalls[0][0] === ORIGIN + '/instagram/status', 'B2 conectado: GET no /instagram/status do Worker');
  await flush();
  ok(e.bySel('#igStatus').className === 'cstatus on', 'B3 conectado: status ligado');
  ok(e.bySel('#igStatusTitle').textContent.includes('@viviomed'), 'B4 conectado: título mostra o @ da conta');
  ok(e.bySel('#igConnect').href === ORIGIN + '/instagram/connect', 'B5 conectado: botão aponta para o /instagram/connect do Worker');
  e.Ig.syncCard();
  ok(e.bySel('#igState').hidden === false && e.bySel('#igState').textContent === 'Conectado', 'B6 conectado: selo Conectado no cartão da Home');

  // (C) Worker diz não conectado: título neutro, botão aponta para o connect, selo escondido
  e = makeEnv({ fetchImpl: async () => statusResp({ connected: false }) });
  e.Ig.render();
  await flush();
  ok(e.bySel('#igStatus').className === 'cstatus off', 'C1 não conectado: status off');
  ok(e.bySel('#igStatusTitle').textContent.includes('não conectado'), 'C2 não conectado: título diz que não está conectado');
  ok(e.bySel('#igConnect').href === ORIGIN + '/instagram/connect', 'C3 não conectado: botão aponta para o connect');
  e.Ig.syncCard();
  ok(e.bySel('#igState').hidden === true, 'C4 não conectado: selo escondido');

  // (D) rede fora: falha graciosa — nunca "conectado", texto explica que não deu para verificar
  e = makeEnv({ fetchImpl: async () => { throw new TypeError('Failed to fetch'); } });
  e.Ig.render();
  await flush();
  ok(e.bySel('#igStatus').className === 'cstatus fail', 'D1 rede: status falha (nunca ligado)');
  ok(e.bySel('#igStatusTitle').textContent.includes('Não consegui verificar'), 'D2 rede: título diz que não deu para verificar');
  ok(e.bySel('#igStatusSub').textContent.length > 0, 'D3 rede: subtítulo explica');
  e.Ig.syncCard();
  ok(e.bySel('#igState').hidden === true, 'D4 rede: selo escondido (não afirma nada)');

  // (E) base do Worker: sem convite guardado, usa a origem pública do Worker
  e = makeEnv({ key: '', fetchImpl: async () => statusResp({ connected: false }) });
  ok(e.Ig.workerOrigin() === ORIGIN, 'E1 sem convite: origem pública do Worker');
  e = makeEnv({ key: KEY, fetchImpl: async () => statusResp({ connected: false }) });
  ok(e.Ig.workerOrigin() === ORIGIN, 'E2 com convite: mesma origem pública (o endereço do MCP é do mesmo Worker)');

  // (F) botão "Verificar de novo" testa outra vez; timeout vira falha com texto próprio
  e = makeEnv({ fetchImpl: async () => statusResp({ connected: false }) });
  e.Ig.render();
  await flush();
  ok(e.fetchCalls.length === 1, 'F1 verificar: primeiro teste ao abrir');
  e.bySel('#igCheck').click();
  await flush();
  ok(e.fetchCalls.length === 2, 'F2 verificar: botão testa de novo');
  e = makeEnv({ fetchImpl: (u, o) => new Promise((_, rej) => { const er = new Error('aborted'); er.name = 'AbortError'; o.signal.addEventListener('abort', () => rej(er)); }) });
  e.Ig.render();
  ok(e.timers.length >= 1, 'F3 timeout: watchdog armado');
  e.timers[0]();
  await flush();
  ok(e.bySel('#igStatus').className === 'cstatus fail', 'F4 timeout: falha depois do watchdog');
  ok(e.bySel('#igStatusTitle').textContent.includes('Não consegui verificar'), 'F5 timeout: texto de falha');

  // (G2) conectado sem permissão de publicar: status avisa antes do Publicar falhar
  e = makeEnv({ fetchImpl: async () => statusResp({ connected: true, username: 'vivio.med', ig_user_id: '999', can_publish: false, missing_permissions: ['instagram_content_publish'] }) });
  e.Ig.render();
  await flush();
  ok(e.bySel('#igStatus').className === 'cstatus nopub', 'G2a nopub: classe de status própria');
  ok(e.bySel('#igStatusTitle').textContent.includes('sem permissão de publicar'), 'G2b nopub: título diz que não publica');
  ok(e.bySel('#igStatusSub').textContent.includes('instagram_content_publish'), 'G2c nopub: subtítulo nomeia a permissão que falta');
  ok(e.bySel('#igConnect').textContent === 'Reconectar Instagram', 'G2d nopub: botão vira Reconectar');
  e.Ig.syncCard();
  ok(e.bySel('#igState').textContent === 'Sem permissão de publicar', 'G2e nopub: selo da Home não diz Conectado');

  // (H) v1.8: chave do convite no cabeçalho; sem convite não chama o servidor e explica; 401 vira o mesmo aviso
  e = makeEnv({ fetchImpl: async () => statusResp({ connected: false }) });
  e.Ig.render(); await flush();
  ok(e.fetchCalls[0][1] && e.fetchCalls[0][1].headers && e.fetchCalls[0][1].headers.Authorization === 'Bearer ' + KEY, 'H1 status manda Authorization: Bearer <convite>');
  ok(!String(e.fetchCalls[0][0]).includes(KEY), 'H2 a chave nunca vai na URL');
  e = makeEnv({ key: '', fetchImpl: async () => statusResp({ connected: true, username: 'x' }) });
  e.Ig.render(); await flush();
  ok(e.fetchCalls.length === 0, 'H3 sem convite: nem chama o servidor');
  ok(e.bySel('#igStatus').className === 'cstatus nokey', 'H4 sem convite: status nokey');
  ok(e.bySel('#igStatusTitle').textContent.includes('Falta o convite'), 'H5 sem convite: título claro');
  ok(/convite/.test(e.bySel('#igStatusSub').textContent), 'H6 sem convite: subtítulo explica o caminho');
  e = makeEnv({ fetchImpl: async () => ({ status: 401, ok: false, json: async () => ({ error: 'x' }) }) });
  e.Ig.render(); await flush();
  ok(e.bySel('#igStatus').className === 'cstatus nokey', 'H7 401 do servidor: status nokey (nunca conectado)');
  // conectar: POST + Bearer, abre a URL do diálogo devolvida
  let opened = null;
  e = makeEnv({ fetchImpl: async (u, o) => (o && o.method === 'POST') ? ({ status: 200, ok: true, json: async () => ({ url: 'https://www.facebook.com/v21.0/dialog/oauth?state=abc' }) }) : statusResp({ connected: false }) });
  e.sb.window.open = () => { const w = { closed: false, location: {} }; opened = w; return w; };
  await e.Ig.startConnect({ preventDefault() {} });
  const cc = e.fetchCalls.find((c) => c[1] && c[1].method === 'POST');
  ok(cc && cc[0] === ORIGIN + '/instagram/connect' && cc[1].headers.Authorization === 'Bearer ' + KEY, 'H8 conectar: POST /instagram/connect com a chave no cabeçalho');
  ok(opened && opened.location.href === 'https://www.facebook.com/v21.0/dialog/oauth?state=abc', 'H9 conectar: abre o diálogo do Facebook devolvido');
  e = makeEnv({ key: '', fetchImpl: async () => statusResp({ connected: false }) });
  await e.Ig.startConnect({ preventDefault() {} });
  ok(e.fetchCalls.length === 0, 'H10 conectar sem convite: não chama o servidor (avisa)');

  // (I) v1.8: acesso perto de vencer — o status avisa para reconectar
  e = makeEnv({ fetchImpl: async () => statusResp({ connected: true, username: 'vivio.med', ig_user_id: '999', can_publish: true, token_days_left: 4, token_warning: 'O acesso ao Instagram vence em 4 dia(s). Toque em Reconectar Instagram.' }) });
  e.Ig.render(); await flush();
  ok(e.bySel('#igStatus').className === 'cstatus on' && /vence em 4 dia/.test(e.bySel('#igStatusSub').textContent), 'I1 aviso de vencimento no subtítulo do status');
  // (G) textos de status (puros) — nenhum inventa @ nem token
  const T = e.Ig.statusText;
  ok(T('on', 'viviomed').includes('@viviomed'), 'G1 texto on traz o @');
  ok(T('off', null).includes('não conectado'), 'G2 texto off');
  ok(T('fail', null).includes('Não consegui verificar'), 'G3 texto fail');
  ok(T('checking', null).includes('Verificando'), 'G4 texto checking');

  console.log(`instagram-status tests OK (${n} checks)`);
})().catch((e) => { console.error(e); process.exit(1); });
