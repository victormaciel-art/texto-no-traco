/* WebDiet · Gerador de posts — renderizador compartilhado (página web + CLI headless)
   Linguagem visual "ofit" (inspirada em jornalismo de bem-estar: capa com degradê + pílula,
   miolo em papel com cartão de foto, régua de rodapé) com a identidade WebDiet:
   Fraunces + DM Sans, grafite / lima / verde / claro, símbolo e @webdiet.com.br. */
(function (root) {
'use strict';
const VERSION = 'v1.10';
const LOGO = 'data:image/png;base64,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';

// ------------------------------------------------------------ paleta: UM sistema só (capa e miolo são a mesma marca)
// Lima #DBE826 = o acento da marca: palavra-chave, pílulas, CTA. Sobre papel claro vira
// marca-texto (chip lima com tinta escura); sobre o escuro, cor direta.
// Coral #E4482B = SÓ dados: número gigante, barra em destaque, numerais da lista "Na prática".
// Nunca palavra-chave, pílula ou CTA. Grafite/tinta = texto e estrutura; papel claro #F4EFE6.
// O verde-petróleo #126064 saiu do sistema (era o texto do miolo "claro" antigo).
const INK = '#1E2423';
const DATA_ACCENT = '#E4482B'; // coral: só dados
const SW = {
  grafite: { label: 'Grafite', bg: '#343839', text: '#F2EFEF', muted: 'rgba(242,239,239,.62)', accent: '#DBE826', rule: 'rgba(242,239,239,.38)', cardBg: '#3F4546', pillBg: '#DBE826', pillFg: INK, chipBg: '#DBE826', chipFg: INK, logo: '#F2EFEF', dark: true, grad: '#101314', emphasis: 'color', data: DATA_ACCENT },
  lima:    { label: 'Lima',    bg: '#DBE826', text: INK,       muted: 'rgba(30,36,35,.62)',   accent: INK,       rule: 'rgba(30,36,35,.38)',   cardBg: '#E6EF5C', pillBg: '#343839', pillFg: '#DBE826', chipBg: '#343839', chipFg: '#DBE826', logo: INK,       dark: false, grad: '#101314', emphasis: 'chip', data: DATA_ACCENT },
  verde:   { label: 'Verde',   bg: '#0F6C53', text: '#FFFFFF', muted: 'rgba(255,255,255,.66)', accent: '#F3D93E', rule: 'rgba(255,255,255,.40)', cardBg: '#17795F', pillBg: '#F3D93E', pillFg: '#0B2A22', chipBg: '#F3D93E', chipFg: '#0B2A22', logo: '#FFFFFF', dark: true, grad: '#04201A', emphasis: 'color', data: DATA_ACCENT },
  claro:   { label: 'Claro',   bg: '#F4EFE6', text: INK,       muted: 'rgba(30,36,35,.62)',   accent: '#DBE826', rule: 'rgba(30,36,35,.38)',   cardBg: '#FFFFFF', pillBg: '#343839', pillFg: '#DBE826', chipBg: '#DBE826', chipFg: INK,       logo: INK,       dark: false, grad: '#1B1F20', emphasis: 'chip', data: DATA_ACCENT },
};
const COVER_ACCENT = { grafite: '#DBE826', lima: '#DBE826', verde: '#F3D93E', claro: '#DBE826' }; // acento sobre degradê escuro: sempre o da marca
const THEMES_EXT = {}, FONT_KINDS = {}; // temas protegidos (cofre) se registram aqui depois de destravar
const FS_CAP = 34; // tamanho óptico fixo da Fraunces (como no tema do Texto no Traço)

// ------------------------------------------------------------ utilidades
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
function mk(w, h) { const c = document.createElement('canvas'); c.width = Math.round(w); c.height = Math.round(h); return c; }
function hex2rgb(h) { const n = parseInt(h.replace('#', ''), 16); return [n >> 16, (n >> 8) & 255, n & 255]; }
function rgba(h, a) { const [r, g, b] = hex2rgb(h); return `rgba(${r},${g},${b},${a})`; }
function relLum(r, g, b) { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); }
function lumHex(h) { const [r, g, b] = hex2rgb(h); return relLum(r, g, b); }
function ratio(l1, l2) { const a = Math.max(l1, l2), b = Math.min(l1, l2); return (a + 0.05) / (b + 0.05); }
function rr(c, x, y, w, h, r) { r = Math.min(r, w / 2, h / 2); c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r); c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath(); }

let _logo = null;
function loadLogo() { return _logo || (_logo = new Promise((res) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => res(null); i.src = LOGO; })); }
const _tint = {};
async function logoTinted(color, d) {
  const key = color + d; if (_tint[key]) return _tint[key];
  const im = await loadLogo(); if (!im) return null;
  const c = mk(d * 2, d * 2), x = c.getContext('2d');
  const k = Math.min(c.width / im.width, c.height / im.height), w = im.width * k, h = im.height * k;
  x.drawImage(im, (c.width - w) / 2, (c.height - h) / 2, w, h);
  x.globalCompositeOperation = 'source-in'; x.fillStyle = color; x.fillRect(0, 0, c.width, c.height);
  return (_tint[key] = c);
}

async function loadFonts() {
  const want = ['400 40px "Fraunces"', '600 40px "Fraunces"', '700 40px "Fraunces"', '400 30px "DM Sans"', '500 30px "DM Sans"', '700 30px "DM Sans"'];
  try { await Promise.race([Promise.all(want.map((f) => document.fonts.load(f, 'AaÇçãé0123456789%+−'))), new Promise((r) => setTimeout(r, 6000))]); } catch (e) {}
  const ok = document.fonts.check('700 40px "Fraunces"') && document.fonts.check('500 30px "DM Sans"');
  return ok;
}
const _imgCache = new Map(); // foto por tela: mesma URL carrega uma vez só
function loadImage(src) {
  if (_imgCache.has(src)) return _imgCache.get(src);
  const pr = new Promise((res, rej) => { const i = new Image(); i.crossOrigin = 'anonymous'; i.onload = () => res(i); i.onerror = () => rej(new Error('imagem não carregou')); i.src = src; });
  _imgCache.set(src, pr);
  pr.catch(() => _imgCache.delete(src)); // falha não fica cacheada: pode tentar de novo
  return pr;
}
// Foto DESTA tela: slide de texto com foto_url carrega a própria imagem.
// Se falhar, a tela fica sem foto. Nunca cai pra foto da capa: foto
// repetida em outra tela foi o defeito que isso corrige. Slide de texto
// sem foto_url (peça antiga) mantém o comportamento anterior.
async function photoForSlide(spec, photo, slide) {
  if (!slide || slide.tipo === 'capa') return photo;
  if (slide.tipo !== 'texto' || slide.foto === false) return null;
  if (slide.foto_url) {
    try { return await loadImage(slide.foto_url); } catch (e) { return null; }
  }
  return photo;
}

// ------------------------------------------------------------ saliência (sujeito da foto)
function boxBlur(src, w, h, r) {
  if (r < 1) return src;
  const tmp = new Float32Array(w * h), out = new Float32Array(w * h), n = 2 * r + 1;
  for (let y = 0; y < h; y++) { let s = 0; for (let k = -r; k <= r; k++) s += src[y * w + clamp(k, 0, w - 1)]; for (let x = 0; x < w; x++) { tmp[y * w + x] = s / n; s += src[y * w + clamp(x + r + 1, 0, w - 1)] - src[y * w + clamp(x - r, 0, w - 1)]; } }
  for (let x = 0; x < w; x++) { let s = 0; for (let k = -r; k <= r; k++) s += tmp[clamp(k, 0, h - 1) * w + x]; for (let y = 0; y < h; y++) { out[y * w + x] = s / n; s += tmp[clamp(y + r + 1, 0, h - 1) * w + x] - tmp[clamp(y - r, 0, h - 1) * w + x]; } }
  return out;
}
function pct(arr, p) { const s = Array.from(arr).sort((a, b) => a - b); return s[Math.min(s.length - 1, Math.floor(p * s.length))]; }
function normalize(a) { const hi = Math.max(1e-6, pct(a, 0.98)); const o = new Float32Array(a.length); for (let i = 0; i < a.length; i++) o[i] = clamp(a[i] / hi, 0, 1); return o; }
// source: canvas/img; devolve grade gw×gh com saliência 0..1, luminância relativa e cor média
function saliency(source, sw, sh, gw) {
  const gh = Math.max(8, Math.round(gw * sh / sw)), c = mk(gw, gh), x = c.getContext('2d', { willReadFrequently: true });
  x.imageSmoothingQuality = 'high'; x.drawImage(source, 0, 0, gw, gh);
  const d = x.getImageData(0, 0, gw, gh).data, n = gw * gh;
  const L = new Float32Array(n), A = new Float32Array(n), B = new Float32Array(n), lum = new Float32Array(n);
  for (let i = 0; i < n; i++) { const r = d[i * 4], g = d[i * 4 + 1], b = d[i * 4 + 2]; L[i] = 0.299 * r + 0.587 * g + 0.114 * b; A[i] = r - g; B[i] = b - (r + g) / 2; lum[i] = relLum(r, g, b); }
  // cor de fundo estimada = média do anel externo
  let m = [0, 0, 0], cnt = 0; const ring = Math.max(1, Math.round(Math.min(gw, gh) * 0.06));
  for (let yy = 0; yy < gh; yy++) for (let xx = 0; xx < gw; xx++) if (xx < ring || yy < ring || xx >= gw - ring || yy >= gh - ring) { const i = yy * gw + xx; m[0] += L[i]; m[1] += A[i]; m[2] += B[i]; cnt++; }
  m = m.map((v) => v / cnt);
  const dist = new Float32Array(n); for (let i = 0; i < n; i++) dist[i] = Math.hypot(L[i] - m[0], (A[i] - m[1]) * 0.8, (B[i] - m[2]) * 0.8);
  const rs = Math.max(1, Math.round(gw / 40)), rl = Math.max(3, Math.round(gw / 9));
  const Ls = boxBlur(L, gw, gh, rs), Ll = boxBlur(L, gw, gh, rl), As = boxBlur(A, gw, gh, rs), Al = boxBlur(A, gw, gh, rl), Bs = boxBlur(B, gw, gh, rs), Bl = boxBlur(B, gw, gh, rl);
  const dog = new Float32Array(n); for (let i = 0; i < n; i++) dog[i] = Math.abs(Ls[i] - Ll[i]) + 0.6 * (Math.abs(As[i] - Al[i]) + Math.abs(Bs[i] - Bl[i]));
  const grad = new Float32Array(n);
  for (let yy = 1; yy < gh - 1; yy++) for (let xx = 1; xx < gw - 1; xx++) { const i = yy * gw + xx; const gx = Ls[i + 1] - Ls[i - 1], gy = Ls[i + gw] - Ls[i - gw]; grad[i] = Math.hypot(gx, gy); }
  const D = normalize(boxBlur(dist, gw, gh, rs)), G = normalize(boxBlur(dog, gw, gh, rs)), E = normalize(boxBlur(grad, gw, gh, Math.max(2, rs * 2)));
  const s = new Float32Array(n);
  for (let yy = 0; yy < gh; yy++) for (let xx = 0; xx < gw; xx++) { const i = yy * gw + xx; const cx = (xx / gw - 0.5) / 0.55, cy = (yy / gh - 0.5) / 0.6; const prior = 0.8 + 0.2 * Math.exp(-(cx * cx + cy * cy)); s[i] = (0.25 * D[i] + 0.45 * G[i] + 0.30 * E[i]) * prior; }
  const S = boxBlur(normalize(s), gw, gh, 1);
  let tot = 0, sx = 0, sy = 0; for (let yy = 0; yy < gh; yy++) for (let xx = 0; xx < gw; xx++) { const v = Math.pow(S[yy * gw + xx], 2); tot += v; sx += v * (xx + 0.5); sy += v * (yy + 0.5); }
  return { gw, gh, S, lum, cx: sx / tot / gw, cy: sy / tot / gh };
}
// massa de saliência dentro de um retângulo (frações 0..1 do quadro)
function massIn(sal, x0, y0, x1, y1) {
  const { gw, gh, S } = sal; let s = 0, n = 0, pk = 0;
  const ix0 = clamp(Math.floor(x0 * gw), 0, gw), ix1 = clamp(Math.ceil(x1 * gw), 0, gw), iy0 = clamp(Math.floor(y0 * gh), 0, gh), iy1 = clamp(Math.ceil(y1 * gh), 0, gh);
  for (let y = iy0; y < iy1; y++) for (let x = ix0; x < ix1; x++) { const v = S[y * gw + x]; s += Math.pow(v, 1.6); if (v > 0.5) pk++; n++; }
  return n ? s / n + 0.6 * pk / n : 0;
}
function lumStats(sal, x0, y0, x1, y1) {
  const { gw, gh, lum } = sal; let s = 0, s2 = 0, n = 0;
  const ix0 = clamp(Math.floor(x0 * gw), 0, gw - 1), ix1 = clamp(Math.ceil(x1 * gw), 1, gw), iy0 = clamp(Math.floor(y0 * gh), 0, gh - 1), iy1 = clamp(Math.ceil(y1 * gh), 1, gh);
  for (let y = iy0; y < iy1; y++) for (let x = ix0; x < ix1; x++) { const v = lum[y * gw + x]; s += v; s2 += v * v; n++; }
  const mean = s / Math.max(1, n); return { mean, std: Math.sqrt(Math.max(0, s2 / Math.max(1, n) - mean * mean)) };
}

// recorte "cover" com foco no sujeito
function coverCrop(img, dw, dh, strategy, zoneFrac, salFull) {
  const iw = img.naturalWidth || img.width, ih = img.naturalHeight || img.height;
  const k = Math.max(dw / iw, dh / ih), cw = dw / k, ch = dh / k; // janela em px da foto
  const slackX = iw - cw, slackY = ih - ch;
  const sal = salFull || saliency(img, iw, ih, 64);
  const box = salientBox(sal); // retângulo do sujeito: a janela que corta o topo dele perde
  let best = { t: 0.5, score: Infinity };
  const horiz = slackX > slackY;
  const slack = horiz ? slackX : slackY;
  if (slack < 2) return { sx: 0, sy: 0, sw: iw, sh: ih, sal };
  for (let i = 0; i <= 16; i++) {
    const t = i / 16;
    const x0 = horiz ? (slackX * t) / iw : 0, y0 = horiz ? 0 : (slackY * t) / ih, x1 = x0 + cw / iw, y1 = y0 + ch / ih;
    let score;
    const cut = massIn(sal, 0, 0, 1, 1) * 1 - 0; // placeholder (mantém escala)
    // saliência cortada fora da janela
    const outside = (() => { let tot = 0, ins = 0; const { gw, gh, S } = sal; for (let y = 0; y < gh; y++) for (let x = 0; x < gw; x++) { const v = Math.pow(S[y * gw + x], 1.6); tot += v; const fx = (x + 0.5) / gw, fy = (y + 0.5) / gh; if (fx >= x0 && fx <= x1 && fy >= y0 && fy <= y1) ins += v; } return tot ? 1 - ins / tot : 0; })();
    if (strategy === 'zone') { // texto na faixa inferior (zoneFrac): sujeito longe dela
      const zy0 = y0 + (y1 - y0) * (1 - zoneFrac); const zone = massIn(sal, x0, zy0, x1, y1);
      score = zone * 1.0 + outside * 3.0 + Math.abs(t - 0.5) * 0.02;
    } else { // centralizar o centro de massa do sujeito
      const cxw = x0 + (x1 - x0) / 2, cyw = y0 + (y1 - y0) / 2; score = Math.hypot(sal.cx - cxw, sal.cy - cyw) + outside * 3.0;
    }
    // Guarda da cabeça: janela que corta o topo do sujeito ou o tira do quadro
    // perde 10 pontos (escala ~0–4) — só ganha se não houver janela segura.
    // A regra dura (rejeitar) é bandCrop, usada na faixa do slide de texto.
    if (box) {
      const cortaCabeca = horiz ? (sal.cx < x0 || sal.cx > x1) : (y0 > box.top);
      if (cortaCabeca) score += 10;
    }
    if (score < best.score) best = { t, score };
  }
  const sx = horiz ? slackX * best.t : 0, sy = horiz ? 0 : slackY * best.t;
  return { sx, sy, sw: cw, sh: ch, sal };
}
function drawCover(ctx, img, dx, dy, dw, dh, crop) { ctx.imageSmoothingQuality = 'high'; ctx.drawImage(img, crop.sx, crop.sy, crop.sw, crop.sh, dx, dy, dw, dh); }

function salientBox(sal) {
  // Retângulo do sujeito: células com saliency > 0.5 (0.5 = limiar do saliency(),
  // então "sujeito" é exatamente o que o mapa marca como relevante).
  let l = sal.gw, r = -1, t = sal.gh, b = -1;
  for (let y = 0; y < sal.gh; y++) for (let x = 0; x < sal.gw; x++) {
    if (sal.S[y * sal.gw + x] > 0.5) { if (x < l) l = x; if (x > r) r = x; if (y < t) t = y; if (y > b) b = y; }
  }
  if (r < 0) return null;
  return { left: l / sal.gw, right: (r + 1) / sal.gw, top: t / sal.gh, bottom: (b + 1) / sal.gh, cx: sal.cx, cy: sal.cy };
}
function salientCells(sal, x0, y0, x1, y1) {
  // Nº de células salientes (S > 0.5) dentro de um retângulo (frações 0..1).
  // massIn() é densidade média, não massa — para "quanto do sujeito está no quadro"
  // a medida certa é a contagem de células salientes.
  const { gw, gh, S } = sal; let n = 0;
  const ix0 = clamp(Math.floor(x0 * gw), 0, gw), ix1 = clamp(Math.ceil(x1 * gw), 0, gw), iy0 = clamp(Math.floor(y0 * gh), 0, gh), iy1 = clamp(Math.ceil(y1 * gh), 0, gh);
  for (let y = iy0; y < iy1; y++) for (let x = ix0; x < ix1; x++) if (S[y * gw + x] > 0.5) n++;
  return n;
}
function bandCrop(sal, imgW, imgH, bandW, bandH) {
  // Corte determinístico da faixa fotográfica do slide de texto.
  // Regra (dura): a janela tem que incluir o topo da cabeça e o centro do sujeito,
  // conter >= 25% das células salientes do sujeito e não incluir segunda pessoa na
  // borda (células salientes nas faixas laterais de 12% <= 30% do total).
  // Se nenhuma janela cumprir, devolve null e o slide reflui sem foto.
  if (!sal || !imgW || !imgH || !bandW || !bandH) return null;
  const box = salientBox(sal);
  if (!box) return null;
  const pkTotal = salientCells(sal, 0, 0, 1, 1);
  if (!pkTotal) return null;
  const k = Math.max(bandW / imgW, bandH / imgH);
  const winW = bandW / k / imgW, winH = bandH / k / imgH;
  if (winW >= 1 && winH >= 1) return { sx: 0, sy: 0, sw: imgW, sh: imgH };
  const borda = (salientCells(sal, 0, 0, 0.12, 1) + salientCells(sal, 0.88, 0, 1, 1)) / pkTotal;
  if (borda > 0.30) return null; // segunda pessoa na borda: nenhuma faixa é segura
  const dx = 0.5, dy = 0.05;
  let best = null, bestScore = -1e9;
  for (let sy = 0; sy <= 1 - winH + 1e-9; sy += dy) {
    for (let sx = 0; sx <= 1 - winW + 1e-9; sx += dx) {
      const x0 = Math.min(sx, 1 - winW), y0 = Math.min(sy, 1 - winH);
      const frac = salientCells(sal, x0, y0, x0 + winW, y0 + winH) / pkTotal;
      let score = massIn(sal, x0, y0, x0 + winW, y0 + winH);
      if (y0 <= box.top) score += 10;              // inclui o topo da cabeça
      if (box.cx >= x0 && box.cx <= x0 + winW) score += 10; // sujeito no quadro
      if (frac < 0.25) score -= 10;                // menos de 1/4 do sujeito: só um pedaço
      if (score > bestScore) { bestScore = score; best = { sx: x0 * imgW, sy: y0 * imgH, sw: winW * imgW, sh: winH * imgH, _frac: frac }; }
    }
  }
  if (!best) return null;
  const incluiCabeca = best.sy / imgH <= box.top;
  const sujeitoNoQuadro = box.cx >= best.sx / imgW && box.cx <= (best.sx + best.sw) / imgW;
  if (!incluiCabeca || !sujeitoNoQuadro || best._frac < 0.25) return null;
  return { sx: best.sx, sy: best.sy, sw: best.sw, sh: best.sh };
}
// ------------------------------------------------------------ slides de dados: barras + número gigante
function barLayout(items, w, barH) {
  // Barras estritamente proporcionais aos valores, escala ancorada no máximo.
  // O destaque é só cor + rótulo: se a barra em destaque não for a maior, as demais
  // afinam (0.55× de altura) para que o destaque tenha a maior área visual — sem
  // falsificar nenhum comprimento. Quando o destaque É a maior, todas ficam iguais.
  const vals = items.map((it) => Math.abs(it.valor || 0));
  const max = Math.max.apply(null, vals.concat([1e-9]));
  const destaqueMaior = vals.every((v, i) => !items[i].destaque || v >= max - 1e-9);
  return items.map((it, i) => ({
    destaque: !!it.destaque,
    width: Math.max(6, w * vals[i] / max),
    height: it.destaque || destaqueMaior ? barH : Math.round(barH * 0.55),
  }));
}
function bigNumberSize(numero, W) {
  // Número gigante: com vírgula (descendente) o corpo encolhe ~20% para a vírgula
  // não alcançar o rótulo — "acerte a tipografia do número, dê folga".
  const s = String(numero || '');
  const temDescendente = /[,\.;gjpqy]/.test(s);
  const longo = s.length > 6;
  return Math.round(W * (longo ? (temDescendente ? 0.17 : 0.2) : (temDescendente ? 0.24 : 0.3)));
}
function descenderClearance(str, size, gapAfter) {
  // Folga depois do número gigante para a vírgula não encostar no rótulo:
  // a vírgula desce ~0.25× do corpo; a folga = descida + 10px − o vão que já existe.
  if (!/[,\.;gjpqy]/.test(String(str || ''))) return 0;
  return Math.max(0, Math.round(size * 0.25 + 10 - (gapAfter || 0)));
}
function textPlan(free, H) {
  // Distribuição vertical do slide de texto: quando sobra espaço, o título e o corpo
  // crescem um pouco (até +18% / +12%) e os vãos entre os blocos crescem (até H*0.02
  // depois da tag, H*0.05 depois do título, H*0.02 entre parágrafos); o resto divide
  // meio a meio acima e abaixo do bloco — nada de 35–40% vazio embaixo.
  const f = Math.max(0, free || 0);
  return {
    titleK: 1 + Math.min(0.18, f / (H * 2.4)),
    bodyK: 1 + Math.min(0.12, f / (H * 3.4)),
    gapTag: Math.min(Math.floor(H * 0.02), Math.round(f * 0.06)),
    gapTitle: Math.min(Math.floor(H * 0.05), Math.round(f * 0.14)),
    gapPara: Math.min(Math.floor(H * 0.02), Math.round(f * 0.05)),
  };
}

// ------------------------------------------------------------ tipografia
function fontFor(kind, size, weight) {
  if (FONT_KINDS[kind]) return FONT_KINDS[kind](size, weight);
  if (kind === 'serif') return { fs: Math.min(size, FS_CAP), K: size / Math.min(size, FS_CAP), css: (fs) => `${weight} ${fs}px "Fraunces", Georgia, serif` };
  return { fs: size, K: 1, css: (fs) => `${weight} ${fs}px "DM Sans", system-ui, sans-serif` };
}
function parseRuns(str) { // *em* e quebra manual com | ou \n
  const words = []; let cur = null, em = false;
  const push = () => { if (cur && cur.runs.length) words.push(cur); cur = null; };
  for (const ch of String(str || '')) {
    if (ch === '*') { em = !em; continue; }
    if (ch === '|' || ch === '\n') { push(); words.push({ br: true }); continue; }
    if (/\s/.test(ch)) { push(); continue; }
    if (!cur) cur = { runs: [] };
    const l = cur.runs[cur.runs.length - 1]; if (l && l.em === em) l.s += ch; else cur.runs.push({ s: ch, em });
  }
  push(); return words;
}
function measureRun(ctx, kind, size, weight, s, track) {
  const F = fontFor(kind, size, weight); ctx.save(); ctx.font = F.css(F.fs); if ('letterSpacing' in ctx) ctx.letterSpacing = (track / F.K) + 'px';
  const w = ctx.measureText(s).width * F.K; ctx.restore(); return w;
}
// o = {kind,size,weight,emWeight,lh,maxW,track,balance}
function layoutText(ctx, str, o) { // com maxH: reduz a fonte até caber na altura (texto longo não vaza da arte)
  if (!o.maxH) return layoutText0(ctx, str, o);
  let k = 1, L;
  for (let i = 0; i < 12; i++, k *= 0.92) { L = layoutText0(ctx, str, Object.assign({}, o, { size: Math.max(14, Math.round(o.size * k)), track: (o.track || 0) * k })); if (L.height <= o.maxH) break; }
  L.shrunk = k < 0.99 || undefined; return L;
}
function layoutText0(ctx, str, o) {
  const words = parseRuns(str), emW = o.emWeight || o.weight;
  const run = (maxW) => {
    const lines = []; let line = { items: [], w: 0 };
    const sp = measureRun(ctx, o.kind, o.size, o.weight, ' ', o.track || 0);
    for (const wd of words) {
      if (wd.br) { lines.push(line); line = { items: [], w: 0 }; continue; }
      let ww = 0; const runs = wd.runs.map((r) => { const w = measureRun(ctx, o.kind, o.size, r.em ? emW : o.weight, r.s, o.track || 0); ww += w; return { s: r.s, em: r.em, w }; });
      if (line.items.length && line.w + sp + ww > maxW) { lines.push(line); line = { items: [], w: 0 }; }
      const x = line.items.length ? line.w + sp : 0; line.items.push({ runs, x, w: ww, em: runs.some((r) => r.em) }); line.w = x + ww;
    }
    lines.push(line); while (lines.length > 1 && !lines[lines.length - 1].items.length) lines.pop();
    return lines;
  };
  let lines = run(o.maxW);
  if (o.balance && lines.length > 1) { const n = lines.length; let w = o.maxW, best = lines; for (let i = 0; i < 40; i++) { w -= o.maxW * 0.012; const t = run(w); if (t.length > n) break; best = t; if (w < o.maxW * 0.5) break; } lines = best; }
  const lhpx = o.size * o.lh, cap = o.size * 0.72;
  return { lines, lhpx, cap, size: o.size, height: (lines.length - 1) * lhpx + cap, width: Math.max(0, ...lines.map((l) => l.w)), o };
}
// desenha; (x, topY) = canto superior esquerdo (topo das maiúsculas)
function drawLayout(ctx, L, x, topY, col) {
  const o = L.o, emW = o.emWeight || o.weight, F = fontFor(o.kind, o.size, o.weight);
  L.lines.forEach((ln, li) => {
    const base = topY + L.cap + li * L.lhpx;
    // chips (marca-texto) atrás das palavras enfatizadas
    if (col.emphasis === 'chip') {
      let i = 0; while (i < ln.items.length) { if (!ln.items[i].em) { i++; continue; } let j = i; while (j + 1 < ln.items.length && ln.items[j + 1].em) j++;
        const a = ln.items[i], b = ln.items[j], pad = o.size * 0.12, cx0 = x + a.x - pad, cw = b.x + b.w - a.x + 2 * pad, cy0 = base - o.size * 0.82, ch = o.size * 1.08;
        ctx.save(); ctx.fillStyle = col.chipBg; rr(ctx, cx0, cy0, cw, ch, o.size * 0.2); ctx.fill(); ctx.restore(); i = j + 1; }
    }
    for (const it of ln.items) {
      let px = x + it.x;
      for (const r of it.runs) {
        const wgt = r.em ? emW : o.weight, G = fontFor(o.kind, o.size, wgt);
        let fill = col.text; if (r.em) fill = col.emphasis === 'chip' ? col.chipFg : (col.emphasis === 'bold' ? col.text : col.accent);
        ctx.save(); ctx.translate(px, base); ctx.scale(G.K, G.K); ctx.font = G.css(G.fs); ctx.fillStyle = fill; ctx.textBaseline = 'alphabetic';
        if ('letterSpacing' in ctx) ctx.letterSpacing = ((o.track || 0) / G.K) + 'px';
        // alinhamento óptico da primeira letra da linha
        let off = 0; if (o.optical && it === ln.items[0] && r === it.runs[0]) { const m = ctx.measureText(r.s[0]); off = (m.actualBoundingBoxLeft || 0); }
        ctx.fillText(r.s, off, 0); ctx.restore(); px += r.w;
      }
    }
  });
}
function textBlock(ctx, str, o, x, topY, col) { const L = layoutText(ctx, str, o); drawLayout(ctx, L, x, topY, col); return L; }

function pill(ctx, label, x, y, col, size, maxW) { // y = topo; retorna {w,h}
  size = size || 21; const txt = String(label || '').toUpperCase();
  let track = size * 0.07;
  let w = measureRun(ctx, 'sans', size, 700, txt, track) + size * 2.4;
  // Nunca estoura a largura útil: reduz a fonte até caber com margem.
  if (maxW && w > maxW) {
    size = Math.max(9, Math.floor(size * maxW / w));
    track = size * 0.07;
    w = measureRun(ctx, 'sans', size, 700, txt, track) + size * 2.4;
    while (w > maxW && size > 8) { size -= 1; track = size * 0.07; w = measureRun(ctx, 'sans', size, 700, txt, track) + size * 2.4; }
  }
  const h = size * 2.4;
  ctx.save(); ctx.fillStyle = col.pillBg; rr(ctx, x, y, w, h, h / 2); ctx.fill();
  ctx.fillStyle = col.pillFg; ctx.font = `700 ${size}px "DM Sans", system-ui, sans-serif`; ctx.textBaseline = 'middle'; if ('letterSpacing' in ctx) ctx.letterSpacing = track + 'px';
  ctx.fillText(txt, x + size * 1.2, y + h / 2 + size * 0.04); ctx.restore(); return { w, h };
}
function microCaps(ctx, txt, x, y, col, size, align, color) {
  size = size || 17; ctx.save(); ctx.fillStyle = color || col.muted; ctx.font = `500 ${size}px "DM Sans", system-ui, sans-serif`; ctx.textBaseline = 'middle'; ctx.textAlign = align || 'left';
  const tr = size * 0.3; if ('letterSpacing' in ctx) ctx.letterSpacing = tr + 'px';
  let xx = x; if (align === 'right' && 'letterSpacing' in ctx) xx = x + tr; // compensa o espaçamento final
  ctx.fillText(String(txt).toUpperCase(), xx, y); ctx.restore();
}
async function lockup(ctx, x, y, col, W, handle, onPhoto) { // símbolo + @handle, y = centro
  const d = Math.round(W * 0.05), t = await logoTinted(col.logo, d);
  if (t) ctx.drawImage(t, x, y - d / 2, d, d);
  ctx.save(); ctx.fillStyle = col.logo; ctx.globalAlpha = 0.96; ctx.font = `500 ${Math.round(W * 0.0225)}px "DM Sans", system-ui, sans-serif`; ctx.textBaseline = 'middle';
  if (onPhoto) { ctx.shadowColor = 'rgba(0,0,0,.35)'; ctx.shadowBlur = 8; }
  ctx.fillText(handle, x + d + W * 0.014, y + 1); ctx.restore();
  return d;
}
function footerRule(ctx, W, H, M, col, label, idx, total) {
  const y = H - Math.round(H * 0.066);
  ctx.save(); ctx.strokeStyle = col.rule; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.moveTo(M, y); ctx.lineTo(W - M, y); ctx.stroke();
  if (idx < total) { ctx.beginPath(); ctx.moveTo(W - M - 12, y - 8); ctx.lineTo(W - M, y); ctx.lineTo(W - M - 12, y + 8); ctx.stroke(); }
  ctx.restore();
  microCaps(ctx, label, W - M, y + 34, col, 16, 'right');
}

// ------------------------------------------------------------ elementos de dados
function bars(ctx, items, x, y, w, col, W) { // barras horizontais; retorna altura usada
  const barH = Math.round(W * 0.04), gap = Math.round(W * 0.05), lab = Math.round(W * 0.031);
  const L = barLayout(items, w, barH);
  let yy = y;
  items.forEach((it, i) => {
    ctx.save(); ctx.font = `500 ${lab}px "DM Sans", system-ui, sans-serif`; ctx.fillStyle = it.destaque ? col.text : col.muted; ctx.textBaseline = 'alphabetic'; ctx.fillText(it.rotulo, x, yy + lab * 0.8);
    ctx.textAlign = 'right'; ctx.font = `700 ${lab}px "DM Sans", system-ui, sans-serif`; ctx.fillStyle = it.destaque ? col.accentSafe || col.accent : col.text; ctx.fillText(it.texto || String(it.valor), x + w, yy + lab * 0.8); ctx.restore();
    yy += lab * 1.35; const bw = L[i].width, bh = L[i].height, yb = yy + (barH - bh) / 2;
    ctx.save(); ctx.fillStyle = col.dark ? 'rgba(255,255,255,.10)' : 'rgba(0,0,0,.08)'; rr(ctx, x, yb, w, bh, bh / 2); ctx.fill();
    ctx.fillStyle = it.destaque ? (col.data || col.accentSafe || col.accent) : (col.dark ? 'rgba(242,239,239,.55)' : 'rgba(30,36,35,.45)'); rr(ctx, x, yb, bw, bh, bh / 2); ctx.fill(); ctx.restore();
    yy += barH + gap;
  });
  return yy - y - gap;
}

function tabela(ctx, tb, x, y, w, col, W) { // {cols:[a,b], linhas:[[rotulo,a,b],...]} ; retorna altura
  const lab = Math.round(W * 0.03), rowH = Math.round(W * 0.115), c1 = x + w * 0.60, c2 = x + w; let yy = y;
  const acc = ratio(lumHex(col.data || col.accent), lumHex(col.bg)) >= 3 ? (col.data || col.accent) : col.text; // valores da tabela = cor de dados (coral)
  ctx.save(); ctx.textBaseline = 'alphabetic';
  if (tb.cols) { ctx.font = `500 ${Math.round(lab * 0.6)}px "DM Sans", sans-serif`; ctx.fillStyle = col.muted; ctx.textAlign = 'right'; if ('letterSpacing' in ctx) ctx.letterSpacing = '1.5px'; ctx.fillText(String(tb.cols[0]).toUpperCase(), c1, yy + lab * 0.6); ctx.fillText(String(tb.cols[1]).toUpperCase(), c2, yy + lab * 0.6); if ('letterSpacing' in ctx) ctx.letterSpacing = '0px'; yy += lab * 1.2; }
  (tb.linhas || []).forEach((r) => {
    ctx.strokeStyle = col.rule; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.moveTo(x, yy); ctx.lineTo(x + w, yy); ctx.stroke();
    ctx.textAlign = 'left'; ctx.fillStyle = col.dark ? 'rgba(242,239,239,.9)' : col.text; ctx.font = `500 ${lab}px "DM Sans", sans-serif`; ctx.fillText(r[0], x, yy + rowH * 0.62);
    ctx.textAlign = 'right'; ctx.font = `500 ${lab}px "DM Sans", sans-serif`; ctx.fillStyle = col.muted; ctx.fillText(r[1], c1, yy + rowH * 0.62);
    ctx.font = `700 ${lab}px "DM Sans", sans-serif`; ctx.fillStyle = acc; ctx.fillText(r[2], c2, yy + rowH * 0.62); yy += rowH;
  });
  ctx.strokeStyle = col.rule; ctx.beginPath(); ctx.moveTo(x, yy); ctx.lineTo(x + w, yy); ctx.stroke(); ctx.restore();
  return yy - y;
}

// ------------------------------------------------------------ renderização
const DIM = { post: [1080, 1350], story: [1080, 1920] };
function colorsFor(sw) { const c = Object.assign({}, SW[sw] || SW.grafite); c.accentSafe = c.accent; return c; }

// escolhe cor segura para a palavra-chave sobre um fundo de luminância bgLum
function safeEmphasis(col, bgLum) {
  const r = ratio(lumHex(col.accent), bgLum);
  if (col.emphasis === 'chip') return Object.assign({}, col);
  if (r >= 3.0) return Object.assign({}, col);
  const out = Object.assign({}, col); // acento falha: marca-texto lima/cor com texto escuro (ou negrito)
  out.emphasis = 'chip'; out.chipBg = '#DBE826'; out.chipFg = INK; return out;
}

// ---- v1.10 · fundo de textura (só no motor local; opt-in). O motor entrega `spec.fundo = { itens: [{ id, tema, veu }] }` já escolhido na
// biblioteca dele e com o véu que garante a leitura do texto. Aqui só desenhamos: textura + véu na cor de fundo do tema, no lugar do fundo
// chapado do tema. O tema (pack) não muda: o gancho entra no KIT que ele já recebe, na 1ª vez que ele preenche a tela toda com a cor de fundo.
const _fundoImg = new Map();
function fundoCarregar(id) {
  if (_fundoImg.has(id)) return _fundoImg.get(id);
  const p = new Promise((res) => { const im = new Image(); im.crossOrigin = 'anonymous'; im.onload = () => res(im); im.onerror = () => res(null); im.src = 'https://motor.local/fundo/' + id + '.jpg'; });
  _fundoImg.set(id, p); return p;
}
async function fundoPreparar(spec) {
  const f = spec && spec.fundo, M = typeof window !== 'undefined' && window.TNTMotor;
  if (!f || !Array.isArray(f.itens) || !f.itens.length) return null;
  if (!M || !M.fundos) return { semMotor: true, itens: [] };
  const itens = [];
  for (const it of f.itens) { const img = await fundoCarregar(it.id); if (img) itens.push({ id: it.id, tema: it.tema, veu: it.veu, img }); }
  return { itens, usado: null };
}
function fundoPintar(ctx, W, H, fz, fill) {
  const cor = String(ctx.fillStyle), l = /^#[0-9a-f]{6}$/i.test(cor) ? lumHex(cor) : 0;
  const tema = l < 0.3 ? 'escuro' : 'claro', it = fz.itens.find((i) => i.tema === tema);
  if (!it) return;
  const im = it.img, r = Math.max(W / im.naturalWidth, H / im.naturalHeight), dw = im.naturalWidth * r, dh = im.naturalHeight * r;
  ctx.save(); ctx.drawImage(im, (W - dw) / 2, (H - dh) / 2, dw, dh);
  if (it.veu > 0) { ctx.globalAlpha = it.veu; ctx.fillStyle = cor; fill(0, 0, W, H); }
  ctx.restore(); fz.usado = { id: it.id, veu: it.veu, tema };
}
function kitComFundo(fz) {
  const mk = (W, H) => {
    const c = KIT.mk(W, H), ctx = c.getContext('2d'), fill = ctx.fillRect.bind(ctx); let feito = false;
    ctx.fillRect = function (x, y, w, h) {
      fill(x, y, w, h);
      if (!feito && x === 0 && y === 0 && w >= W && h >= H) { feito = true; fundoPintar(ctx, W, H, fz, fill); }
    };
    return c;
  };
  return Object.assign({}, KIT, { mk });
}

// ---- v1.11 · profundidade: texto atrás do sujeito, texto vazado e cartões de dashboard.
// Vale para QUALQUER tema (WebDiet e temas protegidos como o VivioMed): o efeito é montado DENTRO da foto
// (fundo escurecido, palavra atrás, sujeito recortado por cima) e a foto composta segue para o tema, que
// desenha manchete, pílula, logo e degradê por cima como sempre. Não toca no pack cifrado do cofre.
// Contrato (slide.profundidade): { estilo: 'fundo'|'contorno'|'hud', palavra, recorte_url, escurecer, y }
//   fundo    = palavra cheia atrás do sujeito (capa de revista)
//   contorno = palavra só com borda, atrás do sujeito
//   hud      = cartões vetoriais de dashboard (gráfico, anel, barras) atrás do sujeito, do lado mais vazio
//   sem profundidade = tela normal (o ritmo "fundo, normal, contorno…" é só alternar este campo)
const PROF_ESTILOS = ['fundo', 'contorno', 'hud'];
const PROF_ESCURECER = { fundo: 0.38, contorno: 0.45, hud: 0.18 };
function profAcento(spec) { return spec && spec.tema === 'viviomed' ? '#C6F432' : (COVER_ACCENT[(spec && spec.swatch) || 'grafite'] || '#DBE826'); }
const _profCache = new Map();

function profPerfil(cut) { // onde está o sujeito: topo (fração da altura) e massa à esquerda/direita
  const gw = 48, gh = Math.max(8, Math.round(48 * cut.height / cut.width));
  const c = mk(gw, gh), x = c.getContext('2d', { willReadFrequently: true });
  x.drawImage(cut, 0, 0, gw, gh); const d = x.getImageData(0, 0, gw, gh).data;
  let top = 1, l = 0, r = 0;
  for (let j = 0; j < gh; j++) for (let i = 0; i < gw; i++) {
    const a = d[(j * gw + i) * 4 + 3] / 255; if (a < 0.5) continue;
    if (j / gh < top) top = j / gh;
    if (i < gw / 2) l += a; else r += a;
  }
  return { top, l, r };
}
function profPalavra(ctx, W, H, o, perfil, acento) {
  const txt = String(o.palavra || '').toUpperCase().slice(0, 12); if (!txt) return;
  const fam = '"Fraunces", Georgia, serif';
  let size = W * 0.34; ctx.font = `700 ${size}px ${fam}`; if ('letterSpacing' in ctx) ctx.letterSpacing = (-size * 0.02) + 'px';
  let w = ctx.measureText(txt).width; if (w > W * 0.94) { size = size * W * 0.94 / w; ctx.font = `700 ${size}px ${fam}`; if ('letterSpacing' in ctx) ctx.letterSpacing = (-size * 0.02) + 'px'; }
  const cap = size * 0.7; // altura das maiúsculas
  // padrão: a cabeça do sujeito cobre ~30% de baixo da palavra; limites protegem a pílula do topo e o texto da base
  let top = o.y != null ? H * o.y : perfil.top * H - cap * 0.7;
  top = clamp(top, H * 0.07, H * 0.5 - cap);
  ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'center'; ctx.lineJoin = 'round';
  const base = top + cap, cx = W / 2;
  if (o.estilo === 'contorno') { ctx.lineWidth = Math.max(3, size * 0.028); ctx.strokeStyle = acento; ctx.strokeText(txt, cx, base); }
  else { ctx.fillStyle = 'rgba(244,244,240,.96)'; ctx.shadowColor = 'rgba(0,0,0,.25)'; ctx.shadowBlur = size * 0.12; ctx.fillText(txt, cx, base); ctx.shadowBlur = 0; }
  if ('letterSpacing' in ctx) ctx.letterSpacing = '0px';
}
function profHud(ctx, W, H, perfil, acento) { // cartões de dashboard no lado mais vazio, atrás do sujeito
  const dir = perfil.r < perfil.l; // sujeito mais à esquerda → cartões à direita
  const X = (x, w) => (dir ? W - x - w : x), u = W / 432, y0 = H * 0.17;
  ctx.save(); ctx.lineWidth = Math.max(1, u);
  const card = (x, y, w, h) => { ctx.fillStyle = 'rgba(255,255,255,.07)'; ctx.strokeStyle = rgba(acento, 0.45); rr(ctx, X(x * u, w * u), y, w * u, h * u, 12 * u); ctx.fill(); ctx.stroke(); };
  card(14, y0, 196, 112); card(26, y0 + 128 * u, 104, 104); card(144, y0 + 134 * u, 118, 84);
  ctx.shadowColor = acento; ctx.shadowBlur = 8 * u; ctx.strokeStyle = acento; ctx.lineWidth = 2.5 * u; ctx.lineCap = 'round';
  const lx = X(28 * u, 170 * u), sx = dir ? -1 : 1, bx = dir ? lx + 170 * u : lx;
  const P = [[0, 94], [20, 84], [28, 58], [50, 64], [76, 34], [94, 42], [120, 26], [138, 14], [170, 8]]; // curva do gráfico de linha
  ctx.beginPath(); P.forEach(([px, py], i) => { const X0 = bx + sx * px * u, Y0 = y0 + py * u; i ? ctx.lineTo(X0, Y0) : ctx.moveTo(X0, Y0); }); ctx.stroke();
  const ring = (cxu, cyu, r, frac) => { ctx.lineWidth = 8 * u; ctx.strokeStyle = 'rgba(255,255,255,.18)'; ctx.beginPath(); ctx.arc(X(cxu * u, 0), cyu, r * u, 0, Math.PI * 2); ctx.stroke(); ctx.strokeStyle = acento; ctx.beginPath(); ctx.arc(X(cxu * u, 0), cyu, r * u, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * frac); ctx.stroke(); };
  ring(78, y0 + 180 * u, 30, 0.72);
  ctx.shadowBlur = 0; ctx.fillStyle = acento; [[0, 28, .5], [20, 42, .7], [40, 52, 1], [60, 38, .7], [80, 56, 1]].forEach(([dx, h, a]) => { ctx.globalAlpha = a; const bw = 12 * u, bxp = X((158 + dx) * u, bw); rr(ctx, bxp, y0 + 204 * u - h * u, bw, h * u, 3 * u); ctx.fill(); });
  ctx.restore();
}

// ---- v1.12 · motor automático de profundidade: decide sozinho palavra, efeito e posição pela foto e pela manchete.
// Regras: (1) a palavra vem da manchete (destaque *assim* primeiro; senão a mais forte, sem artigos);
// (2) o sujeito precisa ocupar entre 6% e 70% da foto, senão o efeito não funciona e a tela fica normal, com o motivo;
// (3) a altura da palavra é calculada para o sujeito cobrir ~30% dela (legível e com profundidade de verdade);
// (4) palavra curta = texto cheio atrás; palavra longa = texto vazado, que pesa menos na foto.
const PROF_STOP = new Set('de do da dos das e em no na nos nas um uma uns umas com sem para pra por que se ao aos as os o a ou mais menos mas como tem ter faz fazer sobre entre até após depois antes quando são ser foi pode podem isso esse essa este esta seu sua seus suas nem já só muito pouco todo toda'.split(' '));
const _recCache = new Map();
function profEscolherPalavra(headline) {
  const raw = String(headline || ''), limpa = (t) => t.replace(/[^\p{L}\p{N}]/gu, '');
  const grifos = [...raw.matchAll(/\*([^*]+)\*/g)].map((m) => m[1]);
  for (const g of grifos) {
    const w = g.split(/\s+/).map(limpa).filter(Boolean).sort((a, b) => b.length - a.length)[0];
    if (w && w.length >= 4 && w.length <= 12) return w.toUpperCase();
  }
  const cands = raw.replace(/\*/g, '').split(/\s+/).map(limpa).filter((w) => w.length >= 4 && w.length <= 12 && !PROF_STOP.has(w.toLowerCase()));
  if (!cands.length) return '';
  const nota = (w) => (/\d/.test(w) ? 4 : 0) - Math.abs(w.length - 8) * 0.5;
  return cands.sort((a, b) => nota(b) - nota(a))[0].toUpperCase();
}
function profGrade(cut, gw) {
  const gh = Math.max(8, Math.round(gw * cut.height / cut.width)), c = mk(gw, gh), x = c.getContext('2d', { willReadFrequently: true });
  x.drawImage(cut, 0, 0, gw, gh); const d = x.getImageData(0, 0, gw, gh).data, a = new Uint8Array(gw * gh); let n = 0;
  for (let i = 0; i < gw * gh; i++) { if (d[i * 4 + 3] >= 128) { a[i] = 1; n++; } }
  return { a, gw, gh, cov: n / (gw * gh) };
}
function profAutoDecidir(o, cut, W, H, headline) {
  const g = profGrade(cut, 64);
  if (g.cov < 0.06) return { skip: 'o sujeito é pequeno demais na foto' };
  if (g.cov > 0.70) return { skip: 'o sujeito ocupa quase a foto toda, a palavra sumiria' };
  const palavra = (o.palavra && String(o.palavra).trim().toUpperCase().slice(0, 12)) || profEscolherPalavra(headline);
  if (!palavra) return { skip: 'não achei uma palavra forte na manchete' };
  const c = mk(8, 8), x = c.getContext('2d'), fam = '"Fraunces", Georgia, serif';
  let size = W * 0.34; x.font = `700 ${size}px ${fam}`; let w = x.measureText(palavra).width; if (w > W * 0.94) { size = size * W * 0.94 / w; x.font = `700 ${size}px ${fam}`; w = x.measureText(palavra).width; }
  const cap = size * 0.7, x0 = Math.max(0, Math.floor((W - w) / 2 / W * g.gw)), x1 = Math.min(g.gw, Math.ceil((W + w) / 2 / W * g.gw));
  let best = null;
  for (let top = H * 0.07; top <= H * 0.5 - cap; top += H * 0.01) {
    const j0 = Math.floor(top / H * g.gh), j1 = Math.max(j0 + 1, Math.floor((top + cap) / H * g.gh)); let hit = 0, tot = 0;
    for (let j = j0; j < j1 && j < g.gh; j++) for (let i = x0; i < x1; i++) { tot++; hit += g.a[j * g.gw + i]; }
    const occ = tot ? hit / tot : 0, score = Math.abs(occ - 0.30);
    if (!best || score < best.score) best = { top, occ, score };
  }
  if (!best || best.occ < 0.08) return { skip: 'a palavra não encostaria no sujeito, sem profundidade' };
  if (best.occ > 0.60) return { skip: 'o sujeito taparia a palavra' };
  const estilo = o.estilo === 'fundo' || o.estilo === 'contorno' ? o.estilo : (palavra.length <= 8 ? 'fundo' : 'contorno');
  return { estilo, palavra, y: best.top / H, decisao: `Motor: palavra ${palavra}, ${estilo === 'fundo' ? 'texto cheio' : 'texto vazado'} atrás do sujeito, ${Math.round(best.occ * 100)}% coberta.` };
}
async function profRecorteDe(photo) {
  const src = photo.src || ''; if (_recCache.has(src)) return _recCache.get(src);
  const pr = (async () => {
    let body; try { const u = new URL(src, location.href); if (u.pathname.startsWith('/midia/')) body = { foto_url: u.pathname }; } catch (e) {}
    if (!body) { const W = photo.naturalWidth || photo.width, H = photo.naturalHeight || photo.height, k = Math.min(1, 1400 / Math.max(W, H)); const c = mk(Math.round(W * k), Math.round(H * k)); c.getContext('2d').drawImage(photo, 0, 0, c.width, c.height); body = { imagem: c.toDataURL('image/jpeg', 0.9) }; }
    try { const r = await fetch('/api/midia/recorte', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }); const j = await r.json(); return j && j.ok ? j.url : null; } catch (e) { return null; }
  })();
  _recCache.set(src, pr); return pr;
}
async function comporProfundidade(spec, photo, slide) {
  let o = slide && slide.profundidade;
  if (photo && o && o.estilo === 'auto') { // motor automático: recorta a foto atual e decide tudo
    const headline = slide.headline || '', keyA = ['auto', photo.src || '', headline, o.palavra || '', profAcento(spec)].join('|');
    if (_profCache.has(keyA)) return _profCache.get(keyA);
    const prA = (async () => {
      const url = await profRecorteDe(photo);
      if (!url) { o.decisao = 'Motor: não achei um sujeito para recortar nesta foto. Tela normal.'; return photo; }
      let cut; try { cut = await loadImage(url); } catch (e) { o.decisao = 'Motor: o recorte não carregou. Tela normal.'; return photo; }
      const W = photo.naturalWidth || photo.width, H = photo.naturalHeight || photo.height, d = profAutoDecidir(o, cut, W, H, headline);
      if (d.skip) { o.decisao = 'Motor: tela normal, ' + d.skip + '.'; return photo; }
      o.decisao = d.decisao;
      return await comporProfundidade(spec, photo, Object.assign({}, slide, { profundidade: Object.assign({}, o, { estilo: d.estilo, palavra: d.palavra, y: d.y, recorte_url: url }) }));
    })();
    _profCache.set(keyA, prA); return prA;
  }
  if (!photo || !o || PROF_ESTILOS.indexOf(o.estilo) < 0 || !o.recorte_url) return photo;
  const key = [photo.src || '', o.recorte_url, o.estilo, o.palavra || '', o.escurecer, o.y, profAcento(spec)].join('|');
  if (_profCache.has(key)) return _profCache.get(key);
  const pr = (async () => {
    let cut; try { cut = await loadImage(o.recorte_url); } catch (e) { return photo; } // sem recorte: foto normal, nunca quebra a tela
    const W = photo.naturalWidth || photo.width, H = photo.naturalHeight || photo.height;
    const c = mk(W, H), ctx = c.getContext('2d'); ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(photo, 0, 0, W, H);
    const esc = clamp(o.escurecer != null ? +o.escurecer : PROF_ESCURECER[o.estilo], 0, 0.7);
    if (esc > 0) { ctx.fillStyle = 'rgba(20,22,24,' + esc + ')'; ctx.fillRect(0, 0, W, H); }
    const perfil = profPerfil(cut), ac = profAcento(spec);
    if (o.estilo === 'hud') profHud(ctx, W, H, perfil, ac); else profPalavra(ctx, W, H, o, perfil, ac);
    ctx.drawImage(cut, 0, 0, W, H); // sujeito por cima: dá a profundidade
    const blob = await new Promise((res) => c.toBlob(res, 'image/png'));
    return await new Promise((res) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => res(photo); i.src = URL.createObjectURL(blob); });
  })();
  _profCache.set(key, pr);
  return pr;
}

async function renderSlide(spec, photo, slide, idx, total) {
  photo = await photoForSlide(spec, photo, slide);
  photo = await comporProfundidade(spec, photo, slide);
  const XT = spec.tema && THEMES_EXT[spec.tema];
  if (XT) {
    const fz = await fundoPreparar(spec);
    const out = await XT.renderSlide(spec, photo, slide, idx, total, fz && !fz.semMotor && fz.itens.length ? kitComFundo(fz) : KIT);
    if (fz && out && out.info) { if (fz.usado) out.info.fundo = fz.usado; else if (fz.semMotor) out.info.fundo_aviso = 'fundo só existe no motor de imagens; ignorado'; else if (!fz.itens.length) out.info.fundo_aviso = 'o fundo não carregou'; }
    return out;
  }
  if (spec.layout === 'blocos') spec = Object.assign({}, spec, { layout: 'tipografico' });
  const fmt = spec.formato || 'post', [W, H] = DIM[fmt] || DIM.post, S = H / 1350;
  const sw = spec.swatch || 'grafite', col0 = colorsFor(sw), handle = spec.handle || '@webdiet.com.br';
  const M = Math.round(W * 0.068);
  const c = mk(W, H), ctx = c.getContext('2d'); const info = { tipo: slide.tipo || 'capa', idx };
  const tipo = slide.tipo || 'capa';
  const layout = spec.layout || 'sobre';
  if (tipo === 'capa') {
    if (photo && layout !== 'tipografico') return renderCover(ctx, W, H, S, M, spec, photo, slide, col0, idx, total, info, c);
    return renderTypoCover(ctx, W, H, S, M, spec, photo, slide, col0, idx, total, info, c);
  }
  const colI = spec.miolo && spec.miolo !== 'igual' && SW[spec.miolo] ? colorsFor(spec.miolo) : col0; // miolo: papel diferente da capa (ex.: capa grafite + miolo claro)
  return renderInterior(ctx, W, H, S, M, spec, photo, slide, colI, idx, total, info, c);
}

function paper(ctx, W, H, col) { ctx.fillStyle = col.bg; ctx.fillRect(0, 0, W, H); }

// ---- capa com foto: "sobre" (degradê + pílula, estilo manchete), "cartao", "faixa"
async function renderCover(ctx, W, H, S, M, spec, photo, slide, col0, idx, total, info, c) {
  const layout = spec.layout || 'sobre', modo = spec.textoModo || 'auto', handle = spec.handle || '@webdiet.com.br';
  const tag = slide.tag, head = slide.headline || '', sub = slide.sub, footer = slide.rodape;
  const dy = (spec.ajusteY || 0) * H / 100;
  if (layout === 'faixa') return renderFaixa(ctx, W, H, S, M, spec, photo, slide, col0, idx, total, info, c);
  // foto + recorte
  const strat = layout === 'cartao' ? 'centroid' : 'zone';
  const crop = coverCrop(photo, W, H, strat, 0.42);
  drawCover(ctx, photo, 0, 0, W, H, crop);
  const sal = saliency(c, W, H, 54); info.salCentroid = [+sal.cx.toFixed(2), +sal.cy.toFixed(2)];
  const headSize = Math.round(W * (layout === 'cartao' ? 0.062 : 0.078));
  if (layout === 'cartao') {
    const col = Object.assign({}, col0), pad = Math.round(W * 0.055), maxCardW = W * 0.78;
    // cabe o texto no cartão: reduz a fonte até o cartão ocupar no máximo ~62% da altura (manchete longa não quebra mais)
    let Lh, Ls, pillH, gap1, gap2, contentH, cw, ch, k = 1;
    for (let it = 0; it < 9; it++, k *= 0.88) {
      const hs = Math.max(26, Math.round(headSize * k)), ss = Math.max(20, Math.round(W * 0.027 * Math.max(k, 0.8)));
      const hOpt = { kind: 'serif', size: hs, weight: 400, emWeight: 700, lh: 1.04, track: -hs * 0.02, maxW: maxCardW - 2 * pad, balance: true, optical: true };
      Lh = layoutText(ctx, head, hOpt);
      const subOpt = { kind: 'sans', size: ss, weight: 400, lh: 1.32, track: 0, maxW: maxCardW - 2 * pad };
      Ls = sub ? layoutText(ctx, sub, subOpt) : null;
      pillH = tag ? Math.round(21 * 2.4) : 0; gap1 = tag ? Math.round(W * 0.03) : 0; gap2 = sub ? Math.round(W * 0.036) : 0;
      contentH = pillH + gap1 + Lh.height + (Ls ? gap2 + Ls.height : 0);
      cw = Math.min(maxCardW, Math.max(Lh.width, Ls ? Ls.width : 0, tag ? measureRun(ctx, 'sans', 21, 700, tag.toUpperCase(), 1.5) + 50 : 0, W * 0.5) + 2 * pad); ch = contentH + 2 * pad;
      if (ch <= H * 0.62) break;
    }
    if (k < 0.99) info.aviso = 'texto longo: a fonte foi reduzida para caber. Considere encurtar a manchete.';
    // busca a posição com menos sujeito sob o cartão
    const xs = [M, (W - cw) / 2, W - M - cw], cands = [];
    for (const x of xs) for (let y = H * 0.115; y <= H - M * 1.2 - ch; y += H * 0.015) {
      const mass = massIn(sal, x / W, y / H, (x + cw) / W, (y + ch) / H), pref = Math.abs((y + ch) - H * 0.93) / H * 0.8, side = x === M ? 0.012 : (x === W - M - cw ? 0.006 : 0.03);
      cands.push({ x, y, score: mass * 1.0 + pref * 0.22 + side });
    }
    if (!cands.length) cands.push({ x: xs[1], y: Math.max(H * 0.115, H - M * 1.2 - ch), score: 0 });
    cands.sort((a, b) => a.score - b.score); const best = cands[0];
    const bx = best.x, by = clamp(best.y + dy, H * 0.12, H - M * 1.2 - ch);
    info.placement = { card: [Math.round(bx), Math.round(by), Math.round(cw), Math.round(ch)], mass: +best.score.toFixed(3) };
    // véu leve no pé para dar chão ao cartão
    const g = ctx.createLinearGradient(0, H * 0.55, 0, H); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,.14)'); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    ctx.save(); ctx.shadowColor = 'rgba(0,0,0,.28)'; ctx.shadowBlur = 40; ctx.shadowOffsetY = 12; ctx.fillStyle = rgba(col.bg, 0.97); rr(ctx, bx, by, cw, ch, W * 0.034); ctx.fill(); ctx.restore();
    let yy = by + pad; if (tag) { pill(ctx, tag, bx + pad, yy, col, 21, cw - 2 * pad); yy += pillH + gap1; }
    drawLayout(ctx, Lh, bx + pad, yy, safeEmphasis(col, lumHex(col.bg))); yy += Lh.height;
    if (Ls) { yy += gap2; drawLayout(ctx, Ls, bx + pad, yy, { text: col.muted.replace('.62', '.82'), emphasis: 'bold', accent: col.text }); }
    // marca sobre a foto: cor conforme luminância do canto superior
    const st = lumStats(sal, 0, 0, 0.5, 0.12), lcol = st.mean > 0.55 ? Object.assign({}, col, { logo: INK }) : Object.assign({}, col, { logo: '#FFFFFF' });
    await lockup(ctx, M, Math.round(H * 0.06), lcol, W, handle, st.mean <= 0.55);
    info.cor = { texto: col.text, acento: col.accent, modo: 'cartao-' + sw0(spec) };
    creditArt(ctx, W, H, spec);
    return { canvas: c, info };
  }
  // ---- "sobre": manchete com degradê
  // VivioMed usa o MESMO layout "Sobre a foto" do WebDiet, só com as cores da marca (#121418 preto, #C6F432 limão, texto #F4F3EF).
  const VM = spec.tema === 'viviomed', VL = '#C6F432', VBG = '#121418', VTX = '#F4F3EF';
  if (VM) col0 = Object.assign({}, col0, { bg: VBG, grad: VBG, text: VTX, accent: VL });
  const accent = VM ? VL : (COVER_ACCENT[sw0(spec)] || '#DBE826');
  const colDark = Object.assign({}, col0, { text: VM ? VTX : '#F7F5F2', muted: VM ? 'rgba(244,243,239,.88)' : 'rgba(247,245,242,.88)', accent, emphasis: 'color', pillBg: VM || accent === '#DBE826' || accent === '#F3D93E' ? accent : '#FFFFFF', pillFg: VM ? VBG : INK, logo: '#FFFFFF', rule: 'rgba(255,255,255,.4)' });
  const colInk = Object.assign({}, col0, { text: INK, muted: 'rgba(30,36,35,.70)', accent: INK, emphasis: 'chip', chipBg: VM ? VL : '#DBE826', chipFg: VM ? VBG : INK, pillBg: VM ? VBG : '#1E2423', pillFg: VM ? VL : '#DBE826', logo: INK, rule: 'rgba(30,36,35,.4)' });
  const hOpt = { kind: 'serif', size: headSize, weight: 600, emWeight: 700, lh: 1.02, track: -headSize * 0.022, maxW: W - 2 * M - (sub ? 0 : 40) - W * 0.06, balance: true, optical: true, maxH: H * 0.44 };
  const Lh = layoutText(ctx, head, hOpt);
  const subOpt = { kind: 'sans', size: Math.round(W * 0.03), weight: 400, lh: 1.32, track: 0, maxW: W - 2 * M - W * 0.1 };
  const Ls = sub ? layoutText(ctx, sub, subOpt) : null;
  const pillH = tag ? Math.round(21 * 2.4) : 0, g1 = tag ? Math.round(H * 0.026) : 0, g2 = Ls ? Math.round(H * 0.03) : 0;
  const footY = H - Math.round(H * 0.056), gFoot = Math.round(H * 0.045);
  const stackH = pillH + g1 + Lh.height + (Ls ? g2 + Ls.height : 0);
  // posição: base (padrão) ou topo se o sujeito estiver embaixo
  const bottomTop = footY - gFoot - stackH, tagW = tag ? measureRun(ctx, 'sans', 21, 700, tag.toUpperCase(), 1.5) + 50 : 0;
  const textW = Math.max(Lh.width, Ls ? Ls.width : 0, tagW) + W * 0.03, x1f = Math.min(1, (M + textW) / W);
  const zoneB = [0, (bottomTop - H * 0.03) / H, x1f, (bottomTop + stackH + H * 0.02) / H], topStartAuto = Math.round(H * 0.125), zoneT = [0, (topStartAuto - H * 0.02) / H, x1f, (topStartAuto + stackH + H * 0.02) / H];
  const mB = massIn(sal, ...zoneB), mT = massIn(sal, ...zoneT);
  let pos = 'base'; if (mB > mT * 1.6 + 0.08) pos = 'topo';
  if (spec.posicao === 'topo' || spec.posicao === 'base') pos = spec.posicao;
  const topStart = pos === 'base' ? bottomTop + dy : topStartAuto + dy;
  const zone = pos === 'base' ? zoneB : zoneT; const st = lumStats(sal, ...zone);
  let mode = modo; if (mode === 'auto') mode = (st.mean > 0.62 && st.std < 0.16) ? 'escuro' : 'claro';
  const col = mode === 'escuro' ? colInk : colDark;
  if (mode === 'claro') { // degradê ancorado no bloco de texto: forte sob o texto, some ~28% da altura depois
    const gc = col0.grad, stackEnd = topStart + stackH;
    let g;
    if (pos === 'base') { const y0 = Math.max(0, topStart - H * 0.30); g = ctx.createLinearGradient(0, y0, 0, H); const q = clamp((topStart - H * 0.03 - y0) / (H - y0), 0.05, 0.9); [[0, 0], [q * 0.5, 0.32], [q, 0.80], [1, 0.95]].forEach(([p, a]) => g.addColorStop(p, rgba(gc, a))); }
    else { const y1 = Math.min(H, stackEnd + H * 0.30); g = ctx.createLinearGradient(0, y1, 0, 0); const q = clamp((y1 - (stackEnd + H * 0.03)) / y1, 0.05, 0.9); [[0, 0], [q * 0.5, 0.32], [q, 0.80], [1, 0.95]].forEach(([p, a]) => g.addColorStop(p, rgba(gc, a))); }
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  } else { const g = ctx.createLinearGradient(0, H * 0.5, 0, pos === 'base' ? H : 0); g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(1, 'rgba(255,255,255,.16)'); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H); }
  let yy = topStart; if (tag) { pill(ctx, tag, M, yy, col, 21, W - 2 * M); yy += pillH + g1; }
  const emCol = mode === 'escuro' ? col : safeEmphasis(col, 0.02);
  drawLayout(ctx, Lh, M, yy, emCol); yy += Lh.height;
  if (Ls) { yy += g2; drawLayout(ctx, Ls, M, yy, { text: col.muted, emphasis: 'bold', accent: col.text }); }
  const stT = lumStats(sal, 0, 0, 0.55, 0.12), lcol = (pos === 'topo' && mode === 'claro') || stT.mean <= 0.5 ? Object.assign({}, col, { logo: '#FFFFFF' }) : Object.assign({}, col, { logo: INK });
  await lockup(ctx, M, Math.round(H * 0.06), lcol, W, handle, lcol.logo === '#FFFFFF');
  const foot = footer || (total > 1 ? 'Arraste para o lado' : 'Saiba mais na legenda');
  let footLight; if (pos === 'base' && mode === 'claro') footLight = true; else { const fs = lumStats(sal, 0, (footY - H * 0.02) / H, 0.5, (footY + H * 0.02) / H); footLight = fs.mean < 0.5; }
  microCaps(ctx, foot + '  →', M, footY, col, 17, 'left', footLight ? 'rgba(255,255,255,.72)' : 'rgba(30,36,35,.66)');
  info.placement = { posicao: pos, massaBase: +mB.toFixed(3), massaTopo: +mT.toFixed(3), lumZona: +st.mean.toFixed(2), desvio: +st.std.toFixed(2) };
  info.cor = { modo: mode, texto: col.text, acento: mode === 'escuro' ? 'chip lima' : col.accent, razaoAcento: mode === 'escuro' ? null : +ratio(lumHex(col.accent), 0.02).toFixed(1) };
  creditArt(ctx, W, H, spec);
  return { canvas: c, info };
}
function sw0(spec) { return spec.swatch || 'grafite'; }
function creditArt(ctx, W, H, spec, color) { // color = cor sobre papel claro; padrão = branco com sombra (sobre foto)
  if (!spec.creditoNaArte || !spec.credito) return;
  ctx.save(); ctx.font = `400 ${Math.round(W * 0.0135)}px "DM Sans", sans-serif`; ctx.fillStyle = color || 'rgba(255,255,255,.7)'; ctx.shadowColor = color ? 'rgba(0,0,0,0)' : 'rgba(0,0,0,.5)'; ctx.shadowBlur = 4; ctx.textAlign = 'right'; ctx.textBaseline = 'alphabetic'; ctx.fillText(spec.credito, W - W * 0.03, H - H * 0.016); ctx.restore();
}
function counter(ctx, W, H, M, col, idx, total) {
  const t = String(idx + 1).padStart(2, '0') + ' / ' + String(total).padStart(2, '0');
  ctx.save(); ctx.fillStyle = col.logo; ctx.globalAlpha = 0.8; ctx.font = `500 ${Math.round(W * 0.02)}px "DM Sans", sans-serif`; ctx.textAlign = 'right'; ctx.textBaseline = 'middle'; if ('letterSpacing' in ctx) ctx.letterSpacing = '1.5px'; ctx.fillText(t, W - M, Math.round(H * 0.06) + 1); ctx.restore();
}

// ---- capa em "faixa": papel + título + cartão de foto
async function renderFaixa(ctx, W, H, S, M, spec, photo, slide, col0, idx, total, info, c) {
  const col = Object.assign({}, col0), handle = spec.handle || '@webdiet.com.br';
  paper(ctx, W, H, col);
  await lockup(ctx, M, Math.round(H * 0.06), col, W, handle, false); if (total > 1) counter(ctx, W, H, M, col, idx, total);
  let yy = Math.round(H * 0.125);
  if (slide.tag) { const p = pill(ctx, slide.tag, M, yy, col, 21, W - 2 * M); yy += p.h + Math.round(H * 0.026); }
  const size = Math.round(W * 0.08);
  const Lh = layoutText(ctx, slide.headline || '', { kind: 'serif', size, weight: 400, emWeight: 700, lh: 1.0, track: -size * 0.022, maxW: W - 2 * M, balance: true, optical: true, maxH: H * 0.34 }); if (Lh.shrunk) info.aviso = 'manchete longa: a fonte foi reduzida para caber';
  drawLayout(ctx, Lh, M, yy, safeEmphasis(col, lumHex(col.bg))); yy += Lh.height + Math.round(H * 0.026);
  let Ls = null; if (slide.sub) { Ls = layoutText(ctx, slide.sub, { kind: 'sans', size: Math.round(W * 0.03), weight: 400, lh: 1.32, track: 0, maxW: W - 2 * M }); drawLayout(ctx, Ls, M, yy, { text: col.muted, emphasis: 'bold', accent: col.text }); yy += Ls.height + Math.round(H * 0.03); }
  const footY = H - Math.round(H * 0.066), bottom = footY - Math.round(H * 0.055);
  const ch = Math.max(240, bottom - yy), cw = W - 2 * M;
  const crop = coverCrop(photo, cw, ch, 'centroid', 0); const sal = crop.sal;
  ctx.save(); rr(ctx, M, yy, cw, ch, W * 0.03); ctx.clip(); drawCover(ctx, photo, M, yy, cw, ch, crop); ctx.restore();
  creditArt(ctx, W, H, spec, col.dark ? 'rgba(255,255,255,.7)' : 'rgba(30,36,35,.66)'); // crédito CC BY também na capa quando a licença exige
  footerRule(ctx, W, H, M, col, slide.rodape || (total > 1 ? 'Arraste para o lado' : 'Saiba mais na legenda'), idx + 1, total);
  info.placement = { card: [M, yy, cw, ch] }; info.cor = { texto: col.text, acento: col.accent };
  return { canvas: c, info };
}

// ---- capa sem foto (tipográfica)
async function renderTypoCover(ctx, W, H, S, M, spec, photo, slide, col0, idx, total, info, c) {
  const col = Object.assign({}, col0), handle = spec.handle || '@webdiet.com.br';
  paper(ctx, W, H, col);
  await lockup(ctx, M, Math.round(H * 0.06), col, W, handle, false); if (total > 1) counter(ctx, W, H, M, col, idx, total);
  let yy = Math.round(H * (spec.formato === 'story' ? 0.2 : 0.2));
  if (slide.tag) { const p = pill(ctx, slide.tag, M, yy, col, 21, W - 2 * M); yy += p.h + Math.round(H * 0.035); }
  const size = Math.round(W * 0.105);
  const Lh = layoutText(ctx, slide.headline || '', { kind: 'serif', size, weight: 400, emWeight: 700, lh: 1.0, track: -size * 0.024, maxW: W - 2 * M, balance: true, optical: true, maxH: H * 0.46 }); if (Lh.shrunk) info.aviso = 'manchete longa: a fonte foi reduzida para caber';
  drawLayout(ctx, Lh, M, yy, safeEmphasis(col, lumHex(col.bg))); yy += Lh.height + Math.round(H * 0.035);
  if (slide.sub) { const Ls = layoutText(ctx, slide.sub, { kind: 'sans', size: Math.round(W * 0.032), weight: 400, lh: 1.32, track: 0, maxW: W - 2 * M - W * 0.06 }); drawLayout(ctx, Ls, M, yy, { text: col.muted, emphasis: 'bold', accent: col.text }); }
  footerRule(ctx, W, H, M, col, slide.rodape || (total > 1 ? 'Arraste para o lado' : 'Saiba mais na legenda'), idx + 1, total);
  info.cor = { texto: col.text, acento: col.accent };
  return { canvas: c, info };
}

// ---- miolo: texto | dado | lista | fonte
async function renderInterior(ctx, W, H, S, M, spec, photo, slide, col0, idx, total, info, c) {
  const col = Object.assign({}, col0), handle = spec.handle || '@webdiet.com.br', tipo = slide.tipo;
  const dataAcc = col.data || col.accent; // coral = cor de dados em todo o miolo (número, barras, numerais, tabela)
  paper(ctx, W, H, col);
  await lockup(ctx, M, Math.round(H * 0.06), col, W, handle, false); counter(ctx, W, H, M, col, idx, total);
  const footY = H - Math.round(H * 0.066), bottomLimit = footY - Math.round(H * 0.05);
  let yy = Math.round(H * 0.125); const emc = safeEmphasis(col, lumHex(col.bg));
  const T = (str, size, o) => layoutText(ctx, str, Object.assign({ kind: 'serif', size, weight: 700, emWeight: 700, lh: 0.98, track: -size * 0.024, maxW: W - 2 * M, balance: true, optical: true, maxH: H * 0.3 }, o || {}));
  const bodyOpt = { kind: 'sans', size: Math.round(W * 0.0335), weight: 400, lh: 1.36, track: 0, maxW: W - 2 * M };
  const bodyCol = { text: col.dark ? 'rgba(242,239,239,.88)' : col.text, emphasis: 'bold', accent: col.text };
  const para = (txt, y, sizeK, extraGap) => { // vários parágrafos separados por linha em branco; sizeK/extraGap = crescimento do textPlan
    sizeK = sizeK || 1; extraGap = extraGap || 0;
    const o = Object.assign({}, bodyOpt, { size: Math.round(bodyOpt.size * sizeK) });
    const gap = Math.round(o.size * 0.95) + extraGap;
    let h = 0; const paras = String(txt || '').split(/\n\s*\n/).filter((p) => p.trim());
    paras.forEach((p) => { const L = layoutText(ctx, p.replace(/\n/g, ' '), o); if (y !== null) drawLayout(ctx, L, M, y + h, bodyCol); h += L.height + gap; });
    return Math.max(0, h - gap); };
  const label = slide.rodape || (idx + 1 < total ? 'Arraste para o lado' : 'Salve para consultar');
  if (tipo === 'dado') {
    if (slide.tag) { const p = pill(ctx, slide.tag, M, yy, col, 21, W - 2 * M); yy += p.h + Math.round(H * 0.03); }
    const numSize = bigNumberSize(slide.numero, W);
    const N = layoutText(ctx, slide.numero || '', { kind: 'serif', size: numSize, weight: 700, emWeight: 700, lh: 1, track: -numSize * 0.03, maxW: W - 2 * M, optical: true });
    const numCol = ratio(lumHex(dataAcc), lumHex(col.bg)) >= 3 ? dataAcc : col.text; // número gigante = cor de dados (coral no papel claro), nunca em cor ilegível
    drawLayout(ctx, N, M, yy, { text: numCol, emphasis: 'bold', accent: numCol }); yy += N.height + Math.round(H * 0.026) + descenderClearance(slide.numero, numSize, Math.round(H * 0.026));
    if (slide.rotulo) { const R = T(slide.rotulo, Math.round(W * 0.056), { weight: 400, emWeight: 700, lh: 1.04 }); drawLayout(ctx, R, M, yy, emc); yy += R.height + Math.round(H * 0.03); }
    if (slide.barras) { const bc = Object.assign({}, col, { accentSafe: ratio(lumHex(dataAcc), lumHex(col.bg)) >= 3 ? dataAcc : col.text }); yy += Math.round(H * 0.012); yy += bars(ctx, slide.barras, M, yy, W - 2 * M, bc, W) + Math.round(H * 0.035); }
    if (slide.tabela) yy += tabela(ctx, slide.tabela, M, yy, W - 2 * M, col, W) + Math.round(H * 0.035);
    if (slide.corpo) { const h = para(slide.corpo, null); if (yy + h <= bottomLimit) para(slide.corpo, yy); else info.aviso = 'corpo não coube no slide'; }
  } else if (tipo === 'lista') {
    if (slide.tag) { const p = pill(ctx, slide.tag, M, yy, col, 21, W - 2 * M); yy += p.h + Math.round(H * 0.03); }
    const Tl = T(slide.titulo || '', Math.round(W * 0.09), { weight: 600, emWeight: 700 }); drawLayout(ctx, Tl, M, yy, emc); yy += Tl.height + Math.round(H * 0.04);
    const items = slide.itens || [], n = items.length; const avail = bottomLimit - yy; const rowH = Math.min(Math.round(H * 0.17), avail / Math.max(1, n));
    items.forEach((it, i) => {
      const y0 = yy + i * rowH; ctx.save(); ctx.strokeStyle = col.rule; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.moveTo(M, y0); ctx.lineTo(W - M, y0); ctx.stroke(); ctx.restore();
      const nsz = Math.round(W * 0.06); const NL = layoutText(ctx, String(i + 1).padStart(2, '0'), { kind: 'serif', size: nsz, weight: 700, lh: 1, track: -1, maxW: 200 });
      drawLayout(ctx, NL, M, y0 + rowH * 0.2, { text: ratio(lumHex(dataAcc), lumHex(col.bg)) >= 3 ? dataAcc : col.text, emphasis: 'bold', accent: col.text }); // numerais = cor de dados (coral no papel claro)
      const L = layoutText(ctx, it, Object.assign({}, bodyOpt, { size: Math.round(W * 0.0335), maxW: W - 2 * M - W * 0.16, lh: 1.3 })); drawLayout(ctx, L, M + W * 0.16, y0 + rowH * 0.2 + 2, bodyCol);
    });
  } else if (tipo === 'fonte') {
    if (slide.tag) { const p = pill(ctx, slide.tag, M, yy, col, 21, W - 2 * M); yy += p.h + Math.round(H * 0.03); }
    const Tl = T(slide.titulo || 'Fonte e limites', Math.round(W * 0.09), { weight: 600, emWeight: 700 }); drawLayout(ctx, Tl, M, yy, emc); yy += Tl.height + Math.round(H * 0.04);
    const small = Object.assign({}, bodyOpt, { size: Math.round(W * 0.0305), lh: 1.38 });
    if (slide.citacao) { microCaps(ctx, 'Referência', M, yy + 8, col, 15, 'left'); yy += 30; const L = layoutText(ctx, slide.citacao, small); drawLayout(ctx, L, M, yy, bodyCol); yy += L.height + Math.round(H * 0.03); }
    if (slide.limites && slide.limites.length) { microCaps(ctx, 'Limitações', M, yy + 8, col, 15, 'left'); yy += 34; slide.limites.forEach((t) => { const L = layoutText(ctx, '·  ' + t, Object.assign({}, small, { maxW: W - 2 * M })); drawLayout(ctx, L, M, yy, bodyCol); yy += L.height + Math.round(H * 0.012); }); yy += Math.round(H * 0.012); }
    if (slide.corpo) { const L = layoutText(ctx, slide.corpo, small); if (yy + L.height < bottomLimit) { drawLayout(ctx, L, M, yy, { text: col.muted, emphasis: 'bold', accent: col.text }); yy += L.height; } }
    if (slide.cta) { const y = bottomLimit - 52 - (spec.credito ? 40 : 0); pill(ctx, slide.cta, M, y, col, 21, W - 2 * M); }
    if (spec.credito) microCaps(ctx, spec.credito, M, bottomLimit + 14, col, 13, 'left');
  } else { // texto
    // Distribui verticalmente: sem foto (ou foto sem corte seguro) o texto cresce e
    // ancora no meio da altura útil — nunca aviso + 35–40% vazio embaixo.
    const tagH = slide.tag ? Math.round(21 * 2.4) + Math.round(H * 0.03) : 0;
    const availH = bottomLimit - yy;
    const gapTitle0 = Math.round(H * 0.045);
    const titleSize = Math.round(W * 0.092);
    let Tl = T(slide.titulo || '', titleSize, { weight: 600, emWeight: 700 });
    const bodyH0 = para(slide.corpo, null);
    // Faixa de foto: só se couber com corte seguro da cabeça (bandCrop); senão
    // o texto distribui e preenche o espaço — nada de "sem espaço para a foto".
    let band = null, bandH = 0;
    if (slide.foto !== false && photo) {
      const ch = bottomLimit - (yy + tagH + Tl.height + gapTitle0 + bodyH0 + Math.round(H * 0.035));
      if (ch >= 250) {
        const cw = W - 2 * M, iw = photo.naturalWidth || photo.width, ih = photo.naturalHeight || photo.height;
        band = bandCrop(saliency(photo, iw, ih, 64), iw, ih, cw, ch);
        if (band) bandH = ch;
      }
    }
    if (band) {
      if (slide.tag) { const p = pill(ctx, slide.tag, M, yy, col, 21, W - 2 * M); yy += p.h + Math.round(H * 0.03); }
      drawLayout(ctx, Tl, M, yy, emc); yy += Tl.height + Math.round(H * 0.045);
      para(slide.corpo, yy); yy += bodyH0 + Math.round(H * 0.035);
      const cw = W - 2 * M;
      ctx.save(); rr(ctx, M, yy, cw, bandH, W * 0.03); ctx.clip(); drawCover(ctx, photo, M, yy, cw, bandH, band); ctx.restore();
      info.placement = { card: [M, Math.round(yy), cw, Math.round(bandH)] };
    } else {
      const plan = textPlan(Math.max(0, availH - (tagH + Tl.height + gapTitle0 + bodyH0)), H);
      if (plan.titleK > 1) Tl = T(slide.titulo || '', Math.round(titleSize * plan.titleK), { weight: 600, emWeight: 700 });
      const bodyH1 = para(slide.corpo, null, plan.bodyK, plan.gapPara);
      const usedH = tagH + plan.gapTag + Tl.height + gapTitle0 + plan.gapTitle + bodyH1;
      const topPad = Math.max(0, (availH - usedH) / 2);
      let y = yy + topPad;
      if (slide.tag) { const p = pill(ctx, slide.tag, M, y, col, 21, W - 2 * M); y += p.h + Math.round(H * 0.03) + plan.gapTag; }
      drawLayout(ctx, Tl, M, y, emc); y += Tl.height + gapTitle0 + plan.gapTitle;
      para(slide.corpo, y, plan.bodyK, plan.gapPara);
      if (tagH + Tl.height + gapTitle0 + bodyH1 > availH) info.aviso = 'texto longo: encurte o corpo';
    }
  }
  footerRule(ctx, W, H, M, col, label, idx + 1, total);
  info.cor = { texto: col.text, acento: col.accent, emphasis: emc.emphasis };
  return { canvas: c, info };
}

// ------------------------------------------------------------ API
async function renderAll(spec, photo) {
  await loadFonts();
  const slides = [Object.assign({ tipo: 'capa' }, spec.capa || {})].concat((spec.slides || []).map((s) => Object.assign({}, s)));
  const out = [];
  for (let i = 0; i < slides.length; i++) { out.push(await renderSlide(spec, photo, slides[i], i, slides.length)); }
  return out;
}
const KIT = { mk, rr, pill, photoForSlide, rgba, hex2rgb, lumHex, ratio, clamp, loadImage, saliency, massIn, lumStats, coverCrop, drawCover, layoutText, drawLayout, measureRun, parseRuns, DIM, fontKinds: FONT_KINDS, barLayout, bigNumberSize, descenderClearance, salientBox, salientCells, bandCrop, textPlan, dataAccent: DATA_ACCENT };
function registerTheme(id, impl) { THEMES_EXT[id] = impl; }
const WD = { VERSION, SW, DIM, renderAll, renderSlide, photoForSlide, comporProfundidade, saliency, loadFonts, loadImage, massIn, coverCrop, kit: KIT, themes: THEMES_EXT, registerTheme };
root.WD = WD;
})(typeof window !== 'undefined' ? window : globalThis);
