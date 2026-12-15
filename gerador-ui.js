/* WebDiet posts v1.7 · seletor de tipo de post + interface do Post com cartão e do Carrossel científico.
   O renderizador é o gerador.js (window.WD). O editor "Texto no Traço" continua no script do index.html. */
(function () {
'use strict';
const $ = (s) => document.querySelector(s), $$ = (s) => Array.prototype.slice.call(document.querySelectorAll(s));
// Diálogos próprios: a janela nativa do app da mesa (WKWebView) não trata confirm()/prompt()
// e devolve "não" em silêncio, o que fazia o Publicar parar sem aviso. Estes rodam na própria página.
const tntAsk = (msg, opt) => new Promise((resolve) => {
  opt = opt || {};
  const ov = document.createElement('div');
  ov.setAttribute('role', 'dialog'); ov.setAttribute('aria-modal', 'true');
  ov.style.cssText = 'position:fixed;inset:0;z-index:99999;background:rgba(18,20,24,.55);display:flex;align-items:center;justify-content:center;padding:20px';
  const box = document.createElement('div');
  box.style.cssText = 'background:#fff;color:#121418;border-radius:20px;max-width:460px;width:100%;padding:22px;box-shadow:0 20px 60px rgba(0,0,0,.35);font:500 16px/1.45 system-ui,sans-serif';
  const p = document.createElement('div'); p.style.cssText = 'white-space:pre-wrap;margin-bottom:14px'; p.textContent = msg; box.appendChild(p);
  let inp = null;
  if (opt.input != null) { inp = document.createElement('textarea'); inp.value = opt.input; inp.rows = 3; inp.style.cssText = 'width:100%;box-sizing:border-box;padding:10px;border-radius:10px;border:1px solid #ccc;font:inherit;margin-bottom:14px'; box.appendChild(inp); }
  const row = document.createElement('div'); row.style.cssText = 'display:flex;gap:10px;justify-content:flex-end;flex-wrap:wrap';
  const done = (v) => { ov.remove(); resolve(v); };
  const no = document.createElement('button'); no.type = 'button'; no.textContent = opt.no || 'Cancelar';
  no.style.cssText = 'min-height:46px;padding:0 20px;border-radius:999px;border:1.5px solid #121418;background:#fff;color:#121418;font:700 15px system-ui';
  const ok = document.createElement('button'); ok.type = 'button'; ok.textContent = opt.ok || 'Confirmar';
  ok.style.cssText = 'min-height:46px;padding:0 20px;border-radius:999px;border:0;background:#121418;color:#C6F432;font:700 15px system-ui';
  no.onclick = () => done(inp ? null : false); ok.onclick = () => done(inp ? inp.value : true);
  row.appendChild(no); row.appendChild(ok); box.appendChild(row); ov.appendChild(box); document.body.appendChild(ov);
  (inp || ok).focus();
});
window.TNTAsk = tntAsk;
const toast = (m, ms, err) => { if (window.TNT && window.TNT.toast) window.TNT.toast(m, ms, err); };
// Recarregar sozinho quando o app muda no disco: só com versão nova de
// verdade e tela ociosa. Digitando, publicando ou exportando, espera.
// O rascunho já vive em localStorage (saveStore a cada mudança).
function podeRecarregarApp(o) {
  o = o || {};
  if (!o.versaoAtual || !o.versaoNova || o.versaoAtual === o.versaoNova) return false;
  if (o.ocupado || o.digitando) return false;
  const agora = Number(o.agoraMs) || 0, ultima = Number(o.ultimaDigitacaoMs) || 0;
  if (ultima && agora - ultima < 4000) return false;
  return true;
}
const TYPES = ['texto', 'cartao', 'carrossel'];
const TITLES = { texto: 'Texto no Traço', cartao: 'Post com cartão', carrossel: 'Carrossel científico' };
const GKEY = 'tnt.gen.v1', LAST = 'tnt.lastType', VERSION = (window.TNT && window.TNT.VERSION) || (window.WD && window.WD.VERSION) || 'v1.7';
const EXAMPLE = {"estilo": "ofit", "layout": "sobre", "swatch": "grafite", "handle": "@webdiet.com.br", "capa": {"tag": "Estudo · Nature Medicine 2026", "headline": "Tirzepatida emagrece. O *treino de força* protege o que fica", "sub": "Ensaio clínico com 120 adultos, 40 semanas", "rodape": "Arraste para o lado"}, "slides": [{"tipo": "texto", "tag": "O achado", "titulo": "Mesma perda de peso. *Menos* massa magra perdida", "corpo": "120 adultos com obesidade usaram tirzepatida por 40 semanas. Metade também fez treino de resistência três vezes por semana.\n\nO peso caiu igual nos dois grupos: *−22,6 kg* só com a medicação e *−22,3 kg* com treino. A diferença apareceu no que saiu junto com a gordura.", "foto": true}, {"tipo": "dado", "tag": "Os números", "numero": "1,09 kg", "rotulo": "de tecido magro a mais preservado com o treino", "barras": [{"rotulo": "Só tirzepatida", "valor": 4.67, "texto": "−4,67 kg"}, {"rotulo": "Tirzepatida + treino", "valor": 3.57, "texto": "−3,57 kg", "destaque": true}], "corpo": "Perda de tecido magro total (DXA). Diferença de 1,09 kg, IC 95% 0,43 a 1,75; P < 0,001."}, {"tipo": "dado", "tag": "Força", "numero": "+4,7 kg", "rotulo": "no supino com treino. Sem treino, *−4,1 kg*", "tabela": {"cols": ["Só medicação", "Com treino"], "linhas": [["Supino", "−4,1 kg", "+4,7 kg"], ["Puxada", "−4,4 kg", "+8,6 kg"], ["Extensão de joelho", "−4,4 kg", "+5,9 kg"]]}, "corpo": "O grupo do treino ganhou força mesmo emagrecendo 22 kg."}, {"tipo": "lista", "tag": "Na prática", "titulo": "O que levar pro *consultório*", "itens": ["Combine treino de resistência com o GLP-1 desde o início do tratamento.", "No estudo foram 3 sessões por semana, com 91% de adesão.", "Acompanhe força e função, não só o peso: a balança igualou os grupos.", "Proteína não foi testada aqui. Todos só foram orientados a manter a ingestão."]}, {"tipo": "fonte", "tag": "Fonte e limites", "titulo": "De onde vem *isso*", "citacao": "Green DJ, Haynes A, Underwood DR et al. Resistance exercise to attenuate lean mass loss during tirzepatide therapy for obesity: a randomized controlled trial. Nature Medicine, nov. 2026. doi:10.1038/s41591-026-04752-5", "limites": ["A DXA mede tecido magro, não só músculo.", "Estudo aberto, sem placebo e sem braço sem medicação.", "Adultos sedentários, sem diabetes: pode não valer para todos.", "Treino supervisionado em centro ainda é difícil na rotina."], "cta": "Salve e envie pra um colega"}], "miolo": "claro"};

// ------------------------------------------------------------ gerador (cartão / carrossel)
const Gen = (function () {
  let type = 'cartao', spec = null, photo = null, photoP = null, photoSrc = '', cur = 0, timer = 0, seq = 0, tab = 'foto', openIdx = -1, ready = false, results = [], outs = [], blobs = [], urls = [];
  let store = {}; try { store = JSON.parse(localStorage.getItem(GKEY) || '{}') || {}; } catch (e) { store = {}; }
  const lines = (s) => String(s || '').split('\n').map((x) => x.trim()).filter(Boolean);
  const num = (s) => parseFloat(String(s).replace(/[^\d,.\-−]/g, '').replace('−', '-').replace(',', '.')) || 0;
  const clone = (o) => JSON.parse(JSON.stringify(o));
  const TPL = {
    texto: { tipo: 'texto', tag: 'O achado', titulo: '', corpo: '', foto: true },
    dado: { tipo: 'dado', tag: 'Os números', numero: '', rotulo: '', barras: [], tabela: null, corpo: '' },
    lista: { tipo: 'lista', tag: 'Na prática', titulo: '', itens: [] },
    fonte: { tipo: 'fonte', tag: 'Fonte e limites', titulo: 'De onde vem *isso*', citacao: '', limites: [], cta: 'Salve e envie pra um colega' },
  };
  const LABEL = { texto: 'Achado', dado: 'Números', lista: 'Na prática', fonte: 'Fonte e limites' };
  const SAMPLE_H = 'Escreva sua *manchete* aqui', SAMPLE_S = 'Uma linha de apoio, se precisar';
  function defaults(t) {
    const base = { estilo: 'ofit', layout: t === 'cartao' ? 'cartao' : 'sobre', swatch: 'grafite', miolo: 'claro', formato: 'post', textoModo: 'auto', ajusteY: 0, handle: '@webdiet.com.br', credito: '', creditoNaArte: false };
    if (t === 'cartao') return Object.assign(base, { capa: { tag: 'Nutrição', headline: '', sub: '', rodape: '' }, slides: [] });
    return Object.assign(base, {
      capa: { tag: 'Estudo · Revista 2026', headline: 'O achado do estudo em *uma frase*', sub: 'Quem foi estudado, quantos, por quanto tempo', rodape: 'Arraste para o lado' },
      slides: [
        { tipo: 'texto', tag: 'O achado', titulo: 'O que o estudo *mostrou*', corpo: 'Explique o desenho do estudo e o resultado principal em duas ou três frases.\n\nSegundo parágrafo, se precisar.', foto: true },
        { tipo: 'dado', tag: 'Os números', numero: '0,0 kg', rotulo: 'o número que resume o achado', barras: [{ rotulo: 'Grupo controle', valor: 4, texto: '−4,0 kg' }, { rotulo: 'Grupo intervenção', valor: 3, texto: '−3,0 kg', destaque: true }], tabela: null, corpo: 'Diferença, IC 95% e valor de P.' },
        { tipo: 'lista', tag: 'Na prática', titulo: 'O que levar pro *consultório*', itens: ['Primeiro ponto prático.', 'Segundo ponto prático.', 'Terceiro ponto prático.'] },
        { tipo: 'fonte', tag: 'Fonte e limites', titulo: 'De onde vem *isso*', citacao: 'Autores. Título. Revista, mês/ano. doi:...', limites: ['Primeira limitação do estudo.', 'Segunda limitação do estudo.'], cta: 'Salve e envie pra um colega' },
      ],
    });
  }
  const saveStore = () => { store[type] = { tipo: type, v: VERSION, spec }; try { localStorage.setItem(GKEY, JSON.stringify(store)); } catch (e) {} };
  function savePhoto() {
    const k = GKEY + '.img.' + type;
    try {
      if (!photo || !photoSrc) { localStorage.removeItem(k); return; }
      const f = Math.min(1, 1600 / Math.max(photo.naturalWidth, photo.naturalHeight)), c = document.createElement('canvas');
      c.width = Math.round(photo.naturalWidth * f); c.height = Math.round(photo.naturalHeight * f); c.getContext('2d').drawImage(photo, 0, 0, c.width, c.height);
      localStorage.setItem(k, c.toDataURL('image/jpeg', 0.82));
    } catch (e) { try { localStorage.removeItem(k); } catch (_) {} }
  }
  // ---- versão anterior (backup) e projeto "intocado"
  const BKEY = GKEY + '.bak';
  const readBak = () => { try { return JSON.parse(localStorage.getItem(BKEY) || '{}') || {}; } catch (e) { return {}; } };
  const hasPhotoStored = (t) => { try { return !!localStorage.getItem(GKEY + '.img.' + t); } catch (e) { return false; } };
  function isPristine(t, sp) { try { return JSON.stringify(sp) === JSON.stringify(defaults(t)) && !hasPhotoStored(t); } catch (e) { return false; } }
  function stash(t) { // guarda o projeto atual de t (se tiver conteúdo) como "versão anterior"
    const cur = store[t] && store[t].spec; if (!cur || isPristine(t, Object.assign(defaults(t), cur))) return false;
    try {
      const b = readBak(); b[t] = { t: Date.now(), spec: cur }; localStorage.setItem(BKEY, JSON.stringify(b));
      const im = localStorage.getItem(GKEY + '.img.' + t); if (im) localStorage.setItem(BKEY + '.img.' + t, im); else localStorage.removeItem(BKEY + '.img.' + t);
      return true;
    } catch (e) { return false; }
  }
  function hasBackup(t) { return !!readBak()[t]; }
  function restore(t) { // troca o atual pela versão anterior (o atual vira a "anterior")
    const b = readBak(); if (!b[t]) return false;
    try {
      const curSpec = store[t] && store[t].spec, curImg = localStorage.getItem(GKEY + '.img.' + t), bakImg = localStorage.getItem(BKEY + '.img.' + t);
      store[t] = { tipo: t, v: VERSION, spec: b[t].spec }; localStorage.setItem(GKEY, JSON.stringify(store));
      if (bakImg) localStorage.setItem(GKEY + '.img.' + t, bakImg); else localStorage.removeItem(GKEY + '.img.' + t);
      if (curSpec && !isPristine(t, Object.assign(defaults(t), curSpec))) { b[t] = { t: Date.now(), spec: curSpec }; if (curImg) localStorage.setItem(BKEY + '.img.' + t, curImg); else localStorage.removeItem(BKEY + '.img.' + t); } else { delete b[t]; localStorage.removeItem(BKEY + '.img.' + t); }
      localStorage.setItem(BKEY, JSON.stringify(b)); skipSave = true; return true;
    } catch (e) { return false; }
  }
  let skipSave = false;
  function storeImg(img, k) {
    const f = Math.min(1, 1600 / Math.max(img.naturalWidth, img.naturalHeight)), c = document.createElement('canvas');
    c.width = Math.round(img.naturalWidth * f); c.height = Math.round(img.naturalHeight * f); c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
    localStorage.setItem(k, c.toDataURL('image/jpeg', 0.82));
  }
  // importa um spec já normalizado (WDSpec.normalizeSpec) como projeto novo de t; o atual, se tiver conteúdo, vira a versão anterior
  async function importSpec(t, norm) {
    if (ready && type === t && spec && !skipSave) saveStore();
    const same = store[t] && JSON.stringify(store[t].spec) === JSON.stringify(Object.assign(defaults(t), norm.spec));
    const backedUp = same ? false : stash(t);
    const semMiolo = !norm || norm.mioloInformado !== true;
    store[t] = { tipo: t, v: VERSION, spec: Object.assign(defaults(t), clone(norm.spec)) };
    { const st = store[t].spec, id = unlockedTemaId(), X = id && XTs()[id]; if (!st.tema && X) { st.tema = id; fixFor(X, st); } if (semMiolo && st.tema && XTs()[st.tema]) themeMioloDefault(XTs()[st.tema], st); if (X && st.tema === id && X.meta && X.meta.handle && legacyH(st.handle)) st.handle = X.meta.handle; } // link sem tema: projeto novo abre no tema destravado; com tema, a arroba segue o tema destravado (o link não carimba a arroba WebDiet num post VivioMed)
    try { localStorage.setItem(GKEY, JSON.stringify(store)); } catch (e) {}
    try { localStorage.removeItem(GKEY + '.img.' + t); } catch (e) {}
    let photoFailed = false;
    if (norm.foto) { try { const img = await WD.loadImage(norm.foto); storeImg(img, GKEY + '.img.' + t); } catch (e) { photoFailed = true; } }
    skipSave = true; linkNote = { backedUp, photoFailed, warnings: norm.warnings || [] };
    return { backedUp, photoFailed };
  }
  let linkNote = null;
  let pendingGen = null; // tema protegido trancado no projeto aberto: { tema, handle } — a arroba só volta se destravar
  function fixHandle(sp) { const s2 = sp || spec; if (!s2) return; const X = s2.tema && XTs()[s2.tema];
    if (X && X.meta && X.meta.handle && legacyH(s2.handle)) s2.handle = X.meta.handle; }
  function exportSpec() { fixHandle(); const o = clone(spec); o.estilo = 'ofit'; if (!o.posicao) delete o.posicao; delete o.publicado; return o; } // publicado não vai para o JSON: é estado local, não conteúdo

  // ---- controles <-> spec
  const SEGS = [['gLay', 'layout'], ['gSwatch', 'swatch'], ['gMiolo', 'miolo'], ['gFmt', 'formato'], ['gTxm', 'textoModo'], ['gPos2', 'posicao']];
  function syncUI() {
    fixHandle();
    const c = spec.capa || {};
    applyMeta(); if (window.TNT && window.TNT.syncBrandBar) window.TNT.syncBrandBar(spec.tema || 'webdiet'); $$('#gTema button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === (spec.tema || 'webdiet')))); { const V = window.TNTVault, un = !!(V && V.isUnlocked()); $('#gVmLock').hidden = !un; $$('#gTema button').forEach((b) => { if (V && V.isLockable(b.dataset.v)) { const sm = b.querySelector('small'); if (sm) sm.textContent = un ? 'liberado neste aparelho' : 'protegido · senha'; } }); }
    const set = (id, v) => { const el = $('#' + id); if (el && document.activeElement !== el) el.value = v == null ? '' : v; };
    set('gTag', c.tag); set('gHead', c.headline); set('gSub', c.sub); set('gRod', c.rodape); set('gCred', spec.credito); set('gHandle', spec.handle);
    { const X = XT(), eb = $('#gExample'); if (eb) eb.textContent = (X && X.meta && X.meta.exampleLabel) || 'Ver exemplo pronto (GLP-1 e massa magra)'; }
    $('#gCredArte').checked = !!spec.creditoNaArte; $('#gAj').value = spec.ajusteY || 0; $('#gAjV').textContent = (spec.ajusteY || 0) + '%';
    SEGS.forEach(([id, key]) => $$('#' + id + ' button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === String(spec[key] == null ? '' : spec[key])))));
    const car = type === 'carrossel';
    $('#gTabSlides').hidden = !car; $('#gMioloCard').hidden = !car; $('#gnav').hidden = !car; $('#gTabTexto').textContent = car ? 'Capa' : 'Texto'; $('#gTxtTitle').textContent = car ? 'Capa do carrossel' : 'Texto do post';
    $('#gNoImg').hidden = !photo; buildCapaProf();
    $('#gExport').textContent = car ? 'Exportar PNGs' : 'Exportar PNG';
    $('#gNovo').textContent = 'Recomeçar';
    if (window.TNT && window.TNT.applyBrowserTheme) { try { window.TNT.applyBrowserTheme(); } catch (e) {} } // a barra do navegador acompanha o tema/swatch do gerador
    syncPublish(); // Publicar SEMPRE visível: o estado diz o que falta, nunca some
  }
  function readText() {
    const pfCapa = spec.capa && spec.capa.profundidade;
    spec.capa = { tag: $('#gTag').value, headline: $('#gHead').value, sub: $('#gSub').value, rodape: $('#gRod').value };
    if (pfCapa) spec.capa.profundidade = pfCapa;
    spec.credito = $('#gCred').value; spec.creditoNaArte = $('#gCredArte').checked; spec.handle = $('#gHandle').value || ((XT() && XT().meta && XT().meta.handle) || '@webdiet.com.br');
    spec.ajusteY = +$('#gAj').value; $('#gAjV').textContent = spec.ajusteY + '%';
  }
  function change(toCover) { if (toCover) cur = 0; schedule(); }
  function schedule() { saveStore(); clearTimeout(timer); timer = setTimeout(draw, 110); hint(); }

  // ---- slides (acordeão)
  const F = {
    texto: [['tag', 'Etiqueta', 't'], ['titulo', 'Título', 'ta'], ['corpo', 'Texto (linha em branco = novo parágrafo)', 'ta'], ['foto', 'Mostrar a foto neste slide', 'cb']],
    dado: [['tag', 'Etiqueta', 't'], ['numero', 'Número grande (ex.: 1,09 kg)', 't'], ['rotulo', 'Legenda do número', 'ta'], ['barras', 'Barras (uma por linha: nome | valor | texto)', 'bars'], ['tabela', 'Tabela (1ª linha = títulos das colunas)', 'tab'], ['corpo', 'Texto de apoio', 'ta']],
    lista: [['tag', 'Etiqueta', 't'], ['titulo', 'Título', 'ta'], ['itens', 'Itens (um por linha)', 'lines']],
    fonte: [['tag', 'Etiqueta', 't'], ['titulo', 'Título', 'ta'], ['citacao', 'Referência completa', 'ta'], ['limites', 'Limitações (uma por linha)', 'lines'], ['cta', 'Botão final', 't']],
  };
  function getV(s, k, kind) {
    if (kind === 'lines') return (s[k] || []).join('\n');
    if (kind === 'bars') return (s.barras || []).map((b) => [b.rotulo, b.valor, b.texto, b.destaque ? '*' : ''].join(' | ').replace(/( \| )+$/, '')).join('\n');
    if (kind === 'tab') { const t = s.tabela; if (!t) return ''; return [(t.cols || []).join(' | ')].concat((t.linhas || []).map((r) => r.join(' | '))).join('\n'); }
    return s[k] == null ? '' : s[k];
  }
  function setV(s, k, kind, raw) {
    if (kind === 'lines') s[k] = lines(raw);
    else if (kind === 'bars') s.barras = lines(raw).map((l) => { const p = l.split('|').map((x) => x.trim()); return { rotulo: p[0], valor: Math.abs(num(p[1])), texto: p[2] || p[1], destaque: p[3] === '*' }; });
    else if (kind === 'tab') { const L = lines(raw); s.tabela = L.length ? { cols: L[0].split('|').map((x) => x.trim()), linhas: L.slice(1).map((l) => l.split('|').map((x) => x.trim())) } : null; }
    else s[k] = raw;
  }
  const summary = (s) => String(s.titulo || s.numero || s.citacao || s.tag || '').replace(/\*/g, '').slice(0, 60);
  // ---- profundidade (v1.11): texto atrás/contornado ou dashboard, com foto + recorte gerados no Mac
  const PROF_OPTS = [['', 'Normal (foto sem efeito)'], ['auto', 'Automático (o motor decide)'], ['fundo', 'Texto atrás da pessoa'], ['contorno', 'Texto vazado atrás da pessoa'], ['hud', 'Dashboard de tecnologia']];
  const PROF_PRESETS = [['retrato', 'Pessoas / consultório'], ['objeto', 'Objeto em close'], ['flatlay', 'Mesa vista de cima'], ['ambiente', 'Ambiente']];
  let capaCena = '';
  async function gerarEditorial(cena, preset, onMsg) {
    const r = await fetch('/api/midia/editorial', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ cena, preset, formato: spec.formato === 'story' ? 'story' : 'post' }) });
    const j = await r.json().catch(() => ({}));
    if (!r.ok || !j.job) throw new Error(j.erro || 'O ajudante local não aceitou o pedido (precisa estar reiniciado com a versão nova).');
    for (let n = 0; n < 240; n++) {
      await new Promise((ok) => setTimeout(ok, 2500));
      const jr = await fetch('/api/midia/job/' + j.job, { cache: 'no-store' }); const job = await jr.json().catch(() => ({}));
      if (job.mensagem) onMsg(job.mensagem);
      if (job.status === 'erro') throw new Error(job.erro || 'A geração falhou.');
      if (job.status === 'pronto') { const res = job.resultado || {}; if (!res.foto || !res.foto.url) throw new Error('A foto não veio.'); return res; }
    }
    throw new Error('Demorou demais. Confira se o Draw Things está aberto.');
  }
  // holder: objeto que guarda `profundidade` (spec.capa ou um slide de texto). aplicar(foto_url): coloca a foto na tela.
  function profCtl(holder, getCena, setCena, aplicar) {
    const w = document.createElement('div'); w.className = 'gprof';
    const pf = holder.profundidade || {};
    const mk = (tag, cls) => { const e = document.createElement(tag); if (cls) e.className = cls; return e; };
    const lab = (t, el) => { const l = mk('label', 'f'); l.appendChild(document.createTextNode(t)); l.appendChild(el); return l; };
    const sel = mk('select'); PROF_OPTS.forEach(([v, t]) => { const o = mk('option'); o.value = v; o.textContent = t; sel.appendChild(o); }); sel.value = pf.estilo || '';
    const pal = mk('input'); pal.type = 'text'; pal.maxLength = 12; pal.placeholder = 'ex.: NUTRIÇÃO (até 12 letras)'; pal.value = pf.palavra || ''; pal.setAttribute('autocomplete', 'off');
    const cena = mk('textarea'); cena.style.minHeight = '56px'; cena.placeholder = 'Cena em inglês. Ex.: female nutritionist showing a tablet to a smiling patient, bright clinic'; cena.value = getCena() || '';
    const pre = mk('select'); PROF_PRESETS.forEach(([v, t]) => { const o = mk('option'); o.value = v; o.textContent = t; pre.appendChild(o); });
    const btn = mk('button', 'btn'); btn.type = 'button'; btn.textContent = 'Gerar foto + recorte no Mac';
    const st = mk('div', 'note'); st.setAttribute('role', 'status');
    const wp = lab('Palavra grande (atrás da pessoa)', pal), wc = lab('Cena da foto', cena), wr = lab('Tipo de foto', pre);
    const info = () => {
      const e = sel.value; wp.hidden = !e || e === 'hud'; wc.hidden = wr.hidden = btn.hidden = !e || e === 'auto';
      if (e === 'auto') { st.textContent = (holder.profundidade && holder.profundidade.decisao) || 'Automático: o motor recorta a foto atual, escolhe a palavra da manchete e a posição. Pode escrever uma palavra para forçar.'; return; }
      st.textContent = !e ? '' : (pf.recorte_url || (holder.profundidade && holder.profundidade.recorte_url)) ? 'Foto com recorte pronta. Pode trocar a palavra ou gerar outra.' : 'Falta gerar a foto com recorte: sem ela a tela fica normal.';
    };
    const salvar = () => {
      const e = sel.value;
      if (!e) { delete holder.profundidade; }
      else { holder.profundidade = Object.assign({}, holder.profundidade || {}, { estilo: e, palavra: pal.value.trim().toUpperCase().slice(0, 12) }); if (e === 'hud') delete holder.profundidade.palavra; }
      info(); schedule();
    };
    sel.onchange = () => { salvar(); info(); if (sel.value === 'auto') { schedule(); [1800, 4500, 9000].forEach((t) => setTimeout(info, t)); } };
    pal.oninput = salvar;
    cena.oninput = () => setCena(cena.value);
    btn.onclick = async () => {
      const c = cena.value.trim(); if (!c) { st.textContent = 'Escreva a cena em inglês primeiro.'; return; }
      if (!sel.value) { st.textContent = 'Escolha o efeito antes.'; return; }
      btn.disabled = true; st.textContent = 'Gerando no Draw Things (1 a 2 min)…';
      try {
        const res = await gerarEditorial(c, pre.value, (m) => { st.textContent = m; });
        await aplicar(res.foto.url);
        holder.profundidade = Object.assign({}, holder.profundidade || { estilo: sel.value }, { recorte_url: res.recorte && res.recorte.url ? res.recorte.url : undefined });
        if (!holder.profundidade.recorte_url) { delete holder.profundidade; st.textContent = 'A foto veio, mas não achei uma pessoa/objeto para recortar. Tela ficou normal.'; }
        else { salvar(); info(); }
        schedule();
      } catch (e) { st.textContent = e.message || 'Não deu certo.'; toast(st.textContent, 4200, true); }
      finally { btn.disabled = false; }
    };
    [lab('Efeito de profundidade', sel), wp, wc, wr].forEach((x) => w.appendChild(x)); w.appendChild(btn); w.appendChild(st);
    wc.hidden = wr.hidden = btn.hidden = !sel.value; info();
    return w;
  }
  function buildCapaProf() {
    const box = $('#gProfCapa'); if (!box) return; box.innerHTML = '';
    box.appendChild(profCtl(spec.capa, () => capaCena, (v) => { capaCena = v; }, async (url) => { await setPhoto(url); }));
  }
  function buildSlides() {
    const box = $('#gSlides'); box.innerHTML = '';
    spec.slides.forEach((sl, i) => {
      const card = document.createElement('div'); card.className = 'gsl' + (i === openIdx ? ' open' : '') + (cur === i + 1 ? ' cur' : '');
      card.innerHTML = '<div class="hd"><button class="t" type="button"><span>Slide ' + (i + 2) + ' · ' + (LABEL[sl.tipo] || sl.tipo) + '</span><small></small></button><button class="ib" data-a="up" aria-label="Subir" type="button">↑</button><button class="ib" data-a="dn" aria-label="Descer" type="button">↓</button><button class="ib" data-a="rm" aria-label="Remover slide" type="button">✕</button></div><div class="bd"></div>';
      const small = card.querySelector('small'); small.textContent = summary(sl);
      const bd = card.querySelector('.bd');
      (F[sl.tipo] || []).forEach(([k, lab, kind]) => {
        const l = document.createElement('label'); l.className = 'f' + (kind === 'cb' ? ' cb' : ''); let el;
        if (kind === 'cb') { el = document.createElement('input'); el.type = 'checkbox'; el.checked = sl[k] !== false; el.addEventListener('change', () => { sl[k] = el.checked; cur = i + 1; schedule(); }); l.appendChild(el); l.appendChild(document.createTextNode(lab)); }
        else {
          l.appendChild(document.createTextNode(lab));
          el = document.createElement(kind === 't' ? 'input' : 'textarea'); if (kind === 't') { el.type = 'text'; el.setAttribute('autocomplete', 'off'); } else el.style.minHeight = (kind === 'ta' ? '64px' : '96px');
          el.value = getV(sl, k, kind); if (kind === 'tab') el.placeholder = 'Só medicação | Com treino\nSupino | −4,1 kg | +4,7 kg'; if (kind === 'bars') el.placeholder = 'Só medicação | 4,67 | −4,67 kg\nCom treino | 3,57 | −3,57 kg | *   (o * destaca a barra)';
          el.addEventListener('input', () => { setV(sl, k, kind, el.value); small.textContent = summary(sl); cur = i + 1; schedule(); });
          l.appendChild(el);
        }
        bd.appendChild(l);
      });
      if (sl.tipo === 'texto') bd.appendChild(profCtl(sl, () => sl.cena, (v) => { sl.cena = v; }, async (url) => { sl.foto_url = url; sl.foto = true; }));
      card.querySelector('.t').onclick = () => { openIdx = openIdx === i ? -1 : i; cur = i + 1; buildSlides(); draw(); const c2 = $$('#gSlides .gsl')[i]; if (c2 && openIdx === i) c2.scrollIntoView({ block: 'nearest' }); };
      card.querySelector('[data-a=up]').onclick = () => { if (i > 0) { const a = spec.slides; [a[i - 1], a[i]] = [a[i], a[i - 1]]; openIdx = i - 1; cur = i; buildSlides(); schedule(); } };
      card.querySelector('[data-a=dn]').onclick = () => { const a = spec.slides; if (i < a.length - 1) { [a[i + 1], a[i]] = [a[i], a[i + 1]]; openIdx = i + 1; cur = i + 2; buildSlides(); schedule(); } };
      card.querySelector('[data-a=rm]').onclick = async () => { if (!(await tntAsk('Remover este slide?', { ok: 'Remover' }))) return; spec.slides.splice(i, 1); openIdx = -1; cur = Math.min(cur, spec.slides.length); buildSlides(); schedule(); };
      box.appendChild(card);
    });
    if (!spec.slides.length) box.innerHTML = '<p class="note" style="margin:0 0 10px">Nenhum slide ainda. Adicione abaixo: a capa já é o primeiro.</p>';
  }
  function jsonOut() { $('#gJson').value = JSON.stringify(exportSpec(), null, 1); }

  // ---- foto
  function setPhoto(src, quiet) {
    return WD.loadImage(src).then((img) => { photo = img; photoSrc = src; $('#gNoImg').hidden = false; savePhoto(); schedule(); return true; })
      .catch(() => { if (!quiet) toast('não consegui abrir essa foto: baixe e escolha da galeria', 3800, true); return false; });
  }
  const okLic = (l) => !/nc|nd/.test(l || '');
  const fetchT = (u, o) => { const c = new AbortController(), t = setTimeout(() => c.abort(), 20000);
    return fetch(u, Object.assign({}, o, { signal: c.signal })).finally(() => clearTimeout(t)); };
  let netFail = 0;
  async function openverse(q) {
    const out = [];
    for (const tall of [true, false]) {
      const p = { q, license_type: 'commercial', mature: 'false', page_size: '20' }; if (tall) p.aspect_ratio = 'tall'; else p.category = 'photograph';
      try {
        const r = await fetchT('https://api.openverse.org/v1/images/?' + new URLSearchParams(p)); if (!r.ok) continue; const j = await r.json();
        (j.results || []).filter((x) => okLic(x.license)).forEach((x) => out.push({ fonte: x.source ? x.source.charAt(0).toUpperCase() + x.source.slice(1) : 'Openverse', thumb: x.thumbnail, url: x.url, w: x.width || 0, h: x.height || 0, titulo: x.title || '', autor: x.creator || '', lic: (['cc0', 'pdm'].indexOf(x.license) >= 0 ? x.license.toUpperCase() : 'CC ' + x.license.toUpperCase() + (x.license_version ? ' ' + x.license_version : '')), need: ['cc0', 'pdm'].indexOf(x.license) < 0 }));
      } catch (e) { netFail++; }
    }
    return out;
  }
  async function commons(q) {
    const p = { action: 'query', format: 'json', origin: '*', generator: 'search', gsrsearch: q + ' filetype:bitmap', gsrnamespace: '6', gsrlimit: '30', prop: 'imageinfo', iiprop: 'url|size|mime|extmetadata', iiurlwidth: '1600' };
    try {
      const j = await (await fetchT('https://commons.wikimedia.org/w/api.php?' + new URLSearchParams(p))).json(); const P = Object.keys((j.query || {}).pages || {}).map((k) => j.query.pages[k]); const BAD = /diagram|chart|graph|table|figure|logo|map|screenshot|flow|study|trial|review|analysis|poster|scheme|svg/i;
      return P.map((pg) => {
        const ii = (pg.imageinfo || [])[0]; if (!ii || ii.mime !== 'image/jpeg' || BAD.test(pg.title)) return null; const m = ii.extmetadata || {}, ln = (m.LicenseShortName || {}).value || ''; if (!ln || /NC|ND/i.test(ln)) return null;
        const autorTxt = String((m.Artist || {}).value || '').replace(/<[^>]*>/g, '');
        return { fonte: 'Wikimedia Commons', thumb: ii.thumburl, url: ii.thumburl || ii.url, w: ii.width, h: ii.height, titulo: pg.title.replace(/^File:|\.\w+$/g, ''), autor: autorTxt.trim().slice(0, 60), lic: ln, need: !/cc0|public domain|pd/i.test(ln) };
      }).filter(Boolean);
    } catch (e) { netFail++; return []; }
  }
  async function buscar() {
    const q = $('#gQ').value.trim(); if (!q) { toast('digite o que procurar (ex.: woman lifting weights)', 2600, true); $('#gQ').focus(); return; } netFail = 0; $('#gBuscaSt').textContent = 'Buscando…'; $('#gRes').innerHTML = ''; $('#gBuscar').disabled = true;
    const both = await Promise.all([openverse(q), commons(q)]); $('#gBuscar').disabled = false;
    const seen = {}; results = [];
    both[0].concat(both[1]).forEach((r) => { const k = r.titulo.toLowerCase().replace(/\W+/g, '').slice(0, 40) + r.autor; if (seen[k] || !r.thumb) return; seen[k] = 1; results.push(r); });
    // qualidade primeiro (Victor: banco de imagens EXCELENTE): banco, resolução,
    // corte 4:5 e licença limpa; foto pequena/amadora cai fora se houver melhores
    const banco = (r) => /stocksnap|rawpixel/i.test(r.fonte) ? 24 : /flickr/i.test(r.fonte) ? 14 : /wikimedia|commons/i.test(r.fonte) ? 12 : 16;
    const sc = (r) => { const asp = (r.w || 1) / (r.h || 1), crop = Math.max(0, 1 - Math.abs(Math.log(asp / 0.8)) / Math.log(3));
      return banco(r) + Math.min(1, Math.max((r.w || 0) / 1600, (r.h || 0) / 2000)) * 20 + crop * 15 + (r.need ? 3 : 5) - ((r.w && r.w < 1080 && r.h < 1350) ? 25 : 0); };
    results.forEach((r) => { r.q = Math.round(sc(r)); });
    results.sort((a, b) => b.q - a.q);
    const boas = results.filter((r) => r.q >= 40); if (boas.length >= 6) results = boas;
    results = results.slice(0, 24);
    $('#gBuscaSt').textContent = results.length ? results.length + ' opções, as melhores primeiro. Toque para usar.' : (netFail >= 2 ? 'Não consegui buscar: parece que a internet falhou. Tente de novo ou use “Escolher da galeria”.' : 'Nada encontrado. Tente outras palavras, de preferência em inglês, ou use “Escolher da galeria”.');
    try { $('#gBuscaSt').scrollIntoView({ block: 'start' }); } catch (e) {}
    results.forEach((r) => {
      const f = document.createElement('figure'); f.innerHTML = '<img loading="lazy" alt=""><figcaption></figcaption>'; f.querySelector('img').src = r.thumb; f.querySelector('figcaption').textContent = r.fonte + ' · ' + r.lic + (r.w && r.w < 1080 ? ' ⚠ baixa' : ''); f.title = r.titulo + ' · ' + r.autor;
      f.querySelector('img').onerror = () => f.remove();
      f.onclick = async () => {
        $$('#gRes figure.on').forEach((x) => x.classList.remove('on')); f.classList.add('on'); $('#gBuscaSt').textContent = 'Carregando a foto…';
        if (spec.capa.profundidade) { delete spec.capa.profundidade; buildCapaProf(); } const ok = await setPhoto(r.url); $('#gBuscaSt').textContent = ok ? 'Foto aplicada. Pode escolher outra ou tocar em “Próximo”.' : 'Não consegui carregar essa. Tente outra.';
        if (ok) { spec.credito = r.need ? 'Foto: ' + (r.autor || 'autor desconhecido') + ' / ' + r.fonte + ', ' + r.lic : ''; $('#gCred').value = spec.credito; saveStore(); schedule(); }
      };
      $('#gRes').appendChild(f);
    });
  }

  // ---- render
  function fitCanvas() {
    const st = $('#view-gen .stage'), cv = $('#gcv'); if (!st || !cv.width) return; const r = st.getBoundingClientRect(); if (!r.width || !r.height) return;
    const a = cv.width / cv.height, w = Math.min(r.width, r.height * a); cv.style.width = Math.floor(w) + 'px'; cv.style.height = Math.floor(w / a) + 'px';
  }
  function slidesOf(s) { return [Object.assign({ tipo: 'capa' }, s.capa)].concat((s.slides || []).map((x) => Object.assign({}, x))); }
  async function draw() {
    if (!ready) return; const my = ++seq;
    try {
      const s = exportSpec(), sl = slidesOf(s); let ghost = false;
      if (s.tema && !XTs()[s.tema]) { delete s.tema; if (s.layout === 'blocos') s.layout = 'tipografico'; askUnlock(); }
      if (!String(sl[0].headline || '').trim()) { sl[0].headline = SAMPLE_H; if (!sl[0].sub) sl[0].sub = SAMPLE_S; ghost = true; }
      if (cur >= sl.length) cur = sl.length - 1; if (cur < 0) cur = 0;
      await WD.loadFonts(); if (my !== seq) return;
      const o = await WD.renderSlide(s, photo, sl[cur], cur, sl.length); if (my !== seq) return;
      const pv = $('#gcv'); pv.width = o.canvas.width; pv.height = o.canvas.height; pv.getContext('2d').drawImage(o.canvas, 0, 0); fitCanvas();
      $('#gPos').textContent = sl.length > 1 ? (cur + 1) + ' / ' + sl.length + (cur === 0 ? ' · capa' : '') : '1 / 1';
      const gw = $('#gWarn'); gw.className = 'gwarn' + (ghost && cur === 0 ? ' info' : ''); gw.textContent = ghost && cur === 0 ? 'Texto de exemplo: escreva a sua manchete na aba Texto.' : ((o.info && o.info.aviso) || '');
      $$('#gSlides .gsl').forEach((c, i) => c.classList.toggle('cur', cur === i + 1));
    } catch (e) { $('#gWarn').textContent = 'Erro ao desenhar: ' + e.message; console.error(e); }
  }

  // ---- dica de primeiro uso / aviso de link
  function livePristine() { try { const m = clone(spec); if (m && noOwnTheme(m)) delete m.tema; return !photo && JSON.stringify(m) === JSON.stringify(defaults(type)); } catch (e) { return false; } }
  function hint() {
    const el = $('#gHint'); if (!el || !spec) return;
    if (linkNote) {
      const n = linkNote, w = n.warnings || [];
      el.innerHTML = '<b>Aberto de um link.</b> ' + (n.backedUp ? 'Seu projeto anterior ficou guardado. ' : '') + (n.photoFailed ? 'A foto do link não carregou: escolha uma na aba Foto. ' : '') + (w.length ? '<br><small>' + w.length + ' ajuste(s) automático(s): ' + String(w[0]).replace(/</g, '&lt;') + (w.length > 1 ? ' …' : '') + '</small>' : '') + '<div class="hb"></div>';
      const hb = el.querySelector('.hb');
      if (n.backedUp && hasBackup(type)) { const b = document.createElement('button'); b.className = 'btn'; b.type = 'button'; b.textContent = 'Restaurar o anterior'; b.onclick = () => { if (restore(type)) { linkNote = null; open(type); toast('Versão anterior restaurada', 2200); } }; hb.appendChild(b); }
      const ok = document.createElement('button'); ok.className = 'btn primary'; ok.type = 'button'; ok.textContent = 'Entendi'; ok.onclick = () => { linkNote = null; hint(); }; hb.appendChild(ok);
      el.hidden = false; return;
    }
    if (!livePristine()) { el.hidden = true; return; }
    if (type === 'carrossel') {
      el.innerHTML = '<b>Primeira vez?</b> Veja um carrossel pronto e troque os textos pelos seus. Ou comece pela foto da capa.<div class="hb"><button class="btn primary" type="button" id="gHintEx">Ver exemplo pronto</button></div>';
      $('#gHintEx').onclick = loadExample;
    } else el.innerHTML = '<b>3 passos:</b> escolha a foto, escreva o texto e ajuste o estilo. Depois toque em <b>Exportar PNG</b>.';
    el.hidden = false;
  }
  const PLACE = { carrossel: null };
  function placeholders() { // textos de modelo que ainda não foram trocados
    const d = defaults('carrossel'), out = [];
    if (type !== 'carrossel') return out;
    if (spec.capa && spec.capa.headline === d.capa.headline) out.push('capa');
    spec.slides.forEach((x, i) => {
      const t = x.tipo; let bad = false;
      if (t === 'texto') bad = x.titulo === d.slides[0].titulo || (x.corpo || '').indexOf('Explique o desenho do estudo') === 0;
      if (t === 'dado') bad = x.numero === '0,0 kg';
      if (t === 'lista') bad = (x.itens || [])[0] === 'Primeiro ponto prático.';
      if (t === 'fonte') bad = (x.citacao || '').indexOf('Autores. Título.') === 0;
      if (bad) out.push('slide ' + (i + 2));
    });
    return out;
  }
  async function preflight() {
    if (!String((spec.capa || {}).headline || '').trim()) { toast('escreva a manchete primeiro', 2800, true); cur = 0; showTab('texto'); window.scrollTo(0, 0); setTimeout(() => { try { $('#gHead').focus(); } catch (e) {} }, 80); return false; }
    const ph = placeholders();
    if (ph.length && !(await tntAsk('Ainda há textos de modelo (' + ph.join(', ') + ').\nExportar mesmo assim?', { ok: 'Exportar mesmo assim' }))) return false;
    return true;
  }
  async function loadExample() {
    if (!livePristine()) { if (!(await tntAsk('Substituir o carrossel atual pelo exemplo?\nO atual fica guardado: dá para restaurar na tela inicial.', { ok: 'Substituir' }))) return; saveStore(); stash(type); }
    const X = XT(), ex = X && X.meta && X.meta.example; // o tema protegido pode trazer o exemplo dele; sem ele, vale o WebDiet
    spec = Object.assign(defaults('carrossel'), clone(ex || EXAMPLE)); if (X && X.meta && X.meta.handle && legacyH(spec.handle)) spec.handle = X.meta.handle; spec.formato = 'post'; syncUI(); buildSlides(); jsonOut(); cur = 0; schedule(); toast('Exemplo carregado. Troque os textos e escolha uma foto na aba Foto.', 3600);
  }

  // ---- exportação
  const stamp = () => { const d = new Date(), p = (n) => String(n).padStart(2, '0'); return d.getFullYear() + p(d.getMonth() + 1) + p(d.getDate()) + '-' + p(d.getHours()) + p(d.getMinutes()); };
  function toBlob(c) { return new Promise((res, rej) => c.toBlob((b) => b ? res(b) : rej(new Error('toBlob')), 'image/png')); }
  // O Instagram só aceita JPEG no image_url da publicação; PNG é recusado.
  function toJpeg(c) { return new Promise((res, rej) => c.toBlob((b) => b ? res(b) : rej(new Error('toBlob')), 'image/jpeg', 0.92)); }
  function closeSheet() { $('#gsheet').classList.remove('on'); $('#gGal').innerHTML = ''; $('#gDlLinks').innerHTML = ''; urls.forEach((u) => setTimeout(() => URL.revokeObjectURL(u), 60000)); urls = []; }
  let files = [];
  async function exportAll() {
    if (!(await preflight())) return;
    const btn = $('#gExport'); btn.disabled = true; const old = btn.textContent; btn.textContent = 'Gerando…';
    try {
      await WD.loadFonts(); outs = await WD.renderAll(exportSpec(), photo); blobs = [];
      for (const o of outs) blobs.push(await toBlob(o.canvas));
      const st = stamp(), pfx = (spec.tema && XTs()[spec.tema]) ? spec.tema : 'webdiet';
      files = blobs.map((b, i) => new File([b], pfx + '-' + (type === 'cartao' ? 'post' : 'carrossel') + '-' + st + '-' + String(i + 1).padStart(2, '0') + '.png', { type: 'image/png' }));
      closeSheet(); const gal = $('#gGal'), links = $('#gDlLinks');
      files.forEach((f, i) => { const u = URL.createObjectURL(f); urls.push(u); const fg = document.createElement('figure'); fg.innerHTML = '<img alt=""><figcaption>' + (i + 1) + '</figcaption>'; fg.querySelector('img').src = u; gal.appendChild(fg);
        const a = document.createElement('a'); a.className = 'btn'; a.href = u; a.download = f.name; a.textContent = files.length > 1 ? 'Baixar ' + (i + 1) : 'Baixar arquivo'; links.appendChild(a); });
      if (files.length === 1) gal.style.gridTemplateColumns = '1fr';
      else gal.style.gridTemplateColumns = '';
      $('#gSheetNote').textContent = files.length > 1 ? 'Toque em “Compartilhar / salvar” e escolha “Salvar imagens”: os ' + files.length + ' slides vão juntos para o Fotos, na ordem.' : 'Toque em “Compartilhar / salvar” e escolha “Salvar imagem”. Se não abrir, segure a imagem para salvar.';
      $('#gsheet').classList.add('on');
    } catch (e) { console.error(e); toast('falhou ao gerar os PNGs', 3000, true); }
    btn.disabled = false; btn.textContent = old;
  }
  async function share() {
    if (!files.length) return;
    try { if (navigator.canShare && navigator.canShare({ files })) { await navigator.share({ files, title: (XT() ? XT().name + ' posts' : 'WebDiet posts') }); return; } } catch (e) { if (e && e.name === 'AbortError') return; }
    toast('compartilhar não disponível aqui: use “Baixar”', 3500);
  }

  // ---- publicar no Instagram (só com o toque do Victor, depois de revisar)
  // A legenda é a spec.legenda completa quando o post traz uma; senão, manchete
  // + subtítulo + arroba, sem os * de destaque. O estado de publicado fica
  // guardado na spec salva (spec.publicado), então reabrir o post não republica
  // por acidente: o botão vira "Publicado ✓" com o link.
  function publishCaption(sp) {
    fixHandle(sp);
    if (sp && typeof sp.legenda === 'string' && sp.legenda.trim()) {
      let leg = sp.legenda.trim();
      const X = sp.tema && XTs()[sp.tema];
      if (X && X.meta && X.meta.handle) leg = leg.replace(/@webdiet\.com\.br/g, X.meta.handle).replace(/#webdiet\b/gi, '');
      return leg.replace(/\n{3,}/g, '\n\n').trim();
    }
    const plain = (s) => String(s || '').replace(/\*/g, '').trim();
    const c = (sp && sp.capa) || {};
    return [plain(c.headline), plain(c.sub), String((sp && sp.handle) || '').trim()].filter(Boolean).join('\n');
  }
  // Publicar NUNCA some (regra do Victor: publicar em um toque depois de
  // aprovar). Sem conexão/convite/permissão, o estado comunica o que falta
  // e o toque leva ao fluxo de conectar — silêncio nunca.
  function publishButtonState(o) {
    o = o || {};
    if (o.publishing) return 'publishing';
    if (o.hasKey === false) return 'nokey';
    if (o.connected && o.canPublish === false) return 'nopub';
    if (o.connected) return o.published ? 'again' : 'ready';
    if (o.checking) return 'checking';
    return 'connect';
  }
  // Conta de destino segue o tema da peça: Rabisco publica no
  // @vicmartellacci, VivioMed no @vivio.med. WebDiet não tem conta
  // própria: segue como sempre foi, na conta da VivioMed, nomeada no botão.
  function contaDoTema(tema) { return tema === 'rabisco' ? 'vicmartellacci' : 'viviomed'; }
  function publishButtonLabel(st, stage, handle) {
    const onde = handle ? ' em ' + handle : ' no Instagram';
    return st === 'publishing' ? (stage || 'Publicando…')
      : st === 'again' ? 'Publicar de novo' + onde
      : st === 'nopub' ? 'Publicar · sem permissão'
      : st === 'nokey' ? 'Publicar · verificar conexão'
      : st === 'checking' ? 'Publicar' + onde
      : st === 'connect' ? 'Publicar · conectar Instagram'
      : 'Publicar' + onde;
  }
  function publishStateNow() {
    const Ig = window.TNTIg;
    if (Ig && Ig.publishState) return Ig.publishState(contaDoTema(spec && spec.tema));
    return { connected: !!(Ig && Ig.isConnected()), hasKey: Ig && Ig.hasKey ? Ig.hasKey() : false,
      canPublish: null, checking: false };
  }
  // O botão mora no index.html ao lado de Exportar; se o HTML vier sem ele
  // (ou com hidden), o JS garante: cria antes do Exportar, destaque lima
  // (primary = fundo tinta, texto lima) e nunca hidden.
  function ensurePublishButton() {
    let b = $('#gPublish');
    if (!b) {
      b = document.createElement('button');
      b.id = 'gPublish'; b.type = 'button';
      const ex = $('#gExport');
      if (ex && ex.parentNode) ex.parentNode.insertBefore(b, ex);
      else document.body.appendChild(b);
      b.onclick = publish;
    }
    b.hidden = false;
    if (!/(^|\s)btn(\s|$)/.test(b.className)) b.className = 'btn primary';
    else if (!/(^|\s)primary(\s|$)/.test(b.className)) b.className += ' primary';
    return b;
  }
  function goConnectInstagram(msg) {
    toast(msg, 6000, true);
    if (window.TNTShell && window.TNTShell.go) window.TNTShell.go('instagram');
    else location.hash = '#instagram';
  }
  let publishing = false, pubError = null, publishStage = '';
  function syncPublish() {
    const b = ensurePublishButton();
    const ps = publishStateNow();
    const st = publishButtonState(Object.assign({}, ps, { published: !!(spec && spec.publicado), publishing }));
    b.hidden = false; // sempre visível, em qualquer estado
    b.disabled = st === 'publishing';
    b.textContent = publishButtonLabel(st, publishStage, ps.handle);
    b.title = st === 'nokey' ? 'Falta o convite neste aparelho. Toque para abrir a tela de conectar.'
      : st === 'connect' ? 'Instagram não conectado. Toque para conectar e publicar.'
      : st === 'nopub' ? 'Conectado, mas sem permissão de publicar. Toque para ver como liberar.'
      : (spec && !(typeof spec.legenda === 'string' && spec.legenda.trim()))
        ? 'Sem legenda completa na peça: ao publicar, confirmo antes.'
        : 'Publicar esta peça no Instagram, com a legenda que veio nela.';
    const r = $('#gPubResult');
    if (!r) return;
    if (spec && spec.publicado) {
      r.hidden = false; r.innerHTML = ''; r.textContent = 'Publicado no Instagram · ';
      const a = document.createElement('a'); a.href = /^https:\/\//.test(spec.publicado.post_url || '') ? spec.publicado.post_url : '#'; a.target = '_blank'; a.rel = 'noopener'; a.textContent = 'Ver o post publicado'; r.appendChild(a);
    } else if (pubError) { r.hidden = false; r.textContent = pubError; }
    else { r.hidden = true; r.textContent = ''; }
  }
  async function publish() {
    if (publishing || !spec) return;
    const ps = publishStateNow();
    const st = publishButtonState(Object.assign({}, ps, { published: !!spec.publicado, publishing }));
    if (st === 'nokey') { goConnectInstagram('Para publicar pelo servidor, falta salvar a conexão neste aparelho. Produzir a peça não é bloqueado.'); return; }
    if (st === 'nopub') { goConnectInstagram('Conectado, mas sem permissão de publicar (instagram_content_publish). Na tela do Instagram está o caminho para liberar e reconectar.'); return; }
    if (st === 'connect' || st === 'checking') {
      // Quem já está integrado não cai na tela de conectar por clicar
      // antes da verificação terminar: espera o servidor responder.
      if (window.TNTIg && window.TNTIg.check) { toast('Verificando a conexão…', 4000); await window.TNTIg.check(true); return publish(); }
      goConnectInstagram('Instagram não conectado ainda. Conecte nesta tela e volte: sua peça e a legenda ficam guardadas no editor.'); return;
    }
    const conta = contaDoTema(spec.tema);
    const handle = (window.TNTIg && window.TNTIg.handleOf) ? window.TNTIg.handleOf(conta) : '@vivio.med';
    if (spec.publicado && !(await tntAsk('Este post já foi publicado. Publicar de novo, como um post novo?', { ok: 'Publicar de novo' }))) return;
    if (!(await tntAsk('Publicar esta peça em ' + handle + '?\n\nConfira a arte e a legenda. Nada publica sem esse toque.', { ok: 'Publicar em ' + handle }))) return;
    if (!(typeof spec.legenda === 'string' && spec.legenda.trim()) &&
        !(await tntAsk('Esta peça está sem legenda completa.\n\nPublicar só com a manchete e o subtítulo?', { ok: 'Publicar assim' }))) return;
    if (!preflight()) return;
    publishing = true; pubError = null; publishStage = 'Preparando as telas…'; syncPublish();
    const snap = { type, spec: clone(spec), photo }; // foto do clique: trocar de tela no meio não mistura projetos
    const startedAt = Date.now();
    const caption = publishCaption(snap.spec);
    const markPublished = (postUrl, mediaId) => {
      if (store[snap.type] && store[snap.type].spec) store[snap.type].spec.publicado = { post_url: postUrl, media_id: mediaId, at: Date.now() };
      if (type === snap.type && spec) spec.publicado = { post_url: postUrl, media_id: mediaId, at: Date.now() };
      saveStore();
      toast('Publicado em ' + handle + ' ✓', 3600);
    };
    try {
      await WD.loadFonts();
      const outs = await WD.renderAll(Object.assign(clone(snap.spec), { estilo: 'ofit' }), snap.photo);
      const fd = new FormData();
      const blobs = await Promise.all(outs.map((o) => toJpeg(o.canvas)));
      blobs.forEach((blob, i) => fd.append('images', blob, 'slide-' + String(i + 1).padStart(2, '0') + '.jpg'));
      fd.append('caption', caption);
      fd.append('type', snap.type);
      publishStage = 'Publicando no Instagram…'; syncPublish();
      // Carrossel de 7 telas no Graph leva mais que os 60 s antigos: o post
      // saía e a resposta não voltava, botão preso em "Publicando…".
      const ctl = new AbortController(), to = setTimeout(() => ctl.abort(), 180000);
      let r = null, j = null;
      try {
        r = await fetch(window.TNTIg.apiUrl('publish', conta), { method: 'POST', signal: ctl.signal, credentials: 'omit', body: fd, headers: window.TNTIg.authHeaders ? window.TNTIg.authHeaders() : {} });
        try { j = await r.json(); } catch (e) {}
      } catch (e) { r = null; }
      finally { clearTimeout(to); }
      if (r && r.ok && j && j.post_url) {
        markPublished(j.post_url, j.media_id);
      } else if (r && r.status === 401) {
        pubError = 'O convite deste aparelho não vale para publicar. Abra o link de convite novo do WebDiet e tente de novo.';
        toast(pubError, 5000, true);
      } else {
        // Resposta perdida não é post perdido: confere o feed antes de
        // dizer que falhou (era o caso do carrossel GLP-1 de 2026-12-09).
        publishStage = 'Conferindo o feed…'; syncPublish();
        let achado = null;
        for (let i = 0; i < 6 && !achado; i++) {
          if (i) await new Promise((res) => setTimeout(res, 5000));
          try { achado = window.TNTIg.findPublished ? await window.TNTIg.findPublished(caption, startedAt, conta) : null; } catch (e) {}
        }
        if (achado) markPublished(achado.permalink, achado.id);
        else {
          pubError = (j && j.error) || 'A resposta demorou e não sei se publicou. Confira o feed na aba Instagram antes de tentar de novo, para não duplicar.';
          toast(pubError, 5000, true);
        }
      }
    } catch (e) { pubError = 'Não consegui publicar no Instagram. Confira a conexão e tente de novo.'; toast(pubError, 5000, true); }
    publishing = false; publishStage = ''; syncPublish();
  }

  // ---- abas / eventos
  function showTab(n) { tab = n; $$('#gTabs .tab').forEach((t) => t.setAttribute('aria-selected', String(t.dataset.gtab === n))); ['foto', 'texto', 'slides', 'estilo'].forEach((x) => { $('#gp-' + x).hidden = x !== n; }); if (n === 'slides') { buildSlides(); jsonOut(); if (cur === 0 && spec.slides.length) { cur = 1; openIdx = 0; buildSlides(); schedule(); } } if (n === 'texto') { cur = 0; schedule(); } }
  // ---- temas protegidos (cofre)
  const SEG0 = {}; let themeFor = 'webdiet', asking = false;
  const XTs = () => (window.WD && WD.themes) || {};
  const XT = () => (spec && spec.tema && XTs()[spec.tema]) || null;
  // tema protegido destravado: projeto novo abre nele (v1.7)
  const unlockedTemaId = () => { const V = window.TNTVault; if (!V || !V.isUnlocked()) return null; const ids = Object.keys(XTs()); return ids.length ? ids[0] : null; };
  // "sem tema próprio": tema ausente ou 'webdiet' (a normalização transforma "sem tema" em 'webdiet'/ausente)
  const noOwnTheme = (sp) => !sp || !sp.tema || sp.tema === 'webdiet';
  function isNewSpec(t, sp) { // salvo e intocado (igual a defaults, sem foto) = projeto novo, mesmo já guardado
    try { const m = Object.assign(defaults(t), clone(sp || {})); if (noOwnTheme(m)) delete m.tema; return isPristine(t, m); } catch (e) { return false; }
  }
  function legacyH(h) { return h === '@webdiet.com.br' || h === '@viviomed'; } // arrobas antigas que viram a do tema (a grafia @viviomed foi trocada por @vivio.med)
  function themeMioloDefault(X, s) { // tema com miolo padrão próprio (meta.defaults.miolo): só quando o spec não trouxe miolo
    const dm = X && X.meta && X.meta.defaults && X.meta.defaults.miolo; if (dm && s && (X.meta.miolo || []).some((o) => o.v === dm)) s.miolo = dm;
  }
  function applyUnlockedToNew(onlyPristine) { // projeto novo sem tema próprio abre no tema destravado; devolve true se aplicou
    if (!ready || !spec || !noOwnTheme(spec)) return false;
    if (onlyPristine && !livePristine()) return false;
    const id = unlockedTemaId(); if (!id || !XTs()[id]) return false;
    spec.tema = id; fixFor(XTs()[id]);
    themeMioloDefault(XTs()[id], spec); // projeto novo intocado: miolo padrão do tema
    const X = XTs()[id]; if (X && X.meta && X.meta.handle && legacyH(spec.handle)) spec.handle = X.meta.handle;
    if (window.TNT && window.TNT.setChrome) window.TNT.setChrome(id, X.name);
    syncUI(); change(false);
    return true;
  }
  function onSeg(key, v) { spec[key] = key === 'posicao' && v === '' ? undefined : v; if (key === 'ajusteY') spec[key] = +spec[key]; syncUI(); change(true); if (key === 'miolo' && spec.slides.length && cur === 0) { cur = 1; schedule(); } }
  function applyMeta() {
    const X = XT(), id = X ? spec.tema : 'webdiet'; if (id === themeFor) return;
    [['gLay', 'layout', 'layouts'], ['gSwatch', 'swatch', 'swatches'], ['gMiolo', 'miolo', 'miolo']].forEach(([el, key, k]) => {
      const box = $('#' + el); if (!box) return; if (!(el in SEG0)) SEG0[el] = box.innerHTML;
      if (X && X.meta && X.meta[k]) box.innerHTML = X.meta[k].map((o) => '<button data-v="' + o.v + '">' + (o.dot ? '<i class="dotc" style="background:' + o.dot + (o.border ? ';border:1px solid #bbb' : '') + '"></i>' : '') + o.label + '<small>' + (o.sub || '') + '</small></button>').join('');
      else box.innerHTML = SEG0[el];
      $$('#' + el + ' button').forEach((b) => { b.onclick = () => onSeg(key, b.dataset.v); });
    });
    themeFor = id;
  }
  function fixFor(X, sp) { // valores que o tema não tem voltam ao padrão dele (sp: spec a ajustar; sem ele, o atual)
    const s = sp || spec, m = X && X.meta, d = defaults(type);
    if (m) { [['layout', 'layouts'], ['swatch', 'swatches'], ['miolo', 'miolo']].forEach(([k, l]) => { if (m[l] && !m[l].some((o) => o.v === s[k])) s[k] = (m.defaults && m.defaults[k]) || (k === 'layout' ? m[l][0].v : m[l][0].v); }); }
    else { if (s.layout === 'blocos') s.layout = d.layout; if (!['grafite', 'lima', 'verde', 'claro'].includes(s.swatch)) s.swatch = 'grafite'; if (!['claro', 'igual', 'grafite', 'verde'].includes(s.miolo)) s.miolo = 'claro'; }
  }
  async function setTema(id) {
    const V = window.TNTVault;
    if (id !== 'webdiet' && V && V.isLockable(id) && !XTs()[id]) { const ok = await V.ensure(id); if (!ok || !XTs()[id]) return; }
    const prev = XT(), X = XTs()[id] || null, oldH = prev && prev.meta ? prev.meta.handle : '@webdiet.com.br';
    spec.tema = X ? id : undefined; fixFor(X);
    if (spec.handle === oldH) spec.handle = X && X.meta && X.meta.handle ? X.meta.handle : '@webdiet.com.br';
    if (window.TNT && window.TNT.setChrome) window.TNT.setChrome(X ? id : 'webdiet', X ? X.name : null);
    syncUI(); change(true);
  }
  function askUnlock() {
    const V = window.TNTVault, id = spec && spec.tema; if (asking || !V || !id) return; asking = true;
    V.ensure(id).then((ok) => { asking = false; if (!spec || spec.tema !== id) { pendingGen = null; return; } if (ok && XTs()[id]) { fixFor(XTs()[id]); if (pendingGen && pendingGen.tema === id && spec.handle === '@webdiet.com.br') spec.handle = pendingGen.handle; pendingGen = null; } else { spec.tema = undefined; fixFor(null); pendingGen = null; } syncUI(); change(false); });
  }
  function revertLocked() { // "bloquear": projetos que usavam o tema voltam ao padrão (também os backups)
    const V = window.TNTVault; if (!V) return;
    const fix = (sp, t) => {
      if (!sp || !sp.tema || !V.isLockable(sp.tema)) return; const X = XTs()[sp.tema], h = X && X.meta && X.meta.handle;
      delete sp.tema; if (sp.layout === 'blocos') sp.layout = t === 'cartao' ? 'cartao' : 'sobre';
      if (!['grafite', 'lima', 'verde', 'claro'].includes(sp.swatch)) sp.swatch = 'grafite'; if (!['claro', 'igual', 'grafite', 'verde'].includes(sp.miolo)) sp.miolo = 'claro';
      if (h && sp.handle === h) sp.handle = '@webdiet.com.br';
    };
    if (spec) fix(spec, type);
    try { Object.keys(store).forEach((t) => fix(store[t] && store[t].spec, t)); localStorage.setItem(GKEY, JSON.stringify(store)); } catch (e) {}
    try { const b = readBak(); Object.keys(b).forEach((t) => fix(b[t] && b[t].spec, t)); localStorage.setItem(BKEY, JSON.stringify(b)); } catch (e) {}
    if (window.TNT && window.TNT.setChrome) window.TNT.setChrome('webdiet');
  }
  function init() {
    $$('#gTabs .tab').forEach((t) => { t.onclick = () => showTab(t.dataset.gtab); });
    ['gTag', 'gHead', 'gSub', 'gRod', 'gCred', 'gHandle', 'gAj'].forEach((id) => $('#' + id).addEventListener('input', () => { readText(); change(id !== 'gCred' && id !== 'gHandle' && id !== 'gAj' ? true : false); }));
    $('#gCredArte').addEventListener('change', () => { readText(); change(false); });
    SEGS.forEach(([id, key]) => $$('#' + id + ' button').forEach((b) => { b.onclick = () => { spec[key] = key === 'posicao' && b.dataset.v === '' ? undefined : b.dataset.v; if (key === 'ajusteY') spec[key] = +spec[key]; syncUI(); change(key !== 'miolo' || true); if (key === 'miolo' && spec.slides.length && cur === 0) { cur = 1; schedule(); } }; }));
    $('#gFile').addEventListener('change', (e) => { const f = e.target.files && e.target.files[0]; e.target.value = ''; if (!f) return; if (spec.capa.profundidade) { delete spec.capa.profundidade; buildCapaProf(); } const r = new FileReader(); r.onload = () => setPhoto(r.result); r.readAsDataURL(f); });
    $('#gNoImg').onclick = () => { photo = null; photoSrc = ''; $$('#gRes figure.on').forEach((x) => x.classList.remove('on')); $('#gNoImg').hidden = true; savePhoto(); schedule(); };
    $('#gBuscar').onclick = buscar; $('#gQ').addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.target.blur(); buscar(); } });
    $$('[data-gadd]').forEach((b) => { b.onclick = () => { spec.slides.push(clone(TPL[b.dataset.gadd])); openIdx = spec.slides.length - 1; cur = spec.slides.length; buildSlides(); jsonOut(); schedule(); const c2 = $$('#gSlides .gsl')[openIdx]; if (c2) c2.scrollIntoView({ block: 'nearest' }); }; });
    $('#gPrev').onclick = () => { cur = Math.max(0, cur - 1); openIdx = cur - 1; if (tab === 'slides') buildSlides(); draw(); };
    $('#gNext').onclick = () => { cur = Math.min(spec.slides.length, cur + 1); openIdx = cur - 1; if (tab === 'slides') buildSlides(); draw(); };
    $('#gJsonApply').onclick = () => { try {
      const j = JSON.parse($('#gJson').value);
      const jt = (WDSpec.typeOf(j && j.tipo)) || type; // o tipo do JSON manda; sem ele, vale a tela atual
      if (jt === 'texto') { // plano B com frase: vai para o editor Texto no Traço
        const o = (j.spec && typeof j.spec === 'object') ? j.spec : j;
        const n = WDSpec.normalizeTexto(o); if (!n.ok) throw new Error(n.errors.join('; '));
        window.TNT.importTexto(n.opts); if (window.TNTShell) window.TNTShell.show('texto');
        toast('JSON aplicado — abri no Texto no Traço', 2600); return;
      }
      const n = WDSpec.normalizeSpec(jt, j); if (!n.ok) throw new Error(n.errors.join('; '));
      if (jt !== type) open(jt); // o JSON é de outro tipo: troca de tela e carrega o projeto salvo dele antes de aplicar
      saveStore(); stash(type); spec = Object.assign(defaults(type), n.spec); if (type === 'cartao') spec.slides = [];
      { const X = XTs()[spec.tema]; if (X && X.meta && X.meta.handle && legacyH(spec.handle)) spec.handle = X.meta.handle; } // a arroba segue o tema do JSON
      if (n.mioloInformado !== true && spec.tema && XTs()[spec.tema]) themeMioloDefault(XTs()[spec.tema], spec);
      syncUI(); buildSlides(); cur = 0; if (type === 'cartao' && tab === 'slides') showTab('foto'); schedule();
      toast(n.warnings.length ? 'JSON aplicado. ' + n.warnings.length + ' ajuste(s): ' + n.warnings[0] : 'JSON aplicado', n.warnings.length ? 5000 : 1800);
    } catch (e) { toast('JSON inválido: ' + e.message, 4200, true); } };
    $('#gJsonCopy').onclick = () => { jsonOut(); try { navigator.clipboard.writeText($('#gJson').value); toast('JSON copiado', 1500); } catch (e) { $('#gJson').select(); } };
    $('#gExample').onclick = loadExample;
    $$('#gTema button').forEach((b) => { b.onclick = () => setTema(b.dataset.v); });
    $('#gVmLock').onclick = () => window.TNTVault && window.TNTVault.lock();
    $('#gNovo').onclick = async () => { if (!livePristine()) { if (!(await tntAsk('Recomeçar do zero?\nA versão atual fica guardada: dá para restaurar na tela inicial.', { ok: 'Recomeçar' }))) return; saveStore(); stash(type); } spec = defaults(type); applyUnlockedToNew(); photo = null; photoSrc = ''; savePhoto(); $('#gRes').innerHTML = ''; $('#gBuscaSt').textContent = ''; cur = 0; openIdx = -1; syncUI(); buildSlides(); saveStore(); showTab('texto'); };
    $$('[data-gnext]').forEach((b) => { b.onclick = () => { let n = b.dataset.gnext; if (n === 'NEXT') n = type === 'carrossel' ? 'slides' : 'estilo'; showTab(n); window.scrollTo(0, 0); }; });
    $('#gExport').onclick = exportAll; $('#gShare').onclick = share; $('#gSheetClose').onclick = closeSheet;
    $('#gPublish').onclick = publish;
    $('#gsheet').addEventListener('click', (e) => { if (e.target.id === 'gsheet') closeSheet(); });
    $('#gp-slides details.jsn').addEventListener('toggle', jsonOut);
    window.addEventListener('resize', fitCanvas); if (window.ResizeObserver) new ResizeObserver(fitCanvas).observe($('#view-gen .stage'));
  }
  function open(t) {
    if (!ready) { init(); ready = true; } else if (!skipSave) saveStore();
    type = t; const saved = store[t] && store[t].spec; spec = saved ? Object.assign(defaults(t), clone(saved)) : defaults(t);
    if (isNewSpec(t, saved)) applyUnlockedToNew(); // salvo intocado = projeto novo: reavalia o tema destravado a cada abertura
    if (spec.tema && window.TNTVault && window.TNTVault.isLockable(spec.tema) && !XTs()[spec.tema]) { pendingGen = { tema: spec.tema, handle: spec.handle }; spec.handle = '@webdiet.com.br'; } // trancado: a arroba da marca protegida não aparece no cartão WebDiet (volta se destravar em askUnlock)
    if (t === 'cartao') spec.slides = []; if (!['cartao', 'sobre', 'faixa', 'tipografico', 'blocos'].includes(spec.layout)) spec.layout = defaults(t).layout;
    photo = null; photoSrc = ''; photoP = null;
    try { const d = localStorage.getItem(GKEY + '.img.' + t); if (d) photoP = setPhoto(d, true); } catch (e) {} // photoP: o motor local espera a foto antes de exportar
    $('#gRes').innerHTML = ''; $('#gBuscaSt').textContent = ''; cur = 0; openIdx = -1;
    if (spec.capa) { if (spec.capa.headline === SAMPLE_H) spec.capa.headline = ''; if (spec.capa.sub === SAMPLE_S) spec.capa.sub = ''; }
    skipSave = false; syncUI(); showTab(t === 'carrossel' && tab === 'slides' ? 'slides' : (tab === 'slides' ? 'foto' : tab)); schedule(); hint();
    if (window.TNTIg) window.TNTIg.check(false); // atualiza o estado do botão Publicar (sempre visível)
  }
  function close() { if (ready && !skipSave) saveStore(); }
  return { open, close, draw, exportAll, setPhoto, importSpec, restore, hasBackup, placeholders, defaults, state: () => ({ type, spec, hasPhoto: !!photo, cur }), exportSpec: () => exportSpec(), setTema, linkNote: () => linkNote,
    // v1.8 · motor local: MESMO caminho do botão Exportar (exportSpec + foto do projeto), depois que a foto terminou de abrir
    renderExport: async () => { if (photoP) await photoP; await WD.loadFonts(); return WD.renderAll(exportSpec(), photo); }, revertLocked, applyUnlockedToNew, publish, syncPublish, publishCaption, publishButtonState, publishButtonLabel, ensurePublishButton,
    ocupadoParaAtualizar: () => publishing || asking };
})();

// ------------------------------------------------------------ Produção local (#conectar) e convite (#convite=<chave>)
// v1.15: sem instruções de conector/MCP. O convite guardado aqui serve só
// para o app verificar e publicar nas contas do Instagram, com o ok do Victor.
const Conn = (function () {
  const KEYK = 'wd.mcp.convite', BASE = 'https://webdiet-mcp.vmartellacci.workers.dev/mcp/';
  const OK = /^[A-Za-z0-9_-]{16,128}$/;
  const key = () => { try { const k = localStorage.getItem(KEYK) || ''; return OK.test(k) ? k : ''; } catch (e) { return ''; } };
  const url = () => (key() ? BASE + key() : '');
  const PINGK = 'wd.mcp.ping.v1', PING_TTL = 10 * 60 * 1000, PING_TIMEOUT = 8000;
  let lastPing = null, pinging = false, lastAutoAt = 0, pingMsg = null;
  try { const p = JSON.parse(localStorage.getItem(PINGK) || 'null'); if (p && typeof p.st === 'string' && typeof p.at === 'number') lastPing = p; } catch (e) {}
  function savePing(r) { lastPing = r; try { localStorage.setItem(PINGK, JSON.stringify(r)); } catch (e) {} }
  function clearPing() { lastPing = null; pingMsg = null; try { localStorage.removeItem(PINGK); } catch (e) {} }
  const freshOk = (p, now) => !!(p && p.st === 'ok' && now - p.at <= PING_TTL);
  function statusOf(o) {
    if (!o.hasKey) return 'off';
    if (o.pinging) return 'checking';
    if (o.ping && o.ping.st === 'ok' && o.now - o.ping.at <= PING_TTL) return 'on';
    if (o.ping && o.ping.st !== 'ok' && o.now - o.ping.at <= PING_TTL) return 'fail';
    return 'ready';
  }
  const STATUS_TEXT = {
    off: ['Produção local pronta', 'Produzir não depende de convite. Publicar pede o convite salvo neste aparelho.'],
    ready: ['Produção local pronta', 'Convite guardado aqui. Toque em Testar publicação para confirmar.'],
    checking: ['Verificando a publicação…', 'Aguarde um instante.'],
    on: ['Produção local pronta ✓', 'Publicação verificada. Tema VivioMed sempre; outro tema só se você pedir.'],
    fail: ['Produção local pronta', ''], // o subtítulo é a mensagem do teste
  };
  function pingText(r) { // nunca inclui a chave
    switch (r && r.st) {
      case 'ok': return 'Publicação respondendo ✓ — pronto para publicar com o seu ok';
      case 'badkey': return 'O convite não foi aceito. Salve um convite novo em Integrar Instagram.';
      case 'ratelimit': return 'O servidor pediu uma pausa (muitas chamadas). Espere um minuto e tente de novo.';
      case 'http': return 'O servidor respondeu com erro (HTTP ' + (r.code || '?') + '). Tente de novo.';
      case 'badreply': return 'O servidor respondeu, mas a resposta não veio como esperado. Tente de novo.';
      case 'timeout': return 'O servidor demorou demais para responder (8 s). Confira a rede e tente de novo.';
      default: return 'Não consegui alcançar o servidor. Confira a rede e tente de novo.';
    }
  }
  async function pingServer() {
    const u = url(); if (!u) return { st: 'nokey', at: Date.now() };
    const ctl = new AbortController(), to = setTimeout(() => ctl.abort(), PING_TIMEOUT);
    try {
      const r = await fetch(u, { method: 'POST', signal: ctl.signal, credentials: 'omit',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream', 'Mcp-Protocol-Version': '2025-03-26' },
        body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'initialize', params: { protocolVersion: '2025-03-26', capabilities: {}, clientInfo: { name: 'texto-no-traco', version: '1.15' } } }) });
      if (r.status === 401) return { st: 'badkey', at: Date.now() };
      if (r.status === 429) return { st: 'ratelimit', at: Date.now() };
      if (!r.ok) return { st: 'http', code: r.status, at: Date.now() };
      let j = null; try { j = await r.json(); } catch (e) { j = null; }
      if (j && j.result && j.result.serverInfo) return { st: 'ok', at: Date.now() };
      return { st: 'badreply', at: Date.now() };
    } catch (e) {
      if (e && e.name === 'AbortError') return { st: 'timeout', at: Date.now() };
      return { st: 'network', at: Date.now() };
    } finally { clearTimeout(to); }
  }
  function renderStatus() {
    const has = !!url();
    const st = statusOf({ hasKey: has, ping: lastPing, pinging, now: Date.now() });
    const box = $('#cStatus'); if (box) box.className = 'cstatus ' + st;
    const t = STATUS_TEXT[st];
    const ti = $('#cStatusTitle'); if (ti) ti.textContent = t[0];
    const su = $('#cStatusSub'); if (su) su.textContent = st === 'fail' ? pingText(lastPing) : t[1];
    const b = $('#cPing'); if (b) b.disabled = !has || pinging;
    const el = $('#cPingResult');
    if (el) {
      if (!pingMsg) { el.hidden = true; el.textContent = ''; el.className = 'cping'; }
      else if (pingMsg.st === 'testing') { el.hidden = false; el.textContent = 'Testando a publicação…'; el.className = 'cping'; }
      else { el.hidden = false; el.textContent = pingText(pingMsg); el.className = 'cping ' + (pingMsg.st === 'ok' ? 'ok' : 'err'); }
    }
    const need = $('#cNeed'); if (need) need.hidden = has;
    const forget = $('#cForget'); if (forget) forget.hidden = !has;
  }
  function syncCard() {
    const b = $('#connState'); if (!b) return;
    if (!key()) { b.hidden = true; return; }
    const on = freshOk(lastPing, Date.now());
    b.hidden = false; b.textContent = on ? 'Ligado' : 'Endereço pronto';
    b.classList.toggle('on', on);
  }
  async function testPing(manual) {
    if (pinging || !url()) return null;
    pinging = true; if (manual) pingMsg = { st: 'testing' }; renderStatus();
    let r; try { r = await pingServer(); } catch (e) { r = { st: 'network', at: Date.now() }; }
    pinging = false; savePing(r); if (manual) pingMsg = r; lastAutoAt = Date.now(); renderStatus(); syncCard(); return r;
  }
  function takeInvite(hash) { // devolve true se o hash era um convite (e já limpa a URL)
    const m = String(hash || '').match(/^#\/?convite=([^&?#]*)/); if (!m) return false;
    const k = decodeURIComponent(m[1] || '').trim();
    try { history.replaceState(null, '', location.pathname + '#conectar'); } catch (e) {}
    if (OK.test(k)) { try { localStorage.setItem(KEYK, k); } catch (e) {} clearPing(); toast('Convite guardado neste aparelho. Publicação liberada com o seu ok.', 3600); }
    else toast('Este convite não é válido. Peça um novo ao Victor.', 5000, true);
    return true;
  }
  function render() {
    renderStatus(); syncCard();
    if (url() && !pinging && !freshOk(lastPing, Date.now()) && Date.now() - lastAutoAt > 60000) testPing(false);
  }
  let wired = false;
  function wire() {
    if (wired) return; wired = true;
    const ping = $('#cPing'); if (ping) ping.onclick = () => testPing(true);
    const forget = $('#cForget');
    if (forget) forget.onclick = () => { try { localStorage.removeItem(KEYK); } catch (e) {} clearPing(); render(); toast('Convite removido deste aparelho. Para voltar, salve o convite em Integrar Instagram.', 3600); };
  }
  return { takeInvite, render: () => { wire(); render(); }, hasKey: () => !!key(), syncCard, ping: testPing, pingText, statusOf };
})();

// ------------------------------------------------------------ v1.7 · conectar o Instagram da VivioMed (#instagram)
const Ig = (function () {
  const PUBLIC_ORIGIN = 'https://webdiet-mcp.vmartellacci.workers.dev';
  const CHECK_TIMEOUT = 8000, AUTO_MIN = 60 * 1000;
  // Duas contas no mesmo servidor (2026-12-13): VivioMed e Rabisco.
  const CONTAS = {
    viviomed: { handle: '@vivio.med', rotulo: 'VivioMed' },
    vicmartellacci: { handle: '@vicmartellacci', rotulo: 'Rabisco' },
  };
  const contaOk = (c) => CONTAS[c] ? c : 'viviomed';
  let checking = false, lastCheck = 0;
  let last = null; // compat: estado da conta em foco na tela
  const estado = { viviomed: null, vicmartellacci: null };
  const feeds = { viviomed: null, vicmartellacci: null };
  let foco = 'viviomed'; // conta mostrada no perfil/grade da tela Conectar
  // A base do Worker é a mesma do MCP: o endereço guardado no aparelho é do
  // mesmo Worker; sem ele, vale a origem pública. Nada de segredo aqui.
  const workerOrigin = () => {
    try { const k = localStorage.getItem('wd.mcp.convite'); if (k) return new URL(PUBLIC_ORIGIN + '/mcp/' + k).origin; } catch (e) {}
    return PUBLIC_ORIGIN;
  };
  const isConnected = (conta) => !!(estado[contaOk(conta)] && estado[contaOk(conta)].connected);
  // App local (127.0.0.1): o navegador não chama o Worker direto (CORS só
  // libera a origem pública — era o "Failed to fetch"). As chamadas vão
  // pelo proxy do helper, /api/instagram/*. Fora do local, direto no Worker.
  // O link Conectar continua navegação pro Worker, sem proxy.
  function igApiUrl(hostname, rota, worker) {
    // App da mesa (janela própria) pode abrir sem hostname: aí a rota é o
    // ajudante local absoluto, senão a chamada cai no Worker e o CORS barra.
    if (!hostname) return 'http://127.0.0.1:8765/api/instagram/' + rota;
    return /^(127\.0\.0\.1|localhost|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3})$/.test(hostname)
      ? '/api/instagram/' + rota
      : worker + '/instagram/' + rota;
  }
  const apiUrl = (rota, conta) => igApiUrl(location.hostname, rota, workerOrigin()) + '?conta=' + contaOk(conta);
  // Erro de rede nunca aparece cru ("Failed to fetch"): vira português claro.
  function mensagemErroRede(e, fallback) {
    if (e && e.name === 'AbortError') return 'O servidor demorou para responder. Tente de novo.';
    const m = String((e && e.message) || '');
    if ((e && e.name === 'TypeError') || /Failed to fetch|NetworkError|Load failed/i.test(m))
      return 'Não consegui falar com o servidor do Instagram. Confira a rede e toque em Verificar de novo.';
    return m || fallback || 'Não consegui falar com o servidor do Instagram. Tente de novo.';
  }
  // v1.8 (segurança): toda rota do Instagram no servidor exige a chave do convite (a mesma do MCP).
  // Ela já mora neste aparelho (wd.mcp.convite, guardada pelo link #convite=…); vai só no cabeçalho, nunca na URL.
  const KEY_OK = /^[A-Za-z0-9_-]{16,128}$/;
  const igKey = () => { try { const k = localStorage.getItem('wd.mcp.convite') || ''; return KEY_OK.test(k) ? k : ''; } catch (e) { return ''; } };
  const hasKey = () => !!igKey();
  const authHeaders = (extra) => Object.assign({}, extra || {}, igKey() ? { Authorization: 'Bearer ' + igKey() } : {});
  const NOKEY_MSG = 'Para publicar pelo servidor, falta salvar a conexão neste aparelho. Produzir não é bloqueado.';
  const BADKEY_MSG = 'O convite deste aparelho não vale mais. Abra o link de convite novo do WebDiet e tente de novo.';
  // ---- aba Instagram: perfil + últimos posts, de verdade, do Worker /instagram/feed
  const feedLoading = {}; const lastFeedAt = { viviomed: 0, vicmartellacci: 0 };
  async function fetchFeed(conta) { conta = contaOk(conta);
    const ctl = new AbortController(), to = setTimeout(() => ctl.abort(), CHECK_TIMEOUT);
    try {
      if (!hasKey()) return { failed: true, nokey: true };
      const r = await fetch(apiUrl('feed', conta), { method: 'GET', signal: ctl.signal, credentials: 'omit', headers: authHeaders() });
      if (r.status === 401) return { failed: true, nokey: true };
      if (!r.ok) return { failed: true };
      const j = await r.json();
      if (!j.connected) return { connected: false };
      return { connected: true, profile: j.profile || {}, media: j.media || [] };
    } catch (e) { return { failed: true }; }
    finally { clearTimeout(to); }
  }
  // Resposta do publish perdida: o post pode ter saído mesmo assim.
  // Procura no feed um post recente com a mesma legenda (primeira linha).
  async function findPublished(caption, sinceMs, conta) {
    const feed = await fetchFeed(conta);
    if (!feed || !feed.connected || !Array.isArray(feed.media)) return null;
    const norm = (s) => String(s || '').replace(/\s+/g, ' ').trim().toLowerCase();
    const key = norm(String(caption || '').split('\n')[0]).slice(0, 60);
    if (!key) return null;
    return feed.media.find((m) => {
      const t = Date.parse(m.timestamp || '');
      return norm(m.caption).startsWith(key) && (!sinceMs || !t || t >= sinceMs - 120000);
    }) || null;
  }
  function drawFeed() { const lastFeed = feeds[foco];
    const prof = $('#igProfile'), note = $('#igFeedNote'), grid = $('#igGrid');
    if (!prof || !grid) return;
    if (!lastFeed) { prof.hidden = true; if (grid) grid.innerHTML = ''; if (note) note.hidden = true; return; }
    if (lastFeed.failed) { prof.hidden = true; grid.innerHTML = ''; if (note) { note.hidden = false; note.textContent = lastFeed.nokey ? NOKEY_MSG : 'Não consegui carregar o Instagram agora. Toque em Verificar de novo.'; } return; }
    if (!lastFeed.connected) { prof.hidden = true; if (grid) grid.innerHTML = ''; if (note) note.hidden = true; return; }
    const p = lastFeed.profile || {};
    prof.hidden = false;
    if (note) note.hidden = true;
    const av = $('#igAvatar'); if (av) { if (p.profile_picture_url) { av.src = p.profile_picture_url; av.hidden = false; } else av.hidden = true; }
    const nm = $('#igName'); if (nm) nm.textContent = p.name || ('@' + (p.username || ''));
    const hd = $('#igHandle'); if (hd) hd.textContent = p.username ? '@' + p.username : '';
    const bio = $('#igBio'); if (bio) bio.textContent = p.biography || '';
    const ct = $('#igCounts'); if (ct) {
      const parts = [];
      if (typeof p.followers_count === 'number') parts.push(p.followers_count.toLocaleString('pt-BR') + ' seguidores');
      if (typeof p.media_count === 'number') parts.push(p.media_count.toLocaleString('pt-BR') + ' posts');
      ct.textContent = parts.join(' · ');
    }
    grid.innerHTML = '';
    (lastFeed.media || []).forEach((m) => {
      const src = m.thumbnail_url || m.media_url; if (!src) return;
      const item = document.createElement('div'); item.className = 'igitem';
      const a = document.createElement('a'); a.href = /^https:\/\//.test(m.permalink || '') ? m.permalink : '#'; a.target = '_blank'; a.rel = 'noopener';
      const img = document.createElement('img'); img.src = src; img.alt = (m.caption || '').slice(0, 80); img.loading = 'lazy';
      a.appendChild(img); item.appendChild(a);
      if (m.id) {
        const del = document.createElement('button'); del.type = 'button'; del.className = 'igdel'; del.textContent = 'Apagar';
        del.setAttribute('aria-label', 'Apagar este post do Instagram');
        del.onclick = () => deletePost(m, del);
        item.appendChild(del);
      }
      grid.appendChild(item);
    });
    if (note) { if (!(lastFeed.media || []).length) { note.hidden = false; note.textContent = 'Nenhum post publicado ainda.'; } else note.hidden = true; }
  }
  // ---- painel analítico (leitura): alcance, visitas, engajamento e top posts da conta em foco
  const insights = { viviomed: null, vicmartellacci: null }; const insLoading = {}; const insAt = { viviomed: 0, vicmartellacci: 0 };
  async function fetchInsights(conta) { conta = contaOk(conta);
    const ctl = new AbortController(), to = setTimeout(() => ctl.abort(), 20000);
    try {
      if (!hasKey()) return { failed: true };
      const r = await fetch(apiUrl('insights', conta), { method: 'GET', signal: ctl.signal, credentials: 'omit', headers: authHeaders() });
      if (!r.ok) return { failed: true };
      const j = await r.json(); return j && j.connected ? j : { failed: true };
    } catch (e) { return { failed: true }; } finally { clearTimeout(to); }
  }
  async function loadInsights(force, conta) { conta = contaOk(conta || foco);
    if (insLoading[conta] || !isConnected(conta)) return;
    if (!force && insights[conta] && Date.now() - insAt[conta] < 5 * 60 * 1000) return;
    insLoading[conta] = true; insights[conta] = await fetchInsights(conta); insLoading[conta] = false; insAt[conta] = Date.now(); drawPanel();
  }
  function drawPanel() {
    const box = $('#igPanel'); if (!box) return;
    const I = insights[foco], F = feeds[foco];
    if (!I || I.failed) { box.hidden = !I; if (I) { $('#igKpis').innerHTML = ''; $('#igBars').innerHTML = ''; $('#igTop').textContent = 'Não consegui carregar as métricas agora. Toque em Verificar de novo.'; } return; }
    box.hidden = false;
    const n = (v) => (typeof v === 'number' ? v.toLocaleString('pt-BR') : '–');
    const t = I.total7 || {}, p = (F && F.profile) || {};
    const k = [['Seguidores', p.followers_count], ['Alcance · 7 dias', t.reach], ['Visitas ao perfil', t.profile_views], ['Contas engajadas', t.accounts_engaged]];
    $('#igKpis').innerHTML = k.map((x) => '<div class="igkpi"><span>' + x[0] + '</span><b>' + n(x[1]) + '</b></div>').join('');
    const d = Array.isArray(I.alcance_dia) ? I.alcance_dia : [], mx = Math.max(1, ...d.map((x) => x.v || 0));
    $('#igBars').innerHTML = d.map((x) => '<i title="' + String(x.d).slice(5).split('-').reverse().join('/') + ': ' + n(x.v) + '" style="height:' + Math.max(2, Math.round((x.v || 0) / mx * 100)) + '%"><em>' + String(x.d).slice(8) + '</em></i>').join('');
    const pi = I.posts_insights || {}, media = (F && F.media) || [];
    const top = media.filter((m) => pi[m.id]).sort((a, b) => (pi[b.id].reach || 0) - (pi[a.id].reach || 0)).slice(0, 3);
    const tp = $('#igTop'); tp.innerHTML = '';
    if (!top.length) tp.textContent = 'Sem dados de posts ainda.';
    top.forEach((m) => { const a = document.createElement('a'); a.href = /^https:\/\//.test(m.permalink || '') ? m.permalink : '#'; a.target = '_blank'; a.rel = 'noopener';
      const x = pi[m.id]; const l = document.createElement('span'); l.textContent = (m.caption || '(sem legenda)').split('\n')[0].slice(0, 60);
      const r = document.createElement('span'); r.textContent = n(x.reach) + ' alcance · ' + (x.saved || 0) + ' salvos · ' + (x.shares || 0) + ' env.'; a.appendChild(l); a.appendChild(r); tp.appendChild(a); });
  }
  function pickConta(conta) { foco = contaOk(conta); renderContas(); drawFeed(); drawPanel(); if (isConnected(foco)) { loadFeed(false, foco).then(() => loadInsights(false, foco)); } }
  // Apagar post publicado, pela nossa API (Worker /instagram/delete).
  // Confirmação sempre: vai para Excluídos recentes do Instagram (30 dias).
  let deleting = false;
  async function deletePost(m, btn) {
    if (deleting || !m || !m.id) return;
    const label = (m.caption || '').split('\n')[0].slice(0, 60); const contaDel = foco;
    if (!(await tntAsk('Apagar este post de ' + CONTAS[contaDel].handle + '?' +
      (label ? '\n\n“' + label + '”' : '') + '\n\nEle sai do feed e fica 30 dias em Excluídos recentes do Instagram.', { ok: 'Apagar' }))) return;
    if (!hasKey()) { toast(NOKEY_MSG, 6000, true); return; }
    deleting = true; if (btn) { btn.disabled = true; btn.textContent = 'Apagando…'; }
    try {
      const r = await fetch(apiUrl('delete', contaDel), {
        method: 'POST', credentials: 'omit', headers: authHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ media_id: String(m.id) }),
      });
      let j = null; try { j = await r.json(); } catch (e) {}
      if (r.status === 401) throw new Error(BADKEY_MSG);
      if (!r.ok || !j || !j.deleted) throw new Error((j && j.error) || 'Não consegui apagar o post. Confira a conexão e tente de novo.');
      toast('Post apagado ✓', 3600);
      await loadFeed(true, contaDel);
    } catch (e) {
      toast(mensagemErroRede(e, 'Não consegui apagar o post.'), 6000, true);
      if (btn) { btn.disabled = false; btn.textContent = 'Apagar'; }
    }
    deleting = false;
  }
  async function loadFeed(force, conta) {
    conta = contaOk(conta || foco);
    if (feedLoading[conta] || !isConnected(conta)) return feeds[conta];
    if (!force && Date.now() - lastFeedAt[conta] < AUTO_MIN && feeds[conta]) return feeds[conta];
    feedLoading[conta] = true;
    try { feeds[conta] = await fetchFeed(conta); } catch (e) { feeds[conta] = { failed: true }; }
    feedLoading[conta] = false; lastFeedAt[conta] = Date.now(); drawFeed(); renderContas(); drawPanel(); loadInsights(false, conta);
    return feeds[conta];
  }
  // 'nopub': conectado, mas o token não tem a permissão de publicar
  // (instagram_content_publish fora da configuração do Login para Empresas).
  // Lê o feed, mas o Publicar falharia — o status diz isso antes, não depois.
  function statusOf(o) { return o.checking ? 'checking' : o.badkey ? 'badkey' : o.nokey ? 'nokey' : o.connected ? (o.canPublish === false ? 'nopub' : 'on') : o.failed ? 'fail' : 'off'; }
  function statusText(st, username) {
    if (st === 'on') return 'Conectado como @' + (username || '');
    if (st === 'nopub') return 'Conectado como @' + (username || '') + ', sem permissão de publicar';
    if (st === 'checking') return 'Verificando a conexão…';
    if (st === 'fail') return 'Não consegui verificar';
    if (st === 'badkey') return 'Convite antigo neste aparelho';
    if (st === 'nokey') return 'Falta salvar o convite neste aparelho';
    return 'Instagram não conectado';
  }
  const STATUS_SUB = {
    on: 'Publica nesta conta, sempre com a sua aprovação no app.',
    nopub: 'Falta instagram_content_publish na configuração do Login do Facebook para Empresas (app da Meta → Configurações → editar → Permissões). Salve lá e toque em Reconectar Instagram.',
    off: 'Toque em Conectar Instagram e escolha a conta no Facebook.',
    checking: 'Aguarde um instante.',
    fail: 'Confira a rede e toque em Verificar de novo.',
    nokey: 'A integração continua no servidor. Cole o link de convite abaixo uma vez e o app volta a verificar e publicar.',
    badkey: 'A integração continua no servidor, mas o convite salvo aqui não vale mais (chave trocada). Cole o link de convite novo abaixo.',
  };
  async function fetchStatus(conta) { conta = contaOk(conta);
    const ctl = new AbortController(), to = setTimeout(() => ctl.abort(), CHECK_TIMEOUT);
    try {
      if (!hasKey()) return { connected: false, failed: true, nokey: true };
      const r = await fetch(apiUrl('status', conta), { method: 'GET', signal: ctl.signal, credentials: 'omit', headers: authHeaders() });
      if (r.status === 401) return { connected: false, failed: true, nokey: true, badkey: true };
      const j = await r.json().catch(() => null);
      if (!r.ok) return { connected: false, failed: true, erro: (j && (j.erro || j.error)) || null };
      return { connected: !!j.connected, username: j.username || '', failed: false,
        canPublish: j.can_publish === false ? false : j.can_publish === true ? true : null,
        tokenWarning: typeof j.token_warning === 'string' && j.token_warning ? j.token_warning : null }; // v1.8: acesso perto de vencer
    } catch (e) { return { connected: false, failed: true, erro: mensagemErroRede(e) }; }
    finally { clearTimeout(to); }
  }
  function stDe(conta) {
    const e = estado[conta];
    return statusOf({ connected: !!(e && e.connected), canPublish: e && e.canPublish, checking,
      failed: !!(e && e.failed), nokey: !!(e && e.nokey) || !hasKey(), badkey: !!(e && e.badkey) });
  }
  function renderContas() {
    Object.keys(CONTAS).forEach((c) => { const pb = $('#igPick-' + c); if (pb) pb.setAttribute('aria-selected', String(foco === c)); });
    Object.keys(CONTAS).forEach((conta) => {
      const e = estado[conta], st = stDe(conta), C = CONTAS[conta];
      const box = $('#igStatus-' + conta); if (box) box.className = 'cstatus ' + st + (foco === conta ? ' foco' : '');
      const ti = $('#igTitle-' + conta);
      if (ti) ti.textContent = C.rotulo + ' · ' + (st === 'on' || st === 'nopub'
        ? 'conectado como ' + C.handle + (st === 'nopub' ? ', sem permissão de publicar' : '')
        : statusText(st, e && e.username).replace('Instagram ', ''));
      const su = $('#igSub-' + conta);
      if (su) {
        const f = feeds[conta], p = f && f.connected && f.profile;
        su.textContent = (st === 'on' || st === 'nopub') && e && e.tokenWarning ? '⚠ ' + e.tokenWarning
          : p && typeof p.followers_count === 'number'
            ? p.followers_count.toLocaleString('pt-BR') + ' seguidores · ' + (p.media_count || 0) + ' posts · publica aqui com a sua aprovação'
            : st === 'fail' && e && e.erro ? e.erro
            : st === 'on' ? 'Publica nesta conta, sempre com a sua aprovação no app.'
            : STATUS_SUB[st];
      }
      const b = $('#igCheck-' + conta); if (b) b.disabled = checking;
      const a = $('#igConnect-' + conta);
      if (a) { a.href = workerOrigin() + '/instagram/connect?conta=' + conta;
        a.textContent = (st === 'on' || st === 'nopub') ? 'Reconectar ' + C.handle : 'Conectar ' + C.handle; }
    });
    const algum = Object.keys(CONTAS).some((c) => ['nokey', 'badkey'].includes(stDe(c)));
    const inv = $('#igInvite'); if (inv) inv.hidden = !algum;
    const lead = $('#igLead');
    if (lead) lead.textContent = 'Duas contas, um app: VivioMed publica em @vivio.med, Rabisco em @vicmartellacci. A conta segue o tema da peça e o botão Publicar diz onde vai sair — sempre com a sua aprovação, depois de revisar.';
  }
  function renderStatus() { last = estado[foco]; renderContas(); }
  // Conectar: o link solto não carrega a chave, então o app pede a URL do diálogo ao servidor
  // (POST + Bearer; o state anti-CSRF só nasce com a chave) e abre o Facebook com ela.
  let connecting = false;
  async function startConnect(conta, ev) {
    conta = contaOk(conta);
    if (ev && ev.preventDefault) ev.preventDefault();
    if (connecting) return false;
    if (!hasKey()) { toast(NOKEY_MSG, 6000, true); return false; }
    connecting = true;
    let w = null; try { w = window.open('', '_blank'); } catch (e) { w = null; }
    try {
      const ctl = new AbortController(), to = setTimeout(() => ctl.abort(), CHECK_TIMEOUT);
      let r; try { r = await fetch(apiUrl('connect', conta), { method: 'POST', signal: ctl.signal, credentials: 'omit', headers: authHeaders() }); } finally { clearTimeout(to); }
      let j = null; try { j = await r.json(); } catch (e) {}
      if (r.status === 401) throw new Error(BADKEY_MSG);
      if (!r.ok || !j || !/^https:\/\/www\.facebook\.com\//.test(j.url || '')) throw new Error((j && j.error) || 'Não consegui começar a conexão. Tente de novo.');
      if (w && !w.closed) w.location.href = j.url; else location.href = j.url;
    } catch (e) {
      try { if (w && !w.closed) w.close(); } catch (_) {}
      toast(mensagemErroRede(e, 'Não consegui começar a conexão.'), 6000, true);
    } finally { connecting = false; }
    return false;
  }
  function syncCard() {
    const b = $('#igState'); if (!b) return;
    const on = Object.keys(CONTAS).filter((c) => isConnected(c));
    if (!on.length) { b.hidden = true; return; }
    b.hidden = false;
    b.textContent = on.length === 2 ? '2 contas conectadas' : 'Conectado ' + CONTAS[on[0]].handle;
    b.classList.add('on');
  }
  async function check(manual) {
    if (checking) return estado[foco];
    if (!manual && estado[foco] && Date.now() - lastCheck < AUTO_MIN) return estado[foco];
    checking = true; renderContas();
    const rs = await Promise.all(Object.keys(CONTAS).map(async (c) => {
      try { estado[c] = await fetchStatus(c); } catch (e) { estado[c] = { connected: false, failed: true }; }
      return estado[c];
    }));
    checking = false; lastCheck = Date.now(); last = estado[foco];
    renderContas(); syncCard();
    if (window.TNTGen && window.TNTGen.syncPublish) window.TNTGen.syncPublish();
    Object.keys(CONTAS).forEach((c) => { if (estado[c] && estado[c].connected) loadFeed(manual, c); });
    return estado[foco];
  }
  function extractInviteKey(raw) {
    let txt = String(raw || '').replace(/\s+/g, '');
    try { txt = decodeURIComponent(txt); } catch (e) {}
    const m = txt.match(/convite=([A-Za-z0-9_-]{16,128})/) || txt.match(/\/mcp\/([A-Za-z0-9_-]{16,128})/) || txt.match(/^([A-Za-z0-9_-]{16,128})[.,;:)]*$/);
    return m ? m[1] : '';
  }
  async function saveInvite(raw) {
    const chave = extractInviteKey(raw);
    if (!chave) { toast('Não achei a chave nesse texto. Cole o link de convite inteiro, do jeito que você recebeu.', 6000, true); return false; }
    try { localStorage.setItem('wd.mcp.convite', chave); } catch (e) { toast('Não consegui salvar neste aparelho. Feche e abra o app e tente de novo.', 6000, true); return false; }
    estado.viviomed = estado.vicmartellacci = null; last = null; lastCheck = 0;
    toast('Convite salvo neste aparelho. Verificando as duas contas…', 3000);
    await check(true);
    const on = Object.keys(CONTAS).filter((c) => isConnected(c));
    if (on.length) { toast('Conectado: ' + on.map((c) => CONTAS[c].handle).join(' e ') + ' ✓', 4000); return true; }
    if (estado.viviomed && estado.viviomed.badkey) { toast('Salvei, mas esse convite não vale mais: a chave foi trocada. Cole o link de convite novo.', 7000, true); return false; }
    toast('Convite salvo, mas não consegui verificar agora. Toque em Verificar de novo; não precisa colar outra vez.', 7000, true);
    return false;
  }
  // Publicar uma imagem solta (peça do Rabisco no editor de texto) na conta
  // pedida. Confirmação é de quem chama; aqui só o caminho até o servidor.
  async function publishImage(blob, caption, conta) {
    conta = contaOk(conta);
    if (!hasKey()) throw new Error(NOKEY_MSG);
    const fd = new FormData();
    fd.append('images', blob, 'peca.jpg'); fd.append('caption', caption || '');
    const ctl = new AbortController(), to = setTimeout(() => ctl.abort(), 180000);
    try {
      const r = await fetch(apiUrl('publish', conta), { method: 'POST', signal: ctl.signal, credentials: 'omit', body: fd, headers: authHeaders() });
      let j = null; try { j = await r.json(); } catch (e) {}
      if (r.status === 401) throw new Error(BADKEY_MSG);
      if (!r.ok || !j || !j.post_url) throw new Error((j && j.error) || 'Não consegui publicar. Confira o feed de ' + CONTAS[conta].handle + ' antes de tentar de novo, para não duplicar.');
      check(true);
      return j;
    } finally { clearTimeout(to); }
  }
  let wired = false;
  function wire() {
    if (wired) return; wired = true;
    Object.keys(CONTAS).forEach((conta) => {
      const pk = $('#igPick-' + conta); if (pk) pk.onclick = () => pickConta(conta);
      const b = $('#igCheck-' + conta); if (b) b.onclick = () => { foco = conta; check(true); loadInsights(true, conta); };
      const a = $('#igConnect-' + conta); if (a) a.onclick = (ev) => startConnect(conta, ev);
      const box = $('#igStatus-' + conta);
      if (box) box.addEventListener('click', (ev) => {
        if (ev.target.closest('button,a')) return;
        pickConta(conta);
      });
    });
    const sv = $('#igInviteSave'), inp = $('#igInviteInput');
    if (sv && inp) {
      sv.onclick = async () => { sv.disabled = true; try { if (await saveInvite(inp.value)) inp.value = ''; } finally { sv.disabled = false; } };
      inp.addEventListener('keydown', (e) => { if (e.key === 'Enter') sv.onclick(); });
    }
  }
  function render() {
    wire(); renderContas(); syncCard(); drawFeed();
    if (!checking && Date.now() - lastCheck > AUTO_MIN) check(false);
    else if (isConnected(foco)) loadFeed(false, foco);
  }
  return { render, syncCard, check, saveInvite, extractInviteKey, statusOf, statusText, workerOrigin, apiUrl, igApiUrl, mensagemErroRede, isConnected, loadFeed, feedState: () => feeds[foco], drawFeed, deletePost, startConnect, hasKey, authHeaders, findPublished, publishImage,
    handleOf: (conta) => CONTAS[contaOk(conta)].handle,
    publishState: (conta) => { conta = contaOk(conta); const e = estado[conta]; return { connected: isConnected(conta), hasKey: hasKey(), checking,
      canPublish: e && e.canPublish != null ? e.canPublish : null, handle: CONTAS[conta].handle,
      username: (e && e.username) || '', failed: !!(e && e.failed) }; } };
})();

// ------------------------------------------------------------ seletor de tipo (primeira tela) + links diretos
const Shell = (function () {
  let cur = null, busy = false;
  const fromLoc = () => WDSpec.parseRoute(location.hash, location.search).type;
  function hasProject(t) {
    try {
      if (t === 'texto') { const s = JSON.parse(localStorage.getItem('tnt.project.v1') || 'null'); return !!(s && ((s.text && s.text.trim()) || (s.strokes && s.strokes.length))); }
      const st = JSON.parse(localStorage.getItem(GKEY) || '{}'); const sp = st[t] && st[t].spec; if (!sp) return false;
      return !(JSON.stringify(Object.assign(Gen.defaults(t), sp)) === JSON.stringify(Gen.defaults(t)) && !localStorage.getItem(GKEY + '.img.' + t));
    } catch (e) { return false; }
  }
  function markContinue() { $$('.tcard').forEach((c) => { const b = c.querySelector('.cont'); if (b) b.hidden = !hasProject(c.dataset.go); }); restoreRow(); }
  function restoreRow() {
    const row = $('#restoreRow'); if (!row) return; const items = [];
    if (Gen.hasBackup('cartao')) items.push(['cartao', 'Post com cartão']); if (Gen.hasBackup('carrossel')) items.push(['carrossel', 'Carrossel']);
    try { if (localStorage.getItem('tnt.project.v1.bak')) items.push(['texto', 'Texto no Traço']); } catch (e) {}
    row.hidden = !items.length; row.textContent = '';
    if (!items.length) return;
    row.appendChild(document.createTextNode('Versão anterior guardada (de um link ou de “Recomeçar”). Restaurar: '));
    items.forEach(([t, lab]) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = lab; b.onclick = () => { if (t === 'texto') { if (window.TNT.restoreTexto()) { location.hash = '#texto'; location.reload(); } return; } if (Gen.restore(t)) { toast('Versão anterior restaurada', 2200); go(t); markContinue(); } }; row.appendChild(b); });
  }
  function show(t) {
    if (cur === 'cartao' || cur === 'carrossel') Gen.close();
    cur = t;
    if (window.TNTDash) window.TNTDash.hide(); $('#picker').hidden = !(t === 'criar'); const vv = document.getElementById('view-video'); if (vv) vv.hidden = true;
    $('#view-conectar').hidden = t !== 'conectar'; $('#view-instagram').hidden = t !== 'instagram'; $('#view-texto').hidden = t !== 'texto'; $('#view-gen').hidden = !(t === 'cartao' || t === 'carrossel');
    $('#typeBar').hidden = !t; $('#homeBtn').hidden = !t;
    $$('#typeBar button').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.type === t)));
    $('#typeBar').hidden = !t || t === 'conectar' || t === 'instagram' || t === 'criar';
    const bn = (window.TNT && window.TNT.chromeName && window.TNT.chromeName()) || 'WebDiet';
    const bt = bn === 'Poesia Visual' ? bn : bn + ' posts';
    document.title = t === 'conectar' ? 'Produção local · ' + bt : t === 'instagram' ? 'Conectar Instagram · ' + bt : t && TITLES[t] ? TITLES[t] + ' · ' + bt : bt + ' · texto no traço';
    if (t === 'conectar') Conn.render(); else if (t === 'instagram') Ig.render(); else if (t) { try { localStorage.setItem(LAST, t); } catch (e) {} } else if (t === 'criar') { markContinue(); Ig.check(false); } else if (window.TNTDash) { window.TNTDash.show(); }
    Conn.syncCard(); Ig.syncCard();
    if (t === 'cartao' || t === 'carrossel') Gen.open(t);
    else if (window.TNT && window.TNT.applyBrowserTheme) { try { window.TNT.applyBrowserTheme(); } catch (e) {} } // ao voltar para Texto/Home/Conectar, a barra volta a seguir a marca
    window.scrollTo(0, 0);
    setTimeout(() => window.dispatchEvent(new Event('resize')), 30);
  }
  function go(t) { const h = t || ''; if ((location.hash || '').replace('#', '') === h) show(t || null); else location.hash = h; }
  async function fetchSpec(u) {
    const bad = WDSpec.checkSpecUrl(u); if (bad) throw new Error('specUrl: ' + bad);
    const ctl = new AbortController(), to = setTimeout(() => ctl.abort(), 12000);
    try {
      const r = await fetch(u, { signal: ctl.signal, credentials: 'omit', redirect: 'follow' }); if (!r.ok) throw new Error('o servidor respondeu ' + r.status);
      const txt = await r.text(); if (txt.length > WDSpec.LIM.json) throw new Error('specUrl: arquivo grande demais (máx. ' + Math.round(WDSpec.LIM.json / 1000) + ' KB)');
      try { return JSON.parse(txt); } catch (e) { throw new Error('specUrl: a resposta não é JSON'); }
    } catch (e) {
      if (e && e.name === 'AbortError') throw new Error('specUrl: demorou demais (12 s)');
      if (e instanceof TypeError || /Failed to fetch|NetworkError|Load failed/i.test(String(e && e.message))) throw new Error('specUrl: não consegui baixar (link fora do ar ou o servidor não libera CORS)');
      throw e;
    } finally { clearTimeout(to); }
  }
  const cleanUrl = (t) => { try { history.replaceState(null, '', location.pathname + (t ? '#' + t : '')); } catch (e) {} };
  // abre #tipo?spec=… / ?specUrl=… / (texto) ?text=…; nunca apaga o projeto atual sem guardar uma cópia
  async function route() {
    if (/^#\/?video\b/.test(location.hash || '')) { if (window.TNTVideo) window.TNTVideo.route(); return; }
    if (/^#\/?instagram\b/.test(location.hash || '')) { show('instagram'); return; }
    if (/^#\/?criar\b/.test(location.hash || '')) { show('criar'); return; }
    if (Conn.takeInvite(location.hash) || /^#\/?conectar\b/.test(location.hash || '')) { show('conectar'); return; }
    const rt = WDSpec.parseRoute(location.hash, location.search);
    if (!rt.hasLink) { show(rt.type); return; }
    if (busy) return; busy = true; show(null);
    let t = rt.type;
    try {
      toast('Abrindo o post do link…', 8000);
      let obj = null; const p = Object.assign({}, rt.params); delete p.spec; delete p.specUrl;
      if (rt.params.specUrl) obj = await fetchSpec(rt.params.specUrl); else if (rt.params.spec) obj = WDSpec.decodeSpec(rt.params.spec);
      if (!t && obj) t = WDSpec.typeOf(obj.tipo);
      if (!t && rt.params.text) t = 'texto';
      if (!t) throw new Error('o link não diz o tipo: use #carrossel, #cartao ou #texto');
      if (obj && typeof obj === 'object' && !Array.isArray(obj) && obj.spec && typeof obj.spec === 'object' && !obj.capa && t !== 'texto') obj = Object.assign({}, obj.spec, { foto: obj.spec.foto || obj.foto });
      let lockedOut = false;
      { const o2 = obj && typeof obj === 'object' ? (obj.spec && typeof obj.spec === 'object' && t === 'texto' ? obj.spec : obj) : null;
        const want = String(t === 'texto' ? ((o2 && o2.theme) || p.theme || '') : ((o2 && o2.tema) || rt.params.tema || '')).toLowerCase();
        if (t !== 'texto' && o2 && rt.params.tema && !o2.tema) o2.tema = rt.params.tema; delete p.tema;
        if (window.TNTVault && window.TNTVault.isLockable(want)) {
          toast('Este link usa um tema protegido. Digite a senha para continuar.', 6000);
          const ok = await window.TNTVault.ensure(want);
          if (!ok) { lockedOut = true; if (t === 'texto') { p.theme = 'webdiet'; if (o2) o2.theme = 'webdiet'; } else if (o2) o2.tema = 'webdiet'; }
        } }
      if (t === 'texto') {
        const n = WDSpec.normalizeTexto(Object.assign(p, obj && typeof obj === 'object' ? (obj.spec && typeof obj.spec === 'object' ? obj.spec : obj) : {}));
        if (!n.ok) throw new Error(n.errors.join('; '));
        const r = window.TNT.importTexto(n.opts); show('texto'); cleanUrl('texto');
        toast('Aberto do link.' + (r.backedUp ? ' Seu projeto anterior ficou guardado na tela inicial.' : '') + (n.warnings.length ? ' ' + n.warnings.length + ' ajuste(s): ' + n.warnings[0] : ''), 6000);
        if (lockedOut) setTimeout(() => toast('Tema protegido não liberado: abri no WebDiet.', 6000), 3400);
        r.photo.then((ok) => { if (!ok) toast('A foto do link não carregou. Escolha uma na aba Fundo.', 5000, true); });
      } else {
        if (obj && !obj.foto && rt.params.foto) obj.foto = rt.params.foto;
        if (obj && rt.params.credito && !obj.credito) obj.credito = rt.params.credito;
        const n = WDSpec.normalizeSpec(t, obj); if (!n.ok) throw new Error(n.errors.join('; '));
        const r = await Gen.importSpec(t, n); show(t); cleanUrl(t);
        if (lockedOut) setTimeout(() => toast('Tema protegido não liberado: abri no WebDiet.', 6000), 3400);
        toast('Aberto do link' + (n.warnings.length ? ' (' + n.warnings.length + ' ajuste' + (n.warnings.length > 1 ? 's' : '') + ')' : '') + '.', 3200);
      }
    } catch (e) {
      toast('O link não abriu: ' + (e && e.message ? e.message : e) + '. Nada foi alterado.', 7000, true);
      if (window.TNTEngine) window.TNTEngine._lastError = (e && e.message) ? e.message : String(e); // o motor local devolve o motivo em vez de esperar
      cleanUrl(t); show(t || null);
    } finally { busy = false; }
  }
  function init() {
    $$('.tcard').forEach((c) => { c.onclick = () => go(c.dataset.go); });
    $$('#typeBar button').forEach((b) => { b.onclick = () => go(b.dataset.type); });
    $('#homeBtn').onclick = () => { if ((location.hash || '') === '' || location.hash === '#') show(null); else location.hash = ''; };
    const _cc=$('#connCard'); if(_cc) _cc.onclick = () => go('conectar');
    $('#igCard').onclick = () => go('instagram');
    window.addEventListener('hashchange', route);
    route();
  }
  return { init, go, show, route, current: () => cur };
})();

window.TNTShell = Shell; window.TNTGen = Gen; window.TNTConn = Conn; window.TNTIg = Ig;

// ------------------------------------------------------------ menu Vídeo
// Um menu só pra produzir vídeo, tudo dentro da interface: roteiro,
// configurações salvas no aparelho e um botão. O helper orquestra
// roteiro -> imagens -> clipes -> montagem e a tela mostra cada etapa.
// Sem Terminal, sem colar prompt, sem salvar arquivo na mão.
const VIDEO_KEY = 'tnt.video.v1';
const ROTEIRO_VIDEO_EXEMPLO = [
  'Imagina uma IA que entende 100% do contexto médico.',
  'Que sabe a ciência por trás de cada decisão. Que lê o paciente inteiro, não só a pergunta que você fez.',
  'Que sugere o caminho certo, e sabe dizer por que. E quando não sabe, ela fala que não sabe.',
  'Isso muda a consulta. Você volta a olhar pro paciente, e a máquina cuida do resto.',
  'Eu acho que a medicina vai pra aí. E quem entender isso primeiro, sai na frente.',
].join('\n');
function videoConfigPadrao() {
  return { roteiro: ROTEIRO_VIDEO_EXEMPLO, cenas: 5, modelo_imagem: 'drawthings',
    modo_video: 'animada', motor_video: 'ltx', usar_imagens_salvas: true, qualidade: 'boa', tamanho: '1080x1920',
    tempo_cena: 6.5, texto: true, assinatura: true };
}
function normalizarVideoConfig(p) {
  const d = videoConfigPadrao(); p = p || {};
  const num = (v, padrao, min, max) => {
    const n = Number(v); return isFinite(n) && n > 0 ? Math.max(min, Math.min(max, n)) : padrao;
  };
  return {
    roteiro: typeof p.roteiro === 'string' && p.roteiro.trim() ? p.roteiro : d.roteiro,
    cenas: Math.round(num(p.cenas, d.cenas, 1, 8)),
    modelo_imagem: 'drawthings',
    modo_video: (p.modo_video || p.modelo_video) === 'camera' ? 'camera' : 'animada',
    motor_video: p.motor_video === 'wan' ? 'wan' : 'ltx',
    usar_imagens_salvas: p.usar_imagens_salvas !== false,
    qualidade: ['rascunho', 'boa', 'maxima'].indexOf(p.qualidade) >= 0 ? p.qualidade : d.qualidade,
    tamanho: ['1080x1920', '1080x1350', '1080x1080'].indexOf(p.tamanho) >= 0 ? p.tamanho : d.tamanho,
    tempo_cena: num(p.tempo_cena, d.tempo_cena, 3, 10),
    texto: p.texto !== false,
    assinatura: p.assinatura !== false,
  };
}
function rotuloEtapaVideo(etapa) {
  return { roteiro: 'Roteiro', imagens: 'Imagens no Draw Things',
    clipes: 'Cena animada', montagem: 'Montagem', pronto: 'Pronto' }[etapa] || 'Produzindo';
}
function mensagemErroVideo(e, etapa) {
  const bruto = String((e && e.message) || e || '');
  const onde = etapa ? ' na etapa ' + rotuloEtapaVideo(etapa).toLowerCase() : '';
  if (/Failed to fetch|NetworkError|Load failed|TypeError/i.test(bruto))
    return 'Não consegui falar com o helper local' + onde + '. Confira se o app local está aberto e toque em Tentar de novo.';
  if (/abort|timeout|demorou/i.test(bruto))
    return 'Demorou demais' + onde + '. Toque em Tentar de novo.';
  return bruto || ('A produção falhou' + onde + '. Toque em Tentar de novo.');
}
function estimativaVideo(cfg) {
  const cenas = Math.max(1, cfg.cenas || 5);
  const fator = Math.max(0.6, (cfg.tempo_cena || 6.5) / 6.5);
  let min = 0.1, max = 0.4, resolucao = cfg.tamanho.replace('x', '×');
  if (cfg.modo_video === 'animada' && cfg.qualidade === 'maxima') {
    min = 8 * fator; max = 15 * fator;
  } else if (cfg.modo_video === 'animada' && cfg.qualidade === 'rascunho') {
    min = 1 * fator; max = 2.5 * fator;
    resolucao = '512×896, monta em ' + resolucao;
  } else if (cfg.modo_video === 'animada') {
    min = 2.5 * fator; max = 5 * fator;
    resolucao = '720×1280, monta em ' + resolucao;
  }
  const fmt = (v) => String(Math.round(v * 10) / 10).replace('.', ',');
  return { minPorCena: min, maxPorCena: max,
    texto: 'estimativa: ' + fmt(min) + '–' + fmt(max) + ' min por cena · ' +
      fmt(min * cenas) + '–' + fmt(max * cenas) + ' min no total · gera em ' + resolucao +
      (cfg.modo_video === 'animada' && cfg.qualidade === 'maxima'
        ? ' · Máxima demora muito' : '') };
}
function formatarDecorrido(segundos) {
  const s = Math.max(0, Math.floor(segundos || 0));
  return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
}
const Video = (function () {
  let cfg = videoConfigPadrao(), produzindo = false, instalando = false, jobAtual = null, inicioJob = 0, view = null, els = {};
  try { cfg = normalizarVideoConfig(JSON.parse(localStorage.getItem(VIDEO_KEY) || 'null')); } catch (e) {}
  const salvar = () => { try { localStorage.setItem(VIDEO_KEY, JSON.stringify(cfg)); } catch (e) {} };
  const local = () => /^(127\.0\.0\.1|localhost|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3})$/.test(location.hostname);
  function campo(rotulo, controle) {
    const wrap = document.createElement('label');
    wrap.style.cssText = 'display:flex;flex-direction:column;gap:6px;font-size:14px;font-weight:600;color:#121418';
    wrap.appendChild(document.createTextNode(rotulo)); wrap.appendChild(controle);
    return wrap;
  }
  function select(opcoes, valor) {
    const s = document.createElement('select');
    s.style.cssText = 'padding:12px;border-radius:12px;border:1px solid rgba(0,0,0,.18);font-size:15px;background:#fff;color:#121418;-webkit-text-fill-color:#121418;caret-color:#121418';
    opcoes.forEach(([v, rotulo]) => {
      const o = document.createElement('option'); o.value = v; o.textContent = rotulo;
      if (v === valor) o.selected = true; s.appendChild(o);
    });
    return s;
  }
  function ensureView() {
    if (view) return view;
    view = document.createElement('section');
    view.id = 'view-video'; view.hidden = true;
    view.style.cssText = 'max-width:880px;margin:0 auto;padding:28px 20px 60px;color:#121418';
    const titulo = document.createElement('h2');
    titulo.textContent = 'Vídeo';
    titulo.style.cssText = 'font-size:34px;margin:0 0 6px;color:#121418';
    const sub = document.createElement('p');
    sub.textContent = 'Escreva o roteiro, ajuste se quiser e toque em Produzir vídeo. O resto acontece sozinho neste Mac: imagens, clipes e montagem.';
    sub.style.cssText = 'color:#3d4149;margin:0 0 20px;line-height:1.45';
    els.roteiro = document.createElement('textarea');
    els.roteiro.rows = 7; els.roteiro.value = cfg.roteiro;
    els.roteiro.style.cssText = 'width:100%;box-sizing:border-box;padding:14px;border-radius:14px;border:1px solid rgba(0,0,0,.18);font-size:16px;line-height:1.5;background:#fff;color:#121418;-webkit-text-fill-color:#121418;caret-color:#121418';
    els.cenas = select([[3, '3 cenas'], [4, '4 cenas'], [5, '5 cenas'], [6, '6 cenas'], [8, '8 cenas']], cfg.cenas);
    els.modeloImagem = select([['drawthings', 'Draw Things local (FLUX.2 klein)']], cfg.modelo_imagem);
    // Victor decide a cada vídeo: cena animada de verdade (ComfyUI local
    // gera o clipe de cada cena) ou movimento de câmera. Escolha visível,
    // salva na config, e o modo escolhido é o que roda.
    els.modoVideo = document.createElement('div');
    els.modoVideo.style.cssText = 'display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:4px 0 18px';
    els.modoBotoes = {};
    [['animada', 'Cena animada', 'Motor: LTX local. O Mac anima cada cena de verdade. Demora mais.'],
     ['camera', 'Movimento de câmera', 'Câmera suave sobre as imagens. Rápido.']].forEach(([valor, rotulo, ajuda]) => {
      const b = document.createElement('button');
      b.type = 'button'; b.dataset.modo = valor;
      b.innerHTML = '<strong style="display:block;font-size:17px"></strong>' +
        '<span style="display:block;margin-top:4px;font-size:13px;line-height:1.4;opacity:.8"></span>';
      b.querySelector('strong').textContent = rotulo;
      b.querySelector('span').textContent = ajuda;
      b.onclick = () => { cfg.modo_video = valor; pintarModo(); ler(); checarModelo(); };
      els.modoBotoes[valor] = b; els.modoVideo.appendChild(b);
    });
    function pintarModo() {
      Object.entries(els.modoBotoes).forEach(([valor, b]) => {
        const ativo = cfg.modo_video === valor;
        b.style.cssText = 'text-align:left;padding:16px;border-radius:16px;cursor:pointer;' +
          (ativo ? 'border:2px solid #121418;background:#121418;color:#F4F3EF'
                 : 'border:1px solid rgba(0,0,0,.2);background:#fff;color:#121418');
        b.querySelector('strong').style.color = ativo ? '#C6F432' : '#121418';
      });
    }
    pintarModo();
    els.modeloStatus = document.createElement('div');
    els.modeloStatus.style.cssText = 'display:none;margin:0 0 18px;padding:16px;border-radius:16px;background:#FFF4E5;color:#121418;line-height:1.5';
    els.modeloTexto = document.createElement('p');
    els.modeloTexto.style.cssText = 'margin:0 0 12px';
    els.instalarModelo = document.createElement('button');
    els.instalarModelo.type = 'button';
    els.instalarModelo.style.cssText = 'padding:14px 20px;border:0;border-radius:999px;background:#121418;color:#C6F432;font-weight:800;cursor:pointer';
    els.instalarModelo.onclick = () => instalarModelo();
    els.modeloStatus.append(els.modeloTexto, els.instalarModelo);
    els.motorVideo = select([['ltx', 'Motor: LTX local (padrão)'], ['wan', 'Motor: Wan local (alternativa)']], cfg.motor_video);
    els.usarSalvas = select([['sim', 'Usar imagens já salvas (Cena1–5): sim'], ['nao', 'Gerar imagens novas no Draw Things']], cfg.usar_imagens_salvas ? 'sim' : 'nao');
    els.qualidade = select([['rascunho', 'Rascunho (rápido, 512p)'], ['boa', 'Boa (720p, monta em 1080p)'], ['maxima', 'Máxima (1080p, demora muito)']], cfg.qualidade);
    els.tamanho = select([['1080x1920', '1080×1920 · Reels/Story'], ['1080x1350', '1080×1350 · Post'], ['1080x1080', '1080×1080 · Quadrado']], cfg.tamanho);
    els.tempo = select([[4, '4s por cena'], [5, '5s por cena'], [6.5, '6,5s por cena'], [7.5, '7,5s por cena'], [9, '9s por cena']], cfg.tempo_cena);
    els.texto = select([['sim', 'Texto na tela: sim'], ['nao', 'Texto na tela: não']], cfg.texto ? 'sim' : 'nao');
    els.assinatura = select([['sim', 'Assinatura vivio med: sim'], ['nao', 'Assinatura: não']], cfg.assinatura ? 'sim' : 'nao');
    const grade = document.createElement('div');
    grade.style.cssText = 'display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px;margin:18px 0';
    grade.append(campo('Cenas', els.cenas), campo('Modelo de imagem', els.modeloImagem),
      campo('Motor da cena animada', els.motorVideo), campo('Imagens das cenas', els.usarSalvas), campo('Qualidade', els.qualidade),
      campo('Tamanho', els.tamanho), campo('Tempo', els.tempo),
      campo('Texto', els.texto), campo('Assinatura', els.assinatura));
    els.resumo = document.createElement('p');
    els.resumo.style.cssText = 'color:#3d4149;margin:0 0 16px';
    els.botao = document.createElement('button');
    els.botao.type = 'button'; els.botao.textContent = 'Produzir vídeo';
    els.botao.style.cssText = 'width:100%;padding:18px;border:0;border-radius:16px;background:#121418;color:#C6F432;font-size:18px;font-weight:800;cursor:pointer';
    els.botao.onclick = produzir;
    els.cancelar = document.createElement('button');
    els.cancelar.type = 'button'; els.cancelar.id = 'cancelarVideo';
    els.cancelar.textContent = 'Cancelar';
    els.cancelar.hidden = true;
    els.cancelar.style.cssText = 'width:100%;padding:16px;margin-top:10px;border:2px solid #B3261E;border-radius:16px;background:#fff;color:#B3261E;font-size:17px;font-weight:800;cursor:pointer';
    els.cancelar.onclick = cancelar;
    els.etapas = document.createElement('ol');
    els.etapas.style.cssText = 'margin:20px 0;padding-left:22px;line-height:1.9;color:#121418';
    els.status = document.createElement('p');
    els.status.style.cssText = 'line-height:1.5;white-space:pre-wrap;color:#121418';
    els.player = document.createElement('video');
    els.player.controls = true; els.player.playsInline = true; els.player.hidden = true;
    els.player.style.cssText = 'width:min(420px,100%);border-radius:18px;background:#121418;display:block;margin:18px auto';
    els.acoes = document.createElement('div');
    els.acoes.style.cssText = 'display:flex;gap:10px;flex-wrap:wrap;justify-content:center';
    const voltar = document.createElement('button');
    voltar.type = 'button'; voltar.textContent = '← Voltar';
    voltar.style.cssText = 'padding:10px 16px;border-radius:999px;border:1px solid rgba(0,0,0,.2);background:transparent;color:#121418;cursor:pointer;margin-bottom:18px';
    voltar.onclick = () => { location.hash = ''; };
    view.append(voltar, titulo, sub, campo('Tema / roteiro (uma cena por linha)', els.roteiro),
      campo('Como o vídeo se move', els.modoVideo), els.modeloStatus,
      grade, els.resumo, els.botao, els.cancelar, els.etapas, els.status, els.player, els.acoes);
    document.body.appendChild(view);
    Object.values(els).forEach((el) => {
      if (el && el.addEventListener) el.addEventListener('change', () => { ler(); checarModelo(); });
    });
    els.roteiro.addEventListener('input', ler);
    ler();
    return view;
  }
  function ler() {
    if (!els.roteiro) return cfg;
    cfg = normalizarVideoConfig({
      roteiro: els.roteiro.value, cenas: els.cenas.value,
      modelo_imagem: els.modeloImagem.value, modo_video: cfg.modo_video, motor_video: els.motorVideo.value, usar_imagens_salvas: els.usarSalvas.value === 'sim',
      qualidade: els.qualidade.value, tamanho: els.tamanho.value,
      tempo_cena: els.tempo.value, texto: els.texto.value === 'sim',
      assinatura: els.assinatura.value === 'sim',
    });
    salvar();
    const total = Math.round(cfg.cenas * cfg.tempo_cena * 10) / 10;
    els.resumo.textContent = (cfg.modo_video === 'animada' ? 'Cena animada · Motor: ' + (cfg.motor_video === 'wan' ? 'Wan' : 'LTX') + ' local · ' : 'Movimento de câmera · ') + (cfg.usar_imagens_salvas ? 'imagens salvas Cena1–' + cfg.cenas + ' · ' : '') +
      cfg.cenas + ' cenas · ' + String(cfg.tempo_cena).replace('.', ',') +
      's por cena · cerca de ' + String(total).replace('.', ',') + 's no total · ' + cfg.tamanho.replace('x', '×') +
      ' · ' + estimativaVideo(cfg).texto;
    return cfg;
  }
  function mostrarEtapas(progresso, erroEtapa) {
    const ordem = ['roteiro', 'imagens', 'clipes', 'montagem', 'pronto'];
    const feitas = {};
    (progresso || []).forEach((p) => { feitas[p.etapa] = p.mensagem; });
    els.etapas.textContent = '';
    ordem.forEach((etapa) => {
      const li = document.createElement('li');
      const marca = erroEtapa === etapa ? '✕ ' : feitas[etapa] ? '✓ ' : '· ';
      li.textContent = marca + rotuloEtapaVideo(etapa) +
        (feitas[etapa] ? ' — ' + feitas[etapa] : '');
      li.style.opacity = feitas[etapa] || erroEtapa === etapa ? '1' : '.45';
      if (erroEtapa === etapa) li.style.color = '#B3261E';
      els.etapas.appendChild(li);
    });
  }
  function acao(rotulo, fn) {
    const b = document.createElement('button');
    b.type = 'button'; b.textContent = rotulo;
    b.style.cssText = 'padding:12px 18px;border-radius:999px;border:0;background:#121418;color:#C6F432;font-weight:700;cursor:pointer';
    b.onclick = fn; return b;
  }
  function mostrarCancelar(mostrar) {
    if (els.cancelar) els.cancelar.hidden = !mostrar;
  }
  function voltarAoInicio(aviso) {
    produzindo = false; instalando = false; jobAtual = null;
    els.botao.disabled = false; els.botao.textContent = 'Produzir vídeo';
    els.instalarModelo.disabled = false;
    mostrarCancelar(false);
    els.player.hidden = true; els.acoes.textContent = '';
    mostrarEtapas([]);
    els.status.textContent = aviso ||
      'Cancelado por você. Parei tudo e limpei a fila; nada continua rodando.';
  }
  async function cancelar() {
    if (!jobAtual) { voltarAoInicio(); return; }
    els.cancelar.disabled = true;
    els.cancelar.textContent = 'Cancelando…';
    els.status.textContent = 'Cancelando… interrompendo o ComfyUI e limpando a fila.';
    try {
      await fetch('/api/midia/job/' + jobAtual + '/cancelar', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}',
      });
    } catch (e) { /* o job também para pelo sinal local abaixo */ }
    voltarAoInicio();
    els.cancelar.disabled = false;
    els.cancelar.textContent = 'Cancelar';
  }
  async function checarModelo() {
    if (!els.modeloStatus) return false;
    if (cfg.modo_video !== 'animada' || !local()) {
      els.modeloStatus.style.display = 'none'; return false;
    }
    try {
      const r = await fetch('/api/midia/video/status?motor=' + cfg.motor_video, { cache: 'no-store' });
      const st = await r.json().catch(() => ({}));
      if (st.pronto) { els.modeloStatus.style.display = 'none'; return false; }
      const faltam = (st.faltando || []).map((f) => f.rotulo).join(', ');
      els.modeloTexto.textContent = 'Pra cena animada falta neste Mac: ' + faltam + '.' +
        (st.instalavel
          ? ' Instala em um toque, sem Terminal. Depois é só produzir.'
          : ' Sem o ComfyUI não há cena animada local; movimento de câmera segue funcionando.');
      els.instalarModelo.hidden = !st.instalavel;
      els.instalarModelo.textContent = 'Instalar ' + (cfg.motor_video === 'wan' ? 'Wan' : 'LTX') + ' essencial (' +
        String(st.instalar_gb || '').replace('.', ',') + ' GB)';
      els.modeloStatus.style.display = 'block';
      return !!st.instalavel;
    } catch (e) { els.modeloStatus.style.display = 'none'; return null; }
  }
  async function instalarModelo(botaoErro) {
    // botaoErro: o botão junto do erro, embaixo. O progresso aparece
    // ali no status visível, não só na caixa do topo.
    const mostrar = (texto) => {
      els.modeloTexto.textContent = texto;
      if (botaoErro) els.status.textContent = texto;
    };
    instalando = true;
    els.instalarModelo.disabled = true;
    if (botaoErro) botaoErro.disabled = true;
    mostrarCancelar(true);
    inicioJob = Date.now();
    mostrar('Instalando o modelo de cena animada…');
    try {
      const r = await fetch('/api/midia/video/instalar-modelo', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ motor_video: cfg.motor_video }),
      });
      const j = await r.json().catch(() => ({}));
      if (!r.ok || !j.job) throw new Error(j.erro || 'O helper local não aceitou a instalação.');
      jobAtual = j.job;
      for (;;) {
        if (!instalando) return;
        await new Promise((resolve) => setTimeout(resolve, 3000));
        const jr = await fetch('/api/midia/job/' + j.job, { cache: 'no-store' });
        const job = await jr.json().catch(() => ({}));
        if (job.mensagem) mostrar(job.mensagem + ' · decorrido ' +
          formatarDecorrido(job.decorrido_s != null ? job.decorrido_s : (Date.now() - inicioJob) / 1000));
        if (job.status === 'cancelado') { voltarAoInicio(); return; }
        if (job.status === 'erro') throw new Error(job.erro || 'A instalação falhou.');
        if (job.status === 'pronto') break;
      }
      mostrar('Modelo instalado. Já pode produzir com cena animada.');
      els.instalarModelo.hidden = true;
      if (botaoErro) botaoErro.hidden = true;
      setTimeout(checarModelo, 2500);
    } catch (e) {
      mostrar(mensagemErroVideo(e, 'clipes'));
    } finally {
      instalando = false; jobAtual = null;
      els.instalarModelo.disabled = false;
      if (botaoErro) botaoErro.disabled = false;
      if (!produzindo) mostrarCancelar(false);
    }
  }
  async function produzir() {
    if (produzindo) return;
    ler();
    if (!local()) {
      els.status.textContent = 'A produção de vídeo roda no app local deste Mac (127.0.0.1:8765). Abra o app da sua mesa e toque em Vídeo.';
      return;
    }
    produzindo = true;
    els.botao.disabled = true; els.botao.textContent = 'Produzindo…';
    mostrarCancelar(true); inicioJob = Date.now();
    els.player.hidden = true; els.acoes.textContent = ''; els.status.textContent = '';
    mostrarEtapas([]);
    let etapaAtual = 'roteiro';
    try {
      const r = await fetch('/api/midia/video', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(cfg),
      });
      const j = await r.json().catch(() => ({}));
      if (!r.ok || !j.job) throw new Error(j.erro || 'O helper local não aceitou a produção.');
      jobAtual = j.job;
      for (;;) {
        if (!produzindo) return;
        await new Promise((resolve) => setTimeout(resolve, 2000));
        const jr = await fetch('/api/midia/job/' + j.job, { cache: 'no-store' });
        const job = await jr.json().catch(() => ({}));
        if (!jr.ok) throw new Error(job.erro || 'Perdi o andamento da produção. Confira a pasta de saídas.');
        etapaAtual = job.etapa || etapaAtual;
        mostrarEtapas(job.progresso || [], job.status === 'erro' ? job.etapa : null);
        if (job.mensagem) els.status.textContent = job.mensagem + ' · decorrido ' +
          formatarDecorrido(job.decorrido_s != null ? job.decorrido_s : (Date.now() - inicioJob) / 1000);
        if (job.status === 'cancelado') { voltarAoInicio(); return; }
        if (job.status === 'erro') {
          const erro = new Error(job.erro || 'A produção falhou.');
          erro.etapa = job.etapa || etapaAtual;
          erro.instalavel = !!job.instalavel;
          throw erro;
        }
        if (job.status === 'pronto') {
          const resultado = job.resultado || {};
          els.status.textContent = (resultado.animado
            ? 'Pronto, com cena animada de verdade.'
            : 'Pronto, com movimento de câmera sobre as imagens.') +
            (resultado.aviso ? '\n' + resultado.aviso : '');
          if (resultado.url) {
            els.player.src = resultado.url; els.player.hidden = false;
            els.acoes.append(
              acao('Baixar vídeo', () => {
                const a = document.createElement('a');
                a.href = resultado.url; a.download = (resultado.video || {}).nome || 'viviomed-video.mp4';
                document.body.appendChild(a); a.click(); a.remove();
              }),
              acao('Abrir pasta', async () => {
                try { await fetch('/api/midia/abrir-pasta', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }); }
                catch (e) { toast(mensagemErroVideo(e), 5000, true); }
              }));
          }
          break;
        }
      }
    } catch (e) {
      const etapa = (e && e.etapa) || etapaAtual;
      mostrarEtapas([], etapa);
      els.status.textContent = mensagemErroVideo(e, etapa);
      if (e && e.instalavel) {
        // O botão de instalar vai JUNTO do erro, ao lado de Tentar de
        // novo: a caixa do topo fica fora da vista quando a tela rolou
        // até aqui, e o erro sozinho não diz onde tocar.
        const aindaInstalavel = await checarModelo();
        if (aindaInstalavel !== false) {
          const gb = (els.status.textContent.match(/([\d]+[.,][\d]+)\s*GB/) || [])[1];
          const rotulo = els.instalarModelo.textContent ||
            'Instalar ' + (cfg.motor_video === 'wan' ? 'Wan' : 'LTX') + ' essencial' +
            (gb ? ' (' + gb.replace('.', ',') + ' GB)' : '');
          const instalar = acao(rotulo, () => instalarModelo(instalar));
          instalar.id = 'instalarModeloErro';
          els.acoes.appendChild(instalar);
        }
      }
      els.acoes.appendChild(acao('Tentar de novo', produzir));
      if (e && e.instalavel)
        els.acoes.scrollIntoView({ behavior: 'smooth', block: 'center' });
    } finally {
      if (produzindo) {
        produzindo = false; jobAtual = null;
        els.botao.disabled = false; els.botao.textContent = 'Produzir vídeo';
        mostrarCancelar(false);
      }
    }
  }
  function ensureCard() {
    const picker = document.getElementById('picker');
    if (!picker || document.getElementById('videoCard')) return;
    const card = document.createElement('button');
    card.id = 'videoCard'; card.type = 'button';
    card.style.cssText = 'display:block;width:100%;text-align:left;margin:18px 0;padding:22px;border:0;border-radius:20px;background:#121418;color:#F4F3EF;cursor:pointer';
    card.innerHTML = '<strong style="font-size:22px;color:#C6F432">Vídeo</strong>' +
      '<span style="display:block;margin-top:6px;line-height:1.45;opacity:.85">Roteiro, imagens, clipes e montagem automáticos neste Mac. Um botão só.</span>';
    card.onclick = () => { location.hash = '#video'; };
    const ancora = document.getElementById('igCard') || document.getElementById('connCard');
    if (ancora && ancora.parentNode) ancora.parentNode.insertBefore(card, ancora);
    else picker.appendChild(card);
  }
  function route() {
    ensureCard();
    const ativo = /^#\/?video\b/.test(location.hash || '');
    ensureView().hidden = !ativo;
    if (ativo) {
      ['picker', 'view-conectar', 'view-instagram', 'view-texto', 'view-gen', 'typeBar']
        .forEach((id) => { const el = document.getElementById(id); if (el) el.hidden = true; });
      document.title = 'Vídeo · texto no traço';
      checarModelo();
      window.scrollTo(0, 0);
    }
    return ativo;
  }
  function init() {
    ensureCard(); route();
    window.addEventListener('hashchange', route);
    // o picker pode nascer depois deste script em algumas versões do index
    setTimeout(ensureCard, 600);
  }
  return { init, route, ensureCard, ensureView, produzir,
           config: () => cfg, _ler: ler };
})();
window.TNTVideo = Video;
if (document.readyState === 'loading')
  document.addEventListener('DOMContentLoaded', Video.init);
else Video.init();


// ------------------------------------------------------------ v1.8 · motor local (PC do Victor)
// O motor de imagens (Chrome sem tela no PC) abre o post pelo MESMO caminho do link (#tipo?spec=…) e
// exporta pelo MESMO caminho dos botões Exportar (PNG) e Publicar (JPEG 0,92) — por isso a imagem sai
// idêntica à do app. Nada aqui roda sozinho: só quando o motor chama. Não muda nada para quem usa o app.
window.TNTEngine = {
  api: 1,
  version: VERSION,
  _lastError: null,
  async open(hash) {
    this._lastError = null;
    const h = String(hash || '');
    if (!/^#(carrossel|cartao|texto)\?/.test(h)) throw new Error('link do post inválido');
    try { history.replaceState(null, '', location.pathname + location.search + h); } catch (e) { location.hash = h; }
    await Shell.route();
    if (this._lastError) throw new Error(this._lastError);
    const t = (location.hash || '').replace(/^#\/?/, '').split('?')[0];
    if (!/^(carrossel|cartao|texto)$/.test(t)) throw new Error('o post não abriu');
    return { type: t, note: t === 'texto' ? null : Gen.linkNote() };
  },
  async render() {
    const t = (location.hash || '').replace(/^#\/?/, '').split('?')[0];
    if (t === 'texto') return window.TNT.renderExport();
    return Gen.renderExport();
  },
};
// ------------------------------------------------------------ atualização automática (app da mesa)
// O index.html do editor mora só no Mac: selo e polling entram por aqui,
// igual ao botão Publicar. Só no app local (127.0.0.1): no GitHub Pages
// não há /api/versao e nada aparece. Mudou no disco, a tela recarrega
// sozinha quando ociosa — nunca digitando, publicando ou exportando.
const VersaoApp = (function () {
  let conhecida = null, pendente = null, ultimaDigitacao = 0, selo = null;
  const local = /^(127\.0\.0\.1|localhost|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3})$/.test(location.hostname);
  function ensureSelo() {
    if (selo) return selo;
    selo = document.createElement('div');
    selo.id = 'versaoSelo';
    selo.title = 'Versão do app neste Mac. Mudou no disco, a tela recarrega sozinha quando você estiver ocioso.';
    selo.style.cssText = 'position:fixed;left:12px;bottom:12px;z-index:40;pointer-events:none;' +
      'font:500 11.5px "DM Sans",system-ui,sans-serif;color:#9399A4;background:rgba(18,20,24,.72);' +
      'border:1px solid rgba(244,243,239,.14);border-radius:999px;padding:4px 10px';
    document.body.appendChild(selo);
    return selo;
  }
  function mostrar(rotulo, versao) {
    if (!rotulo) return;
    // código curto junto: comparar app instalado x navegador num olhar
    ensureSelo().textContent = rotulo + (versao ? ' · ' + String(versao).slice(0, 6) : '');
  }
  // Sem service worker segurando versão velha: registro antigo neste
  // aparelho é desregistrado, caches limpos, recarrega uma vez.
  function limparServiceWorkerVelho() {
    if (!('serviceWorker' in navigator)) return;
    navigator.serviceWorker.getRegistrations().then((regs) => {
      if (!regs.length) return;
      const tinhaControle = !!navigator.serviceWorker.controller;
      return Promise.all(regs.map((r) => r.unregister()))
        .then(() => {
          if (!window.caches) return;
          return caches.keys().then((ks) =>
            Promise.all(ks.map((k) => caches.delete(k))));
        }).then(() => {
          if (!tinhaControle) return;
          try {
            if (sessionStorage.getItem('tnt.swLimpo')) return;
            sessionStorage.setItem('tnt.swLimpo', '1');
          } catch (e) {}
          location.reload();
        });
    }).catch(() => {});
  }
  // App instalado (janela própria) fora do 127.0.0.1 está abrindo a
  // versão da internet (GitHub Pages), que nunca pega as mudanças do
  // Mac. Deixa óbvio na tela e aponta o caminho de reinstalar do local.
  function avisarAppInstaladoDeFora() {
    const instalado = (window.matchMedia &&
        window.matchMedia('(display-mode: standalone)').matches) ||
      navigator.standalone === true;
    if (!instalado || local) return;
    const bar = document.createElement('div');
    bar.id = 'appDeFora';
    bar.style.cssText = 'position:fixed;left:12px;right:12px;top:12px;z-index:60;' +
      'background:#121418;color:#F4F3EF;border:1px solid #C6F432;border-radius:16px;' +
      'padding:14px 16px;font:400 14px/1.55 "DM Sans",system-ui,sans-serif;' +
      'box-shadow:0 12px 40px rgba(0,0,0,.35)';
    const txt = document.createElement('div');
    txt.textContent = 'Este app instalado abre a versão da internet, não a do seu Mac — por isso ele fica desatualizado. ' +
      'Abra a versão local no Chrome e instale de novo a partir dela (menu ⋮ → Salvar e compartilhar → Instalar página como app). Depois apague este app velho.';
    const row = document.createElement('div');
    row.style.cssText = 'display:flex;gap:10px;flex-wrap:wrap;margin-top:10px';
    const a = document.createElement('a');
    a.href = 'http://127.0.0.1:8765/';
    a.target = '_blank'; a.rel = 'noopener';
    a.textContent = 'Abrir a versão do meu Mac';
    a.style.cssText = 'background:#C6F432;color:#121418;font-weight:700;text-decoration:none;' +
      'border-radius:999px;padding:10px 18px';
    const fecha = document.createElement('button');
    fecha.type = 'button'; fecha.textContent = 'Entendi';
    fecha.style.cssText = 'background:transparent;color:#F4F3EF;border:1px solid rgba(244,243,239,.3);' +
      'border-radius:999px;padding:10px 18px;font:700 14px "DM Sans",system-ui,sans-serif;cursor:pointer';
    fecha.onclick = () => bar.remove();
    row.appendChild(a); row.appendChild(fecha);
    bar.appendChild(txt); bar.appendChild(row);
    document.body.appendChild(bar);
  }
  function ocupado() {
    if (Gen.ocupadoParaAtualizar()) return true;
    const ex = $('#gExport');
    if (ex && ex.disabled) return true; // exportando PNGs
    const sheet = $('#gsheet');
    if (sheet && sheet.classList.contains('on')) return true; // folha de baixar aberta
    return false;
  }
  function tentarRecarregar() {
    if (!pendente) return;
    const ae = document.activeElement;
    const digitando = !!(ae && /^(INPUT|TEXTAREA|SELECT)$/.test(ae.tagName) &&
      String(ae.value || '').trim());
    if (!podeRecarregarApp({ versaoAtual: conhecida, versaoNova: pendente,
        ocupado: ocupado(), digitando,
        ultimaDigitacaoMs: ultimaDigitacao, agoraMs: Date.now() })) return;
    try { Gen.close(); } catch (e) {} // salva o rascunho antes de recarregar
    try { sessionStorage.setItem('tnt.atualizado', pendente); } catch (e) {}
    location.reload();
  }
  function conferir() {
    fetch('/api/versao', { cache: 'no-store' }).then((r) => {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    }).then((v) => {
      if (!v || !v.ok || !v.versao) return;
      if (!conhecida) { conhecida = v.versao; mostrar(v.rotulo, v.versao); return; }
      if (v.versao !== conhecida) {
        pendente = v.versao;
        mostrar('atualização pronta · recarrego quando você parar');
        tentarRecarregar();
      }
    }).catch(() => { /* helper reiniciando ou antigo: tenta no próximo ciclo */ });
  }
  function init() {
    limparServiceWorkerVelho();
    avisarAppInstaladoDeFora();
    if (!local) return;
    document.addEventListener('input', () => { ultimaDigitacao = Date.now(); }, true);
    let atualizado = null;
    try {
      atualizado = sessionStorage.getItem('tnt.atualizado');
      sessionStorage.removeItem('tnt.atualizado');
    } catch (e) {}
    if (atualizado) setTimeout(() => toast('App atualizado ✓', 3600), 600);
    conferir();
    setInterval(conferir, 8000);
    setInterval(tentarRecarregar, 3000);
  }
  return { init, podeRecarregarApp };
})();
window.TNTVersao = VersaoApp;
if (window.TNTVault) { window.TNTVault.on('lock', () => Gen.revertLocked()); window.TNTVault.on('unlock', () => Gen.applyUnlockedToNew(true)); } // destrave no boot (chave lembrada) ou na sessão: projeto novo intocado abre no tema
if (window.WD) Shell.init(); else { document.getElementById('picker').hidden = false; }
VersaoApp.init();
})();
