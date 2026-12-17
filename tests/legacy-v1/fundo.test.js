// v1.10 · fundo de textura (opt-in, só no motor local): normalização do spec e gancho de desenho.
// O tema protegido NÃO é carregado: um tema de teste preenche a tela com a cor de fundo, como o do pack faz (bgFill).
//   node tests/fundo.test.js
const assert = require('assert');
const fs = require('node:fs');
const vm = require('node:vm');
let n = 0; const ok = (c, m) => { assert(c, m); n++; };

// ---------- spec.js (normalização)
const WDSpec = require('../spec.js');
const norm = (fundo) => WDSpec.normalizePost ? WDSpec.normalizePost('cartao', { tema: 'viviomed', capa: { headline: 'x' }, fundo }) : null;
const fn = WDSpec.normalizePost ? 'normalizePost' : Object.keys(WDSpec).find((k) => /normal|post/i.test(k) && typeof WDSpec[k] === 'function');
const N = (fundo) => WDSpec[fn]('cartao', { tema: 'viviomed', capa: { headline: 'x' }, fundo });
let r = N('auto'); ok(r.ok && r.spec.fundo === 'auto', '"auto" passa');
r = N('material/madeira'); ok(r.spec.fundo === 'material/madeira', 'preset/variante passa');
r = N({ preset: 'grafite-abstrato', indice: 2, lixo: 'x' }); ok(r.spec.fundo.preset === 'grafite-abstrato' && r.spec.fundo.indice === 2 && !('lixo' in r.spec.fundo), 'objeto: só campos conhecidos');
r = N({ itens: [{ id: 'grafite-abstrato-post-1214181', tema: 'escuro', veu: 0.123 }, { id: '../../etc/passwd', tema: 'escuro', veu: 0.1 }, { id: 'papel-claro-post-4343311', tema: 'claro', veu: 0.9 }] });
ok(r.spec.fundo.itens.length === 1 && r.spec.fundo.itens[0].veu === 0.12, 'resolvido: id seguro e véu 0–0,8; o resto cai');
r = N('../../x'); ok(!('fundo' in r.spec) && r.warnings.some((w) => /fundo/.test(w)), 'nome com ".." ignorado com aviso');
r = N(false); ok(!('fundo' in r.spec), 'false = sem fundo');
r = N(undefined); ok(!('fundo' in r.spec), 'sem o campo, nada muda');
ok(!r.warnings.some((w) => /desconhecido/.test(w)), 'campo "fundo" é conhecido (sem aviso de campo desconhecido)');

// ---------- gerador.js (gancho)
class Ctx {
  constructor(c) { this.canvas = c; this.calls = []; this.fillStyle = '#000'; this.globalAlpha = 1; this._st = []; }
  save() { this._st.push([this.fillStyle, this.globalAlpha]); } restore() { const s = this._st.pop(); if (s) [this.fillStyle, this.globalAlpha] = s; }
  fillRect(x, y, w, h) { this.calls.push({ op: 'fillRect', x, y, w, h, fs: this.fillStyle, a: this.globalAlpha }); }
  drawImage(im, x, y, w, h) { this.calls.push({ op: 'drawImage', id: im._src, x, y, w, h, a: this.globalAlpha }); }
  createLinearGradient() { return { addColorStop() {} }; }
  measureText(t) { return { width: String(t).length * 10 }; }
}
class Canvas { constructor() { this.width = 0; this.height = 0; this._c = null; } getContext() { return this._c || (this._c = new Ctx(this)); } }
function mkSandbox({ motor, falha }) {
  class Img { set src(v) { this._src = v; this.naturalWidth = 1080; this.naturalHeight = 1350; (falha ? this.onerror : this.onload) && (falha ? this.onerror : this.onload).call(this); } get src() { return this._src; } }
  const sb = { console, setTimeout, clearTimeout, Promise, document: { createElement: (t) => (t === 'canvas' ? new Canvas() : { style: {}, getContext: () => new Ctx({}) }), fonts: { load: async () => {}, check: () => true, ready: Promise.resolve() } }, Image: Img };
  sb.window = sb; if (motor) sb.TNTMotor = { fundos: true };
  vm.createContext(sb); vm.runInContext(fs.readFileSync(__dirname + '/../gerador.js', 'utf8'), sb, { filename: 'gerador.js' });
  sb.WD.registerTheme('teste', { renderSlide: async (spec, photo, slide, idx, total, K) => {
    const c = K.mk(1080, 1350), ctx = c.getContext('2d'); ctx.fillStyle = spec.fundoCor || '#121418'; ctx.fillRect(0, 0, 1080, 1350); ctx.fillRect(0, 0, 10, 10); return { canvas: c, info: { tipo: 'capa' } };
  } });
  return sb;
}
const FUNDO = { itens: [{ id: 'grafite-abstrato-post-1214181', tema: 'escuro', veu: 0.2 }, { id: 'papel-claro-post-4343311', tema: 'claro', veu: 0.1 }] };
(async () => {
  let sb = mkSandbox({ motor: true });
  ok(sb.WD.VERSION === 'v1.10', 'versão v1.10');
  let out = await sb.WD.renderSlide({ tema: 'teste', fundo: FUNDO }, null, { tipo: 'capa' }, 0, 1);
  let calls = out.canvas.getContext('2d').calls;
  ok(calls[0].op === 'fillRect' && calls[1].op === 'drawImage' && calls[2].op === 'fillRect', 'ordem: cor de fundo → textura → véu');
  ok(calls[1].id === 'https://motor.local/fundo/grafite-abstrato-post-1214181.jpg', 'tema escuro usa o fundo escuro, vindo do motor');
  ok(calls[2].a === 0.2 && calls[2].fs === '#121418', 'véu = 0,2 na cor de fundo do tema');
  ok(calls[3].op === 'fillRect' && calls[3].w === 10, 'o resto do desenho do tema segue normal (só a 1ª tela cheia é interceptada)');
  ok(out.info.fundo && out.info.fundo.id === 'grafite-abstrato-post-1214181' && out.info.fundo.veu === 0.2, 'info.fundo informa o que foi usado');
  out = await sb.WD.renderSlide({ tema: 'teste', fundoCor: '#f4f3ef', fundo: FUNDO }, null, { tipo: 'capa' }, 0, 1);
  calls = out.canvas.getContext('2d').calls;
  ok(calls[1].id.includes('papel-claro') && calls[2].a === 0.1, 'tema claro (cor de fundo clara) usa o fundo claro');
  out = await sb.WD.renderSlide({ tema: 'teste', fundo: { itens: [{ id: 'papel-claro-post-4343311', tema: 'claro', veu: 0.1 }] } }, null, { tipo: 'capa' }, 0, 1);
  ok(!out.canvas.getContext('2d').calls.some((c) => c.op === 'drawImage') && !out.info.fundo, 'fundo claro numa peça escura: fica liso');
  out = await sb.WD.renderSlide({ tema: 'teste' }, null, { tipo: 'capa' }, 0, 1);
  calls = out.canvas.getContext('2d').calls; ok(calls.length === 2 && !calls.some((c) => c.op === 'drawImage') && !('fundo' in out.info), 'sem `fundo`: nada muda');
  sb = mkSandbox({ motor: false });
  out = await sb.WD.renderSlide({ tema: 'teste', fundo: FUNDO }, null, { tipo: 'capa' }, 0, 1);
  ok(!out.canvas.getContext('2d').calls.some((c) => c.op === 'drawImage') && /só existe no motor/.test(out.info.fundo_aviso), 'fora do motor (navegador comum): ignora o fundo, sem pedir nada à rede');
  sb = mkSandbox({ motor: true, falha: true });
  out = await sb.WD.renderSlide({ tema: 'teste', fundo: FUNDO }, null, { tipo: 'capa' }, 0, 1);
  ok(!out.canvas.getContext('2d').calls.some((c) => c.op === 'drawImage') && /não carregou/.test(out.info.fundo_aviso), 'fundo que não carrega: peça sai lisa com aviso');
  console.log(`fundo.test.js OK (${n} checks)`);
})().catch((e) => { console.error(e); process.exit(1); });
