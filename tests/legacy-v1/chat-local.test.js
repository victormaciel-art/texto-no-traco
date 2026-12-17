// Chat local: prompt, extração de spec, link e busca de estudos.
// node tests/chat-local.test.js
const assert = require('assert');
const C = require('../chat-local.js');
const S = require('../spec.js');
let n = 0; const ok = (c, m) => { assert(c, m); n++; };

// regras no system prompt
ok(/VivioMed SEMPRE/.test(C.SYSTEM_PROMPT), 'tema VivioMed sempre');
ok(/Formato SEMPRE perguntado/.test(C.SYSTEM_PROMPT), 'formato sempre perguntado');
ok(/nunca promete mais/.test(C.SYSTEM_PROMPT), 'manchete não promete mais que o estudo');
ok(/Publicar só com aprovação/.test(C.SYSTEM_PROMPT), 'publicar só com aprovação');
ok(/Nunca invente estudo/.test(C.SYSTEM_PROMPT), 'não inventa estudo');

// detecção de formato e intenção
ok(C.detectFormat('faz um carrossel sobre sono') === 'carrossel', 'detecta carrossel');
ok(C.detectFormat('quero um cartão') === 'cartao', 'detecta cartão com acento');
ok(C.detectFormat('um post sobre creatina') === null, 'sem formato dito, pergunta');
ok(C.wantsGenerate('pode fazer') && !C.wantsGenerate('o que você acha?'), 'intenção de gerar');

// extração do bloco spec-json
const resp = 'Montei pra você:\n```spec-json\n{"tipo":"cartao","tema":"viviomed","layout":"cartao","swatch":"lima","capa":{"tag":"Estudo · Sleep 2026","headline":"Dormir *mais cedo* ajuda","sub":"196 adultos"},"legenda":"Legenda pronta"}\n```';
const found = C.extractSpecBlock(resp);
ok(found && found.tipo === 'cartao' && found.spec.capa.headline.includes('Dormir'), 'extrai spec do bloco');
ok(C.stripSpecBlock(resp) === 'Montei pra você:', 'tira o bloco do texto visível');
ok(C.extractSpecBlock('só conversa, sem bloco') === null, 'sem bloco, sem spec');
ok(C.extractSpecBlock('```spec-json\n{quebrado}\n```') === null, 'JSON quebrado não vira spec');

// link compatível com spec.js: valida e faz ida e volta
const link = C.buildPostLink(found, S, './');
ok(link.startsWith('./#cartao?spec='), 'link abre no cartão: ' + link.slice(0, 30));
const route = S.parseRoute(link.slice(2), '');
ok(route.type === 'cartao' && route.params.spec, 'rota do link é cartao com spec');
const norm = S.normalizeSpec('cartao', route.params.spec);
ok(norm.ok && norm.spec.tema === 'viviomed' && norm.spec.handle === '@vivio.med', 'spec normaliza no tema VivioMed');
ok(C.validateSpec(found, S).ok, 'validação do chat aprova o spec');

// carrossel com slides tipados
const car = C.extractSpecBlock('```spec-json\n{"tipo":"carrossel","capa":{"headline":"Teste"},"slides":[{"tipo":"dado","numero":"1,09 kg","rotulo":"a mais","barras":[{"rotulo":"A","valor":4.67,"texto":"−4,67 kg"}]},{"tipo":"fonte","citacao":"Autor et al. Revista 2026","limites":["amostra pequena"]}]}\n```');
ok(car && C.buildPostLink(car, S, './').startsWith('./#carrossel?spec='), 'link de carrossel');
ok(C.validateSpec(car, S).ok, 'carrossel valida');

// texto no traço: frase intacta, tema viviomed
const txt = C.extractSpecBlock('```spec-json\n{"tipo":"texto","text":"...que inicie o fim.","format":"story"}\n```');
const tlink = C.buildPostLink(txt, S, './');
ok(tlink.startsWith('./#texto?') && tlink.includes('theme=viviomed'), 'link de texto no tema VivioMed');
ok(S.parseRoute(tlink.slice(2), '').params.text === '...que inicie o fim.', 'frase do Victor intacta no link');

// Europe PMC: termos, URL e parse
ok(C.searchTerms('quero um post sobre GLP-1 e massa magra').join(' ') === 'glp-1 lean mass', 'termos limpos e traduzidos');
ok(C.searchTerms('creatina em idosos').join(' ') === 'creatine older adults', 'traduz tema comum');
const url = C.europePmcUrl('creatina em idosos');
ok(url && url.includes('europepmc') && url.includes('creatine'), 'URL do Europe PMC');
const studies = C.parseEuropePmc({ resultList: { result: [{ title: 'Creatine trial', authorString: 'Silva A', journalInfo: { journal: { title: 'Nutrients' } }, pubYear: '2026', doi: '10.1/x', citedByCount: 3, abstractText: '<p>Resumo</p>' }] } });
ok(studies.length === 1 && studies[0].revista === 'Nutrients' && studies[0].resumo === 'Resumo', 'parse do Europe PMC');
ok(C.studiesContext(studies).includes('doi:10.1/x'), 'contexto leva a fonte');
ok(C.parseEuropePmc(null).length === 0 && C.europePmcUrl('oi') === null, 'fallback gracioso sem estudo');

// mensagens: system + estudos + histórico
const msgs = C.buildMessages([{ role: 'user', content: 'oi' }], studies);
ok(msgs[0].role === 'system' && msgs[1].content.includes('ESTUDOS ENCONTRADOS') && msgs[2].content === 'oi', 'monta mensagens com contexto');

// ---- busca determinística e os dois erros reais do Victor
ok(C.wantsSearch('Busca uma pauta forte de hoje'), 'frase exata do chip dispara busca');
ok(C.broadPautaIntent('Busca uma pauta forte de hoje'), 'pauta de hoje é intenção ampla');
const planoHoje = C.searchPlan('Busca uma pauta forte de hoje');
ok(planoHoje.broad && planoHoje.studiesUrl.includes('europepmc') && planoHoje.webQuery.length > 0,
  'sem tema, busca pautas recentes + web');
ok(C.wantsSearch('Monta um carrossel sobre creatina'), 'frase exata do chip de creatina dispara busca');
const planoCreatina = C.searchPlan('Monta um carrossel sobre creatina');
ok(planoCreatina.topic.includes('creatine') && planoCreatina.studiesUrl.includes('creatine'),
  'busca creatina no Europe PMC antes do modelo');
ok(!C.wantsSearch('sim, pode') && !C.wantsSearch('aprovado'), 'aprovação curta não dispara busca nova');
ok(/NUNCA diga que não consegue buscar/.test(C.SYSTEM_PROMPT), 'proibido dizer que não busca');
ok(/NUNCA peça PDF, DOI/.test(C.SYSTEM_PROMPT), 'proibido pedir material como primeira resposta');
ok(/menisco/.test(C.SYSTEM_PROMPT) && /assunto inventado/.test(C.SYSTEM_PROMPT), 'proibido recorte inventado tipo menisco');
ok(/proibido pedir DOI\/PDF\/link/.test(C.SYSTEM_PROMPT), 'com resultado no contexto, proibido pedir material');

// ---- protocolo de ferramentas
const tool = C.extractToolBlock('Vou buscar.\n```tool-json\n{"ferramenta":"buscar_web","consulta":"tirzepatida novidade"}\n```');
ok(tool && tool.ferramenta === 'buscar_web' && tool.consulta.includes('tirzepatida'), 'extrai tool-json de busca');
ok(C.stripToolBlock('Vou buscar.\n```tool-json\n{"ferramenta":"buscar_web","consulta":"x"}\n```') === 'Vou buscar.', 'esconde tool-json da tela');
ok(C.extractToolBlock('```tool-json\n{"ferramenta":"apagar_tudo"}\n```') === null, 'ferramenta desconhecida é ignorada');
ok(C.extractToolBlock('```tool-json\n{"ferramenta":"abrir_pagina","url":"file:///etc/passwd"}\n```') === null, 'abrir_pagina só http/https');
const ctxWeb = C.toolContext(tool, { ok: true, fonte: 'Bing', consulta: 'tirzepatida novidade',
  resultados: [{ titulo: 'Estudo novo', url: 'https://exemplo.com/a', trecho: '25% de perda' }] });
ok(ctxWeb.includes('Estudo novo') && ctxWeb.includes('https://exemplo.com/a') && ctxWeb.includes('Continue a conversa'),
  'contexto da ferramenta leva título, URL e ordem de continuar');
const ctxFoto = C.toolContext({ ferramenta: 'buscar_fotos', consulta: 'injection pen' },
  { ok: true, fotos: [{ titulo: 'Caneta', url: 'https://img.exemplo/c.jpg', origem: 'https://exemplo.com/foto', licenca: 'CC BY', largura: 1600, altura: 1200 }] });
ok(ctxFoto.includes('1600x1200') && ctxFoto.includes('CC BY'), 'contexto de foto leva dimensão e licença');
ok(C.toolContext(tool, { ok: false, erro: 'sem rede' }).includes('Não peça material'),
  'falha de ferramenta não vira pedido de material');
ok(C.toolStepLabel(tool).startsWith('Buscando na web:'), 'passo visível da busca');

// ---- markdown básico, sem ** cru e sem HTML injetado
const md = C.renderMarkdown('**Forte** e *leve*\n- um\n- dois\n[fonte](https://exemplo.com)');
ok(md.includes('<strong>Forte</strong>') && md.includes('<em>leve</em>') && md.includes('<li>um</li>') &&
   md.includes('href="https://exemplo.com"') && !md.includes('**'), 'markdown renderiza negrito, lista e link');
ok(!C.renderMarkdown('<script>alert(1)</script>').includes('<script>'), 'HTML é escapado antes do markdown');

// ---- Ême vivo na janela do chat
const fs = require('fs');
const path = require('path');
const html = fs.readFileSync(path.join(__dirname, '..', 'chat-local.html'), 'utf8');
ok(/<video id="mascotVideo" src="museu-vivo\.mp4" poster="museu-vivo\.jpg"/.test(html), 'Ême usa vídeo e poster próprios');
ok(/autoplay muted loop playsinline/.test(html), 'mascote em loop, mudo, autoplay inline');
ok(fs.existsSync(path.join(__dirname, '..', 'museu-vivo.mp4')) &&
   fs.existsSync(path.join(__dirname, '..', 'museu-vivo.jpg')), 'assets do mascote no repo');
ok(/prefers-reduced-motion/.test(html) && /reducedMotion\.matches/.test(html), 'respeita prefers-reduced-motion');
ok(/chatLocal\.mascote/.test(html) && /mascotHide/.test(html) && /mascotShow/.test(html), 'esconder/mostrar guardado no aparelho');
ok(/aria-label="Esconder o Ême"/.test(html) && /aria-label="Animação do Ême/.test(html), 'Ême com aria-label');
ok(/setMascot\('atento', 'buscando estudos…'\)/.test(html) &&
   /setMascot\('atento', 'pensando…'\)/.test(html), 'mascote atento buscando e pensando');
ok(/setMascot\('pronto', 'pronto, olha aqui'/.test(html) &&
   /setMascot\('pronto', 'pauta nova na fila'/.test(html), 'mascote avisa post pronto e pauta na fila');
ok(/setMascot\('erro'/.test(html) && /renderingHistory/.test(html), 'mascote mostra erro e não comemora histórico antigo');

// ---- layout sem atropelo: fluxo em coluna, agente recolhível
ok(/main\{flex:1 1 auto;min-height:0;overflow-y:auto/.test(html), 'conversa encolhe e rola na própria área');
ok(/body\{display:flex;flex-direction:column;height:100dvh;[^}]*overflow:hidden\}/.test(html), 'página não estoura a janela');
ok(/id="agentBody" hidden/.test(html) && /id="agentExpand" aria-expanded="false"/.test(html), 'painel do agente recolhido por padrão');
ok(/id="queueBadge" hidden/.test(html) && /na fila'/.test(html), 'selo da fila de aprovação');
ok(/\.queue\{[^}]*max-height:30dvh;overflow-y:auto/.test(html) && /\.queue:empty\{display:none/.test(html), 'fila visível sem esmagar a conversa');
ok(/\.chips\{flex:0 0 auto;[^}]*flex-wrap:nowrap;overflow-x:auto/.test(html), 'chips em linha própria com rolagem lateral');
ok(/function placeMascot\(\)/.test(html) && /ResizeObserver/.test(html), 'mascote posicionado pela altura real dos chips e da caixa');

// ---- botão fácil de desligar o modelo local
ok(/id="modelOff"[^>]*>(Ligar|Desligar) modelo</.test(html), 'botão Ligar/Desligar modelo no cabeçalho (Splash)');
ok(/Liga o Splash e carrega o modelo somente quando você tocar/.test(html) && /libera a memória/.test(html),
  'tooltip deixa claro que só o modelo desliga e religa sozinho');
ok(/\/api\/splash\/stop/.test(html) && /\/api\/splash\/start/.test(html),
  'liga e desliga o Splash sob demanda (libera a memória)');
ok(/Modelo desligado · sem consumo/.test(html) && /O modelo está desligado/.test(html),
  'estado desligado visível');
ok(/Toque em “Ligar modelo” antes de conversar/.test(html), 'modelo desligado tem mensagem honesta');

// ---- Ême: nome visível, Reels/Story e mídia na peça
ok(/Você é o Ême/.test(C.SYSTEM_PROMPT), 'o agente se chama Ême no prompt');
ok(/<h1>Ême/.test(html) && /<h2>Ême<\/h2>/.test(html), 'Ême no título e no painel');
ok(!/Museu|Agente VivioMed/.test(html), 'nada visível chama o Ême de outra coisa');
ok(/aria-label="Ême presente na janela/.test(html), 'o serzinho vivo é o Ême presente na janela');
ok(C.detectFormat('faz um Reels sobre GLP-1') === 'reels', 'detecta Reels');
ok(C.detectFormat('quero um story disso') === 'story', 'detecta Story');
ok(/Reels e Story são formatos de primeira classe/.test(C.SYSTEM_PROMPT), 'Reels/Story de primeira classe');
ok(/push-in lento/.test(C.SYSTEM_PROMPT) && /sem música/.test(C.SYSTEM_PROMPT), 'movimento aprovado do Reels no prompt');
const reels = C.extractSpecBlock('```spec-json\n{"tipo":"reels","cena_foto":"injection pen close up editorial","capa":{"headline":"Treino protege a massa magra","sub":"120 adultos"},"slides":[{"tipo":"fonte","citacao":"Silva 2026"}]}\n```');
ok(reels && reels.tipo === 'reels' && C.cenaFromSpec(reels).includes('injection pen'), 'spec de Reels com cena editorial');
const reelsFoto = C.injectFoto(reels, { url: 'https://img.exemplo/caneta.jpg', autor: 'Ana', banco: 'openverse', licenca: 'CC0' });
const reelsLink = C.buildPostLink(reelsFoto, S, './');
ok(reelsLink.startsWith('./#cartao?spec='), 'Reels abre a peça no app');
const reelsNorm = S.normalizeSpec('cartao', S.parseRoute(reelsLink.slice(2), '').params.spec);
ok(reelsNorm.ok && reelsNorm.foto === 'https://img.exemplo/caneta.jpg' && reelsNorm.spec.formato === 'story',
  'foto injetada valida no spec e formato vira story');
ok(C.validateSpec(reelsFoto, S).ok, 'validação aceita Reels com foto');
const toolImg = C.extractToolBlock('```tool-json\n{"ferramenta":"gerar_imagem_local","consulta":"injection pen close up editorial"}\n```');
ok(toolImg && /Draw Things/.test(C.toolStepLabel(toolImg)), 'ferramenta de imagem gerada local');
ok(C.toolContext(toolImg, { ok: true, fallback: true, aviso: 'API desligada',
  escolhida: { titulo: 'Caneta', url: 'https://img.exemplo/c.jpg' } }).includes('fallback honesto'),
  'fallback da imagem gerada é honesto no contexto');
ok(/id="queue"/.test(html) && /mid\.video/.test(html) && /qfoto/.test(html), 'fila mostra foto e vídeo do Ême');
ok(/Fazer Reels/.test(html) && /Gerar imagem local/.test(html) && /Alternativas no card/.test(html),
  'card com foto, alternativas, imagem local e Reels');

const localFoto = C.injectFoto(C.extractSpecBlock('```spec-json\n{"tipo":"cartao","layout":"tipografico","capa":{"headline":"Sono e peso"}}\n```'),
  { url: 'https://img.exemplo/sono.jpg', url_local: '/midia/viviomed-foto-sono.jpg', banco: 'openverse', licenca: 'CC0' });
ok(localFoto.spec.foto === '/midia/viviomed-foto-sono.jpg' && localFoto.spec.layout === 'sobre',
  'foto local entra e layout tipográfico nunca abre com foto');
ok(/Abrir SEM foto/.test(html) && /Foto não carregou/.test(html), 'card avisa sem foto antes de abrir');
// ---- handshake: ajudante antigo não enche a conversa de erro
const statusAntigo = { ok: true, agente: 'vivio-med-local',
  ferramentas: ['buscar_web', 'abrir_pagina', 'buscar_fotos'] };
ok(C.assessHelper(statusAntigo).outdated, 'ajudante antigo sem versão é desatualizado');
ok(C.assessHelper({ ok: true, versao: 1, endpoints: C.HELPER_MEDIA_ENDPOINTS }).outdated,
  'versão abaixo da exigida é desatualizada');
ok(C.assessHelper({ ok: true, versao: C.HELPER_VERSION, endpoints: ['/api/status'] }).outdated,
  'sem endpoints de mídia é desatualizado');
ok(C.assessHelper({ ok: true, versao: C.HELPER_VERSION,
  endpoints: ['/api/status'].concat(C.HELPER_MEDIA_ENDPOINTS) }).ok,
  'ajudante novo com mídia passa no handshake');
ok(!C.assessHelper(null).outdated && !C.assessHelper({ ok: false }).outdated,
  'ajudante fora do ar não é confundido com desatualizado');
ok(C.isUnknownEndpoint({ ok: false, erro: 'Endpoint desconhecido.' }) &&
   C.isUnknownEndpoint({ ok: false, codigo: 'endpoint_desconhecido' }) &&
   !C.isUnknownEndpoint({ ok: false, erro: 'sem rede' }),
  'endpoint desconhecido é reconhecido nas duas formas');
ok(/Último reinício manual/.test(html) &&
   html.includes(C.HELPER_RESTART_CMD) && /id="updateCopy"/.test(html),
  'aviso único no topo com comando copiável');
ok(/function markHelperOutdated\(\) \{\s*if \(helperOutdated\) return;/.test(html),
  'aviso de reinício aparece uma vez só');
ok(/helperOutdated && path\.indexOf\('\/api\/midia\/'\) === 0/.test(html),
  'mídia nem é chamada em ajudante antigo');
ok(/b\.dataset\.media = '1'/.test(html) && /querySelectorAll\('\[data-media\]'\)/.test(html) &&
   /Indisponível até reiniciar o Ême/.test(html),
  'botões de mídia desabilitados com explicação');
ok(/else if \(!\(r && r\.outdated\)\) bubble\('sys'/.test(html),
  'erro de endpoint não repete bolha na conversa');

// ---- spec sem capa nunca vira peça pronta
const semCapa = C.extractSpecBlock('```spec-json\n{"tipo":"reels","legenda":"x"}\n```');
ok(semCapa && C.specProblem(semCapa, S).some(e => /falta "capa"/.test(e)),
  'spec de Reels sem capa é problema, não peça pronta');
const semManchete = C.extractSpecBlock('```spec-json\n{"tipo":"cartao","capa":{"tag":"Estudo"}}\n```');
ok(C.specProblem(semManchete, S).some(e => /manchete/.test(e)),
  'capa sem manchete é problema');
ok(C.specProblem(found, S).length === 0, 'spec completo não tem problema');
ok(/CORREÇÃO OBRIGATÓRIA/.test(C.specCorrectionPrompt(['falta "capa"'])) &&
   /spec-json/.test(C.specCorrectionPrompt(['falta "capa"'])),
  'correção automática pede a peça completa de volta');
ok(/specCorrected/.test(html) && /Pedindo a correção ao modelo/.test(html),
  'página pede correção ao modelo uma vez');
ok(/function invalidSpecCard/.test(html) && /Tentar de novo/.test(html) &&
   /não vou te entregar vazia/.test(html),
  'inválido após correção vira erro honesto com tentar de novo');
ok(/if \(problems\.length\) \{ invalidSpecCard/.test(html),
  'postCard barra spec inválido antes de montar card de peça pronta');

// ---- marcas: padrão VivioMed, troca explícita muda tema/@/identidade
ok(C.MARCA_PADRAO === 'viviomed' && C.marcaInfo().id === 'viviomed' &&
   C.marcaInfo('lixo').id === 'viviomed', 'sem escolha, a marca é VivioMed');
ok(C.detectBrand('faz um post pra WebDiet sobre sono') === 'webdiet', 'detecta WebDiet no pedido');
ok(C.detectBrand('quero um reels no meu insta pessoal') === 'rabisco', 'detecta Rabisco no pedido');
ok(C.detectBrand('faz um cartão sobre sono') === null, 'sem marca dita, não troca');
ok(/WebDiet/.test(C.systemPromptFor('webdiet')) && /@webdiet\.com\.br/.test(C.systemPromptFor('webdiet')),
  'prompt WebDiet leva a identidade WebDiet');
ok(/palavra por palavra/.test(C.systemPromptFor('rabisco')) && /ponto vermelho/.test(C.systemPromptFor('rabisco')),
  'prompt Rabisco protege a frase e a assinatura');
ok(C.buildMessages([{ role: 'user', content: 'oi' }], [], [], 'rabisco')[0].content === C.systemPromptFor('rabisco'),
  'mensagens usam o prompt da marca da sessão');
ok(!C.wantsSearch('faz um reels com esta frase: a calma fica', 'rabisco'),
  'Rabisco não busca estudo');
const wdLink = C.buildPostLink(found, S, './', 'webdiet');
const wdNorm = S.normalizeSpec('cartao', S.parseRoute(wdLink.slice(2), '').params.spec);
ok(!wdNorm.spec.tema && wdNorm.spec.handle === '@webdiet.com.br' && wdNorm.spec.swatch === 'grafite',
  'trocar para WebDiet muda tema, @ e variante da peça');
const vmDeNovo = S.normalizeSpec('cartao', S.parseRoute(C.buildPostLink(found, S, './').slice(2), '').params.spec);
ok(vmDeNovo.spec.tema === 'viviomed' && vmDeNovo.spec.handle === '@vivio.med',
  'sem troca, a peça continua VivioMed (padrão intacto)');
const rab = C.extractSpecBlock('```spec-json\n{"tipo":"reels","text":"O que eu planto em silêncio, floresce em voz alta.","legenda":"Que floresça."}\n```');
ok(C.specProblem(rab, S, 'rabisco').length === 0, 'reel Rabisco vive da frase, sem capa científica');
const rabLink = C.buildPostLink(rab, S, './', 'rabisco');
ok(rabLink.startsWith('./#texto?') && rabLink.includes('theme=nanquim') &&
   S.parseRoute(rabLink.slice(2), '').params.text === 'O que eu planto em silêncio, floresce em voz alta.',
  'frase do Rabisco intacta, tema nanquim (papel, cursiva, assinatura)');
ok(/id="marcas"/.test(html) && /data-marca="rabisco"/.test(html) &&
   /sessionStorage/.test(html), 'seletor de marca de um toque, só na sessão');
ok(/montagem-rabisco/.test(html) && /videos-recentes/.test(html),
  'card Rabisco monta o reel com vídeo local recente');


const indexHtml = require('fs').readFileSync(__dirname + '/../index.html', 'utf8');
ok(/id="brandBar"/.test(indexHtml) && /data-brand="viviomed"/.test(indexHtml) &&
   /data-brand="webdiet"/.test(indexHtml) && /data-brand="rabisco"/.test(indexHtml) &&
   /header\.top\{position:sticky/.test(indexHtml),
  'app: seletor dos 3 temas fixo no topo, sempre visível');
ok(/function chooseBrand/.test(indexHtml) && /chooseTheme\('nanquim'\)/.test(indexHtml) &&
   /TNTGen\.setTema/.test(indexHtml),
  'topo troca editor e gerador; Rabisco é o nanquim');
ok(/#marcas\{[^}]*position:sticky/.test(html), 'chat: seletor de marca grudado no topo');


// ---- o chat herda a marca do tema atual e assume a direção de arte dela
const fsA = require('fs'), pathA = require('path');
['viviomed', 'webdiet'].forEach(function (id) {
  const cfg = C.parseArtConfig(fsA.readFileSync(pathA.join(__dirname, '..', 'direcao-arte', id + '.md'), 'utf8'));
  ok(cfg && cfg.marca === id && cfg.planos.retrato && cfg.planos.tech, 'bíblia ' + id + ' tem bloco JSON válido com planos');
  const ctx = C.artDirectionContext(cfg);
  ok(ctx.indexOf(cfg.nome) >= 0 && ctx.indexOf(cfg.handle) >= 0 && /Planos de foto disponíveis/.test(ctx) && /Nunca na foto/.test(ctx),
    'contexto de arte ' + id + ' leva nome, planos e proibições');
});
ok(/#121418/.test(C.artDirectionContext(C.parseArtConfig(fsA.readFileSync(pathA.join(__dirname, '..', 'direcao-arte', 'viviomed.md'), 'utf8')))) &&
   /#E4482B/.test(C.artDirectionContext(C.parseArtConfig(fsA.readFileSync(pathA.join(__dirname, '..', 'direcao-arte', 'webdiet.md'), 'utf8')))),
  'cada marca leva a própria paleta, sem misturar');
ok(C.parseArtConfig('sem bloco') === null && C.parseArtConfig('```json\n{quebrado\n```') === null, 'bíblia inválida vira null, nunca erro');
ok(/function syncChatLink/.test(indexHtml) && /'chat-local\.html\?marca='/.test(indexHtml) && /syncChatLink\(atual\)/.test(indexHtml),
  'app: o link do chat leva a marca do tema atual');
ok(/loadArt\(marcaAtual\)/.test(html) && /theme-color/.test(html), 'chat: carrega a direção de arte da marca e pinta o tema do navegador');

console.log('chat-local tests OK (' + n + ' checagens)');
