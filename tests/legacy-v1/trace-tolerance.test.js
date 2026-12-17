const fs = require('fs'), vm = require('vm'), assert = require('assert');
const html = fs.readFileSync(__dirname + '/../index.html', 'utf8');
const code = html.split('/* <geometry> */')[1].split('/* </geometry> */')[0];
const g = vm.runInNewContext(code + ';({dist,filterPoints,chaikin,resample,buildPath,pointAt,angleAt,layoutGlyphs,textPeriod,validateTrace})');
const SIZE = 96; // tamanho padrão da fonte no app

function check(raw, size) {
  const p = g.buildPath(raw);
  return { path: p, v: g.validateTrace(p, { size: size || SIZE, spacing: 2 }) };
}

// 1. linha reta passa
let t = check([{x:0,y:0},{x:1000,y:0}]);
assert(t.v.ok, 'reta: ' + t.v.reasons);

// 2. curva em S suave passa (onda longa, amplitude moderada)
const sCurve = []; for (let x = 0; x <= 1600; x += 20) sCurve.push({x, y: 300 + 150 * Math.sin(2 * Math.PI * x / 800)});
t = check(sCurve);
assert(t.v.ok, 'S suave: ' + t.v.reasons);

// 3. onda moderada passa
const wave = []; for (let x = 0; x <= 1800; x += 20) wave.push({x, y: 300 + 100 * Math.sin(2 * Math.PI * x / 600)});
t = check(wave);
assert(t.v.ok, 'onda: ' + t.v.reasons);

// 4. círculo grande passa (ex.: o círculo do "...que inicie o fim")
const big = []; for (let i = 0; i <= 120; i++) { const a = 2 * Math.PI * i / 120; big.push({x: 400 + 300 * Math.cos(a), y: 400 + 300 * Math.sin(a)}); }
t = check(big);
assert(t.v.ok, 'círculo R=300: ' + t.v.reasons);

// 5. laço fechado e apertado falha (raio < 0,75× a fonte)
const loop = []; for (let i = 0; i <= 60; i++) { const a = 2 * Math.PI * i / 60; loop.push({x: 400 + 40 * Math.cos(a), y: 400 + 40 * Math.sin(a)}); }
t = check(loop);
assert(!t.v.ok, 'laço R=40 deveria falhar');
assert(t.v.reasons.some(r => /fechada|brusca/.test(r)), 'motivo do laço: ' + t.v.reasons);

// 6. zigue-zague agressivo falha (viradas bruscas)
const zig = []; for (let i = 0; i <= 20; i++) zig.push({x: i * 40, y: i % 2 ? 60 : 0});
t = check(zig);
assert(!t.v.ok, 'zigue-zague deveria falhar: ' + t.v.reasons);
assert(t.v.reasons.some(r => /brusca|curvas demais|enrolado/.test(r)), 'motivo do zig: ' + t.v.reasons);

// 7. traço que se cruza (oito) falha — pelo cruzamento ou pela proximidade no cruzamento
const eight = []; for (let i = 0; i <= 120; i++) { const a = 2 * Math.PI * i / 120; eight.push({x: 400 + 300 * Math.sin(a), y: 400 + 150 * Math.sin(2 * a)}); }
t = check(eight);
assert(!t.v.ok, 'oito deveria falhar: ' + t.v.reasons);
assert(t.v.reasons.some(r => /cruza|perto/.test(r)), 'motivo do oito: ' + t.v.reasons);

// 8. espiral rabiscada falha (curvas cada vez mais fechadas + braços próximos)
const spiral = []; for (let i = 0; i <= 200; i++) { const a = 6 * Math.PI * i / 200, r = 120 - 112 * i / 200; spiral.push({x: 400 + r * Math.cos(a), y: 400 + r * Math.sin(a)}); }
t = check(spiral);
assert(!t.v.ok, 'espiral deveria falhar: ' + t.v.reasons);

// 9. traço curto falha (buildPath já retorna null; validateTrace concorda)
assert.strictEqual(g.buildPath([{x:0,y:0},{x:3,y:0}]), null);
t = g.validateTrace(null, { size: SIZE });
assert(!t.ok && t.reasons[0] === 'traço curto demais', 'curto: ' + t.reasons);

// 10. motivos são textos curtos em pt-BR
t = check(loop);
assert(t.v.reasons.length > 0 && t.v.reasons.every(r => typeof r === 'string' && r.length > 0 && r.length < 60));

// 11. a tolerância é relativa ao tamanho da fonte: o mesmo círculo R=60
// é ilegível com fonte 96, mas aceitável com fonte 40
const c60 = []; for (let i = 0; i <= 60; i++) { const a = 2 * Math.PI * i / 60; c60.push({x: 400 + 60 * Math.cos(a), y: 400 + 60 * Math.sin(a)}); }
assert(!check(c60, 96).v.ok, 'R=60 com fonte 96 deveria falhar');
assert(check(c60, 40).v.ok, 'R=60 com fonte 40 deveria passar: ' + check(c60, 40).v.reasons);

// 12. círculo que fecha e abre em caminho novo ("...que inicie o fim") passa:
// a saída parte do ponto onde o círculo fecha, sem cruzar o traço
const circ = []; for (let i = 0; i <= 100; i++) { const a = 2 * Math.PI * i / 100; circ.push({x: 540 + 280 * Math.cos(a), y: 700 + 280 * Math.sin(a)}); }
for (let i = 1; i <= 40; i++) circ.push({x: 820 + i * 10, y: 700 + i * 6});
t = check(circ);
assert(t.v.ok, 'círculo que abre em caminho: ' + t.v.reasons);

console.log('trace-tolerance tests OK');
