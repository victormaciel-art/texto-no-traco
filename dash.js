/* v1.14 · navegação principal na frente + dashboards de acompanhamento.
   Primeira tela do app: VivioMed e Rabisco com dados reais do Worker
   (feed + insights por conta), cache curto no aparelho e último dado
   com aviso se a rede falhar. Criar continua a um toque. */
(function () {
  'use strict';
  var CACHE = 'tnt.dash.v1', TTL = 10 * 60 * 1000;
  var CONTAS = [
    { id: 'viviomed', nome: 'VivioMed', handle: '@vivio.med', meta: 100, metaTxt: 'meta 100 até 31/12',
      fila: 'Na fila: decisão da peça de segunda (Labs ou BMJ) · vigia Anvisa qua 16/12 09:30 · sexta, Top Medicine Trends' },
    { id: 'vicmartellacci', nome: 'Rabisco', handle: '@vicmartellacci', meta: 0, metaTxt: 'poesia visual',
      fila: 'Esperando você: legenda das gotas (A ou B) · reel da flor pra publicar com Experience' }
  ];
  var $ = function (s) { return document.querySelector(s); };
  var fmt = function (n) { return n == null ? '—' : Number(n).toLocaleString('pt-BR'); };
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };

  function cacheGet() { try { return JSON.parse(localStorage.getItem(CACHE) || 'null'); } catch (e) { return null; } }
  function cacheSet(d) { try { localStorage.setItem(CACHE, JSON.stringify(d)); } catch (e) {} }

  function card(c, d, stale) {
    var p = (d && d.profile) || {}, media = (d && d.media) || [], t7 = (d && d.total7) || {};
    var seg = p.followers_count;
    var bar = '<div class="dashprog" aria-hidden="true"></div>';
    if (c.meta && seg != null) {
      var pct = Math.min(100, Math.round(seg / c.meta * 100));
      bar = '<div class="dashprog"><div class="dashbar"><i style="width:' + pct + '%"></i></div><small class="dashmeta">' + seg + ' de ' + c.meta + ' · faltam ' + Math.max(0, c.meta - seg) + '</small></div>';
    }
    var posts = media.slice(0, 3).map(function (m) {
      var img = m.thumbnail_url || m.media_url || '';
      var cap = String(m.caption || '').split('\n')[0].trim();
      return '<a class="dashpost" href="' + esc(m.permalink || '#') + '" target="_blank" rel="noopener">' +
        (img ? '<img src="' + esc(img) + '" alt="" loading="lazy">' : '<span class="dashnoimg"></span>') +
        '<span><b title="' + esc(cap || 'Sem legenda') + '">' + esc(cap || 'Sem legenda') + '</b><small>♥ ' + fmt(m.like_count) + ' · 💬 ' + fmt(m.comments_count) + '</small></span></a>';
    }).join('');
    return '<article class="dashcard' + (c.id === 'viviomed' ? ' vm' : ' rb') + '">' +
      '<header><div><h2>' + c.nome + '</h2><small>' + c.handle + ' · ' + c.metaTxt + '</small></div>' +
      '<div class="dashseg"><b>' + fmt(seg) + '</b><small>seguidores</small></div></header>' + bar +
      '<div class="dashkpis">' +
      '<div><b>' + fmt(p.media_count) + '</b><small>posts</small></div>' +
      '<div><b>' + fmt(t7.reach) + '</b><small>alcance 7d</small></div>' +
      '<div><b>' + fmt(t7.profile_views) + '</b><small>visitas 7d</small></div>' +
      '<div><b>' + fmt(t7.accounts_engaged) + '</b><small>engajadas 7d</small></div></div>' +
      '<p class="dashfila">' + esc(c.fila) + '</p>' +
      '<div class="dashposts">' + (posts || '<p class="dashfila">Últimas peças aparecem aqui quando a conta responder.</p>') + '</div>' +
      '<p class="dashstale">' + (stale ? 'Mostrando o último dado guardado. Toque em Atualizar.' : '') + '</p>' +
      '<div class="dashacts"><a class="dashpri" href="chat-local.html?marca=' + (c.id === 'viviomed' ? 'viviomed' : 'rabisco') + '">Nova peça ' + c.nome + '</a>' +
      '<button type="button" data-dash-conta="' + c.id + '">Ver conta</button></div></article>';
  }

  function render(dados, stale) {
    var box = $('#dashCards'); if (!box) return;
    box.innerHTML = CONTAS.map(function (c) { return card(c, dados && dados[c.id], stale); }).join('');
    box.querySelectorAll('[data-dash-conta]').forEach(function (b) {
      b.onclick = function () { location.hash = '#instagram'; };
    });
    var igSub = $('#navIgSub');
    if (igSub && dados) igSub.textContent = '@vivio.med ' + (dados.viviomed ? 'conectado' : 'ver') + ' - @vicmartellacci ' + (dados.vicmartellacci ? 'conectado' : 'ver');
    var upd = $('#dashUpd');
    if (upd && dados && dados.at) upd.textContent = 'Atualizado ' + new Date(dados.at).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
  }

  async function fetchConta(c) {
    var Ig = window.TNTIg; if (!Ig) throw new Error('sem Ig');
    var get = async function (rota) {
      var r = await fetch(Ig.apiUrl(rota, c.id), { credentials: 'omit', headers: Ig.authHeaders() });
      if (!r.ok) throw new Error(rota + ' ' + r.status);
      return r.json();
    };
    var feed = await get('feed');
    if (!feed.connected) return null;
    var ins = null;
    try { ins = await get('insights'); } catch (e) {}
    return { profile: feed.profile || {}, media: feed.media || [], total7: (ins && ins.total7) || {} };
  }

  var loading = false;
  async function load(force) {
    if (loading) return; loading = true;
    var cached = cacheGet();
    if (cached) render(cached, Date.now() - cached.at > TTL);
    if (!force && cached && Date.now() - cached.at < TTL) { loading = false; return; }
    try {
      var out = { at: Date.now() };
      for (var i = 0; i < CONTAS.length; i++) {
        try { out[CONTAS[i].id] = await fetchConta(CONTAS[i]); }
        catch (e) { out[CONTAS[i].id] = cached && cached[CONTAS[i].id]; }
      }
      if (out.viviomed || out.vicmartellacci) { cacheSet(out); render(out, false); }
      else if (!cached) render(null, true);
    } finally { loading = false; }
  }

  function show() {
    var d = $('#dashHome'); if (!d) return false;
    d.hidden = false;
    document.body.classList.add('tnt-dash');
    ['picker', 'themeGate', 'view-texto', 'view-gen', 'view-conectar', 'view-instagram'].forEach(function (id) {
      var el = document.getElementById(id); if (el) el.hidden = true;
    });
    var tb = $('#typeBar'); if (tb) tb.hidden = true;
    var hb = $('#homeBtn'); if (hb) hb.hidden = true;
    document.documentElement.classList.remove('tnt-gate-boot');
    window.scrollTo(0, 0);
    load(false);
    motorLoad();
    return true;
  }
  function hide() { var d = $('#dashHome'); if (d) d.hidden = true; document.body.classList.remove('tnt-dash'); }

  function marcarNav() {
    var h = (location.hash || '').replace(/^#\/?/, '').split(/[?]/)[0];
    var atual = h === '' ? 'inicio' : h === 'conectar' ? 'local' : h;
    document.querySelectorAll('#mainNav a[data-nav]').forEach(function (a) {
      if (a.getAttribute('data-nav') === atual) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    });
  }


  /* Motor de texto local: estado real do Splash/Qwen, ligar e desligar
     num toque, sem Terminal. O OpenBot usa este mesmo caminho e liga
     sozinho quando um agente pede texto. */
  var motorTimer = null;
  function motorRender(info, ram) {
    var box = $('#dashMotor'); if (!box) return;
    var ligado = !!(info && info.ligado), pronto = !!(info && info.modelo_pronto);
    box.classList.toggle('on', pronto);
    var t = $('#dashMotorTitulo'), e = $('#dashMotorEstado');
    var lig = $('#dashMotorLigar'), des = $('#dashMotorDesligar');
    if (t) t.textContent = 'Motor de texto · ' + (pronto ? 'Qwen ligado' : ligado ? 'Splash ligando…' : 'Qwen desligado');
    if (e) e.textContent = pronto
      ? 'OpenBot e Ême respondem pelo Splash local' + (ram ? ' · RAM ' + ram + ' GB em uso' : '') + '. Desliga sozinho após 15 min sem uso.'
      : ligado ? 'Carregando o modelo, leva instantes.'
      : 'Memória livre. Liga sozinho quando um agente do OpenBot ou o Ême pedir texto.';
    if (lig) lig.disabled = ligado;
    if (des) des.disabled = !ligado;
  }
  async function motorLoad() {
    try {
      var r = await fetch('/api/splash/status'); var info = await r.json();
      var ram = null;
      try { var m = await (await fetch('/api/metrics')).json(); ram = m && m.ram && m.ram.usada_gb; } catch (e2) {}
      motorRender(info, ram);
    } catch (e) { motorRender(null, null); }
  }
  async function motorAcao(rota) {
    var lig = $('#dashMotorLigar'), des = $('#dashMotorDesligar');
    if (lig) lig.disabled = true; if (des) des.disabled = true;
    var e = $('#dashMotorEstado'); if (e) e.textContent = rota === 'start' ? 'Ligando o Splash…' : 'Desligando e liberando a memória…';
    try { await fetch('/api/splash/' + rota, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }); } catch (err) {}
    motorLoad();
  }
  function motorInit() {
    var lig = $('#dashMotorLigar'), des = $('#dashMotorDesligar');
    if (lig) lig.onclick = function () { motorAcao('start'); };
    if (des) des.onclick = function () { motorAcao('stop'); };
    motorLoad();
    if (!motorTimer) motorTimer = setInterval(function () {
      var d = $('#dashHome'); if (d && !d.hidden) motorLoad();
    }, 15000);
  }

  function init() {
    // v1.16: acesso pelo celular removido. Limpa cookie e chaves antigas
    // só dessa função; convite, contas e projetos ficam intactos.
    try { document.cookie = 'eme_sessao=; Max-Age=0; Path=/; SameSite=Lax'; } catch (e) {}
    try { Object.keys(localStorage).forEach(function (k) {
      if (/remoto|celular|tailscale/i.test(k)) localStorage.removeItem(k);
    }); } catch (e) {}
    marcarNav();
    motorInit();
    window.addEventListener('hashchange', marcarNav);
    var b = $('#dashRefresh'); if (b) b.onclick = function () { load(true); };
    var criar = $('#dashCriar'); if (criar) criar.onclick = function () { location.hash = '#criar'; };
    window.TNTDash = { show: show, hide: hide, load: load };
    var h = (location.hash || '').replace(/^#\/?/, '');
    if (!h && !location.search) show();
  }
  init();
})();
