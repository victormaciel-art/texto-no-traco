# WebDiet posts (texto no traço) · v1.6

App ao vivo: https://vmartellacci.github.io/texto-no-traco/

App de arquivo único (`index.html`, sem build, sem servidor) para criar posts do @vicmartellacci com o efeito de **texto em pincel**: você escolhe a imagem, desenha uma curva com o dedo e a frase se repete ao longo do traço.

## Como usar no iPhone (Safari)

1. Abra o app no **Safari** (de preferência pela URL do GitHub Pages, não pelo app Arquivos, para as fontes e o ícone carregarem). Toque em **Compartilhar → Adicionar à Tela de Início**. O atalho usa o ícone creme com o laço “o” e o ponto vermelho, e abre em tela cheia.
2. **Fundo**: toque em *Escolher da galeria* ou use um fundo liso (creme `#F4EFE6` por padrão). Escolha o formato: Reel/Story, Post ou Quadrado.
3. **Texto**: escreva a frase, escolha a fonte e se ela repete ao longo do traço.
4. **Desenhe** com o dedo sobre a imagem. A página não rola enquanto você desenha. Cada traço novo é uma linha de texto. *Desfazer* remove o último, *Inverter* troca o sentido do último traço (útil se o texto saiu de cabeça para baixo), *Limpar* apaga tudo (toque duas vezes).
5. **Estilo**: tamanho, espaçamento, subir/descer o texto, cor, sombra, mostrar a linha, assinatura “o” com ponto vermelho.
6. **Exportar PNG** → *Compartilhar / salvar* → *Salvar imagem* (vai para o Fotos).
7. **Animar**: escolha *Escrever* (letra por letra) ou *Fluir* (texto correndo pela curva), duração de 4 a 10 s, *Pré-visualizar* e *Gravar vídeo*. No Safari o resultado sai em **MP4**; depois toque em *Compartilhar / salvar* → *Salvar vídeo*.

O projeto (frase, ajustes e traços) é salvo sozinho neste aparelho. A foto também é guardada, se não for pesada demais.

Easter egg: digite `martela` na frase. Ou toque 5 vezes no nome lá em cima.

## Chat local (Ême) e marcas

`chat-local.html` + `agente-local.py` + `midia_local.py`: o Ême roda no Mac do Victor (Ollama/Qwen4 local, porta 8765 pelo `abrir.sh` do projeto local) e monta a peça para aprovação. Nada publica sem o toque dele.

Marca em um toque, no topo do chat e na home do app: **VivioMed** (`@vivio.med`, preto com lima, tema protegido pelo cofre), **WebDiet** (`@webdiet.com.br`, grafite e coral) e **Rabisco** (`@vicmartellacci`, papel off-white, traço rabiscado, frase cursiva, assinatura com ponto vermelho). VivioMed é o padrão sempre; trocar vale só para a sessão e também acontece se ele pedir a marca na mensagem. A identidade entra na peça (tema, @ e variante), não só no rótulo. Formato é perguntado quando ele não diz.

Para o Ême subir sozinho no login do Mac, uma vez só: `zsh ~/Projetos/texto-no-traco/instalar-eme-automatico.sh` (LaunchAgent `com.victor.eme-local`, religa se cair). Depois é só abrir http://127.0.0.1:8765/chat-local.html. O `abrir-eme.sh`, na mesma pasta, é o caminho de um clique: abre, religa ou instala, nessa ordem.

No Rabisco, a frase é dele palavra por palavra e o reel é montado no Mac pelo agente (`/api/midia/montagem-rabisco`): frase e assinatura em fonte real sobre o clipe local mais recente de Downloads/saídas, 1080x1920, sem música.

## Limitações conhecidas
- A gravação de vídeo precisa de Safari com iOS 14.3 ou mais novo, aberto direto no Safari (não dentro de navegadores embutidos como os do Instagram e do WhatsApp). Se não houver suporte, o app avisa e o PNG continua funcionando.
- Em iPhones mais antigos, 1080p pode travar ou sair vazio: use a qualidade **720p**.
- A gravação roda em tempo real: mantenha a tela acesa e o Safari na frente durante os segundos de gravação.
- O vídeo não tem áudio. Para pôr música, use o Instagram na hora de postar.
- As fontes vêm do Google Fonts (precisa de internet na primeira abertura). Sem rede, entram fontes substitutas.
- O texto é medido letra por letra, sem kerning entre pares. Em fontes serifadas muito apertadas, ajuste o espaçamento.
- Ao trocar de formato, os traços ficam centralizados e sem esticar.


## Publicação
O endereço previsto é https://vmartellacci.github.io/texto-no-traco/

Na primeira vez, ligue o GitHub Pages neste repositório: **Settings → Pages → Source: GitHub Actions**, e depois rode de novo o workflow `pages` (aba Actions). Sem esse passo, a URL responde 404. O conector usado para publicar não consegue ligar o Pages sozinho (não tem ferramenta de Pages nem chamada REST genérica), e o `GITHUB_TOKEN` do Actions também não tem permissão para criar o site na primeira vez.

Como alternativa mais simples: **Settings → Pages → Deploy from a branch → main → / (root)**. O app abre, mas o ícone PNG de 180×180 da Tela de Início não entra nesse modo (o conector só envia arquivos de texto; os PNGs são gerados no workflow).

## Testes
- `node --check` no script do `index.html`.
- `node tests/geometry.test.js`: testa suavização, reamostragem e posicionamento das letras.
- `python3 tests/headless_test.py`: roda o app no Chrome headless (Playwright), desenha traços, exporta os PNGs de `samples/` e grava dois vídeos MP4 de teste.

## v1.1

- **Temas**: *Nanquim (Victor)* — fundo creme, tinta, assinatura com ponto vermelho — e *WebDiet* — identidade da marca (variantes Grafite, Lima, Verde e Claro; fonte Fraunces; símbolo da marca; arroba no topo). Trocar de tema troca a identidade inteira.
- **Modo Bloco**: texto em linhas, alinhado à esquerda, com quebra automática. `*palavra*` vira negrito (opcionalmente na cor de destaque) e `|` quebra a linha. O modo Curva continua funcionando em qualquer tema.
- **Logo do tema**: o símbolo da WebDiet vem embutido (Victor é sócio e autorizou). Dá para trocar por outro PNG/SVG/JPG; a troca fica só no aparelho (localStorage).
- **Auto-contorno**: com uma foto, o botão ✦ acha o objeto principal (cor Lab contra os cantos + branco de prato, morfologia, contorno + casco convexo/elipse, tudo em JS no navegador, sem API) e propõe a frase correndo por fora dele (contorno completo/visível, arco superior, arco inferior). O resultado é um traço comum: dá para desfazer, animar, exportar ou desenhar por cima.
- Testes: `node tests/geometry.test.js`, `node tests/autocontour.test.js`, `tests/check_js.sh`, `python3 tests/headless_test.py`, `python3 tests/theme_auto_test.py`.


## v1.2

- O tema WebDiet passou a ser só a **identidade** (paleta, Fraunces, logo, @handle, ênfase de `*palavra*`, famílias de layout). Não impõe mais a cena da placa na praia nem o painel com grão.
- O fundo é a foto do usuário (com véu, cartão ou faixa de cor, como no feed) ou uma cor lisa da marca.
- As variantes Grafite, Lima, Verde e Claro são swatches: um toque acerta fundo, texto, acento e o tint do logo.
- Quatro layouts opcionais, todos pensados para funcionar por cima da foto: *Sobre a foto*, *Cartão*, *Faixa* e *Tipográfico*.
- Curva e auto-contorno herdam fonte e, quando o contraste deixa, a cor do tema.
- Nanquim (Victor) segue separado e igual: creme, tinta, Caveat, assinatura.
- Estudo do feed em `/workspace/referencias/webdiet/estilo.md` e imagens em `referencias/webdiet/feed/`.

## v1.3

**Auto-contorno liso e ajustável.**

- **O que estava torto na v1.2:** o caminho padrão era o contorno do *casco poligonal* de uma máscara irregular: topo quase reto com cantos apertados (curvatura de 0,3 a 6,7 mil-ésimos por px), texto centrado sobre a linha (cruzava o aro do prato), tamanho único e espaçamento fixo.
- **Agora:** o app ajusta uma **elipse** (mínimos quadrados aparados nas bordas do objeto, inflada até a borda externa) ou uma **forma suave** (casco passa-baixa). A curva final é uma spline cúbica periódica por 8 nós, reamostrada por comprimento de arco; a linha do texto fica deslocada `distância + 0,37 × tamanho`, então a **folga até o objeto é constante**.
- **Texto ajustado ao arco:** tamanho e espaçamento automáticos preenchem ~96% do arco centrado; em laço fechado o número de repetições é inteiro e o espaçamento fecha a emenda; o arco inferior sempre lê da esquerda para a direita (nunca de cabeça para baixo).
- **Ajuste à mão (toque):** bolinhas brancas nos nós da curva (concentradas no trecho visível), bolinha vermelha move tudo; controles **Posição**, **Tamanho**, **Espaçamento** e **Distância**; botão **↻ Reajustar automático**; **Alças** liga/desliga. Tudo entra no **Desfazer** (um passo por gesto). PNG e MP4 usam o caminho ajustado; as alças só aparecem na tela. O modelo é gravado no projeto (localStorage).
- **Tolerância do traço** (`validateTrace`, contribuição do Victor): traço desenhado à mão que vira texto ilegível (virada brusca, curva fechada demais para a fonte, cruzamento, espiral) é recusado com o motivo. O mesmo teste vale para o auto-contorno e para o arrasto das alças: um ajuste que deformaria o texto é recusado e a curva fica onde estava.
- Testes: `bash tests/check_js.sh`, `node tests/geometry.test.js`, `node tests/autocontour.test.js`, `node tests/smoothness.test.js`, `node tests/trace-tolerance.test.js`, `python3 tests/v13_adjust_test.py` (alças, sliders, desfazer, reajustar, persistência, vídeo, laço fechado, tolerância), `python3 tests/headless_test.py`, `python3 tests/theme_auto_test.py`.


## v1.4 · WebDiet posts: três tipos de post em um app

App ao vivo: https://vmartellacci.github.io/texto-no-traco/ (a mesma URL de antes).

**Primeira tela: tipo de post.** Ao abrir, você escolhe:

1. **Texto no Traço**: o editor de sempre (curva, auto-contorno, Bloco, animação em vídeo). Tudo da v1.3 continua: `validateTrace`, alças do contorno, projeto salvo no aparelho, easter egg.
2. **Post com cartão**: um post de foto com a marca WebDiet. Layouts: Cartão, Sobre a foto (degradê), Faixa e Tipográfico. Foto da galeria ou busca livre (Openverse e Wikimedia Commons, só licenças que permitem uso comercial; o crédito entra sozinho). Etiqueta, manchete (`*destaque*`, `|` quebra linha), subtítulo, formato Post 1080×1350 ou Story 1080×1920, cor da marca. O texto vai para a zona mais calma da foto e o contraste se ajusta sozinho.
3. **Carrossel científico**: capa editorial inspirada em jornalismo de bem-estar (foto com degradê + pílula + manchete) e slides em papel claro: *Achado* (texto + foto), *Números* (número grande, barras, tabela), *Na prática* (lista) e *Fonte e limites* (referência, limitações, crédito da foto). Editor de slides em acordeão (subir, descer, remover), JSON para importar/exportar e um exemplo pronto (GLP-1 e massa magra). Exporta todos os slides em PNG de uma vez; no iPhone, “Compartilhar / salvar” leva os slides juntos para o Fotos.

Para trocar de tipo: barra no topo (Texto no traço · Cartão · Carrossel) ou o botão **Início**. Endereços diretos: `#texto`, `#cartao`, `#carrossel`. Cada tipo guarda o seu projeto no aparelho (Texto no Traço em `tnt.project.v1`, os outros dois em `tnt.gen.v1`, cada um com `tipo`); a tela inicial mostra “em andamento” nos tipos que têm projeto.

**Tudo em WebDiet.** O app inteiro (botões, painéis, fontes e cores) usa a identidade WebDiet: Fraunces + DM Sans, grafite `#343839`, lima `#DBE826`, creme, símbolo da marca. Projetos novos de Texto no Traço abrem no tema WebDiet. O **Nanquim (Victor)** continua em *Fundo → Tema*, sem mudanças (o teste compara o PNG com o da v1.3, pixel a pixel). Ícone e manifesto também são WebDiet.

**Celular (iPhone/Safari).** Alvos de toque de 44 px ou mais, margens de área segura (entalhe e barra inferior), sem rolagem horizontal, campos de 16 px (o Safari não dá zoom), prévia fixa no topo.

**Arquivos.** `index.html` (app e editor Texto no Traço), `gerador.js` (renderizador compartilhado da capa e dos slides), `gerador-ui.js` (tela de escolha + interface dos dois tipos novos). O fluxo de publicação copia os três. O código-fonte da v1.4 é gerado por `build-notes/build_v14.sh` (`index.v1.3.html` + `patch_v14.py` + gabaritos).

**Testes.** `bash tests/check_js.sh`, `node tests/geometry.test.js`, `node tests/autocontour.test.js`, `node tests/smoothness.test.js`, `node tests/trace-tolerance.test.js`, `python3 tests/v13_adjust_test.py`, `python3 tests/headless_test.py`, `python3 tests/theme_auto_test.py` e o novo `python3 tests/v14_types_test.py` (tela de escolha, os três tipos em 390×844 com exportação de PNG, persistência, Nanquim idêntico à v1.3, rolagem horizontal, alvos de toque). Capturas em `samples/v14-*.png`. A foto de teste `tests/photo-glp1-cc-by.jpg` é de Shixart1985 (Wikimedia Commons, CC BY 2.0).

**Limites.** A busca de fotos roda no navegador (Openverse e Wikimedia têm CORS); alguns servidores bloqueiam: nesse caso baixe e escolha da galeria. Foto de terceiros só com autorização. O gerador não confere números de estudo. Um projeto salvo por tipo (não há lista de projetos).

## v1.5 · jornada revisada + links diretos

Auditoria de uso em 390×844 (toque), como nutricionista no primeiro uso. Corrigido:

- **Manchete longa travava o Post com cartão com foto** (prévia congelava com "Erro ao desenhar"). Agora o texto encolhe para caber (cartão, sobre a foto, faixa, tipográfico e títulos dos slides) e avisa.
- **Post com cartão começa vazio**: a prévia mostra um exemplo em cinza ("Texto de exemplo…"), o campo fica limpo (antes exportava "Escreva sua manchete aqui" sem avisar). Exportar sem manchete leva ao campo; carrossel com textos de modelo pede confirmação.
- **Primeiro uso do Texto no Traço**: abre na aba Texto; tocar no palco vazio abre o campo; foto e "frase em volta do objeto" também estão na aba Texto (fluxo inteiro sem trocar de aba). Na aba Fundo a foto vem primeiro.
- **Carrossel**: cartão de primeiro uso com "Ver exemplo pronto" (antes ficava no fim da aba Slides); sem confirmação quando o projeto está intocado.
- Botões **Próximo →** no fim de cada aba; busca de foto rola até os resultados e diz se a internet falhou; **Recomeçar** (antes "Novo") guarda a versão anterior; "Versão anterior guardada. Restaurar" na tela inicial.
- Textos: "Película" → "Escurecer", "Alças" → "Bolinhas", "Etiqueta (pílula)" → "selo no topo", "JSON" → "Avançado: copiar ou colar o post". Selo "em andamento" não cobre mais o título. Em teclado aberto, a prévia encolhe.

**Links diretos** (contrato em [`SPEC.md`](SPEC.md)): `#carrossel?spec=<base64url JSON>`, `#cartao?spec=…`, `#texto?text=…&theme=…`, e `?specUrl=<https>`. Abrem como projeto novo; o anterior vira backup restaurável. Validação em `spec.js`.

**Arquivos novos**: `spec.js`, `SPEC.md`. **Build**: a partir da v1.5 o `index.html` e o `gerador-ui.js` vêm de `build-notes/build_v15.sh` (cópias da v1.4 + `patch_v15*.py`); `gerador.js` é editado direto.

**Testes novos**: `node tests/spec.test.js`, `python3 tests/v15_journey_test.py`. Auditoria e capturas antes/depois: `audit/` (`v14/` = ao vivo antes, `v15/` = depois).

## v1.6 · Conectar com minha IA
- **Cartão novo na tela inicial** e rota **`#conectar`**: mostra o endereço MCP pessoal com o botão **Copiar endereço**, abas para **Claude** (botão que abre o claude.ai com o conector já preenchido), **ChatGPT**, **Grok**, **Muse** (dizendo com franqueza que não há caminho oficial e oferecendo o plano B por JSON) e **Outros** (Cursor com instalação em um toque, Claude Code, VS Code). Termina com **Teste agora**, que copia um prompt pronto.
- **Convite**: `…/texto-no-traco/#convite=<chave>` guarda a chave **só neste aparelho** (`localStorage`, `wd.mcp.convite`), tira a chave da URL na hora e abre `#conectar`. A chave **não está no código do site**. Sem convite, a tela explica que é preciso um. Dá para remover o convite pelo link no rodapé da tela.
- O endereço aparece mascarado (`…/mcp/••••••••••ABCD`). **Mostrar** revela e **Copiar** copia o endereço completo.
- **Build**: `build-notes/build_v16.sh` (v1.5 + `patch_v16_conectar.py`). **Teste**: `python3 tests/v16_conectar_test.py`, com chave falsa.


## v1.7 · tema protegido
Temas protegidos ficam cifrados em `pack.js` (AES-GCM 256, chave PBKDF2-SHA256 com 310 mil voltas, sal e IV aleatórios) e são abertos no navegador por `vault.js` com a senha. O código público não tem nenhum dado do tema. "Lembrar neste aparelho" guarda só a chave derivada; "Bloquear" apaga a chave e devolve os projetos ao tema padrão.
- **Tudo muda com o tema**: ao destravar, o topo ("VivioMed posts"), o título da aba e os arquivos exportados (`viviomed-post-…`, `viviomed-carrossel-…`) seguem o tema; o símbolo WebDiet do topo some. O manifesto e os ícones são da instalação (PWA) e não mudam. A tela Conectar continua WebDiet de propósito: o servidor MCP é o da WebDiet (não existe um MCP VivioMed).
- **Trancado, nada vaza**: projeto salvo com tema protegido abre em WebDiet sem mostrar arroba, cores ou variante da marca; se a senha abrir, tudo volta (inclusive o exemplo do carrossel, quando o tema traz `meta.example` / `meta.exampleLabel`).
- **Cofre**: se o pacote não carregar (sem rede), a chave lembrada não é apagada e a janela avisa que não conseguiu carregar — "Senha incorreta." só aparece quando a senha não abre o pacote.
- **Projeto novo abre no tema destravado**: com o cofre destravado (chave lembrada no boot ou senha digitada na sessão), todo projeto novo dos três tipos abre no tema protegido, com topo e título da aba seguindo; o destrave no boot alcança até o projeto novo já aberto e intocado. Projetos salvos mantêm o próprio tema, e com o cofre trancado tudo continua WebDiet. Bloquear volta ao padrão WebDiet. "Projeto novo" inclui o salvo e intocado (igual ao padrão, sem foto): o app guarda o spec a cada abertura, então o cartão/carrossel já visitado não pode bloquear a troca; um spec com tema 'webdiet' conta como sem tema próprio. `TNT.registerTheme` espelha o registro no `WD` quando o objeto já traz a impl do gerador (`renderSlide` + `meta`).
- **Arranque no tema destravado**: com a chave lembrada, a primeira pintura espera o destrave (`TNTVault.ready`, fallback de 1,5 s para WebDiet) para o app já nascer no tema destravado, sem flash de WebDiet — nenhum passo extra do usuário. Sem chave lembrada ou sem rede, abre em WebDiet na hora (nunca trava a abertura). Projeto salvo com tema protegido e cofre destravado também já nasce no tema; trancado, a senha é pedida com a tela visível (a senha é o único passo que não dá para automatizar — ela só existe com o usuário).
- **Tema do navegador**: a barra do navegador (`<meta name="theme-color">`, `color-scheme` e fundo da página) acompanha a MARCA do site. WebDiet → cor da variante ativa no Texto e do swatch ativo no gerador (grafite #343839 por padrão); VivioMed → `bgColor` do tema (`X.state.bgColor`, senão `X.meta.themeColor/bgColor`), fallback grafite. O tema Nanquim é do editor, não da marca: com ele a barra continua WebDiet. O manifesto e os ícones da PWA instalada NÃO mudam em tempo de execução.
- **Animar sem travar**: a gravação agora tem saída garantida — se o loop de quadros morrer (exceção no desenho ou aba em segundo plano) ou o gravador falhar, a tela destrava sozinha (watchdog de duração + 8 s; `onstop` com limite de 4 s) e avisa o que houve, em vez de ficar presa em "gravando…". Nada aqui pede passo manual: o destrave é automático. O botão **"Recomeçar tudo"** é a saída manual visível: fica no topo do cartão Animar (antes dos ajustes), em linha própria de largura total — nunca escondido no fim da tela —, para qualquer pré-visualização ou gravação em curso (encerra stream e tracks, limpa flags e timeouts), volta a animação ao início e libera a tela; funciona mesmo no estado travado, porque nunca é desativado durante a gravação. Durante a gravação, o overlay "gravando…" também tem o botão "cancelar" em largura total. O "Fechar" do modal final também nunca trava.
- **"Recomeçar" no Texto no Traço**: o editor agora tem o seu botão, logo abaixo de Desfazer/Inverter/Limpar, em linha própria de largura total — visível sem rolar (o do gerador fica no fim da tela e o Victor não o achou). Pede confirmação e, confirmando, guarda a versão atual como "versão anterior" (a mesma da tela inicial, via `STORE+'.bak'`) e zera o projeto (traço, foto, frase e ajustes voltam ao padrão); para qualquer pré-visualização ou gravação em curso; abre no tema destravado quando o cofre estiver destravado (ou vira quando destravar depois) e em WebDiet quando trancado. "Limpar" continua apagando só o traço.

## v1.8 · motor local e segurança do Instagram
- **Motor local**: ganchos `TNTEngine` (`open`/`render` desenham exatamente o que o **Exportar PNG** desenha) e linha de status do motor de imagens na tela Conectar. O app deixa de mentir quando o motor está desligado.
- **Segurança**: o Instagram passou a exigir o **convite** (Bearer) para conectar, publicar, apagar, status e feed. Conectar é `POST` + URL do diálogo. Sem convite, a tela explica e não tenta.
- **Aviso de token**: o status avisa quando o acesso está perto de vencer (`token_warning` do servidor).
- Teste novo: o Publicar com o convite no aparelho.

## v1.9 · tema VivioMed
- `@vivio.med` como padrão, miolo grafite por padrão, bloco lima menor, fontes do pack com glifos completos (μ incluso).

## v1.10 · fundo de textura (opt-in)
- Fundo de textura só quando o spec pede (`spec.fundo`), com véu calculado por contraste. O gancho entra no KIT do tema sem tocar o pack cifrado.
- `node tests/fundo.test.js` (19 checagens).

## v1.11 · profundidade, foto editorial local e marcas
- **Profundidade**: texto atrás, texto contornado e dashboard na capa e nos slides.
- **Foto editorial local**: geração no Draw Things, com presets, direção de arte e gate.
- **Chat com anexos** e **três marcas num toque**: VivioMed (padrão), WebDiet e Rabisco, no topo do app e do chat.
- **Chat herda a marca** do tema do app e assume a direção de arte da marca.
- **Motor de direção de arte por marca** (`direcao_arte.py`) + filtro de aparência + integração com os workflows.
- **Painel do sistema**: RAM disponível, energia em watts e total de RAM funcionando no servidor.
- **Estratégia de distribuição** no contexto de cada marca (gancho, QMN, sinais) e análise de todos os posts para contas novas.
- **Início em jornada**: conversar, montar, acompanhar; marca única no topo; tema por marca em todo o app.

## v1.12 · profundidade automática
- O motor decide sozinho **palavra, efeito e posição** da camada tipográfica pela foto e pela manchete.
- O app abre pelos dashboards (`dash.js`); o tema troca pela barra do topo.

## v1.13 · dashboards de acompanhamento
- Os dashboards viram a primeira tela, com proporções próprias para acompanhar produção sem entrar no editor.

## v1.14 · navegação na frente
- Navegação principal na frente e dashboards de acompanhamento ao lado.

## v1.15 · produção local sem conector
- Instruções de conector/MCP saem da produção. O convite guardado serve só para publicar pelo servidor.
- Tela de produção local (`producao.html`) na jornada.

## v1.16 · só local, sem celular
- Acesso pelo celular removido: o servidor escuta **só em 127.0.0.1** e quem não é local é recusado. O app limpa cookie e chaves antigas do modo celular.
- Tudo a um toque, na mesma grade.

## v1.17 · versão atual
- Badge v1.17, versão viva (`/api/versao`): a tela recarrega sozinha quando o código muda.

## Motores do servidor (10–15/12, sem versão de interface)

Não mudam a tela, mudam o que o app é capaz de fazer:

- **Poesia Visual** (`poesia_papel.py`): a difusão gera só o papel/cena; frase e assinatura-asset entram por `tinta_no_papel.py`, com tinta assentada na fibra. Cinco estilos (`macro`, `bordas`, `retrato`, `traco`, `cena`), biblioteca de cena que conversa com a frase e **aprendizado** em `aprendizados-poesia.json` (peça aprovada vira referência, cena nova fica guardada, ajuste de receita volta como padrão).
- **Base de conhecimento** (`conhecimento.py`): busca em `aprendizados.jsonl`, `conhecimento-seed.md` e nos documentos vivos do OpenBot; resumo semanal com Europe PMC.
- **Orquestração de memória**: fila única `motor_pesado(tipo)` para imagem, vídeo e texto; descarrega o Qwen antes do lote de imagem, fecha o Draw Things antes do vídeo. Estado em `/api/motores/status` e comandos externos por `motores-comando.json`.
- **Recorte de sujeito** nativo (`ferramentas/recorte-sujeito.swift`, binário em `~/IA-Local/bin`) para o efeito de texto atrás da pessoa.
- **Banco de fotos com nota**: Openverse (mín. 85), Pexels/Unsplash/Pixabay (mín. 75), lado mínimo 1200 px, licença comercial, filtro de museu/gravura/estátua.
- **Consumo e métricas**: barra de consumo instalável, `/api/consumo`, `/api/metrics` (RAM, watts, tok/s do Splash).
- **Instagram insights** (só leitura) para o painel.

## Documentos deste estado
- [`MAPA-APP-20261215.md`](MAPA-APP-20261215.md): mapa completo do app em 15/12/2026 (arquitetura, marcas, motores, gates, testes, lacunas).
- `direcao-arte/<marca>.md`: bíblia de direção de arte lida pelo chat e pelo gerador.
- `WORKFLOWS-MARCAS.md`: workflows por marca e regras editoriais.
- `DESIGN-SYSTEM-VIVIOMED.md`: sistema visual da VivioMed.

## Backups
Arquivos `.bak-*` e pastas `backup-antes-*` ficam em `backups/` (fora do git), com a regra em [`backups/LEIA-ME.md`](backups/LEIA-ME.md).
