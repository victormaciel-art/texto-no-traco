// v1.7: aba Instagram de verdade — perfil + grade dos últimos posts.
// A aba chama /instagram/status e /instagram/feed do Worker e desenha a conta
// conectada (foto, @, nome/bio, seguidores) e a grade de posts com link.
// Sem conexão, só o botão Conectar Instagram. Falha graciosa se não carregar.
// node tests/instagram-feed.test.js
const assert = require('assert');
const fs = require('node:fs');
const vm = require('node:vm');
const SRC = fs.readFileSync(__dirname + '/../gerador-ui.js', 'utf8');
let n = 0; const ok = (c, m) => { assert(c, m); n++; };

const ORIGIN = 'https://webdiet-mcp.vmartellacci.workers.dev';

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

function makeEnv({ fetchImpl }) {
  const store = new Map([['wd.mcp.convite', 'teste-chave-123456']]); // v1.8: aparelho com convite (a chave vai no cabeçalho)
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

const flush = async () => { for (let i = 0; i < 6; i++) await new Promise((r) => setImmediate(r)); };
const resp = (body) => ({ status: 200, ok: true, json: async () => body });
const FEED = {
  connected: true,
  profile: { username: 'viviomed', name: 'VivioMed', biography: 'Nutrição com ciência.', profile_picture_url: 'https://exemplo.com/avatar.jpg', followers_count: 1234, media_count: 56 },
  media: [
    { id: 'M1', media_type: 'IMAGE', caption: 'Primeiro post', media_url: 'https://exemplo.com/m1.jpg', permalink: 'https://www.instagram.com/p/M1/', timestamp: '2026-12-06T10:00:00+0000' },
    { id: 'M2', media_type: 'CAROUSEL_ALBUM', caption: 'Segundo post', thumbnail_url: 'https://exemplo.com/m2-thumb.jpg', media_url: 'https://exemplo.com/m2.jpg', permalink: 'https://www.instagram.com/p/M2/', timestamp: '2026-12-05T10:00:00+0000' },
  ],
};
const routeFetch = ({ status, feed }) => async (u) => {
  if (String(u).endsWith('/instagram/status')) return resp(status);
  if (String(u).endsWith('/instagram/feed')) {
    if (feed instanceof Error) throw feed;
    return resp(feed);
  }
  throw new Error('URL inesperada: ' + u);
};

(async () => {
  // (A) conectado: status + feed, perfil desenhado e grade com links
  let e = makeEnv({ fetchImpl: routeFetch({ status: { connected: true, username: 'viviomed', ig_user_id: '999' }, feed: FEED }) });
  e.Ig.render();
  await flush();
  ok(e.fetchCalls.some(([u]) => String(u).endsWith('/instagram/status')), 'A1 conectado: chamou o status');
  ok(e.fetchCalls.some(([u]) => String(u).endsWith('/instagram/feed')), 'A2 conectado: chamou o feed');
  ok(e.bySel('#igProfile').hidden === false, 'A3 conectado: perfil visível');
  ok(e.bySel('#igName').textContent === 'VivioMed', 'A4 conectado: nome');
  ok(e.bySel('#igHandle').textContent === '@viviomed', 'A5 conectado: @usuário');
  ok(e.bySel('#igBio').textContent === 'Nutrição com ciência.', 'A6 conectado: bio');
  ok(e.bySel('#igCounts').textContent.includes('1.234 seguidores'), 'A7 conectado: seguidores');
  ok(e.bySel('#igCounts').textContent.includes('56 posts'), 'A8 conectado: contagem de posts');
  ok(e.bySel('#igAvatar').src === 'https://exemplo.com/avatar.jpg', 'A9 conectado: foto de perfil');
  const grid = e.bySel('#igGrid');
  ok(grid.kids.length === 2, 'A10 conectado: grade com 2 posts');
  ok(grid.kids[0].kids[0].href === 'https://www.instagram.com/p/M1/', 'A11 grade: primeiro post linka o permalink');
  ok(grid.kids[0].kids[0].kids[0].src === 'https://exemplo.com/m1.jpg', 'A12 grade: imagem usa media_url quando não há thumbnail');
  ok(grid.kids[1].kids[0].kids[0].src === 'https://exemplo.com/m2-thumb.jpg', 'A13 grade: carrossel usa o thumbnail');
  ok(grid.kids[0].kids[1].textContent === 'Apagar', 'A13b grade: cada post tem botão Apagar');
  ok(e.bySel('#igFeedNote').hidden === true, 'A14 conectado: sem nota de falha');

  // (B) não conectado: só o botão, sem perfil, sem chamar o feed
  e = makeEnv({ fetchImpl: routeFetch({ status: { connected: false }, feed: FEED }) });
  e.Ig.render();
  await flush();
  ok(e.fetchCalls.length === 1 && String(e.fetchCalls[0][0]).endsWith('/instagram/status'), 'B1 não conectado: só chamou o status, não o feed');
  ok(e.bySel('#igProfile').hidden === true, 'B2 não conectado: perfil escondido');
  ok(e.bySel('#igConnect').href === ORIGIN + '/instagram/connect', 'B3 não conectado: botão aponta para o connect');
  ok(e.bySel('#igFeedNote').hidden === true, 'B4 não conectado: sem nota de falha (o botão já diz tudo)');

  // (C) conectado mas o feed falha: falha graciosa, perfil escondido, nota explica
  e = makeEnv({ fetchImpl: routeFetch({ status: { connected: true, username: 'viviomed', ig_user_id: '999' }, feed: new TypeError('Failed to fetch') }) });
  e.Ig.render();
  await flush();
  ok(e.bySel('#igProfile').hidden === true, 'C1 feed falha: perfil escondido');
  ok(e.bySel('#igFeedNote').hidden === false, 'C2 feed falha: nota visível');
  ok(e.bySel('#igFeedNote').textContent.includes('Não consegui carregar o Instagram agora'), 'C3 feed falha: nota explica');
  ok(e.bySel('#igStatus').className === 'cstatus on', 'C4 feed falha: o status continua conectado (o token está ok, só o feed falhou)');

  // (D) conectado sem posts: perfil visível, nota diz que não há posts
  e = makeEnv({ fetchImpl: routeFetch({ status: { connected: true, username: 'viviomed', ig_user_id: '999' }, feed: { connected: true, profile: FEED.profile, media: [] } }) });
  e.Ig.render();
  await flush();
  ok(e.bySel('#igProfile').hidden === false, 'D1 sem posts: perfil visível');
  ok(e.bySel('#igFeedNote').hidden === false, 'D2 sem posts: nota visível');
  ok(e.bySel('#igFeedNote').textContent.includes('Nenhum post publicado ainda'), 'D3 sem posts: nota diz que não há posts');

  // (E) Verificar de novo recarrega o feed: falha depois de ok mostra a nota
  e = makeEnv({ fetchImpl: routeFetch({ status: { connected: true, username: 'viviomed', ig_user_id: '999' }, feed: FEED }) });
  e.Ig.render();
  await flush();
  ok(e.bySel('#igProfile').hidden === false, 'E1 antes: perfil visível');
  e.setFetch(routeFetch({ status: { connected: true, username: 'viviomed', ig_user_id: '999' }, feed: new TypeError('Failed to fetch') }));
  e.bySel('#igCheck').click();
  await flush();
  ok(e.bySel('#igFeedNote').hidden === false, 'E2 depois de verificar com falha: nota aparece');
  ok(e.bySel('#igFeedNote').textContent.includes('Não consegui carregar o Instagram agora'), 'E3 depois de verificar com falha: nota explica');

  // (F) apagar post: confirma, chama /instagram/delete com o media_id e recarrega o feed
  e = makeEnv({ fetchImpl: routeFetch({ status: { connected: true, username: 'viviomed', ig_user_id: '999' }, feed: FEED }) });
  e.Ig.render();
  await flush();
  e.setFetch(async (u, o) => {
    if (String(u).endsWith('/instagram/delete')) return resp({ deleted: true, media_id: 'M1' });
    if (String(u).endsWith('/instagram/feed')) return resp({ connected: true, profile: FEED.profile, media: [FEED.media[1]] });
    throw new Error('URL inesperada: ' + u);
  });
  await e.Ig.deletePost(FEED.media[0], null);
  const delCall = e.fetchCalls.find(([u]) => String(u).endsWith('/instagram/delete'));
  ok(!!delCall && delCall[1].method === 'POST' && JSON.parse(delCall[1].body).media_id === 'M1', 'F1 apagar: POST /instagram/delete com o media_id');
  ok(e.fetchCalls.filter(([u]) => String(u).endsWith('/instagram/feed')).length >= 2, 'F2 apagar: feed recarregado depois');

  console.log(`instagram-feed tests OK (${n} checks)`);
})().catch((e) => { console.error(e); process.exit(1); });
