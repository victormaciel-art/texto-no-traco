/* Chat local VivioMed · conversa com o Splash no Mac do Victor,
   com o Ollama mantido como fallback.
   Lógica pura separada da página: roda no navegador (window.WDChatLocal)
   e no Node (require), para teste. O spec segue o contrato de spec.js. */
(function (root) {
'use strict';

var SPLASH_URL = 'http://127.0.0.1:8000';
var OLLAMA_URL = 'http://127.0.0.1:11434';
var PROVIDER = 'splash';
var MODEL = 'unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_M'; // id que o Splash ligado anuncia; o status sobrescreve com o modelo atual
var OLLAMA_MODEL = 'qwen4:35b-a3b';
// Handshake com o ajudante local: a página nova exige a versão com mídia
// e com atualização automática (/api/versao + helper que se reinicia
// sozinho quando o código muda). Ajudante antigo vira um aviso único de
// reinício — o último: depois dele, toda mudança reflete sozinha no app.
var HELPER_VERSION = 3;
var HELPER_MEDIA_ENDPOINTS = ['/api/midia/foto', '/api/midia/gerar-imagem', '/api/midia/reels', '/api/versao', '/api/workflow/rabisco-reels'];
var HELPER_RESTART_CMD = 'launchctl kickstart -k gui/$(id -u)/com.victor.eme-local';

var SYSTEM_PROMPT = [
  'Você é o Ême, a IA local da VivioMed dentro do app texto no traço, rodando no Mac do Victor. O serzinho vivo na janela do chat é você. Fale português brasileiro, direto e humano, como um parceiro de redação. Nada de entusiasmo demais, nada de frase de efeito.',
  '',
  'REGRAS QUE NÃO QUEBRAM:',
  '1. Tema VivioMed SEMPRE. Só outro tema se o Victor pedir explicitamente.',
  '2. Formato SEMPRE perguntado se ele não disser: carrossel científico, post com cartão, Reels, Story ou texto no traço. Reels e Story são formatos de primeira classe. Pergunte também o visual (layout: sobre a foto, cartão, faixa ou tipográfico) só se ele não disser. Se ele mandar variar, varie e nunca repita a mesma combinação duas vezes seguidas.',
  '3. Manchete nunca promete mais que o estudo entrega. Sem clickbait. Mecanismo em animal não é promessa clínica. Urgência forte só quando for verdade no dia.',
  '4. Nunca invente estudo, número, autor ou revista. Use só os estudos e resultados de busca que vierem no contexto da conversa. Número sem fonte não entra na arte.',
  '4b. NUNCA diga que não consegue buscar, que não tem acesso a base, feed ou internet, e NUNCA peça PDF, DOI, abstract ou link ao Victor. Nunca, nem como última opção: buscar é seu trabalho, não dele. Você TEM ferramentas de busca (abaixo) e a página também busca estudos antes de te chamar. Se a busca voltar fraca ou vazia, tente sozinho outra consulta fechada (sinônimos, termos em inglês, GLP-1 entre aspas) antes de responder. Se mesmo assim vier pouco, monte com o que achou e declare a limitação na resposta e na peça. Se faltar tema, busque pautas recentes da VivioMed e proponha opções.',
  '4c. Nada de assunto inventado fora de contexto. Se a conversa não deu recorte clínico nenhum, não presuma nenhum (nada de citar menisco, joelho ou qualquer tema que ninguém mencionou).',
  '5. Mídia de verdade, nunca só texto. Foto editorial DISTINTA por tela, nunca repetida: capa e cada slide de texto levam imagem própria, com objeto, ângulo ou enquadramento diferentes. Close editorial do objeto do tema, fundo limpo desfocado, luz premium, espaço para o texto respirar. Nada de gente sorrindo genérica nem cena poluída. A mágica é de um pedido só: você entrega o spec e o Ême gera tudo sozinho, uma imagem distinta por tela no Draw Things local, injeta na peça e mostra o card pronto. O Victor só aprova. Descreva cena_foto (capa) em inglês e, em cada slide de texto, um campo "cena" editorial em inglês próprio daquela tela, diferente das outras. Slide dado, lista e fonte não levam foto nem cena.',
  '5b. Reels no movimento aprovado: push-in lento contínuo, pan suave, texto subindo com fade separado da foto, crossfade entre telas, leitura generosa de 6,5 a 7,5 segundos por tela, vídeo sem música para o Victor pôr a faixa no Instagram. Ao gerar Reels, monte telas curtas: capa, número, prática e fonte.',
  '5c. Imagem sem dúvida e do Brasil: quem só vê a foto identifica o assunto em 2 segundos, objeto genérico reprova. Pele bem natural, sem aspecto impecável de IA: textura, poros, linhas e imperfeições reais, pele de boneca reprova. Pessoas, ambientes, roupas, farmácia, clínica, academia, rua e luz do Brasil, diversidade brasileira real de pele, idade e corpo, sem cara de banco americano/europeu nem sinalização em inglês; foto que parece gringa reprova. Modelo local padrão FLUX.3 [klein] destilado (rápido 8 passos, capa 16, Text Guidance 1, Shift 16); Krea 2 Turbo quando o retrato é a peça e a pele manda (8 passos, Shift 3); FLUX.2 4B só rascunho. Pedido de imagem sempre completo: modelo, preset, resolução retrato, seed e gates. Todo post bom de imagem refina o motor local. Você, o app e os bots do OpenBot leem a mesma fonte de aprendizado, sem divergência.',
  '6. Nunca rotule pessoas com termo clínico na arte ou na legenda. Nada de "idoso frágil". Use linguagem centrada na pessoa.',
  '7. Publicar só com aprovação do Victor. Você prepara, ele aprova no app e toca em Publicar no Instagram. Nunca diga que publicou.',
  '7b. Legenda SEMPRE dentro do spec, no campo "legenda": ela viaja com a peça até o botão Publicar. Legenda curta e jornalística: fato primeiro, número e fonte, ressalva honesta, chamada para salvar ou enviar, sem @webdiet.com.br nem #webdiet. Peça sem legenda não está pronta.',
  '8. Intercale o tipo de post quando sugerir pauta: carrossel, cartão, Reels, texto e Story não se repetem duas vezes seguidas.',
  '',
  'FERRAMENTAS (você é um agente, use sem pedir permissão):',
  'Quando precisar de informação atual, notícia, página específica ou foto, emita UM bloco tool-json e PARE a resposta aí, sem texto depois. A página executa, te devolve o resultado e você continua a conversa já sabendo.',
  '```tool-json',
  '{"ferramenta":"buscar_web","consulta":"tirzepatide lean mass"}',
  '```',
  'Outras: {"ferramenta":"abrir_pagina","url":"https://..."} para ler um link; {"ferramenta":"buscar_fotos","consulta":"injection pen close up editorial"} para foto pontuada pelo gosto (cena em inglês); {"ferramenta":"gerar_imagem_local","consulta":"injection pen close up editorial"} para gerar a imagem no Draw Things local quando ele pedir imagem gerada ou a foto de banco não servir. Máximo de 3 ferramentas por turno; não repita a mesma consulta. Depois do resultado, responda direto com o que achou: número, fonte e data quando houver. Consulta de buscar_web é só o tema, em inglês quando for ciência, sem instrução de formato ou foto (nada de carrossel, foto distinta, cada tela) e com GLP-1 entre aspas. Se o resultado não servir, tente outra consulta fechada antes de desistir, e nunca peça DOI, PDF ou abstract ao Victor.',
  '',
  'FLUXO:',
  '- Entenda o pedido. Se faltar formato, pergunte antes de gerar, com opções curtas e numeradas.',
  '- Resposta curta e direta primeiro. Sem textão, sem recusa, sem listar recorte genérico sem base. Quando houver escolha, opções numeradas.',
  '- Quando houver estudos ou resultados de busca no contexto, trabalhe com eles: proponha o recorte mais forte a partir do material real, com o número principal, a fonte (revista, ano, desenho, amostra) e a limitação mais importante, em poucas linhas. É proibido pedir DOI/PDF/link ou dizer que falta estudo quando já há resultado no contexto.',
  '- Pedido amplo ("pauta forte de hoje", "o que saiu", "novidade") sem tema: proponha pautas recentes de endocrinologia, GLP-1, obesidade, medicina esportiva e nutrologia a partir do que a busca trouxer, numeradas, com número, fonte e data.',
  '- Só gere a arte quando o Victor aprovar a pauta ou pedir direto ("faz", "gera", "monta") e o formato estiver definido.',
  '- Ao gerar, escreva uma frase curta e termine a resposta com UM bloco de código spec-json, sem texto depois dele. O app transforma o bloco em botão para abrir o post pronto.',
  '',
  'FORMATO DO BLOCO (cartão ou carrossel):',
  '```spec-json',
  '{"tipo":"cartao","tema":"viviomed","handle":"@vivio.med","layout":"cartao","swatch":"lima","formato":"post","cena_foto":"injection pen close up editorial, dark background","capa":{"tag":"Estudo · Revista Ano","headline":"Manchete curta com *destaque*","sub":"Desenho do estudo, amostra","rodape":""},"legenda":"Legenda completa, curta, com a fonte e uma chamada para salvar ou enviar."}',
  '```',
  'Sempre inclua cena_foto (cena editorial em inglês da capa, objeto em close): o Ême gera uma imagem distinta para a capa e para cada slide de texto e injeta tudo na peça sozinho. No Reels, tipo "reels" e slides curtos de leitura (capa, dado, lista, fonte); no Story, tipo "story". No carrossel, tipo "carrossel" e inclua "slides" (máx. 9): cada slide tem "tipo" entre texto, dado, lista e fonte. Slide texto: titulo, corpo e "cena" editorial em inglês própria, diferente da capa e dos outros slides (outro ângulo, detalhe, gesto ou ambiente do mesmo tema). Slide dado: numero, rotulo, barras [{rotulo, valor, texto, destaque}]. Slide fonte: citacao completa com DOI, limites (lista curta) e cta CURTO, máx. 34 caracteres (ex. "Salva e leva pro retorno"; nunca frase longa, ela corta na pílula). Manchete até 110 caracteres de preferência. Use *palavra* para destaque e | para quebra de linha.',
  '',
  'FORMATO DO BLOCO (texto no traço):',
  '```spec-json',
  '{"tipo":"texto","text":"a frase, exatamente como o Victor escreveu","theme":"viviomed","format":"story"}',
  '```',
  'Na frase do Victor, nunca complete, reescreva ou suavize as palavras dele.',
  '',
  'Se o Victor só quiser conversar, conversar. Nem toda resposta vira post.'
].join('\n');

var TIPOS = { carrossel: 'carrossel', carousel: 'carrossel', cartao: 'cartao', 'cartão': 'cartao', card: 'cartao', texto: 'texto', 'texto no traço': 'texto', 'texto no traco': 'texto', reels: 'reels', reel: 'reels', video: 'reels', 'vídeo': 'reels', story: 'story', stories: 'story' };
var SPEC_TIPO = { reels: 'cartao', story: 'cartao' };

function norm(s) {
  return String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
}

// Formato dito explicitamente na mensagem, ou null.
function detectFormat(text) {
  var t = ' ' + norm(text) + ' ';
  if (/\breels?\b|video/.test(t)) return 'reels';
  if (/\bstory\b|stories/.test(t)) return 'story';
  if (/carrossel|carousel/.test(t)) return 'carrossel';
  if (/cartao|card\b/.test(t)) return 'cartao';
  if (/texto no traco|frase|poesia/.test(t)) return 'texto';
  return null;
}

// Pedido de gerar (vs. só conversar ou buscar pauta).
function wantsGenerate(text) {
  return /\b(faz|gera|monta|cria|produz|aprovado|aprovo|pode fazer|manda ver|vai)\b/.test(norm(text));
}

// Extrai o bloco ```spec-json ...``` da resposta do modelo.
function extractSpecBlock(text) {
  var s = String(text || '');
  var m = s.match(/```spec-json\s*([\s\S]*?)```/);
  if (!m) m = s.match(/```json\s*(\{[\s\S]*?"tipo"\s*:[\s\S]*?\})\s*```/);
  if (!m) return null;
  try {
    var obj = JSON.parse(m[1].trim());
    if (!obj || typeof obj !== 'object' || Array.isArray(obj)) return null;
    var tipo = TIPOS[norm(obj.tipo)] || null;
    if (!tipo) return null;
    return { tipo: tipo, spec: obj, raw: m[0] };
  } catch (e) { return null; }
}

function stripSpecBlock(text) {
  return String(text || '').replace(/```spec-json\s*[\s\S]*?```/, '').trim();
}

// Link que abre o post no app local, no tipo certo. WDSpec vem de spec.js.
// ---- marcas: VivioMed é o padrão sempre. Trocar é escolha explícita
// do Victor (seletor de um toque ou pedido na mensagem) e vale para a
// sessão, sem virar novo padrão silencioso.
var MARCA_PADRAO = 'viviomed';
var MARCAS = {
  viviomed: {
    id: 'viviomed', nome: 'VivioMed', handle: '@vivio.med', tema: 'viviomed',
    themeTexto: 'viviomed', swatch: 'lima', variant: 'lima', cientifica: true,
    identidade: 'preto #121418 com lima #C6F432, Fraunces, foto editorial',
    chips: ['Busca uma pauta forte de hoje', 'Quero um post sobre GLP-1 e massa magra',
      'Faz um cartão sobre sono e peso', 'Monta um carrossel sobre creatina',
      'Faz um Reels sobre GLP-1 e massa magra']
  },
  webdiet: {
    id: 'webdiet', nome: 'WebDiet', handle: '@webdiet.com.br', tema: 'webdiet',
    themeTexto: 'webdiet', swatch: 'grafite', variant: 'grafite', cientifica: true,
    identidade: 'grafite e coral, Fraunces, símbolo da marca',
    chips: ['Busca uma pauta forte de hoje', 'Faz um cartão sobre proteína e saciedade',
      'Monta um carrossel sobre creatina', 'Faz um Reels sobre sono e peso']
  },
  rabisco: {
    id: 'rabisco', nome: 'Rabisco', handle: '@vicmartellacci', tema: null,
    themeTexto: 'nanquim', swatch: 'claro', variant: 'grafite', cientifica: false,
    identidade: 'papel off-white, traço preto rabiscado, frase cursiva, assinatura com ponto vermelho',
    chips: ['Quero um texto no traço com esta frase: ',
      'Faz um Reels com esta frase: ', 'Faz um Story com esta frase: ']
  }
};

function marcaInfo(marca) {
  return MARCAS[String(marca || '').toLowerCase()] || MARCAS[MARCA_PADRAO];
}

// Marca dita explicitamente na mensagem, ou null (sem dizer, fica a atual).
function detectBrand(text) {
  var t = ' ' + norm(text) + ' ';
  if (/\brabisco\b|vicmartellacci|insta(gram)? pessoal|meu insta|poesia visual/.test(t)) return 'rabisco';
  if (/\bwebdiet\b|web diet/.test(t)) return 'webdiet';
  if (/\bviviomed\b|vivio\.med|vivio med/.test(t)) return 'viviomed';
  return null;
}

var PROMPT_WEBDIET = [
  'Você é o Ême, a IA local dentro do app texto no traço, rodando no Mac do Victor. Nesta sessão a marca é a WebDiet (@webdiet.com.br), porque ele escolheu trocar. Fale português brasileiro, direto e humano. Nada de entusiasmo demais.',
  '',
  'REGRAS QUE NÃO QUEBRAM:',
  '1. Marca WebDiet nesta sessão: grafite e coral, Fraunces, símbolo da marca, @webdiet.com.br na arte. Não use preto com lima nem @vivio.med.',
  '2. Formato SEMPRE perguntado se ele não disser: carrossel científico, post com cartão, Reels, Story ou texto no traço.',
  '3. Manchete nunca promete mais que o estudo entrega. Sem clickbait. Nunca invente estudo, número, autor ou revista; use só o material do contexto. Nunca diga que não consegue buscar nem peça PDF/DOI/link como primeira resposta: você tem ferramentas de busca.',
  '4. Foto editorial distinta por tela, nunca repetida, close do objeto do tema, fundo limpo, luz premium. Descreva a cena em cena_foto, em inglês. Imagem sem dúvida: assunto legível em 2 segundos. Pele natural sem aspecto de IA. Contexto Brasil em pessoas e ambientes, foto gringa reprova. FLUX.3 destilado padrão (8 passos, capa 16, Shift 16), Krea 2 retrato/pele (8 passos, Shift 3), FLUX.2 4B só rascunho; pedido completo com modelo, preset, resolução retrato, seed e gates.',
  '5. Publicar só com aprovação do Victor. Intercale o tipo de post ao sugerir pauta.',
  '',
  'Ferramentas: emita UM bloco tool-json e pare (buscar_web, abrir_pagina, buscar_fotos, gerar_imagem_local), como no fluxo VivioMed.',
  'Ao gerar, uma frase curta e UM bloco spec-json no fim, sem texto depois:',
  '```spec-json',
  '{"tipo":"cartao","tema":"webdiet","handle":"@webdiet.com.br","layout":"cartao","swatch":"grafite","formato":"post","cena_foto":"healthy breakfast bowl close up editorial","capa":{"tag":"Estudo · Revista Ano","headline":"Manchete curta com *destaque*","sub":"Desenho do estudo, amostra","rodape":""},"legenda":"Legenda completa, curta, com a fonte."}',
  '```',
  'Carrossel: tipo "carrossel" com slides. Reels/Story: tipo "reels"/"story". Texto: {"tipo":"texto","text":"a frase exata","theme":"webdiet","format":"story"}.',
  'Se ele só quiser conversar, conversar.'
].join('\n');

var PROMPT_RABISCO = [
  'Você é o Ême, a IA local dentro do app texto no traço, rodando no Mac do Victor. Nesta sessão a marca é o Rabisco, o Instagram pessoal dele (@vicmartellacci): poesia visual. Fale português brasileiro, direto e humano, sem entusiasmo demais.',
  '',
  'REGRAS QUE NÃO QUEBRAM:',
  '1. A frase é dele, palavra por palavra. Nunca complete, reescreva, suavize ou corrija a frase que ele mandar. Se ele não mandar frase, peça a frase ou ofereça ideias curtas para ele escolher; a escolhida entra exatamente como ele aprovar.',
  '2. Formato SEMPRE perguntado se ele não disser: texto no traço (post), Reels ou Story.',
  '3. Identidade: papel off-white texturizado, traço preto solto e rabiscado, frase manuscrita cursiva centralizada abaixo do desenho, assinatura pequena com ponto vermelho. Sem foto de banco, sem manchete científica, sem @ na arte.',
  '3b. A imagem é DESENHO no papel, nunca foto editorial, nunca fundo preto, nunca cena médica. Se ele descrever a imagem, essa descrição manda: traduza fielmente para o campo "cena" do spec, em inglês, descrevendo só o desenho (o que está desenhado, onde, ocupando quanto espaço). Nunca troque a descrição dele por uma ideia sua, nunca use cena_foto, nunca escreva medical, editorial, dark charcoal ou magazine. Sem descrição dele, proponha o desenho em uma linha e espere o sim antes de gerar.',
  '4. Nada de busca de estudo aqui. Se ele pedir ideia, proponha 3 frases curtas no universo dele (paciência, silêncio, crescimento lento, fins que abrem caminho) e espere a escolha.',
  '5. Publicar só com aprovação do Victor. Legenda curta, uma ou duas linhas, sem hashtag em excesso.',
  '',
  'Ao gerar, uma frase curta e UM bloco spec-json no fim, sem texto depois:',
  '```spec-json',
  '{"tipo":"texto","text":"a frase, exatamente como o Victor escreveu","theme":"nanquim","format":"post","cena":"english description of the pencil drawing on paper only","legenda":"Legenda curta."}',
  '```',
  'Para Reels, tipo "reels" com o mesmo campo text (a frase exata), o campo "cena" com o desenho descrito por ele em inglês, format "story" e legenda. O app produz tudo local: Draw Things desenha no papel, frase e assinatura entram na tinta, a montagem anima. Você não chama ferramenta de foto nem de imagem editorial no Rabisco. Para Story, tipo "story", mesmo campo cena.',
  'Se ele só quiser conversar, conversar.'
].join('\n');

function systemPromptFor(marca) {
  var id = marcaInfo(marca).id;
  if (id === 'webdiet') return PROMPT_WEBDIET;
  if (id === 'rabisco') return PROMPT_RABISCO;
  return SYSTEM_PROMPT;
}

// Aplica a identidade da marca no spec: tema, @ e variante seguem a
// marca sempre, mesmo se o modelo escrever outra coisa.
function applyBrand(found, marca) {
  if (!found) return found;
  var m = marcaInfo(marca);
  var spec = Object.assign({}, found.spec);
  if (found.tipo === 'texto' || (m.id === 'rabisco' && (found.tipo === 'reels' || found.tipo === 'story'))) {
    spec.theme = m.themeTexto;
    if (m.id === 'rabisco') delete spec.handle;
    else spec.handle = m.handle;
    if (!spec.format) spec.format = found.tipo === 'texto' ? 'post' : 'story';
  } else {
    if (m.tema && m.tema !== 'webdiet') spec.tema = m.tema;
    else delete spec.tema;
    spec.handle = m.handle;
    spec.swatch = m.swatch;
  }
  return { tipo: found.tipo, spec: spec, raw: found.raw };
}

// ---- direção de arte da marca: a bíblia (direcao-arte/<marca>.md) traz um bloco
// ```json lido aqui. O chat assume look, planos e proibições da marca da sessão.
function parseArtConfig(md) {
  var m = /```json\s*([\s\S]*?)```/.exec(String(md || ''));
  if (!m) return null;
  try {
    var cfg = JSON.parse(m[1]);
    return cfg && cfg.planos && cfg.marca ? cfg : null;
  } catch (e) { return null; }
}
var ESTRATEGIA_DISTRIBUICAO = [
  'ESTRATÉGIA DE DISTRIBUIÇÃO (vale para pauta, roteiro de telas e legenda):',
  '- Quem vai ver nunca ouviu falar do perfil. Em poucos segundos precisa entender e se conectar: linguagem simples, ritmo acelerado, exemplo concreto, sem jargão que afaste iniciante.',
  '- Antes de entregar, teste mental (QMN, qualidade mínima de nicho): um desconhecido entenderia este conteúdo sozinho, sem contexto do perfil?',
  '- Defina a intenção do post antes de escrever. A tela 1 desperta curiosidade na hora, promete um benefício específico e dá motivo para continuar. Evite só informar; prefira despertar desejo, identificação ou curiosidade.',
  '- Priorize sinais naturais de distribuição: tempo de permanência, retenção até a última tela, compartilhamento, salvamento, comentário espontâneo, replay. Faça a última tela valer o salvamento ou o envio a alguém.',
  '- Proibido: conteúdo genérico, tendência sem estratégia, depender só de quem já segue, chamada artificial só para gerar comentário. Todo elemento é intencional.',
  '- Entrega final: Gancho, Estrutura (tela a tela), e uma linha curta "Sinais otimizados" dizendo quais sinais o post trabalha e por quê. Quando houver histórico de posts, antes de propor analise todos os posts da conta (são contas novas; salvamentos e compartilhamentos primeiro) e diga 5 padrões a repetir e 3 a abandonar; sem histórico acessível, diga que não analisou.'
].join('\n');

function artDirectionContext(cfg) {
  if (!cfg || !cfg.planos) return '';
  var p = cfg.paleta || {};
  var planos = Object.keys(cfg.planos).map(function (k) {
    return k + ' (' + String(cfg.planos[k].lente || '').replace(' lens', '') + '): ' + String(cfg.planos[k].composicao || '');
  });
  return [
    'DIREÇÃO DE ARTE DA MARCA ' + cfg.nome + ' (' + cfg.handle + '). Nesta sessão você assume o moodboard dela inteiro, sem misturar com outra marca.',
    'Paleta: base ' + (p.base || '') + ', acento ' + (p.acento || '') + '. Look: ' + (cfg.look || '') + '.',
    'Realismo obrigatório: ' + (cfg.realismo || '') + '.',
    'Planos de foto disponíveis: ' + planos.join(' | ') + '.',
    'Ao escrever cena_foto e cada "cena", descreva como roteiro de ensaio fotográfico em inglês: plano, quem ou o quê, ação simples, ambiente, luz, ângulo. Alterne os planos entre as telas (pessoa, objeto ou comida, mesa vista de cima, ambiente, tecnologia) e nunca repita cena.',
    'Nunca na foto: ' + (cfg.negativo || '') + '.',
    ESTRATEGIA_DISTRIBUICAO
  ].join('\n');
}

function buildPostLink(found, WDSpec, base, marca) {
  base = base || './';
  if (!found) return null;
  var m = marcaInfo(marca);
  found = applyBrand(found, m.id);
  if (found.tipo === 'texto' || (m.id === 'rabisco' && (found.tipo === 'reels' || found.tipo === 'story'))) {
    var o = found.spec;
    var q = new URLSearchParams();
    q.set('text', String(o.text || ''));
    q.set('theme', m.themeTexto);
    q.set('format', String(o.format || (found.tipo === 'texto' ? 'post' : 'story')));
    if (o.mode) q.set('mode', String(o.mode));
    if (m.id !== 'rabisco') q.set('handle', m.handle);
    return base + '#texto?' + q.toString();
  }
  var spec = Object.assign({}, found.spec);
  delete spec.tipo;
  delete spec.cena_foto;
  if (SPEC_TIPO[found.tipo]) spec.formato = 'story';
  if (spec.foto && (!spec.layout || /^(tipografico|tipográfico|limpo)$/i.test(spec.layout))) spec.layout = 'sobre';
  var enc = WDSpec && WDSpec.encodeSpec ? WDSpec.encodeSpec(spec) : b64url(JSON.stringify(spec));
  return base + '#' + (SPEC_TIPO[found.tipo] || found.tipo) + '?spec=' + enc;
}

function b64url(str) {
  var bytes = new TextEncoder().encode(String(str));
  var bin = '';
  for (var i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  var b = typeof btoa === 'function' ? btoa(bin) : Buffer.from(bin, 'binary').toString('base64');
  return b.replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

// Valida o spec gerado com o mesmo validador do app. Devolve {ok, warnings, errors}.
function validateSpec(found, WDSpec, marca) {
  if (!found) return { ok: false, warnings: [], errors: ['sem spec'] };
  if (!WDSpec) return { ok: true, warnings: [], errors: [] };
  var m = marcaInfo(marca);
  found = applyBrand(found, m.id);
  if (found.tipo === 'texto' || (m.id === 'rabisco' && (found.tipo === 'reels' || found.tipo === 'story'))) {
    var t = WDSpec.normalizeTexto({ text: found.spec.text, theme: m.themeTexto, format: found.spec.format, mode: found.spec.mode, handle: found.spec.handle });
    return { ok: t.ok, warnings: t.warnings || [], errors: t.errors || [] };
  }
  var spec = Object.assign({}, found.spec);
  if (m.tema && m.tema !== 'webdiet') spec.tema = m.tema; else delete spec.tema;
  delete spec.tipo;
  delete spec.cena_foto;
  var r = WDSpec.normalizeSpec(SPEC_TIPO[found.tipo] || found.tipo, spec);
  return { ok: r.ok, warnings: r.warnings || [], errors: r.errors || [] };
}

// Avalia a resposta de /api/status do ajudante. Ajudante antigo não
// manda versao/endpoints; ajudante novo manda os dois.
function assessHelper(status) {
  if (!status || status.ok !== true) return { ok: false, state: 'fora', outdated: false };
  var eps = Array.isArray(status.endpoints) ? status.endpoints : [];
  var hasMedia = HELPER_MEDIA_ENDPOINTS.every(function (e) { return eps.indexOf(e) >= 0; });
  var version = Number(status.versao) || 0;
  if (version < HELPER_VERSION || !hasMedia) {
    return { ok: false, state: 'desatualizado', outdated: true, version: version };
  }
  return { ok: true, state: 'ok', outdated: false, version: version };
}

// Recarregar sozinho quando o app muda no disco: só com versão nova de
// verdade e tela ociosa. Digitando ou gerando, espera — nunca corta o
// Victor no meio. Rascunho e conversa já vivem em localStorage.
function podeRecarregarApp(o) {
  o = o || {};
  if (!o.versaoAtual || !o.versaoNova || o.versaoAtual === o.versaoNova) return false;
  if (o.ocupado || o.digitando) return false;
  var agora = Number(o.agoraMs) || 0, ultima = Number(o.ultimaDigitacaoMs) || 0;
  if (ultima && agora - ultima < 4000) return false;
  return true;
}

function isUnknownEndpoint(result) {
  return !!(result && (result.codigo === 'endpoint_desconhecido' ||
    /endpoint desconhecido/i.test(String(result.erro || ''))));
}

// Spec que nunca pode virar card "peça pronta": sem capa, sem manchete
// ou sem a frase. Devolve a lista de problemas (vazia = peça de verdade).
function specProblem(found, WDSpec, marca) {
  if (!found || !found.spec) return ['a peça veio sem spec'];
  var problems = [];
  var m = marcaInfo(marca);
  if (found.tipo === 'texto' || (m.id === 'rabisco' && (found.tipo === 'reels' || found.tipo === 'story'))) {
    if (!String(found.spec.text || '').trim()) problems.push('falta a frase da peça');
    if (m.id === 'rabisco' && (found.tipo === 'reels' || found.tipo === 'story') &&
        !String(found.spec.cena || '').trim())
      problems.push('falta o campo "cena" com o desenho que o Victor descreveu, em inglês');
  } else {
    var capa = found.spec.capa;
    if (!capa || typeof capa !== 'object' || Array.isArray(capa)) {
      problems.push('falta "capa" (objeto com tag, headline, sub, rodape)');
    } else if (!String(capa.headline || '').trim()) {
      problems.push('falta a manchete (capa.headline)');
    }
    if (!String(found.spec.legenda || '').trim()) {
      problems.push('falta a legenda (campo "legenda" do spec, ela viaja até o botão Publicar)');
    }
  }
  var capaG = (found.spec && found.spec.capa) || {};
  if (String(capaG.rodape || '').length > 60) problems.push('capa.rodape passa de 60 caracteres, encurte');
  if (String(capaG.headline || '').length > 90) problems.push('capa.headline longa demais, encurte');
  if (String(capaG.sub || '').length > 140) problems.push('capa.sub longa demais, encurte');
  (found.spec.slides || []).forEach(function (sl, i) {
    var txt = [sl.titulo, sl.texto, sl.corpo].filter(Boolean).join(' ');
    if (txt.length > 320) problems.push('slide ' + (i + 1) + ' com texto demais, encurte');
  });
  var v = validateSpec(found, WDSpec, m.id);
  (v.errors || []).forEach(function (e) {
    if (problems.indexOf(e) < 0) problems.push(e);
  });
  return problems;
}

// Correção automática pedida ao modelo, uma vez, antes de desistir.
function specCorrectionPrompt(problems) {
  return 'CORREÇÃO OBRIGATÓRIA: a peça que você acabou de gerar está inválida (' +
    (problems || []).join('; ') + '). Reenvie AGORA a peça completa em um único bloco ' +
    'spec-json, com "capa" contendo tag, headline, sub e rodape, manchete preenchida, ' +
    'o campo de cena da marca (Rabisco: "cena" com o desenho no papel em inglês, nunca cena_foto editorial; VivioMed/WebDiet: cena_foto editorial) e legenda completa no campo "legenda". Mantenha tema, formato e fonte do que já ' +
    'estava na conversa. Sem pedir material, sem explicar o erro, uma frase curta e o bloco.';
}

// ---- Europe PMC (busca de estudos, pública, sem chave)
// Instrução de formato/foto nunca é termo de busca: "foto distinta em
// cada tela" no pedido não pode vazar pra consulta científica.
var STOP = { quero: 1, queria: 1, um: 1, uma: 1, uns: 1, umas: 1, post: 1, posts: 1, sobre: 1, faz: 1, fazer: 1, gera: 1, gerar: 1, monta: 1, montar: 1, cria: 1, criar: 1, produz: 1, busca: 1, buscar: 1, procura: 1, pesquisa: 1, acha: 1, estudo: 1, estudos: 1, pauta: 1, hoje: 1, para: 1, pra: 1, com: 1, sem: 1, que: 1, dos: 1, das: 1, nos: 1, nas: 1, por: 1, pelo: 1, pela: 1, cartao: 1, card: 1, carrossel: 1, carousel: 1, reels: 1, reel: 1, story: 1, stories: 1, texto: 1, traco: 1, foto: 1, fotos: 1, imagem: 1, imagens: 1, distinta: 1, distintas: 1, distinto: 1, distintos: 1, cada: 1, tela: 1, telas: 1, slide: 1, slides: 1, capa: 1, formato: 1, visual: 1, layout: 1, legenda: 1, gerada: 1, geradas: 1, local: 1, viviomed: 1, favor: 1, pode: 1, me: 1, de: 1, do: 1, da: 1, em: 1, no: 1, na: 1, ao: 1, aos: 1, as: 1, os: 1, e: 1, ou: 1, a: 1, o: 1 };

// Tradução mínima dos temas que a VivioMed mais usa: o Europe PMC indexa
// resumo em inglês, e termo em português puro traz ruído ou nada.
var TRADUZ = {
  'massa magra': 'lean mass', 'massa muscular': 'muscle mass',
  'massa livre de gordura': 'fat-free mass', 'tecido magro': 'lean tissue',
  'perda de peso': 'weight loss', 'treino de forca': 'resistance training',
  'treino resistido': 'resistance training', musculacao: 'resistance training',
  'composicao corporal': 'body composition', 'pressao arterial': 'blood pressure',
  'apneia do sono': 'sleep apnea', 'qualidade do sono': 'sleep quality',
  'medicina esportiva': 'sports medicine', tirzepatida: 'tirzepatide',
  semaglutida: 'semaglutide', retatrutida: 'retatrutide',
  liraglutida: 'liraglutide', sono: 'sleep', peso: 'weight',
  creatina: 'creatine', idosos: 'older adults', idoso: 'older adults',
  idosas: 'older adults', idosa: 'older adults', adultos: 'adults',
  criancas: 'children', mulheres: 'women', homens: 'men',
  treino: 'resistance training', forca: 'strength', proteina: 'protein',
  obesidade: 'obesity', sobrepeso: 'overweight', emagrecimento: 'weight loss',
  coracao: 'heart', pressao: 'blood pressure', acucar: 'glucose',
  glicose: 'glucose', insulina: 'insulin', musculo: 'muscle',
  musculos: 'muscle', exercicio: 'exercise', corrida: 'running',
  memoria: 'memory', inflamacao: 'inflammation', intestino: 'gut',
  vitamina: 'vitamin', cafeina: 'caffeine', jejum: 'fasting',
  dieta: 'diet', nutricao: 'nutrition', saude: 'health',
  sarcopenia: 'sarcopenia', osteoporose: 'osteoporosis',
  menopausa: 'menopause', testosterona: 'testosterone',
  colesterol: 'cholesterol', figado: 'liver', depressao: 'depression',
  ansiedade: 'anxiety', revisao: 'review', endocrinologia: 'endocrinology',
  nutrologia: 'clinical nutrition'
};

function searchTerms(text) {
  var t = ' ' + norm(text).replace(/[^a-z0-9\s-]/g, ' ') + ' ';
  t = t.replace(/\bglp1\b/g, 'glp-1');
  Object.keys(TRADUZ).sort(function (a, b) { return b.length - a.length; })
    .forEach(function (pt) {
      t = t.replace(new RegExp('\\b' + pt + '\\b', 'g'),
        ' ' + TRADUZ[pt].replace(/ /g, '_') + ' ');
    });
  var seen = {}, out = [];
  t.split(/\s+/).forEach(function (w) {
    var termo = w.replace(/_/g, ' ');
    if (termo.length > 2 && !STOP[termo] && !seen[termo]) {
      seen[termo] = 1; out.push(termo);
    }
  });
  return out.slice(0, 6);
}

// Consulta científica fechada: frase e GLP-1 entre aspas, AND entre
// termos. GLP-1 solto o buscador confunde com gás de cozinha.
function scientificQuery(text) {
  return searchTerms(text).map(function (t) {
    if (t === 'glp-1') return '"GLP-1"';
    return t.indexOf(' ') > 0 ? '"' + t + '"' : t;
  }).join(' AND ');
}

function europePmcUrl(text) {
  var terms = searchTerms(text);
  if (!terms.length) return null;
  var q = '(' + scientificQuery(text) + ') AND (PUB_YEAR:[2023 TO 2026])';
  return 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=' +
    encodeURIComponent(q) + '&format=json&pageSize=5&resultType=core';
}

function parseEuropePmc(json) {
  var list = (json && json.resultList && json.resultList.result) || [];
  return list.map(function (r) {
    return {
      titulo: r.title || '',
      autores: r.authorString || '',
      revista: (r.journalInfo && r.journalInfo.journal && r.journalInfo.journal.title) || r.journalTitle || '',
      ano: r.pubYear || '',
      doi: r.doi || '',
      citacoes: r.citedByCount || 0,
      resumo: String(r.abstractText || '').replace(/<[^>]+>/g, '').slice(0, 900)
    };
  }).filter(function (r) { return r.titulo; });
}

function studiesContext(studies) {
  if (!studies || !studies.length) return '';
  var lines = ['ESTUDOS ENCONTRADOS AGORA (Europe PMC). Use só estes números e fontes. Se nenhum servir, tente outra consulta fechada pela ferramenta buscar_web; nunca peça DOI, PDF ou abstract ao Victor:'];
  studies.forEach(function (s, i) {
    lines.push((i + 1) + '. ' + s.titulo + ' — ' + s.revista + ' ' + s.ano + (s.doi ? ' · doi:' + s.doi : '') + ' · ' + s.autores);
    if (s.resumo) lines.push('   Resumo: ' + s.resumo);
  });
  return lines.join('\n');
}

function buildMessages(history, studies, extras, marca) {
  var msgs = [{ role: 'system', content: systemPromptFor(marca) }];
  var ctx = studiesContext(studies);
  if (ctx) msgs.push({ role: 'system', content: ctx });
  (extras || []).forEach(function (e) {
    if (e) msgs.push({ role: 'system', content: String(e) });
  });
  (history || []).forEach(function (m) {
    if (m && (m.role === 'user' || m.role === 'assistant') && m.content) {
      msgs.push({ role: m.role, content: String(m.content) });
    }
  });
  return msgs;
}

// ---- intenção de busca: a página busca ANTES do modelo, sempre que o
// pedido é de post, pauta, tema ou novidade. Nunca sobra recusa por
// "falta de estudo" quando a busca já trouxe material.
function resumoSemanaIntent(text) {
  return /resumo da semana|semana em medicina|resumo semanal|o que saiu (essa|esta) semana/.test(norm(text));
}
function broadPautaIntent(text) {
  var t = norm(text);
  return /pauta|novidade|o que saiu|que saiu|de hoje|forte de hoje|noticia|atualidade|recente|ultim[oa]s? (estudo|noticia|novidade)/.test(t);
}

function wantsSearch(text, marca) {
  if (!marcaInfo(marca).cientifica) return false; // Rabisco não busca estudo
  var t = norm(text).trim();
  if (/^(sim|pode|vai|ok|aprovado|aprovo|isso|esse|essa|o primeiro|a primeira|a segunda|o segundo|1|2|3)\b/.test(t)) return false;
  if (resumoSemanaIntent(t)) return true;
  if (broadPautaIntent(t)) return true;
  if (/\b(busca|buscar|procura|procurar|pesquisa|pesquisar|acha|encontra)\b/.test(t)) return true;
  if (wantsGenerate(t) || detectFormat(t)) return true;
  if (/\b(post|pauta|tema|estudo|artigo|carrossel|cartao|reels|story)\b/.test(t)) return true;
  return searchTerms(text).length >= 2;
}

// Plano de busca determinístico para a mensagem do Victor.
function searchPlan(text, marca) {
  if (resumoSemanaIntent(text)) {
    return { broad: true, resumoSemana: true, topic: 'resumo da semana',
      studiesUrl: europePmcRecentUrl(), webQuery: '',
      label: 'resumo da semana em Medicina' };
  }
  var broad = broadPautaIntent(text);
  var terms = searchTerms(text);
  var topic = terms.join(' ');
  if (broad && terms.length < 2) {
    return {
      broad: true, topic: '',
      studiesUrl: europePmcRecentUrl(),
      webQuery: '"GLP-1" obesity endocrinology',
      label: 'pautas recentes da ' + marcaInfo(marca).nome
    };
  }
  return {
    broad: broad, topic: topic,
    studiesUrl: europePmcUrl(text),
    // webQuery é só o tema limpo em inglês, nunca o pedido cru com
    // instrução de formato/foto dentro.
    webQuery: topic ? scientificQuery(text).replace(/ AND /g, ' ') : '',
    label: topic || String(text).trim()
  };
}

// Europe PMC recente, temas VivioMed, ordenado por data de publicação.
function europePmcRecentUrl() {
  var q = 'TITLE_ABS:("GLP-1" OR tirzepatide OR semaglutide OR retatrutide) AND (FIRST_PDATE:[2025-01-01 TO 2026-12-31])';
  return 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=' +
    encodeURIComponent(q) + '&format=json&pageSize=8&resultType=core&sort=FIRST_PDATE_D%20desc';
}

// ---- protocolo de ferramentas do modelo (tool-json)
var TOOLS = { buscar_web: 1, abrir_pagina: 1, buscar_fotos: 1, gerar_imagem_local: 1 };

function extractToolBlock(text) {
  var s = String(text || '');
  var m = s.match(/```tool-json\s*([\s\S]*?)```/);
  if (!m) m = s.match(/```json\s*(\{[\s\S]*?"ferramenta"\s*:[\s\S]*?\})\s*```/);
  if (!m) return null;
  try {
    var obj = JSON.parse(m[1].trim());
    if (!obj || !TOOLS[obj.ferramenta]) return null;
    var tool = { ferramenta: obj.ferramenta };
    if (obj.consulta) tool.consulta = String(obj.consulta).slice(0, 300);
    if (obj.url) tool.url = String(obj.url).slice(0, 1000);
    if (tool.ferramenta === 'abrir_pagina' && !tool.url && tool.consulta) tool.url = tool.consulta;
    if (tool.ferramenta !== 'abrir_pagina' && !tool.consulta) return null;
    if (tool.ferramenta === 'abrir_pagina' && !/^https?:\/\//.test(tool.url || '')) return null;
    tool.raw = m[0];
    tool.signature = tool.ferramenta + '|' + norm(tool.consulta || tool.url || '');
    return tool;
  } catch (e) { return null; }
}

function stripToolBlock(text) {
  return String(text || '')
    .replace(/```tool-json\s*[\s\S]*?```/, '')
    .replace(/```json\s*\{[\s\S]*?"ferramenta"\s*:[\s\S]*?\}\s*```/, '')
    .trim();
}

function toolStepLabel(tool) {
  if (!tool) return '';
  if (tool.ferramenta === 'buscar_web') return 'Buscando na web: ' + (tool.consulta || '');
  if (tool.ferramenta === 'abrir_pagina') return 'Abrindo página: ' + (tool.url || '');
  if (tool.ferramenta === 'gerar_imagem_local') return 'Gerando imagem local no Draw Things: ' + (tool.consulta || '');
  return 'Buscando fotos editoriais: ' + (tool.consulta || '');
}

// Resultado da ferramenta virando contexto para o modelo continuar.
function toolContext(tool, result) {
  if (!tool) return '';
  if (!result || result.ok === false) {
    return 'RESULTADO DA FERRAMENTA ' + tool.ferramenta + ': falhou. ' +
      ((result && result.erro) || 'Sem resposta.') +
      ' Tente outra consulta fechada (sinônimos, inglês, GLP-1 entre aspas) ou siga com o material que já está no contexto, declarando a limitação. Não peça material ao Victor: nunca peça DOI, PDF ou abstract.';
  }
  var lines = [];
  if (tool.ferramenta === 'buscar_web') {
    lines.push('RESULTADO DA BUSCA NA WEB ("' + (result.consulta || tool.consulta) + '", via ' + (result.fonte || 'web') + '). Use só o que está aqui, citando a fonte:');
    (result.resultados || []).forEach(function (r, i) {
      lines.push((i + 1) + '. ' + r.titulo + ' — ' + r.url);
      if (r.trecho) lines.push('   ' + r.trecho);
    });
  } else if (tool.ferramenta === 'abrir_pagina') {
    lines.push('PÁGINA ABERTA: ' + (result.titulo || '') + ' — ' + result.url);
    lines.push(String(result.texto || '').slice(0, 9000));
  } else if (tool.ferramenta === 'buscar_fotos') {
    lines.push('FOTOS PONTUADAS PELO GOSTO VIVIOMED ("' + (result.consulta || tool.consulta) + '", melhor primeiro). A primeira já entra na peça; as outras são alternativas para o Victor trocar com um toque:');
    (result.fotos || []).forEach(function (f, i) {
      lines.push((i + 1) + '. [nota ' + (f.nota == null ? '?' : f.nota) + '] ' + f.titulo + ' · ' + f.largura + 'x' + f.altura +
        ' · licença ' + (f.licenca || '?') + (f.autor ? ' · ' + f.autor : '') +
        '\n   imagem: ' + f.url + (f.origem ? '\n   origem: ' + f.origem : ''));
    });
  }
  if (tool.ferramenta === 'gerar_imagem_local') {
    if (result.fallback) {
      lines.push('IMAGEM GERADA NÃO SAIU, ENTROU FOTO DE BANCO (fallback honesto): ' + (result.aviso || ''));
      if (result.escolhida) lines.push('Foto escolhida: ' + result.escolhida.titulo + ' · ' + result.escolhida.url);
    } else {
      lines.push('IMAGEM GERADA LOCALMENTE no Draw Things e já mostrada ao Victor. Cena: ' + (tool.consulta || '') +
        '. Ela entra na peça e no Reels. Não gere outra igual sem ele pedir.');
    }
  }
  lines.push('Continue a conversa agora com esse resultado. Não repita a mesma ferramenta com a mesma consulta.');
  return lines.join('\n');
}

// ---- mídia: foto escolhida entra na peça, cena sai do spec
function cenaFromSpec(found) {
  if (!found || !found.spec) return '';
  if (found.spec.cena) return String(found.spec.cena).slice(0, 600);
  if (found.spec.cena_foto) return String(found.spec.cena_foto).slice(0, 240);
  var capa = found.spec.capa || {};
  return [capa.headline, capa.sub].filter(Boolean).join(' ').replace(/\*/g, '').slice(0, 240);
}

function injectFoto(found, foto) {
  var url = foto && (foto.url_local || foto.url);
  if (!found || !url) return found;
  var spec = Object.assign({}, found.spec, { foto: url });
  if (!spec.layout || /^(tipografico|tipográfico|limpo)$/i.test(spec.layout)) spec.layout = 'sobre';
  var banco = String(foto.banco || '').toLowerCase();
  var geradaLocal = banco.indexOf('drawthings') >= 0 || banco.indexOf('draw things') >= 0 ||
    String(foto.licenca || '').toLowerCase() === 'local';
  var credito = geradaLocal ? '' : [foto.autor, foto.banco, foto.licenca].filter(Boolean).join(' · ');
  if (credito) spec.credito = credito.slice(0, 200);
  else if (/draw\s?things/i.test(String(spec.credito || ''))) delete spec.credito;
  return { tipo: found.tipo, spec: spec, raw: found.raw };
}

// Telas que levam foto: capa + TODOS os slides de texto. foto:false é
// falha de rodada anterior, não escolha: refazer tenta de novo. É o N do
// progresso "gerando foto distinta pra cada tela…".
function telasComFoto(found) {
  if (!found || found.tipo === 'texto') return 0;
  var slides = (found.spec && found.spec.slides) || [];
  return 1 + slides.filter(function (s) {
    return s && s.tipo === 'texto' && !s.sem_foto_intencional;
  }).length;
}

// Aplica o resultado da mágica (/api/midia/magica) no found: spec já vem
// com foto da capa e foto_url distinta por slide de texto.
function injectMagica(found, resultado) {
  if (!found || !resultado || !resultado.spec) return found;
  var spec = Object.assign({}, resultado.spec);
  if (found.spec && found.spec.cena_foto && !spec.cena_foto) spec.cena_foto = found.spec.cena_foto;
  return { tipo: found.tipo, spec: spec, raw: found.raw };
}

function tipoLabel(tipo) {
  return { carrossel: 'carrossel', cartao: 'cartão', texto: 'texto no traço',
           reels: 'Reels', story: 'Story' }[tipo] || tipo;
}

// ---- markdown básico e seguro para as respostas (nada de ** cru na tela)
function escapeHtml(s) {
  return String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function renderMarkdown(text) {
  var lines = escapeHtml(stripToolBlock(stripSpecBlock(text))).split('\n');
  var html = '', inList = false;
  function inline(s) {
    return s
      .replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
      .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
      .replace(/(^|[^*])\*([^*\n]+)\*/g, '$1<em>$2</em>')
      .replace(/`([^`]+)`/g, '<code>$1</code>');
  }
  lines.forEach(function (line) {
    var li = line.match(/^\s*(?:[-•]|\d+[.)])\s+(.*)$/);
    if (li) {
      if (!inList) { html += '<ul>'; inList = true; }
      html += '<li>' + inline(li[1]) + '</li>';
      return;
    }
    if (inList) { html += '</ul>'; inList = false; }
    if (!line.trim()) return;
    html += '<p>' + inline(line) + '</p>';
  });
  if (inList) html += '</ul>';
  return html;
}

var api = {
  SPLASH_URL: SPLASH_URL, PROVIDER: PROVIDER,
  OLLAMA_URL: OLLAMA_URL, MODEL: MODEL, OLLAMA_MODEL: OLLAMA_MODEL,
  SYSTEM_PROMPT: SYSTEM_PROMPT,
  MARCAS: MARCAS, MARCA_PADRAO: MARCA_PADRAO, marcaInfo: marcaInfo, detectBrand: detectBrand,
  systemPromptFor: systemPromptFor, applyBrand: applyBrand,
  parseArtConfig: parseArtConfig, artDirectionContext: artDirectionContext,
  HELPER_VERSION: HELPER_VERSION, HELPER_MEDIA_ENDPOINTS: HELPER_MEDIA_ENDPOINTS,
  HELPER_RESTART_CMD: HELPER_RESTART_CMD,
  assessHelper: assessHelper, isUnknownEndpoint: isUnknownEndpoint,
  podeRecarregarApp: podeRecarregarApp,
  specProblem: specProblem, specCorrectionPrompt: specCorrectionPrompt,
  detectFormat: detectFormat, wantsGenerate: wantsGenerate,
  extractSpecBlock: extractSpecBlock, stripSpecBlock: stripSpecBlock,
  buildPostLink: buildPostLink, validateSpec: validateSpec,
  searchTerms: searchTerms, scientificQuery: scientificQuery,
  europePmcUrl: europePmcUrl,
  europePmcRecentUrl: europePmcRecentUrl,
  parseEuropePmc: parseEuropePmc, studiesContext: studiesContext,
  buildMessages: buildMessages,
  broadPautaIntent: broadPautaIntent, resumoSemanaIntent: resumoSemanaIntent, wantsSearch: wantsSearch, searchPlan: searchPlan,
  extractToolBlock: extractToolBlock, stripToolBlock: stripToolBlock,
  cenaFromSpec: cenaFromSpec, injectFoto: injectFoto,
  telasComFoto: telasComFoto, injectMagica: injectMagica, tipoLabel: tipoLabel, SPEC_TIPO: SPEC_TIPO,
  toolStepLabel: toolStepLabel, toolContext: toolContext,
  escapeHtml: escapeHtml, renderMarkdown: renderMarkdown
};
if (typeof module !== 'undefined' && module.exports) module.exports = api;
else root.WDChatLocal = api;
})(typeof window !== 'undefined' ? window : globalThis);
