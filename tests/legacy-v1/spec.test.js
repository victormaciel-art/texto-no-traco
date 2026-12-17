// v1.5: validação do spec dos links diretos (spec.js). node tests/spec.test.js
const assert = require('assert'); const S = require('../spec.js');
const ex = require('../build-notes/exemplo-spec.json');
let n = 0; const ok = (c, m) => { assert(c, m); n++; };
// base64url ida e volta, com acentos e emoji
const o = { capa: { headline: 'Tirzepatida: músculo ✓ ação — “aspas”' } }; const e = S.encodeSpec(o);
ok(/^[A-Za-z0-9_-]+$/.test(e), 'base64url sem + / ='); ok(S.decodeSpec(e).capa.headline === o.capa.headline, 'ida e volta UTF-8');
ok(S.decodeSpec(JSON.stringify(o)).capa.headline === o.capa.headline, 'JSON puro também vale');
assert.throws(() => S.decodeSpec('@@@'), /base64/); assert.throws(() => S.decodeSpec(S.b64urlEncode('não é json')), /JSON/); assert.throws(() => S.decodeSpec(''), /vazio/); n += 3;
// exemplo oficial passa limpo
let r = S.normalizeSpec('carrossel', ex); ok(r.ok && !r.errors.length && !r.warnings.length && r.spec.slides.length === 5, 'exemplo oficial sem avisos: ' + r.warnings.join('|'));
// rota
let p = S.parseRoute('#carrossel?spec=' + e, ''); ok(p.type === 'carrossel' && p.params.spec === e && p.hasLink, 'rota carrossel');
p = S.parseRoute('#cartao?specUrl=https%3A%2F%2Fa.com%2Fx.json', ''); ok(p.type === 'cartao' && p.params.specUrl === 'https://a.com/x.json', 'rota cartao specUrl');
p = S.parseRoute('#texto?text=ol%C3%A1&theme=nanquim', ''); ok(p.type === 'texto' && p.params.text === 'olá' && p.params.theme === 'nanquim', 'rota texto');
p = S.parseRoute('#carousel', '?spec=' + e); ok(p.type === 'carrossel' && p.params.spec === e, 'alias + ?spec= antes do #');
p = S.parseRoute('#xyz', ''); ok(p.type === null && !p.hasLink, 'hash desconhecido'); p = S.parseRoute('', ''); ok(p.type === null, 'vazio');
// erros graciosos
r = S.normalizeSpec('carrossel', 'lixo'); ok(!r.ok && r.errors.length, 'lixo → erro'); r = S.normalizeSpec('carrossel', [1]); ok(!r.ok, 'array → erro'); r = S.normalizeSpec('carrossel', {}); ok(!r.ok && /capa/.test(r.errors[0]), 'sem capa → erro');
r = S.normalizeSpec('x', {}); ok(!r.ok, 'tipo inválido');
// limites e saneamento
r = S.normalizeSpec('cartao', { capa: { headline: 'a'.repeat(500), tag: 7 }, layout: 'limpo', swatch: 'roxo', formato: 'story', ajusteY: 99, foo: 1, slides: [{ tipo: 'texto' }] });
ok(r.ok && r.spec.capa.headline.length === 220 && r.spec.capa.tag === '7' && r.spec.layout === 'tipografico' && r.spec.swatch === 'grafite' && r.spec.ajusteY === 15 && r.spec.slides.length === 0, 'limites/enum/alias/clamp');
ok(r.warnings.some((w) => /cortado em 220/.test(w)) && r.warnings.some((w) => /swatch/.test(w)) && r.warnings.some((w) => /foo: campo desconhecido/.test(w)) && r.warnings.some((w) => /slides: ignorado/.test(w)), 'avisos úteis: ' + r.warnings.join('|'));
const many = { capa: { headline: 'x' }, slides: Array.from({ length: 14 }, (_, i) => ({ tipo: i % 2 ? 'lista' : 'texto', titulo: 't' + i, itens: Array.from({ length: 20 }, () => 'i') })).concat([{ tipo: 'xyz' }, 5]) };
r = S.normalizeSpec('carrossel', many); ok(r.spec.slides.length === 9 && r.spec.slides.every((s) => s.tipo === 'texto' || (s.itens || []).length <= 8), 'máx. 9 slides e 8 itens'); ok(r.warnings.some((w) => /só os 9 primeiros/.test(w)), 'aviso de corte');
r = S.normalizeSpec('carrossel', { capa: { headline: 'x' }, slides: [{ tipo: 'dado', numero: 5, barras: [{ rotulo: 'a', valor: '4,5' }, { rotulo: 'b', valor: 'abc' }, { rotulo: 'c', texto: '−3,2 kg' }], tabela: { cols: ['A'], linhas: [['r', '1'], 'oops'] } }, { tipo: 'xyz' }] });
const d = r.spec.slides[0]; ok(r.spec.slides.length === 1 && d.numero === '5' && d.barras.length === 2 && d.barras[0].valor === 4.5 && d.barras[0].texto === '4,5' && d.barras[1].valor === 3.2 && d.tabela.linhas.length === 1, 'dado: números, barras inválidas fora, tabela saneada');
// foto: só https ou data:image
r = S.normalizeSpec('cartao', { capa: { headline: 'x' }, foto: 'http://a.com/x.jpg' }); ok(r.foto === '' && r.warnings.some((w) => /foto/.test(w)), 'http recusado');
r = S.normalizeSpec('cartao', { capa: { headline: 'x' }, foto: 'https://a.com/x.jpg' }); ok(r.foto === 'https://a.com/x.jpg', 'https aceito');
r = S.normalizeSpec('cartao', { capa: { headline: 'x' }, foto: 'javascript:alert(1)' }); ok(r.foto === '', 'javascript: recusado');
// aceita { tipo, spec }
r = S.normalizeSpec('cartao', { tipo: 'cartao', spec: { capa: { headline: 'dentro' } } }); ok(r.ok && r.spec.capa.headline === 'dentro', 'wrapper {spec}');
// texto
let t = S.normalizeTexto({ text: 'olá mundo', theme: 'nanquim', mode: 'curve', layout: 'tipografico', upper: '1' }); ok(t.ok && t.opts.theme === 'nanquim' && t.opts.mode === 'curve' && t.opts.layout === 'limpo' && t.opts.upper === true, 'texto ok');
t = S.normalizeTexto({}); ok(!t.ok && /text/.test(t.errors[0]), 'texto sem frase'); t = S.normalizeTexto({ text: 'a'.repeat(400), theme: 'azul' }); ok(t.ok && t.opts.text.length === 280 && t.opts.theme === 'webdiet' && t.warnings.length >= 2, 'texto limite+enum');
t = S.normalizeTexto({ spec: S.encodeSpec({ text: 'via spec', format: 'post' }) }); ok(t.ok && t.opts.text === 'via spec' && t.opts.format === 'post', 'texto via spec=');
// specUrl
ok(S.checkSpecUrl('https://example.com/a.json') === '', 'https ok'); ok(S.checkSpecUrl('http://example.com/a.json') !== '', 'http recusado'); ok(S.checkSpecUrl('https://localhost/a') !== '' && S.checkSpecUrl('https://192.168.0.2/a') !== '', 'local recusado'); ok(S.checkSpecUrl('lixo') !== '', 'url inválida');
r = S.normalizeSpec('cartao', { capa: { headline: 'x' }, layout: 'tipografico', foto: '/midia/viviomed-foto-abc.jpg' });
ok(r.foto === '/midia/viviomed-foto-abc.jpg' && r.spec.layout === 'sobre', 'foto local /midia aceita e tipográfico vira sobre');
r = S.normalizeSpec('cartao', { capa: { headline: 'x' }, foto: '/etc/passwd' }); ok(r.foto === '', 'caminho local fora de /midia recusado');
console.log('spec tests OK (' + n + ' checagens)');
