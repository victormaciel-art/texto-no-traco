// v1.7: status do MCP na tela Conectar — "ligado" só com verificação real e recente.
// Sem convite: desligado. Com convite sem teste: neutro ("endereço pronto"), nunca ligado.
// Ao abrir a tela com convite, o app testa sozinho (POST initialize); o botão é para testar de novo.
// O selo "Ligado" no cartão da tela inicial segue a mesma regra (teste ok nos últimos 10 min).
// node tests/mcp-status.test.js
const assert = require('assert');
const fs = require('node:fs');
const vm = require('node:vm');
const SRC = fs.readFileSync(__dirname + '/../gerador-ui.js', 'utf8');
let n = 0; const ok = (c, m) => { assert(c, m); n++; };

const KEY = 'teste-chave-123456'; // 18 caracteres, válido pelo regex do convite
const BASE = 'https://webdiet-mcp.vmartellacci.workers.dev/mcp/';
const okBody = () => ({ jsonrpc: '2.0', id: 1, result: { protocolVersion: '2025-03-26', capabilities: {}, serverInfo: { name: 'webdiet-mcp', version: '1.0.0' } } });
const okResp = () => ({ status: 200, ok: true, json: async () => okBody() });

class El {
  constructor(tag) { this.tagName = tag; this.children = {}; this.handlers = {}; this.style = {}; this.value = ''; this.checked = false; this.textContent = ''; this.innerHTML = ''; this.hidden = false; this.disabled = false; this.width = 0; this.height = 0; }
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

function makeEnv({ key, ping, fetchImpl }) {
  const store = new Map();
  if (key) store.set('wd.mcp.convite', key);
  if (ping) store.set('wd.mcp.ping.v1', JSON.stringify(ping));
  const ls = { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) };
  const els = new Map();
  const bySel = (s) => { if (!els.has(s)) els.set(s, new El(s)); return els.get(s); };
  const timers = [];
  const fetchCalls = [], motorCalls = [];
  let fetchFn = fetchImpl || (async () => { throw new TypeError('Failed to fetch'); });
  const sb = {
    console, localStorage: ls, toast: () => {},
    setTimeout: (f) => { timers.push(f); return timers.length; },
    clearTimeout: () => {},
    AbortController: FakeAbortController,
    // v1.8: a linha do motor de imagens lê /motor/status à parte — fora da contagem do teste do MCP
    fetch: (u, o) => { if (String(u).endsWith('/motor/status')) { motorCalls.push(u); return Promise.resolve({ ok: true, status: 200, json: async () => ({ online: true }) }); } fetchCalls.push([u, o]); return fetchFn(u, o); },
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
  return { Conn: sb.TNTConn, Shell: sb.TNTShell, sb, els, bySel, timers, fetchCalls, motorCalls, ls, setFetch: (f) => { fetchFn = f; } };
}

const flush = async () => { for (let i = 0; i < 3; i++) await new Promise((r) => setImmediate(r)); };

(async () => {
  // (A) sem convite: desligado, botão desabilitado, nenhum teste, selo escondido
  let e = makeEnv({});
  e.Conn.render();
  ok(e.bySel('#cStatus').className === 'cstatus off', 'A1 sem chave: status off');
  ok(e.bySel('#cStatusTitle').textContent === 'MCP desligado — falta o convite', 'A2 sem chave: título desligado');
  ok(e.bySel('#cPing').disabled === true, 'A3 sem chave: botão Testar desabilitado');
  ok(e.fetchCalls.length === 0, 'A4 sem chave: nenhum teste automático');
  e.Shell.show(null);
  ok(e.bySel('#connState').hidden === true, 'A5 sem chave: selo do cartão escondido');

  // (B) com convite: testa sozinho ao abrir; ok → ligado; selo Ligado; nada mostra a chave
  let resolveFetch;
  e = makeEnv({ key: KEY, fetchImpl: () => new Promise((res) => { resolveFetch = () => res(okResp()); }) });
  e.Conn.render();
  ok(e.fetchCalls.length === 1, 'B1 com chave: teste automático dispara ao abrir');
  ok(e.fetchCalls[0][0] === BASE + KEY, 'B2 teste: POST no endereço com a chave');
  ok(e.fetchCalls[0][1].method === 'POST', 'B3 teste: método POST (GET não basta)');
  ok(JSON.parse(e.fetchCalls[0][1].body).method === 'initialize', 'B4 teste: JSON-RPC initialize');
  await flush();
  ok(e.motorCalls.length === 1 && /\/motor\/status$/.test(e.motorCalls[0]), 'B4m motor: lê o /motor/status (público) uma vez');
  ok(/Motor de imagens ligado/.test(e.bySel('#cMotor').textContent) && e.bySel('#cMotor').hidden === false, 'B4n motor: mostra que o motor está ligado');
  ok(e.bySel('#cStatus').className === 'cstatus checking', 'B5 durante o teste: status verificando');
  resolveFetch(); await flush();
  ok(e.bySel('#cStatus').className === 'cstatus on', 'B6 teste ok: status ligado');
  ok(e.bySel('#cStatusTitle').textContent === 'MCP ligado — servidor respondendo ✓', 'B7 teste ok: título ligado');
  ok(!e.bySel('#cStatusTitle').textContent.includes(KEY) && !e.bySel('#cStatusSub').textContent.includes(KEY), 'B8 título/sub nunca mostram a chave');
  const saved = JSON.parse(e.ls.getItem('wd.mcp.ping.v1'));
  ok(saved && saved.st === 'ok' && typeof saved.at === 'number', 'B9 teste ok: resultado guardado com carimbo de tempo');
  e.Shell.show(null);
  ok(e.bySel('#connState').hidden === false && e.bySel('#connState').textContent === 'Ligado', 'B10 teste ok: selo Ligado no cartão');

  // (C) ok recente guardado: não testa de novo, já abre ligado
  e = makeEnv({ key: KEY, ping: { st: 'ok', at: Date.now() } });
  e.Conn.render();
  ok(e.fetchCalls.length === 0, 'C1 ok recente: não testa de novo');
  ok(e.bySel('#cStatus').className === 'cstatus on', 'C2 ok recente: status ligado sem testar');
  e.Shell.show(null);
  ok(e.bySel('#connState').textContent === 'Ligado', 'C3 ok recente: selo Ligado');

  // (D) ok velho (11 min): neutro e testa de novo
  ok(e.Conn.statusOf({ hasKey: true, ping: { st: 'ok', at: Date.now() - 11 * 60 * 1000 }, pinging: false, now: Date.now() }) === 'ready', 'D0 ok velho: status neutro (ready)');
  e = makeEnv({ key: KEY, ping: { st: 'ok', at: Date.now() - 11 * 60 * 1000 }, fetchImpl: async () => okResp() });
  e.Conn.render();
  ok(e.fetchCalls.length === 1, 'D1 ok velho: testa de novo ao abrir');
  await flush();
  ok(e.bySel('#cStatus').className === 'cstatus on', 'D2 ok velho: volta a ligado depois do teste');

  // (E) rede fora: falha, nunca ligado; selo "Endereço pronto"; teste manual mostra a linha de resultado
  e = makeEnv({ key: KEY, fetchImpl: async () => { throw new TypeError('Failed to fetch'); } });
  e.Conn.render();
  await flush();
  ok(e.bySel('#cStatus').className === 'cstatus fail', 'E1 rede: status falha (nunca ligado)');
  ok(e.bySel('#cStatusTitle').textContent === 'MCP não respondeu', 'E2 rede: título diz que não respondeu');
  ok(e.bySel('#cStatusSub').textContent.includes('Não consegui alcançar o servidor'), 'E3 rede: subtítulo explica');
  ok(e.bySel('#cPingResult').hidden === true, 'E4 teste automático: sem linha de resultado (o bloco de status já diz)');
  e.Shell.show(null);
  ok(e.bySel('#connState').textContent === 'Endereço pronto', 'E5 rede: selo mostra endereço pronto, nunca Ligado');
  e.bySel('#cPing').click();
  ok(e.bySel('#cPingResult').hidden === false, 'E6 manual: linha de resultado aparece');
  await flush();
  ok(e.bySel('#cPingResult').textContent.includes('Não consegui alcançar o servidor'), 'E7 manual: resultado explica a falha');
  ok(e.bySel('#cPingResult').className.includes('err'), 'E8 manual: resultado marcado como erro');

  // (F) 401: chave não aceita
  e = makeEnv({ key: KEY, fetchImpl: async () => ({ status: 401, ok: false, json: async () => ({}) }) });
  e.Conn.render(); await flush();
  ok(e.bySel('#cStatus').className === 'cstatus fail', 'F1 401: status falha');
  ok(e.bySel('#cStatusSub').textContent.includes('chave não foi aceita'), 'F2 401: explica que a chave não foi aceita');

  // (G) timeout: o watchdog de 8 s aborta e vira falha com texto próprio
  e = makeEnv({ key: KEY, fetchImpl: (u, o) => new Promise((_, rej) => { const er = new Error('aborted'); er.name = 'AbortError'; o.signal.addEventListener('abort', () => rej(er)); }) });
  e.Conn.render();
  ok(e.timers.length >= 1, 'G1 timeout: watchdog armado');
  ok(e.bySel('#cStatus').className === 'cstatus checking', 'G2 timeout: verificando enquanto espera');
  e.timers[0](); // dispara o watchdog de 8 s
  await flush();
  ok(e.bySel('#cStatus').className === 'cstatus fail', 'G3 timeout: falha depois do watchdog');
  ok(e.bySel('#cStatusSub').textContent.includes('demorou demais'), 'G4 timeout: explica a demora');

  // (H) 429: pede pausa
  e = makeEnv({ key: KEY, fetchImpl: async () => ({ status: 429, ok: false, json: async () => ({}) }) });
  e.Conn.render(); await flush();
  ok(e.bySel('#cStatusSub').textContent.includes('pausa'), 'H1 429: pede pausa');

  // (I) textos do resultado (puros) — nenhum mostra a chave
  const T = e.Conn.pingText;
  ok(T({ st: 'ok' }).includes('pronto para usar'), 'I1 texto ok');
  ok(T({ st: 'badkey' }).includes('chave não foi aceita'), 'I2 texto badkey');
  ok(T({ st: 'ratelimit' }).includes('pausa'), 'I3 texto ratelimit');
  ok(T({ st: 'http', code: 500 }).includes('500'), 'I4 texto http traz o código');
  ok(T({ st: 'badreply' }).includes('não veio como esperado'), 'I5 texto badreply');
  ok(T({ st: 'timeout' }).includes('demorou demais'), 'I6 texto timeout');
  ok(T({ st: 'network' }).includes('Não consegui alcançar'), 'I7 texto network');
  for (const s of ['ok', 'badkey', 'ratelimit', 'http', 'badreply', 'timeout', 'network']) {
    ok(!T({ st: s, code: 500 }).includes(KEY), 'I8 texto ' + s + ' nunca mostra a chave');
  }

  // (J) statusOf puro
  const S = e.Conn.statusOf, now = Date.now();
  ok(S({ hasKey: false, ping: null, pinging: false, now }) === 'off', 'J1 sem chave: off');
  ok(S({ hasKey: true, ping: null, pinging: false, now }) === 'ready', 'J2 com chave sem teste: ready (nunca ligado)');
  ok(S({ hasKey: true, ping: null, pinging: true, now }) === 'checking', 'J3 verificando');
  ok(S({ hasKey: true, ping: { st: 'ok', at: now }, pinging: false, now }) === 'on', 'J4 ok recente: on');
  ok(S({ hasKey: true, ping: { st: 'ok', at: now - 11 * 60 * 1000 }, pinging: false, now }) === 'ready', 'J5 ok velho: ready');
  ok(S({ hasKey: true, ping: { st: 'network', at: now }, pinging: false, now }) === 'fail', 'J6 falha recente: fail');
  ok(S({ hasKey: true, ping: { st: 'network', at: now - 11 * 60 * 1000 }, pinging: false, now }) === 'ready', 'J7 falha velha: ready');

  // (K) remover o convite apaga o teste guardado, o status e o selo
  e = makeEnv({ key: KEY, ping: { st: 'ok', at: Date.now() } });
  e.Conn.render();
  ok(e.bySel('#cStatus').className === 'cstatus on', 'K1 antes de remover: ligado');
  e.bySel('#cForget').click();
  ok(e.ls.getItem('wd.mcp.convite') === null, 'K2 remover: convite apagado');
  ok(e.ls.getItem('wd.mcp.ping.v1') === null, 'K3 remover: teste guardado apagado');
  ok(e.bySel('#cStatus').className === 'cstatus off', 'K4 remover: status desligado');
  e.Shell.show(null);
  ok(e.bySel('#connState').hidden === true, 'K5 remover: selo escondido');

  // (L) novo convite invalida o teste antigo: não fica ligado sem testar de novo
  e = makeEnv({ key: KEY, ping: { st: 'ok', at: Date.now() }, fetchImpl: async () => okResp() });
  e.Conn.render();
  ok(e.bySel('#cStatus').className === 'cstatus on', 'L1 antes do novo convite: ligado');
  e.Conn.takeInvite('#convite=outra-chave-987654');
  ok(e.ls.getItem('wd.mcp.ping.v1') === null, 'L2 novo convite: teste antigo invalidado');
  e.Conn.render();
  ok(e.bySel('#cStatus').className === 'cstatus checking', 'L3 novo convite: testa de novo (não fica ligado sem testar)');
  await flush();
  ok(e.bySel('#cStatus').className === 'cstatus on', 'L4 novo convite: ligado depois do teste');

  console.log(`mcp-status tests OK (${n} checks)`);
})().catch((e) => { console.error(e); process.exit(1); });
