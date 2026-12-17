// node tests/smoothness.test.js — suavidade do caminho do texto: spline por nós vs. contorno bruto (estilo v1.2)
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const html = fs.readFileSync(__dirname + '/../index.html', 'utf8');
const geo = html.split('/* <geometry> */')[1].split('/* </geometry> */')[0], ac = html.split('/* <autocontour> */')[1].split('/* </autocontour> */')[0];
const g = vm.runInNewContext(geo + ac + ';({buildPath,layoutGlyphs,acSplineClosed,acResampleClosed,acOffsetClosed,acEllipsePoly,acKnots,acArea,acTrimmedEllipse,acLowpassClosed,acFitText,acLen,acHull,acRuns})');
let seed = 7; const rnd = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
// largura "de fonte": letras com larguras variadas
const widths = 'Comida de verdade, feita com calma. '.split('').map(c => c === ' ' ? 0.28 : 'imlt,.'.includes(c) ? 0.3 : 'dmCvf'.includes(c) ? 0.62 : 0.5);
// métrica: jitter da curvatura (ângulo/arco) entre glifos vizinhos, em 1e-3 por px
function metrics(path, size, sp) {
  const gl = widths.map((w, i) => ({ ch: 'x' + i, w: w * size })); const L = g.layoutGlyphs(path, gl, { repeat: false, spacing: sp, shift: 0 });
  const a = []; let off = 0, prev = null; for (const q of L) { let v = q.a + off; if (prev !== null) { while (v - prev > Math.PI) { off -= 2 * Math.PI; v -= 2 * Math.PI; } while (v - prev < -Math.PI) { off += 2 * Math.PI; v += 2 * Math.PI; } } a.push(v); prev = v; }
  const k = [], step = []; for (let i = 1; i < a.length; i++) { k.push((a[i] - a[i - 1]) / Math.max(1e-6, L[i].s - L[i - 1].s)); step.push(Math.abs(a[i] - a[i - 1]) * 180 / Math.PI); }
  const dev = k.map((v, i) => { let s = 0, n = 0; for (let j = Math.max(0, i - 2); j <= Math.min(k.length - 1, i + 2); j++) if (j !== i) { s += k[j]; n++; } return v - s / n; });
  return { n: L.length, kjit: Math.sqrt(dev.reduce((s, v) => s + v * v, 0) / dev.length) * 1000, maxStep: Math.max(...step) };
}
// forma-alvo: elipse inclinada; "máscara" ruidosa em volta dela
const E = { cx: 540, cy: 760, a: 700, b: 480, th: 0.2 };
const noisy = []; for (let i = 0; i < 400; i++) { const t = i / 400 * 2 * Math.PI, ex = E.a * Math.cos(t), ey = E.b * Math.sin(t), r = 1 + (rnd() - .5) * 0.025, c = Math.cos(E.th), s = Math.sin(E.th); noisy.push({ x: E.cx + (ex * c - ey * s) * r, y: E.cy + (ex * s + ey * c) * r }); }
const inside = p => p.x >= 32 && p.y >= 32 && p.x <= 1048 && p.y <= 1318;
const size = 64, sp = 1.3;
// (A) estilo v1.2: contorno ruidoso, só média móvel leve, texto sobre a linha
const rawLoop = g.acResampleClosed(noisy, 3), rough = g.acResampleClosed(rawLoop.map((p, i, A) => { let sx = 0, sy = 0; for (let j = -6; j <= 6; j++) { const q = A[(i + j + A.length) % A.length]; sx += q.x; sy += q.y; } return { x: sx / 13, y: sy / 13 }; }), 3);
const runA = g.acRuns(g.acOffsetClosed(rough, 0, 3), inside).sort((x, y) => g.acLen(y.pts) - g.acLen(x.pts))[0];
const mA = metrics(g.buildPath(runA.pts), size, sp);
// (B) v1.3: elipse ajustada nos pontos ruidosos → 8 nós → spline → reamostra → deslocamento
const fit = g.acTrimmedEllipse(noisy, 0.7, 12); assert(fit && Math.abs(fit.a - E.a) < 40 && Math.abs(fit.b - E.b) < 40, 'elipse ajustada ' + JSON.stringify(fit));
const P = g.acEllipsePoly(fit, 30, 3), K = g.acKnots(P, 8, inside), S = g.acResampleClosed(g.acSplineClosed(K, 24), 3);
assert(g.acArea(S) > 0, 'horário'); let dev = 0; for (const p of S) { let b = 1e9; for (const q of P) b = Math.min(b, Math.hypot(p.x - q.x, p.y - q.y)); if (inside(p)) dev = Math.max(dev, b); }
assert(dev < 35, 'spline segue a elipse: desvio ' + dev);
const O = g.acOffsetClosed(S, 0.37 * size, 4), runB = g.acRuns(O, inside).sort((x, y) => g.acLen(y.pts) - g.acLen(x.pts))[0];
const mB = metrics(g.buildPath(runB.pts), size, sp);
console.log('jitter de curvatura  v1.2-like:', mA.kjit.toFixed(3), ' v1.3:', mB.kjit.toFixed(3), '| maior salto de ângulo (graus)', mA.maxStep.toFixed(1), '→', mB.maxStep.toFixed(1));
assert(mB.kjit < 0.25, 'v1.3 deve ser liso: ' + mB.kjit); assert(mB.kjit < mA.kjit * 0.5, 'v1.3 deve ser bem mais liso que o contorno bruto'); assert(mB.maxStep < mA.maxStep, 'salto de ângulo menor');
// ajuste do texto: tamanho/tracking preenchem o arco; laço fechado fecha em número inteiro de repetições
const f1 = g.acFitText(1200, false, 1500, 40, { r: 0.02, minS: 30, maxS: 92 }); assert(Math.abs(f1.shift * 2 + f1.ext - 1200) < 1e-6 && f1.ext <= 1200 * 0.97, 'arco: centrado e cabendo');
const f2 = g.acFitText(2900, true, 1500, 41, { r: 0.02, minS: 30, maxS: 92 }); const per = f2.size * 1500 / 100 + 41 * f2.spacing; assert(Math.abs(per * f2.reps - 2900) < 1e-6, 'laço fecha: ' + per * f2.reps);
console.log('smoothness tests OK');
