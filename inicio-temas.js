/* v1.8 · abertura: com qual tema vamos criar hoje?
   WebDiet (marca pública) · VivioMed (cofre com senha) · Poesia Visual (nanquim do Victor).
   A escolha só prepara marca e editor; nenhum modelo de IA é carregado aqui. */
(function () {
  'use strict';
  const LAST = 'tnt.tema.ultimo';
  let gate = null, active = false, choosing = false;

  const state = () => (window.__tnt && window.__tnt.state) || null;

  function brandNeutral() {
    const b = document.querySelector('#brand b');
    if (b) b.textContent = 'texto no traço';
    const dot = document.getElementById('logoDot');
    if (dot) dot.style.visibility = 'hidden';
    document.title = 'texto no traço · temas';
  }

  function restoreChrome() {
    const s = state(), id = s && s.theme;
    const dot = document.getElementById('logoDot');
    if (dot) dot.style.visibility = '';
    if (!window.TNT || !window.TNT.setChrome) return;
    if (id === 'nanquim') window.TNT.setChrome('poesia', 'Poesia Visual');
    else if (id && id !== 'webdiet') window.TNT.setChrome(id, (window.TNTVault && window.TNTVault.names[id]) || id);
    else window.TNT.setChrome('webdiet');
  }

  function markLast() {
    let last = '';
    try { last = localStorage.getItem(LAST) || ''; } catch (e) {}
    gate.querySelectorAll('.glast').forEach((el) => { el.hidden = el.dataset.last !== last; });
  }

  function busy(on) {
    gate.setAttribute('aria-busy', String(!!on));
    gate.classList.toggle('busy', !!on);
    gate.querySelectorAll('[data-gate-theme]').forEach((b) => { b.disabled = !!on; });
  }

  function show() {
    if (!gate) gate = document.getElementById('themeGate');
    if (!gate || active) return;
    active = true;
    window.TNT_GATE_PENDING = true;
    if (window.TNTShell) { try { window.TNTShell.show(null); } catch (e) {} }
    const picker = document.getElementById('picker'); if (picker) picker.hidden = true;
    ['view-texto', 'view-gen', 'view-conectar', 'view-instagram'].forEach((id) => { const el = document.getElementById(id); if (el) el.hidden = true; });
    const tb = document.getElementById('typeBar'); if (tb) tb.hidden = true;
    const hb = document.getElementById('homeBtn'); if (hb) hb.hidden = true;
    const bb = document.getElementById('brandBar'); if (bb) bb.hidden = true;
    gate.hidden = false;
    document.documentElement.classList.remove('tnt-gate-boot');
    brandNeutral();
    markLast();
    window.scrollTo(0, 0);
  }

  function hide(navigate) {
    if (!gate) return;
    active = false;
    gate.hidden = true;
    const bb = document.getElementById('brandBar'); if (bb) bb.hidden = false;
    restoreChrome();
    if (navigate === false) return;
    if (state() && state().theme === 'nanquim') { if (window.TNTShell) window.TNTShell.show('texto'); }
    else if (window.TNTShell) window.TNTShell.go(null);
  }

  async function choose(id) {
    if (choosing) return;
    const B = window.TNTBrand;
    if (!B || !B.choose) return;
    choosing = true;
    busy(true);
    try {
      await B.choose(id);
      const s = state();
      const ok = id === 'viviomed' ? (s && s.theme === 'viviomed')
        : id === 'webdiet' ? (s && s.theme === 'webdiet')
        : (s && s.theme === 'nanquim');
      if (!ok) return; // senha cancelada: a abertura continua aberta
      try { localStorage.setItem(LAST, id); } catch (e) {}
      window.TNT_GATE_PENDING = false;
      hide(false);
      if (id === 'rabisco') { if (window.TNTShell) window.TNTShell.show('texto'); }
      else if (window.TNTShell) window.TNTShell.go(null);
    } finally {
      choosing = false;
      busy(false);
    }
  }

  function init() {
    gate = document.getElementById('themeGate');
    if (!gate) return;
    gate.querySelectorAll('[data-gate-theme]').forEach((b) => {
      b.addEventListener('click', () => { choose(b.dataset.gateTheme); });
    });
    window.addEventListener('hashchange', () => { if (active) { window.TNT_GATE_PENDING = false; hide(false); } });
    const h = (location.hash || '').replace(/^#\/?/, '');
    if (!h && !location.search) { /* v1.12: abre pelos dashboards (dash.js); tema troca pela barra do topo */ window.TNT_GATE_PENDING = false; }
    else window.TNT_GATE_PENDING = false;
  }

  init();
})();
