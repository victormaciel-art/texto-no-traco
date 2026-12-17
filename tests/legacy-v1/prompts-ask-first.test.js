// v1.7: os prompts da tela Conectar perguntam o FORMATO antes de gerar; o tema é
// VivioMed, sempre — só outro tema se o Victor pedir. O TEST ("Teste agora") e o
// MUSE_B (plano B) não podem assumir carrossel: foi assim que saiu o carrossel de
// creatina em WebDiet sem o Victor escolher.
// node tests/prompts-ask-first.test.js
const assert = require('assert');
const fs = require('node:fs');
const vm = require('node:vm');
const SRC = fs.readFileSync(__dirname + '/../gerador-ui.js', 'utf8');
let n = 0; const ok = (c, m) => { assert(c, m); n++; };

// Extrai as duas constantes do código-fonte e avalia só elas (são literais de string).
const start = SRC.indexOf('const TEST = ');
const endMarker = "Artigo:';";
const end = SRC.indexOf(endMarker, start);
assert(start >= 0 && end > start, 'TEST/MUSE_B não encontrados em gerador-ui.js');
const [TEST, MUSE_B] = vm.runInNewContext(SRC.slice(start, end + endMarker.length) + '\n[TEST, MUSE_B];', {});

for (const [nome, p] of [['TEST', TEST], ['MUSE_B', MUSE_B]]) {
  ok(p.includes('me pergunte'), nome + ': pede para perguntar antes de gerar');
  ok(p.includes('VivioMed, sempre'), nome + ': tema é VivioMed, sempre');
  ok(!p.includes('qual tema — WebDiet ou VivioMed'), nome + ': não pergunta o tema');
  ok(p.includes('não pergunte as regras da marca'), nome + ': VivioMed não pergunta regras da marca');
  ok(p.includes('sem @webdiet.com.br nem #webdiet'), nome + ': VivioMed sem marcas WebDiet');
  ok(p.includes('carrossel'), nome + ': oferece carrossel');
  ok(p.includes('post com cartão'), nome + ': oferece post com cartão');
  ok(p.includes('texto no traço'), nome + ': oferece texto no traço');
  ok(/só depois da minha resposta/i.test(p), nome + ': só gera depois da resposta');
  ok(p.includes('Sobre a foto') && p.includes('Cartão') && p.includes('Faixa') && p.includes('Tipográfico'), nome + ': pergunta o layout (Sobre a foto, Cartão, Faixa, Tipográfico)');
  ok(p.includes('Grafite') && p.includes('Lima') && p.includes('Verde') && p.includes('Claro'), nome + ': pergunta a variante (Grafite, Lima, Verde, Claro)');
  ok(p.includes('Post 1080') && p.includes('Story 1080'), nome + ': pergunta o formato (Post, Story)');
  ok(/varie a cada post/i.test(p), nome + ': manda variar o visual quando ele não escolher');
  ok(p.includes('nunca o mesmo tipo duas vezes seguidas'), nome + ': intercala o tipo — nunca o mesmo duas vezes seguidas');
  ok(p.includes('carrossel → cartão → texto → carrossel'), nome + ': rotação carrossel → cartão → texto → carrossel');
  // Refinamento estético: as mesmas regras do guia de estilo e do renderizador
  ok(p.includes('combinar com a população do estudo'), nome + ': foto coerente com a população do estudo');
  ok(p.includes('rosto visível') && p.includes('segunda pessoa na borda'), nome + ': foto com sujeito no quadro e sem segunda pessoa na borda');
  ok(p.includes('crédito CC BY') && /na capa/.test(p), nome + ': crédito CC BY também na capa');
  ok(p.includes('barras são proporcionais') && p.includes('destaque é por cor'), nome + ': slide de dados com barras proporcionais e destaque por cor');
  ok(p.includes('caber nos limites') && p.includes('sem deixar a metade de baixo vazia'), nome + ': texto dentro da capacidade e slide sem vazio embaixo');
}

// Os três JSONs de exemplo do MUSE_B são válidos e carregam o tema.
const car = JSON.parse(MUSE_B.match(/CARROSSEL:\n(\{[\s\S]*?\})\n\nCARTÃO/)[1]);
const cartao = JSON.parse(MUSE_B.match(/CARTÃO \(só a capa, sem slides\):\n(\{[\s\S]*?\})\n\nTEXTO NO TRAÇO/)[1]);
const texto = JSON.parse(MUSE_B.match(/TEXTO NO TRAÇO \(uma frase curta com o achado do artigo, sem números inventados\):\n(\{[\s\S]*?\})\n\nArtigo:/)[1]);
ok(car.tipo === 'carrossel' && car.tema === 'viviomed' && Array.isArray(car.slides) && car.slides.length === 4, 'exemplo carrossel: tipo + tema viviomed + 4 slides');
ok(cartao.tipo === 'cartao' && cartao.tema === 'viviomed' && cartao.layout === 'cartao' && !cartao.slides, 'exemplo cartão: tipo + tema viviomed + layout cartao, sem slides');
ok(texto.tipo === 'texto' && texto.theme === 'viviomed' && typeof texto.text === 'string' && texto.mode === 'block', 'exemplo texto: tipo + theme viviomed + frase em bloco');
ok(MUSE_B.includes('"tema" ou "theme"'), 'MUSE_B: diz para usar viviomed no campo tema/theme');
ok(TEST.includes('use o conector WebDiet'), 'TEST: "use o conector WebDiet" (o servidor, não o tema)');
ok(!MUSE_B.includes('científico da WebDiet'), 'MUSE_B: não apresenta a WebDiet como única marca');
ok(MUSE_B.includes('editor de posts científicos'), 'MUSE_B: abertura neutra quanto à marca');

console.log(`prompts-ask-first tests OK (${n} checks)`);
