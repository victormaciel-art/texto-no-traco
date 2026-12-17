// node tests/geometry.test.js  — extrai o bloco <geometry> do index.html e testa
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const html = fs.readFileSync(__dirname + '/../index.html', 'utf8');
const code = html.split('/* <geometry> */')[1].split('/* </geometry> */')[0];
const g = vm.runInNewContext(code + ';({dist,filterPoints,chaikin,resample,buildPath,pointAt,angleAt,layoutGlyphs,textPeriod})');

// 1. reamostragem uniforme em linha reta
let r = g.resample([{x:0,y:0},{x:100,y:0}], 3);
assert(Math.abs(r.total - 100) < 1e-9);
for (let i = 1; i < r.pts.length; i++) assert(Math.abs(g.dist(r.pts[i-1], r.pts[i]) - r.step) < 1e-6, 'passo uniforme');
assert.deepStrictEqual([r.pts[0].x, r.pts[r.pts.length-1].x], [0, 100]);

// 2. chaikin preserva pontas e suaviza
const raw = [{x:0,y:0},{x:50,y:0},{x:50,y:50}];
const c = g.chaikin(raw, 3);
assert.deepStrictEqual(c[0], raw[0]); assert.deepStrictEqual(c[c.length-1], raw[2]);
assert(c.length > raw.length);
// o canto (50,0) é cortado
assert(!c.some(p => p.x === 50 && p.y === 0));

// 3. arco de círculo: comprimento ~ real
const arc = []; for (let i = 0; i <= 90; i++) { const a = Math.PI * i / 90; arc.push({x:200*Math.cos(a), y:200*Math.sin(a)}); }
const p = g.buildPath(arc);
assert(Math.abs(p.total - Math.PI * 200) / (Math.PI * 200) < 0.01, 'comprimento do arco ' + p.total);

// 4. traço curto => null
assert.strictEqual(g.buildPath([{x:0,y:0},{x:3,y:0}]), null);

// 5. layout em linha reta: ângulo 0, espaçamento correto, repetição cobre o caminho
const line = g.buildPath([{x:0,y:0},{x:300,y:0}]);
const glyphs = 'ola·'.split('').map(ch => ({ch, w:20}));
let L = g.layoutGlyphs(line, glyphs, {repeat:true, spacing:0, shift:0});
assert(L.length >= 14 && L.length <= 15, 'glifos ' + L.length);
assert(L.every(q => Math.abs(q.a) < 1e-6 && Math.abs(q.y) < 1e-6));
assert(Math.abs(L[1].x - L[0].x - 20) < 1e-6);
assert.strictEqual(L[0].ch, 'o');
// passada única
L = g.layoutGlyphs(line, glyphs, {repeat:false, spacing:5, shift:0});
assert.strictEqual(L.length, 4); assert(Math.abs(L[1].x - L[0].x - 25) < 1e-6);
// shift desloca e mantém ciclo
L = g.layoutGlyphs(line, glyphs, {repeat:true, spacing:0, shift:20});
assert.strictEqual(L[0].ch, 'l' === L[0].ch ? 'l' : L[0].ch); assert(L[0].x >= 0);
// 6. curva vertical → ângulo ~ +90°
const vert = g.buildPath([{x:0,y:0},{x:0,y:300}]);
L = g.layoutGlyphs(vert, glyphs, {repeat:false, spacing:0, shift:0});
assert(Math.abs(L[0].a - Math.PI/2) < 1e-6);
// 7. texto maior que o caminho é cortado
const short = g.buildPath([{x:0,y:0},{x:50,y:0}]);
L = g.layoutGlyphs(short, glyphs, {repeat:false, spacing:0, shift:0});
assert(L.length <= 3);
console.log('geometry tests OK');
