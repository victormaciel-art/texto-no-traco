/* Publicar sempre visível + legenda viajando com a peça.
   node tests/publicar.test.js */
'use strict';
const fs = require('fs');
const assert = require('assert');
let n = 0;
const ok = (c, m) => { assert(c, m); n++; console.log('ok -', m); };

const ui = fs.readFileSync(__dirname + '/../gerador-ui.js', 'utf8');
const chat = require('../chat-local.js');
const S = require('../spec.js');

// ---- extrai as funções puras do gerador-ui e executa de verdade
function extract(name) {
  const i = ui.indexOf('function ' + name + '(');
  assert(i >= 0, 'função existe: ' + name);
  let depth = 0, j = ui.indexOf('{', i);
  for (let k = j; k < ui.length; k++) {
    if (ui[k] === '{') depth++;
    else if (ui[k] === '}' && --depth === 0) return ui.slice(i, k + 1);
  }
  throw new Error('sem fechar: ' + name);
}
const sandbox = {};
new Function('sandbox', extract('publishButtonState') + '\n' + extract('publishButtonLabel') +
  '\nsandbox.state = publishButtonState; sandbox.label = publishButtonLabel;')(sandbox);
const st = sandbox.state, label = sandbox.label;

// ---- estados: nunca hidden, sempre comunica
ok(st({ connected: false, hasKey: false }) === 'nokey', 'sem convite: estado nokey, botão visível');
ok(st({ connected: false, hasKey: true }) === 'connect', 'com convite, sem conexão: connect');
ok(st({ connected: false, hasKey: true, checking: true }) === 'checking', 'verificando: checking');
ok(st({ connected: true, hasKey: true, canPublish: false }) === 'nopub', 'conectado sem permissão: nopub');
ok(st({ connected: true, hasKey: true, canPublish: true }) === 'ready', 'conectado com permissão: ready');
ok(st({ connected: true, hasKey: true, canPublish: null }) === 'ready', 'permissão desconhecida não trava: ready');
ok(st({ connected: true, hasKey: true, published: true }) === 'again', 'já publicado: again');
ok(st({ connected: true, hasKey: true, publishing: true }) === 'publishing', 'publicando: publishing');
for (const o of [{}, { connected: false }, { hasKey: false }, { connected: true }])
  ok(st(o) !== 'hidden', 'nenhum estado esconde o botão: ' + JSON.stringify(o));
ok(/falta o convite/.test(label('nokey')), 'rótulo diz que falta o convite');
ok(/conectar Instagram/.test(label('connect')), 'rótulo diz conectar Instagram');
ok(/sem permissão/.test(label('nopub')), 'rótulo diz sem permissão');
ok(label('ready') === 'Publicar no Instagram', 'rótulo pronto é Publicar no Instagram');
ok(label('again') === 'Publicar de novo', 'rótulo de novo preservado');

// ---- syncPublish/ensure: visível, lima, ao lado do Exportar
ok(!/b\.hidden = st === 'hidden'/.test(ui) && /b\.hidden = false; \/\/ sempre visível/.test(ui),
  'syncPublish nunca esconde o botão');
ok(/function ensurePublishButton/.test(ui) && /insertBefore\(b, ex\)/.test(ui),
  'sem botão no HTML, JS cria antes do Exportar');
ok(/primary/.test(extract('ensurePublishButton')), 'botão ganha destaque primary (lima)');
ok(/publishState:/.test(ui) && /canPublish:/.test(ui), 'Ig expõe publishState pro editor');

// ---- clique sem convite/conexão/permissão leva a conectar, com mensagem
ok(/st === 'nokey'.*goConnectInstagram\('Falta o convite/.test(ui), 'clique sem convite: mensagem + conectar');
ok(/st === 'connect'.*goConnectInstagram\('Instagram não conectado/.test(ui), 'clique sem conexão: mensagem + conectar');
ok(/st === 'nopub'.*goConnectInstagram\('Conectado, mas sem permissão/.test(ui), 'clique sem permissão: mensagem + conectar');
ok(/TNTShell\.go\('instagram'\)/.test(ui) && /location\.hash = '#instagram'/.test(ui),
  'conectar abre a view instagram (shell ou hash)');

// ---- proteções antigas intactas
ok(/Este post já foi publicado\. Publicar de novo/.test(ui), 'confirmação antes de publicar de novo');
ok(/const snap = \{ type, spec: clone\(spec\), photo \}/.test(ui), 'snapshot no clique');
ok(/não sei se publicou\. Confira o feed/.test(ui), 'aviso de resposta perdida, sem duplicar');
ok(/setTimeout\(\(\) => ctl\.abort\(\), 180000\)/.test(ui), 'publish espera 180 s, não corta aos 60');
ok(/Preparando as telas…/.test(ui) && /Conferindo o feed…/.test(ui),
  'botão mostra a etapa, não fica mudo em Publicando');
ok(/async function findPublished\(caption, sinceMs\)/.test(ui) && /findPublished,/.test(ui),
  'resposta perdida confere o feed antes de dizer que falhou');
ok(label('publishing', 'Conferindo o feed…') === 'Conferindo o feed…',
  'rótulo de publicando mostra a etapa atual');
ok(/const caption = publishCaption\(snap\.spec\)/.test(ui) && /fd\.append\('caption', caption\)/.test(ui),
  'publish usa a legenda do snapshot');

// ---- legenda viaja: Ême embute, normalização preserva, link carrega
ok(/Legenda SEMPRE dentro do spec/.test(chat.SYSTEM_PROMPT), 'prompt do Ême exige legenda no spec');
const semLeg = chat.extractSpecBlock('```spec-json\n{"tipo":"carrossel","capa":{"headline":"Oi"},"slides":[]}\n```');
ok(chat.specProblem(semLeg, S).some(e => /falta a legenda/.test(e)),
  'peça sem legenda é problema e pede correção ao modelo');
const comLeg = chat.extractSpecBlock('```spec-json\n{"tipo":"carrossel","capa":{"headline":"Oi"},"slides":[],"legenda":"Fato primeiro. Fonte: X 2026. Salva pra revisar."}\n```');
ok(!chat.specProblem(comLeg, S).some(e => /legenda/.test(e)), 'peça com legenda passa');
const link = chat.buildPostLink(comLeg, S, './');
ok(link.startsWith('./#carrossel?spec='), 'card leva ao editor no tipo certo');
const dec = S.decodeSpec(link.split('spec=')[1]);
ok(dec.legenda === 'Fato primeiro. Fonte: X 2026. Salva pra revisar.',
  'legenda sobrevive ao link do card até o editor');
const norm = S.normalizeSpec('carrossel', dec);
ok(norm.ok && norm.spec.legenda === dec.legenda, 'normalização preserva a legenda');

// ---- publishCaption usa spec.legenda (mock das dependências)
const capBox = {};
new Function('sandbox',
  'const fixHandle = () => {}; const XTs = () => ({ viviomed: { meta: { handle: "@vivio.med" } } });\n' +
  extract('publishCaption') + '\nsandbox.cap = publishCaption;')(capBox);
ok(capBox.cap({ legenda: 'Minha legenda\n\nFonte: X 2026', tema: 'viviomed' }) ===
   'Minha legenda\n\nFonte: X 2026', 'publish usa spec.legenda completa');
ok(!/@webdiet/.test(capBox.cap({ legenda: 'Segue @webdiet.com.br #webdiet', tema: 'viviomed' })),
  'legenda VivioMed sem @webdiet/#webdiet');
ok(capBox.cap({ capa: { headline: 'Manchete *forte*', sub: 'Sub' }, handle: '@vivio.med' }) ===
   'Manchete forte\nSub\n@vivio.med', 'sem legenda, fallback manchete+sub+arroba');
ok(/sem legenda completa\.\\n\\nPublicar só com a manchete/.test(ui),
  'publicar sem legenda confirma antes, não publica mudo');

const html = fs.readFileSync(__dirname + '/../chat-local.html', 'utf8');
ok(/Abrir no app e aprovar/.test(html) && /buildPostLink\(atual, S, '\.\/'\)/.test(html),
  'card do Ême abre a peça no editor');
ok(/Peça sem legenda: o Publicar no app vai confirmar/.test(html),
  'card avisa quando a peça vem sem legenda');

console.log('publicar.test.js:', n, 'verificações ok');
