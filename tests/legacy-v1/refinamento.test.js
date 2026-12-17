// Refinamento estético IMPECÁVEL (auditoria 2026-12-06, dois carrosséis ao vivo):
// 1. vazio vertical nos slides de texto (35–40% da lâmina vazia embaixo);
// 2. faixa de foto do slide 2 com corte inseguro (corta o topo da cabeça; ou some com aviso);
// 3. slide de dados: destaque mais curto que as outras barras + vírgula do número gigante
//    sobrepondo o rótulo; 4. paleta partida (lima/grafite na capa, creme+petróleo+coral no miolo);
// 5. foto de capa genérica/desencontrada e crédito CC BY ausente na capa.
// Carrega o gerador.js de verdade num vm com canvas 2d falso (registra os desenhos) e
// uma grade de saliência sintética. Fixtures: os dois carrosséis do Victor (creatina e
// potássio), reconstruídos da auditoria ao vivo.
//   node tests/refinamento.test.js
const assert = require('assert');
const fs = require('node:fs');
const vm = require('node:vm');
const SRC = fs.readFileSync(__dirname + '/../gerador.js', 'utf8');
let n = 0; const ok = (c, m) => { assert(c, m); n++; };

// ------------------------------------------------------------ canvas 2d falso (registra)
class FakeCtx {
  constructor(canvas) {
    this.canvas = canvas; this.calls = [];
    this._tx = 0; this._ty = 0; this._sx = 1; this._sy = 1; this._stack = [];
    this.font = '400 30px "DM Sans"'; this.fillStyle = '#000'; this.strokeStyle = '#000';
    this.textAlign = 'left'; this.textBaseline = 'alphabetic'; this.globalAlpha = 1;
    this.shadowColor = 'rgba(0,0,0,0)'; this.shadowBlur = 0; this.shadowOffsetY = 0; this.lineWidth = 1;
    this.imageSmoothingQuality = 'high'; this._ls = '0px';
  }
  save() { this._stack.push([this._tx, this._ty, this._sx, this._sy]); }
  restore() { const s = this._stack.pop(); if (s) [this._tx, this._ty, this._sx, this._sy] = s; }
  translate(x, y) { this._tx += x * this._sx; this._ty += y * this._sy; }
  scale(x, y) { this._sx *= x; this._sy *= (y === undefined ? x : y); }
  setTransform() { this._tx = 0; this._ty = 0; this._sx = 1; this._sy = 1; }
  beginPath() {} moveTo() {} lineTo() {} arc() {} ellipse() {} closePath() {}
  arcTo() {} stroke() {} fill() {} fillRect(x, y, w, h) { this.calls.push({ op: 'fillRect', x, y, w, h }); }
  clearRect() {} drawImage() {} clip() {} setLineDash() {}
  createLinearGradient() { return { addColorStop() {} }; }
  createRadialGradient() { return { addColorStop() {} }; }
  measureText(text) {
    const m = /(\d+(?:\.\d+)?)px/.exec(this.font || '');
    const size = m ? +m[1] : 30;
    return { width: (text || '').length * size * 0.5, actualBoundingBoxLeft: 0, actualBoundingBoxRight: (text || '').length * size * 0.5 };
  }
  fillText(text, x, y) { this.calls.push({ op: 'text', text: String(text), x: this._tx + x * this._sx, y: this._ty + y * this._sy, font: this.font, k: this._sx }); }
  strokeText() {}
  getImageData(x, y, w, h) {
    // padrão sintético: sujeito (mancha) centrado em (0.50, 0.42), cabeça no topo ~0.10
    const data = new Uint8ClampedArray(w * h * 4);
    const W = this.canvas.width, H = this.canvas.height;
    for (let py = 0; py < h; py++) for (let px = 0; px < w; px++) {
      const fx = (x + px + 0.5) / W, fy = (y + py + 0.5) / H;
      const dx = (fx - 0.5) / 0.20, dy = (fy - 0.42) / 0.32;
      const inside = dx * dx + dy * dy < 1, v = inside ? 200 : 90;
      const i = (py * w + px) * 4;
      data[i] = v; data[i + 1] = inside ? 60 : 90; data[i + 2] = inside ? 60 : 90; data[i + 3] = 255;
    }
    return { data, width: w, height: h };
  }
  set letterSpacing(v) { this._ls = v; }
  get letterSpacing() { return this._ls; }
}
class FakeCanvas {
  constructor() { this.width = 0; this.height = 0; this._ctx = null; }
  getContext() { if (!this._ctx) this._ctx = new FakeCtx(this); return this._ctx; }
  toDataURL() { return 'data:image/png;base64,'; }
}
class FakeImage {
  constructor() { this._src = ''; this.naturalWidth = 0; this.naturalHeight = 0; this.width = 0; this.height = 0; this.onload = null; this.onerror = null; }
  set src(v) { this._src = v; if (this.onerror) this.onerror(new Error('fake')); }
  get src() { return this._src; }
}
const sb = {
  console, setTimeout, clearTimeout, Promise,
  document: {
    createElement(tag) { if (tag === 'canvas') return new FakeCanvas(); return { style: {}, getContext: () => new FakeCtx({ width: 0, height: 0 }) }; },
    fonts: { load: async () => {}, check: () => true, ready: Promise.resolve() },
  },
  Image: FakeImage,
};
vm.createContext(sb);
vm.runInContext(SRC, sb, { filename: 'gerador.js' });
const WD = sb.WD;
const K = WD.kit;
ok(WD && WD.VERSION === 'v1.10', 'gerador.js carrega no vm e expõe WD v1.10');
ok(K && typeof K.barLayout === 'function', 'kit exporta barLayout');
ok(typeof K.descenderClearance === 'function', 'kit exporta descenderClearance');
ok(typeof K.salientBox === 'function', 'kit exporta salientBox');
ok(typeof K.bandCrop === 'function', 'kit exporta bandCrop');
ok(typeof K.textPlan === 'function', 'kit exporta textPlan');

// ------------------------------------------------------------ fixtures (carrosséis do Victor)
const FOTO = { naturalWidth: 1920, naturalHeight: 1280, width: 1920, height: 1280 };
const CREATINA = {
  estilo: 'ofit', layout: 'sobre', swatch: 'grafite', miolo: 'claro', formato: 'post', textoModo: 'auto',
  handle: '@webdiet.com.br', credito: 'Foto: Shixart1985 / Wikimedia Commons, CC BY 2.0',
  foto: 'https://thumb.wikimedia.org/wikipedia/commons/thumb/7/75/Woman_lifting_dumbbells_in_a_modern_gym_during_a_workout_session_focused_on_strength_training_and_fitness.jpg/1920px-Woman_lifting_dumbbells_in_a_modern_gym_during_a_workout_session_focused_on_strength_training_and_fitness.jpg',
  capa: { tag: 'Estudo · Front. Nutr. 2026', headline: 'Creatina + treino em idosos: ganho *modesto* de força', sub: 'Meta-análise de 11 ensaios randomizados com adultos de 60 anos ou mais', rodape: 'Arraste para o lado' },
  slides: [
    { tipo: 'texto', tag: 'O achado', titulo: 'Creatina somada ao treino melhora a *força*, de leve', corpo: 'Onze ensaios randomizados compararam treino de força com creatina contra treino de força sozinho (ou com placebo) em adultos de 60 anos ou mais.\n\nA força aumentou um pouco mais com creatina: *g = 0,31* (IC 95% 0,18 a 0,45), com certeza da evidência moderada (GRADE).', foto: true },
    { tipo: 'dado', tag: 'Os números', numero: '0,31', rotulo: 'tamanho de efeito (g) na força a favor da creatina', barras: [{ rotulo: 'Força · moderada', valor: 0.31, texto: 'g 0,31', destaque: true }, { rotulo: 'Massa · baixa', valor: 0.35, texto: 'g 0,35' }, { rotulo: 'Função · muito baixa', valor: 0.47, texto: 'g 0,47' }], corpo: 'Só a força teve IC que exclui zero. Massa: IC 95% −0,09 a 0,78. Função: −0,08 a 1,03; P = 0,086.' },
    { tipo: 'texto', tag: 'Massa e função', titulo: 'Massa muscular e função: *sem conclusão*', corpo: 'Os efeitos em massa muscular (g = 0,35) e em função física (g = 0,47) não foram estatisticamente significativos, com certeza da evidência baixa e muito baixa.\n\nDose, fase de carga, duração, frequência e intensidade do treino, sexo e local do teste não explicaram a variação do efeito.', foto: false },
    { tipo: 'lista', tag: 'Na prática', titulo: 'O que levar pro *consultório*', itens: ['Em idosos saudáveis, creatina é adjuvante do treino de força, não substituto.', 'Espere ganho modesto de força. Para massa e função, a evidência é incerta.', 'Dose e fase de carga não mudaram o efeito nesta análise.', 'Não extrapole para idosos frágeis, sarcopênicos ou com limitação funcional.'] },
    { tipo: 'fonte', tag: 'Fonte e limites', titulo: 'De onde vem *isso*', citacao: 'Yao L, Yang Q, Gao J. Effects of resistance training combined with creatine supplementation on muscle strength, physical function, and muscle mass in older adults: a systematic review and three-level meta-analysis. Frontiers in Nutrition, ago. 2026. doi:10.3389/fnut.2026.1919884', limites: ['Efeito pequeno na força; ICs amplos para massa e função.', 'Certeza baixa a muito baixa (GRADE) para massa e função.', 'Sem dados em idosos frágeis ou sarcopênicos.', 'Os autores pedem ensaios maiores e melhor relatados nesses grupos.'], cta: 'Salve e envie pra um colega' },
  ],
};
const POTASSIO = {
  estilo: 'ofit', layout: 'sobre', swatch: 'grafite', miolo: 'claro', formato: 'post', textoModo: 'auto',
  handle: '@viviomed', credito: 'Foto: Shixart1985 / Wikimedia Commons, CC BY 2.0',
  foto: 'https://thumb.wikimedia.org/wikipedia/commons/thumb/c/cc/A_female_doctor_who_measures_her_own_blood_pressure_with_a_digital_device.jpg/1920px-A_female_doctor_who_measures_her_own_blood_pressure_with_a_digital_device.jpg',
  capa: { tag: 'Estudo · JAHA 2026', headline: 'Potássio oral reduz a *pressão* no consultório, e menos nas 24 horas', sub: 'Meta-análise de 19 ensaios randomizados (803 adultos com hipertensão primária sem tratamento)', rodape: 'Arraste para o lado' },
  slides: [
    { tipo: 'texto', tag: 'O achado', titulo: 'Potássio oral baixou a PA *clínica* em hipertensos sem tratamento', corpo: 'Foram 19 ensaios (803 participantes; 14 cruzados e 5 paralelos) com adultos com hipertensão primária sem tratamento. O potássio oral foi comparado com placebo, cloreto de sódio ou nenhum tratamento.\n\nA duração mediana foi de *4 semanas*.', foto: true },
    { tipo: 'dado', tag: 'Os números', numero: '−5,3', rotulo: 'mmHg na sistólica de consultório com potássio oral', barras: [{ rotulo: 'PAS consultório', valor: 5.3, texto: '−5,3 mmHg', destaque: true }, { rotulo: 'PAD consultório', valor: 4.5, texto: '−4,5 mmHg' }, { rotulo: 'PAS 24 h (MAPA)', valor: 2.8, texto: '−2,8 mmHg' }, { rotulo: 'PAD 24 h (MAPA)', valor: 3.2, texto: '−3,2 mmHg' }], corpo: 'Diferença média entre grupos ao fim do tratamento, com IC 95%: consultório PAS 4,4 a 6,3 e PAD 3,9 a 5,1; MAPA de 24 h PAS 1,3 a 4,3 e PAD 2,2 a 4,2.' },
    { tipo: 'texto', tag: 'Intervalos e segurança', titulo: 'Efeito menor na MAPA e mais *eventos adversos*', corpo: 'Diferença média entre grupos ao fim do tratamento, com IC 95%: consultório PAS 4,4 a 6,3 e PAD 3,9 a 5,1; MAPA de 24 h PAS 1,3 a 4,3 e PAD 2,2 a 4,2.\n\nEventos adversos foram mais frequentes com potássio: *12,8% contra 3,2%*. Retiradas do estudo, inclusive por eventos adversos, foram incomuns.', foto: false },
    { tipo: 'lista', tag: 'Na prática', titulo: 'O que levar pro *consultório*', itens: ['Em hipertensos sem tratamento, o potássio reduz a PA de consultório de forma modesta.', 'Na MAPA de 24 h a queda foi menor: pese isso ao estimar o benefício.', 'Eventos adversos foram mais comuns (12,8% vs 3,2%): avalie a tolerância.', 'Seguimento curto (mediana de 4 semanas) pede cautela na interpretação.'] },
    { tipo: 'fonte', tag: 'Fonte e limites', titulo: 'De onde vem *isso*', citacao: 'Ravichagua Ashiyama J, Medina FA, Loza C et al. Oral Potassium Supplementation Lowers Clinic Blood Pressure in Untreated Primary Hypertension—Systematic Review and Meta-Analysis of Randomized Trials. Journal of the American Heart Association, nov/2026. doi:10.1161/jaha.125.048590', limites: ['Heterogeneidade substancial entre os ensaios.', 'Seguimento curto: mediana de 4 semanas.', 'Dados de MAPA e de segurança limitados.', 'Apenas hipertensão primária sem tratamento.'], cta: 'Salve e envie pra um colega' },
  ],
};

// grade de saliência sintética: mancha retangular (cabeça em `top`, centro em `cy`)
function fakeSal({ left = 0.35, right = 0.65, top = 0.10, bottom = 0.75, cx = 0.5, cy = 0.42, gw = 64, gh = 48, edge = 0 } = {}) {
  const S = new Float32Array(gw * gh);
  for (let y = 0; y < gh; y++) for (let x = 0; x < gw; x++) {
    const fx = (x + 0.5) / gw, fy = (y + 0.5) / gh;
    let v = 0.05;
    if (fx >= left && fx <= right && fy >= top && fy <= bottom) v = 0.9;
    if (edge && (fx < 0.10 || fx > 0.90) && fy > 0.2 && fy < 0.8) v = Math.max(v, edge);
    S[y * gw + x] = v;
  }
  return { gw, gh, S, cx, cy };
}

// ------------------------------------------------------------ 3. slides de dados: barras + vírgula
const W = 1080, wBar = W - 2 * Math.round(W * 0.068);
const barH = Math.round(W * 0.04);
const cr = K.barLayout(CREATINA.slides[1].barras, wBar, barH);
ok(Math.abs(cr[0].width / wBar - 0.31 / 0.47) < 0.01, 'creatina: barra 0,31 tem 66% da largura (proporcional, escala no máximo 0,47)');
ok(Math.abs(cr[1].width / wBar - 0.35 / 0.47) < 0.01, 'creatina: barra 0,35 tem 74% da largura');
ok(Math.abs(cr[2].width / wBar - 0.47 / 0.47) < 0.01, 'creatina: barra 0,47 tem 100% da largura');
const area = (b) => b.width * b.height;
ok(area(cr[0]) > area(cr[1]) && area(cr[0]) > area(cr[2]), 'creatina: a barra em destaque NÃO parece a menor (maior peso visual, sem falsificar o comprimento)');
ok(cr[1].height < barH && cr[2].height < barH && cr[0].height === barH, 'creatina: barras sem destaque viram trilho fino; o destaque fica em altura cheia');
const po = K.barLayout(POTASSIO.slides[1].barras, wBar, barH);
ok(po.every((b) => b.height === barH), 'potássio: destaque é o maior — todas as barras mantêm a altura (slide modelo intacto)');
ok(po[0].width > po[1].width && po[0].width > po[2].width && po[0].width > po[3].width, 'potássio: destaque é também a mais longa (hierarquia coerente)');
ok(Math.abs(po[0].width / wBar - 1) < 0.01 && Math.abs(po[2].width / wBar - 2.8 / 5.3) < 0.01, 'potássio: barras proporcionais ancoradas no máximo');
const zero = K.barLayout([{ rotulo: 'A', valor: 0, texto: '0' }, { rotulo: 'B', valor: 1, texto: '1', destaque: true }], wBar, barH);
ok(zero[0].width >= 4 && zero[0].width <= 12, 'barras: valor zero vira um filete mínimo (sem piso de altura cheia distorcendo)');
ok(K.barLayout([], wBar, barH).length === 0, 'barras: lista vazia não quebra');

const gapRotulo = Math.round(1350 * 0.026);
ok(K.bigNumberSize('0,31', W) === Math.round(W * 0.24), 'número: com vírgula o corpo encolhe para 0,24×W (' + K.bigNumberSize('0,31', W) + 'px)');
ok(K.bigNumberSize('5', W) === Math.round(W * 0.3), 'número: sem vírgula o corpo fica em 0,3×W');
ok(K.bigNumberSize('−12,5 kg', W) === Math.round(W * 0.17), 'número: longo com vírgula vai para 0,17×W');
const numSize = K.bigNumberSize('0,31', W);
const folga = K.descenderClearance('0,31', numSize, gapRotulo);
ok(folga > 0 && gapRotulo + folga >= numSize * 0.25 + 10, 'vírgula: gap + folga (' + Math.round(gapRotulo + folga) + 'px) cobre a descida da vírgula (' + Math.round(numSize * 0.25) + 'px) com 10px de respiro');
ok(K.descenderClearance('5', numSize, gapRotulo) === 0, 'vírgula: número sem descendente não ganha folga');
ok(K.descenderClearance('−5,3', numSize, gapRotulo) > 0, 'vírgula: "−5,3" também ganha folga');

// ------------------------------------------------------------ 2. faixa de foto: corte seguro
const salCentro = fakeSal({});
const box = K.salientBox(salCentro);
ok(box && Math.abs(box.top - 0.10) < 0.03 && Math.abs(box.cy - 0.42) < 0.03, 'salientBox: acha a cabeça (topo ~0,10) e o centro (~0,42)');
ok(K.salientBox({ gw: 4, gh: 4, S: new Float32Array(16).fill(0.05), cx: 0.5, cy: 0.5 }) === null, 'salientBox: sem sujeito, devolve null');
const band = K.bandCrop(salCentro, 1920, 1280, 934, 300);
ok(band && band.sy <= box.top * 1280 + 1, 'faixa: o corte inclui o topo da cabeça (nunca corta a cabeça)');
ok(band && band.sy + band.sh >= salCentro.cy * 1280, 'faixa: o corte inclui o centro do sujeito');
ok(band && Math.abs((band.sx + band.sw / 2) - salCentro.cx * 1920) < 60, 'faixa: sujeito centralizado na horizontal');
const bandCurta = K.bandCrop(fakeSal({ top: 0.05, bottom: 0.95, cy: 0.55 }), 1920, 1280, 934, 220);
ok(bandCurta && bandCurta.sy <= 0.05 * 1280 + 1, 'faixa: sujeito alto numa faixa curta ainda vira faixa — com a cabeça incluída (cabeça e ombros, não o corpo inteiro)');
const bandAlta = K.bandCrop(fakeSal({ top: 0.0, bottom: 1.0, cy: 0.5 }), 1080, 1920, 934, 250);
ok(bandAlta === null, 'faixa: foto alta com sujeito de corpo inteiro numa faixa curta → null (o slide reflui, sem faixa ruim)');
const bandBorda = K.bandCrop(fakeSal({ edge: 0.9 }), 1920, 1280, 934, 300);
ok(bandBorda === null, 'faixa: segunda pessoa na borda → null (a faixa não pode excluir quem está na borda)');
const bandFotoAlta = K.bandCrop(salCentro, 1080, 1350, 934, 300);
ok(bandFotoAlta && bandFotoAlta.sy <= box.top * 1350 + 1, 'faixa: foto alta também respeita o topo da cabeça');

// ------------------------------------------------------------ 1. distribuição vertical do slide de texto
const plan0 = K.textPlan(0, 1350);
ok(plan0.titleK === 1 && plan0.bodyK === 1 && plan0.gapTag === 0 && plan0.gapTitle === 0 && plan0.gapPara === 0, 'textPlan: sem folga, nada muda');
const planLivre = K.textPlan(600, 1350);
ok(planLivre.titleK > 1 && planLivre.titleK <= 1.18, 'textPlan: título cresce até 1,18 (folga grande)');
ok(planLivre.bodyK > 1 && planLivre.bodyK <= 1.12, 'textPlan: corpo cresce até 1,12');
ok(planLivre.gapTag > 0 && planLivre.gapTag <= 1350 * 0.02 + 0.01, 'textPlan: respiro após a etiqueta, com teto');
ok(planLivre.gapTitle > 0 && planLivre.gapTitle <= 1350 * 0.05 + 0.01, 'textPlan: respiro após o título, com teto');
ok(planLivre.gapPara > 0 && planLivre.gapPara <= 1350 * 0.02 + 0.01, 'textPlan: respiro entre parágrafos, com teto');
const planPouco = K.textPlan(100, 1350);
ok(planPouco.titleK > 1 && planPouco.titleK < planLivre.titleK, 'textPlan: folga pequena cresce menos (proporcional)');

// ------------------------------------------------------------ 4. paleta: um sistema só
const SW = WD.SW;
ok(SW.claro.bg === '#F4EFE6' && SW.claro.text === '#1E2423', 'paleta: miolo claro é papel #F4EFE6 com tinta grafite (não mais pêssego+petróleo)');
ok(SW.claro.accent === '#DBE826' && SW.claro.emphasis === 'chip', 'paleta: acento do miolo claro é lima (chip sobre o papel)');
ok(SW.claro.data === '#E4482B' && SW.grafite.data === '#E4482B', 'paleta: coral é a cor de dados em todos os swatches');
ok(SW.claro.pillBg === '#343839' && SW.claro.pillFg === '#DBE826', 'paleta: pílula do miolo é grafite com lima (mesma marca da capa)');
ok(WD.SW.claro.logo === '#1E2423', 'paleta: logo do miolo claro é grafite');
const lum = (h) => { const n = parseInt(h.slice(1), 16); const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(n >> 16) + 0.7152 * f((n >> 8) & 255) + 0.0722 * f(n & 255); };
const ratio = (a, b) => (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
ok(ratio(lum('#E4482B'), lum('#F4EFE6')) >= 3, 'paleta: coral sobre o papel claro passa em 3:1 (número e barras legíveis)');

// ------------------------------------------------------------ render de verdade (vm + canvas falso)
const H = 1350, footY = H - Math.round(H * 0.066), bottomLimit = footY - Math.round(H * 0.05);
function textsOf(canvas) { return canvas.getContext('2d').calls.filter((c) => c.op === 'text'); }
// só o bloco de conteúdo (fora o @handle/contador do topo e o rodapé)
function contentTexts(canvas) { return textsOf(canvas).filter((t) => t.y > H * 0.10 && t.y < bottomLimit); }
function slideInfo(out, i) { return out[i].info; }

(async () => {
  for (const [nome, spec] of [['creatina', CREATINA], ['potássio', POTASSIO]]) {
    const out = await WD.renderAll(JSON.parse(JSON.stringify(spec)), FOTO);
    ok(out.length === 6, nome + ': renderiza capa + 5 slides');
    ok(!out.some((o) => o.info && o.info.aviso && /foto/.test(o.info.aviso)), nome + ': nenhum aviso de foto (a faixa que não cabe some sem aviso)');
    // o slide de dados do potássio já vinha com o corpo que não cabe (capacidade pré-existente);
    // só o aviso de capacidade é aceitável — nada mais
    const avisos = out.filter((o) => o.info && o.info.aviso).map((o) => o.info.aviso);
    ok(avisos.every((a) => /corpo não coube/.test(a)), nome + ': avisos só de capacidade, se houver (' + avisos.join('; ') + ')');
    if (nome === 'creatina') ok(avisos.length === 0, 'creatina: nenhum aviso');
    if (nome === 'potássio') ok(avisos.length === 1 && /corpo não coube/.test(avisos[0]), 'potássio: só o aviso de capacidade pré-existente no slide de dados');
    ok(!out.some((o) => o.info && o.info.overflow), nome + ': nenhum vazamento');
    // slide de dados (índice 2): a vírgula do número não encosta no rótulo
    const dado = out[2], txts = textsOf(dado.canvas);
    const num = txts.find((t) => t.text === '0,31' || t.text === '−5,3');
    const rot = txts.find((t) => /tamanho|mmHg/.test(t.text)); // primeira palavra da 1ª linha do rótulo (cada palavra é um fillText)
    if (num && rot) {
      const sizeNum = parseInt((num.font.match(/(\d+)px/) || [])[1] || '0', 10) * (num.k || 1);
      const capRotulo = Math.round(W * 0.056) * 0.72;
      const virgulaFundo = num.y + sizeNum * 0.25; // a vírgula desce ~25% do tamanho abaixo da base
      const rotuloTopo = rot.y - capRotulo;
      ok(rotuloTopo - virgulaFundo >= 8, nome + ': vírgula do número não encosta no rótulo (folga ' + Math.round(rotuloTopo - virgulaFundo) + 'px)');
    } else ok(false, nome + ': número e rótulo do slide de dados encontrados no desenho');
    // slide de texto sem foto (índice 3): conteúdo distribuído, sem 35–40% vazio embaixo
    const texto = out[3], tt = contentTexts(texto.canvas);
    const ys = tt.map((t) => t.y);
    const topo = Math.min(...ys), base = Math.max(...ys);
    const vazioTopo = topo - Math.round(H * 0.125), vazioBase = bottomLimit - base;
    ok(vazioBase < H * 0.20, nome + ': slide de texto sem foto não deixa 35–40% vazio embaixo (vazio ' + Math.round(vazioBase) + 'px)');
    ok(Math.abs(vazioBase - vazioTopo) < H * 0.12, nome + ': slide de texto equilibrado (topo ' + Math.round(vazioTopo) + 'px × base ' + Math.round(vazioBase) + 'px)');
  }
  // crédito na capa: com creditoNaArte, o crédito CC BY aparece na capa; sem ele, não
  const comCred = JSON.parse(JSON.stringify(CREATINA)); comCred.creditoNaArte = true;
  const outCred = await WD.renderAll(comCred, FOTO);
  ok(textsOf(outCred[0].canvas).some((t) => /Shixart1985/.test(t.text)), 'crédito: com creditoNaArte, o crédito CC BY aparece na capa');
  const semCred = await WD.renderAll(JSON.parse(JSON.stringify(CREATINA)), FOTO);
  ok(!textsOf(semCred[0].canvas).some((t) => /Shixart1985/.test(t.text)), 'crédito: sem creditoNaArte, a capa não mostra o crédito');
  // slide de texto sintético e curto, sem foto: o "antes" deixava ~44% vazio embaixo
  const curto = { estilo: 'ofit', layout: 'sobre', swatch: 'grafite', miolo: 'claro', formato: 'post', capa: { headline: 'x' }, slides: [{ tipo: 'texto', tag: 'O achado', titulo: 'Título curto', corpo: 'Um parágrafo curto.', foto: false }] };
  const outC = await WD.renderAll(curto, FOTO);
  const tt = contentTexts(outC[1].canvas);
  const ys = tt.map((t) => t.y), topo = Math.min(...ys), base = Math.max(...ys);
  const vazioTopo = topo - Math.round(H * 0.125), vazioBase = bottomLimit - base;
  ok(!outC[1].info.aviso, 'slide curto: sem aviso');
  ok(vazioBase < H * 0.30, 'slide curto: o vazio embaixo cai de ~44% para ' + Math.round(vazioBase / H * 100) + '%');
  ok(Math.abs(vazioBase - vazioTopo) < H * 0.12, 'slide curto: vazio equilibrado (topo ' + Math.round(vazioTopo) + 'px × base ' + Math.round(vazioBase) + 'px)');
  ok(vazioTopo > 40, 'slide curto: o bloco desce (não fica grudado no topo)');
  console.log(`refinamento tests OK (${n} checks)`);
})().catch((e) => { console.error('FALHOU:', e.message); process.exit(1); });
