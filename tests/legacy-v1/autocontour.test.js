// node tests/autocontour.test.js — extrai o bloco <autocontour> do index.html e testa com imagem sintética
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const html = fs.readFileSync(__dirname + '/../index.html', 'utf8');
const code = html.split('/* <autocontour> */')[1].split('/* </autocontour> */')[0];
const g = vm.runInNewContext(code + ';({acSaliency,acClean,acEdt,acContourAt,acFitEllipse,acRansacEllipse,acEllipsePoly,acRuns,acLen,acArea,acEllipseDist})');
// imagem 160x200: fundo bege com ruído e disco branco (cx=80, cy=100, r=50) com “comida” alaranjada dentro
const w = 160, h = 200, rgba = new Uint8ClampedArray(w * h * 4); let seed = 3; const rnd = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
  const i = 4 * (y * w + x), r = Math.hypot(x - 80, y - 100); let c = [196 + rnd() * 14, 170 + rnd() * 14, 120 + rnd() * 14];
  if (r < 50) c = [245, 245, 245]; if (r < 30) c = [220 + rnd() * 10, 120 + rnd() * 10, 60];
  rgba.set([c[0], c[1], c[2], 255], i);
}
const sal = g.acSaliency(rgba, w, h); const cl = g.acClean(sal.mask, w, h);
const expect = Math.PI * 50 * 50 / (w * h);
assert(Math.abs(cl.area - expect) / expect < 0.12, 'área da máscara ' + cl.area + ' vs ' + expect);
assert(Math.abs(cl.cx - 80) < 3 && Math.abs(cl.cy - 100) < 3, 'centroide');
// EDT: distância ao centro de um disco
const e = g.acEdt(cl.mask, w, h); assert(Math.abs(e[100 * w + 140] - (60 - 50)) < 2.5, 'edt ' + e[100 * w + 140]);
// contorno dilatado em 10 => raio ~60, sentido horário (área > 0), comprimento ~ 2πr
const c = g.acContourAt(e, w, h, 10, 1); const L = g.acLen(c.concat([c[0]]));
assert(g.acArea(c) > 0, 'sentido horário'); assert(Math.abs(L - 2 * Math.PI * 60) / (2 * Math.PI * 60) < 0.06, 'comprimento ' + L);
// elipse: pontos de uma elipse inclinada + outliers
const E0 = { cx: 300, cy: 400, a: 200, b: 120, th: 0.5 }; const pts = [];
for (let i = 0; i < 160; i++) { const t = i / 160 * 6.283, x = E0.a * Math.cos(t), y = E0.b * Math.sin(t); pts.push({ x: E0.cx + x * Math.cos(E0.th) - y * Math.sin(E0.th) + (rnd() - .5), y: E0.cy + x * Math.sin(E0.th) + y * Math.cos(E0.th) + (rnd() - .5) }); }
for (let i = 0; i < 60; i++) pts.push({ x: 100 + rnd() * 500, y: 100 + rnd() * 500 });
const fit = g.acRansacEllipse(pts, 3, 20, 2000);
assert(fit && Math.abs(fit.cx - 300) < 3 && Math.abs(fit.cy - 400) < 3 && Math.abs(fit.a - 200) < 4 && Math.abs(fit.b - 120) < 4, 'ransac ' + JSON.stringify(fit));
const poly = g.acEllipsePoly(fit, 0, 4); assert(g.acArea(poly) > 0);
// trechos: elipse parcialmente fora do canvas
const runs = g.acRuns(g.acEllipsePoly(fit, 20, 4), p => p.x > 40 && p.x < 480 && p.y > 40 && p.y < 800);
assert(runs.length >= 1 && !runs[0].closed, 'runs abertos');
console.log('autocontour: ok  (área', cl.area.toFixed(3), 'elipse', JSON.stringify({ a: +fit.a.toFixed(1), b: +fit.b.toFixed(1), th: +fit.th.toFixed(2) }), ')');
