# Texto no Traço · acompanhador local · v2.1

Central local de produção das marcas **VivioMed** (`@vivio.med`) e
**Rabisco** (`@vicmartellacci`), rodando só em `127.0.0.1:8765`, no MacBook
de Victor. O app do Dock abre o WKWebView em `/painel.html`; o servidor é
`agente-local.py`, com biblioteca padrão do Python, sem framework e sem
chave de nuvem.

O que ele faz: mostra a saúde das contas e das produções, recebe pedidos
para as IAs, acompanha a fila, deixa revisar/editar a peça pronta, reúne as
análises do Instagram e só publica depois de um ok explícito. Também guarda
o que já está publicado e usa isso para não repropor peça que já saiu.

> Estado em 17/12/2026. O histórico v1.1–v1.17 fica no git e a versão
> anterior deste texto está em `backups/2026-12/README.md.bak-v2-1-20261216`.
> O mapa técnico novo é [`MAPA-APP-20261216.md`](MAPA-APP-20261216.md).

## Abrir, religar e conferir

- **No Dock**: `Texto no Traço` → `~/IA-Local/build/Texto no Traço.app`.
- **No terminal**: `zsh ~/Projetos/texto-no-traco/abrir-eme.sh` abre o
  acompanhador; se o servidor caiu, pede o LaunchAgent de volta.
- **Login automático**: LaunchAgent `com.victor.eme-local`, com
  `KeepAlive`. O instalador é `instalar-eme-automatico.sh`.
- **Saúde**: `curl -s http://127.0.0.1:8765/api/status` mostra versão,
  uptime, endpoints e se já existe chave do Instagram guardada no Mac.
- **Log**: `~/IA-Local/logs/eme-local.log`.
- **Versão viva**: o painel pergunta `/api/versao`; quando código ou tela
  mudam, recarrega sozinho se não houver edição em andamento. Código
  quebrado é rejeitado antes do restart, e o vigia nunca reinicia no meio
  de um job local.

### Chave do Instagram

A chave do Worker pode estar em `~/.config/paineis-ig/mcp.key`. Quando
existe, o servidor usa a chave dele para ler e publicar e o painel **não**
pede convite de novo. O convite digitado no painel (localStorage
`wd.mcp.convite`) é só o caminho alternativo para um Mac sem chave. O
painel não mostra o antigo cartão "Conectar as contas" quando o feed já
está respondendo.

## A jornada de execução

### Visão geral (`#/`)

- "Sua próxima ação": mostra peças prontas esperando decisão (com atalho
  para abrir a peça direto), produção em andamento ou o estado tranquilo.
- Cards das marcas com seguidores, alcance e visitas, progresso da meta,
  contadores de produção/prontas/publicadas, leitura do Instagram e os
  últimos posts. O Rabisco usa a paleta de papel e tinta; a VivioMed usa
  preto e lima.
- `Análises` e todo o detalhamento ficam dentro da marca, não empurram a
  jornada para baixo.

### Marca (`#/viviomed`, `#/rabisco`)

Duas abas:

1. **Jornada** — a fila de trabalho.
   - **Nova criação**: escolhe a IA, o tema e o tipo. O botão registra o
     pedido e desabilita durante o envio; o pedido não duplica com duplo
     clique. Muse é a rota automática (a ronda externa pega o pedido);
     Manus/Grok/Claude viram pedido pronto para copiar; a IA local leve
     gera só texto neste Mac. **Sugerir temas** usa o modelo local com o
     feed atual e só devolve pauta fora do que já foi publicado.
   - **Produção**: uma linha por pedido em produção, com dono, etapa,
     tempo desde a última etapa, pedido completo e ações **Copiar pedido**
     e **Cancelar pedido**. O bloco do motor local aparece separado e
     nenhum pedido some quando o motor está trabalhando.
   - **Prontas para decidir**: cards com miniatura, estado, legenda e
     frase. Só fica aqui o que ainda não está no feed: se a peça foi
     publicada por fora, a sincronização a move para Publicadas e grava o
     link. O botão Revisar abre a mesa de aprovação.
   - **Mesa de aprovação**: editor completo com palco renderizado no
     canvas, miniaturas, texto, foto, layout, cor, assinatura, legenda e
     as 3 frases. O mockup do Instagram fica ao lado. **Publicar agora**
     aparece no topo e no fim; o botão desabilita enquanto publica.
   - **Publicadas**: acervo das peças marcadas como publicadas.
   - **Histórico e variação** (recolhido): pedidos cancelados, peças
     negadas (restauráveis) e os combos já propostos, para variar.
2. **Análises** — seguidores, alcance, visitas, contas engajadas, gasto
   declarado, custo por mil, alcance por post, alcance diário, tabela
   ordenável e o feed recente. A API do Instagram não dá gasto nem
   seguidores por post; o painel guarda o que for marcado no aparelho.

### Guardas de segurança da edição

- Qualquer alteração não aplicada (editor, design, legenda, frases,
  título ou escolha) liga o aviso **"alterações não aplicadas"** e bloqueia
  saída da peça sem confirmação.
- O recarregamento automático por versão e o `beforeunload` também esperam
  a edição ser aplicada. Só `Aplicar edição`, `Guardar escolha`, publicar
  ou agendar persistem; cancelar/negar pedem confirmação.
- `Guardar escolha` agora também aplica a edição pendente antes de salvar.
- Modal de confirmação fecha com Esc e prende o foco no próprio diálogo.

## Infraestrutura e contrato do servidor

| Peça | Onde |
|---|---|
| Interface | `painel.html` (inline, fontes locais em `fontes/`) |
| Servidor | `agente-local.py` (ThreadingHTTPServer, 127.0.0.1:8765) |
| Entrada | `index.html` redireciona para `painel.html` |
| Dados do acompanhador | `criacoes.json` (por marca), `escolhas-post.json` |
| Memória do Instagram | `instagram-cache.json` (feed+insights, recriado sozinho) |
| Inteligência de publicados | `instagram_intel.py` (sem rede, testável) |
| Mídia servida | `~/IA-Local/saidas` via `/midia/<arquivo>` |
| Chave do Instagram | `~/.config/paineis-ig/mcp.key` |
| Worker do Instagram | `webdiet-mcp.vmartellacci.workers.dev` |

Endpoints principais da jornada:

- `GET /api/painel/estado?marca=` — criações ativas, descartadas, resumo,
  peças do motor, histórico e IAs.
- `POST /api/painel/pedido` — registra um pedido de nova criação.
- `POST /api/painel/criacao/decisao` — guardar, produzir, descartar,
  restaurar, agendar, cancelar agendamento, publicada.
- `POST /api/painel/editor` — aplica telas renderizadas e edição.
- `POST /api/painel/sugerir` — frases, legenda e temas com o modelo local;
  temas e legendas recebem a lista do que já está publicado.
- `GET /api/painel/publicadas?marca=` — publicados do feed + histórico
  local, datas, links e melhores alcances; é a memória que as IAs leem.
- `GET /api/status` — saúde, versão, uptime, `chave_instagram`.
- `GET /api/versao` — hash/versão dos arquivos do app.
- `GET /api/instagram/*` — proxy local para o Worker (a chave nunca vai
  para a página; o servidor usa a chave guardada quando existe).

Produção de mídia e as integrações antigas (imagem, vídeo, Reels, poesia,
conhecimento, OpenBot) continuam no servidor e nos módulos ao lado. O
acompanhador é a porta de entrada; a interface v1 (chat-local, gerador,
dash) foi removida do app em 15/12/2026 e está no git/backups.

### Notas de v2.1

- **Conta**: o falso "falta convite" sumiu; o servidor informa se tem chave
  e o painel usa isso.
- **Fila**: pedidos em produção não somem mais atrás do motor; cancelar
  devolve o card ao histórico e restaurar recupera o estado anterior.
- **Fim da jornada**: publicar direto do topo, com botão travado durante o
  envio e rótulo consistente; o mockup e o aviso de alterações pendentes
  ficam na mesma mesa.
- **Visual**: Fraunces + DM Sans locais, marca "V." coerente com o ícone,
  hierarquia por etapas, paleta por marca, estados vazios acionáveis,
  foco visível, redução de movimento e layout sem rolagem lateral no
  celular.
- **Servidor**: `_decidir_restart` espera job local terminar sem timeout
  destrutivo; `/api/status` ganhou uptime e chave; scripts de abrir/instalar
  apontam para o acompanhador.
- **Limpeza**: 29 `.bak` soltos da raiz foram para `backups/2026-12`;
  testes antigos da interface v1 foram para `tests/legacy-v1`.

### Otimização local (16/12, noite)

- **Qwen/Splash**: sugestões curtas rodam sem raciocínio e respondem em
  ~0,5 s; posts completos locais usam esforço baixo com fallback. O modelo
  fica quente por 30 min, o vigia e o Splash usam a mesma janela, e o
  cache de prefixo agora é persistente em disco (prompt longo cai de
  ~1,0 s para ~0,09 s depois de reiniciar o Splash).
- **Status e início**: `/health` + `/v1/models` + `ps` têm cache de 0,5 s;
  a espera de subida virou polling de 0,5 s; zumbi do Splash é recolhido
  em vez de bloquear uma nova subida.
- **Imagens**: o script de tinta ganhou caminho Numpy (1,4 s → 0,39 s em
  1024×1280, saída equivalente), o preset de modelo viaja no payload do
  Draw Things, o negativo sem efeito (guidance 1) não é codificado, cópias
  na raiz viraram hardlink e o servidor lê só a faixa pedida de vídeo.
- **Falha rápida e fila**: API Server desligado é detectado em ~5 s em
  vez de 90 s; workflows legados entram na fila pesada e liberam o
  Splash (não só o Ollama).
- **Medições e como repetir**: [`PERFORMANCE.md`](PERFORMANCE.md).

### Inteligência de publicados (17/12, manhã)

- **Sincronização**: `agente-local.py` lê feed e insights no Worker ao
  subir e a cada 5 min, mesmo com o painel fechado. As leituras do próprio
  painel alimentam o mesmo cache; publicar/apagar por qualquer rota do
  app dispara nova leitura. O cache fica em `instagram-cache.json`
  (execução, fora do git) e insights são renovados a cada três ciclos.
  A memória de publicados é rolante: o que já apareceu no feed fica
  guardado mesmo depois de sair da janela atual do Graph.
- **Reconciliação**: toda peça com legenda em `pronta`/`produzindo` é
  comparada ao feed e ao histórico `publicada` da marca (legenda,
  primeira linha e título). Se já está no Instagram, ganha
  `estado: publicada`, o link do post, `publicada_em`, e perde
  agendamento. Pedido em produção ainda sem legenda não é confundido
  com publicação pelo título. Foi assim que "Peso leve
  com manguito" saiu das prontas da VivioMed depois de publicada por
  fora: a tela caiu de 3 para 2 peças prontas, sem tocar no Rabisco.
- **Porta de entrada**: `POST /api/painel/criacao` recusa `pronta`/
  `produzindo` que repita uma legenda ou título já publicado (inclusive
  peça local que sumiu do feed) com HTTP 409, `duplicada: true` e o post
  encontrado em `ja_publicado`. Mesmo assunto com ângulo novo continua
  passando; o que reprova é a mesma peça. A IA local de texto passa pela
  mesma checagem antes de ir para as prontas.
- **Inteligência dos pedidos**: todo pedido novo (Muse ou manual) e toda
  refação levam no texto "Já publicados no Instagram desta marca" com as
  25 publicações mais recentes (título+primeira linha+data) e até 3
  posts de maior alcance dos insights. O gerador de frases/legendas e a
  sugestão de temas usam a mesma memória; tema igual a post publicado é
  filtrado antes de aparecer.
- **Para conferir**: `GET /api/painel/publicadas?marca=viviomed` (ou
  `rabisco`) devolve publicados, `fora_do_feed`, data da última leitura
  e melhores posts. O limite é o feed do Graph: Story publicado fora do
  app não entra nessa lista. O contexto compartilhado dos agentes no
  OpenBot ganhou a regra de não repetir e de não reenviar depois de 409.

> O API Server do Draw Things está desligado nesta instalação (porta 7860
> não responde). Para usar os endpoints de geração de imagem, ligue
> Settings → Advanced → API Server (HTTP, 127.0.0.1, 7860). Enquanto
> estiver desligado, o app falha rápido e explica o passo em vez de
> esperar 90 s.

## Testes

Gate atual, sem depender de Playwright:

```sh
zsh ~/Projetos/texto-no-traco/tests/rodar.sh
```

Ele checa sintaxe dos scripts inline, `vault.test.js`,
`painel-v2.test.py`, `local-fast.test.py`, `instagram-intel.test.py`,
`proxy-instagram.test.py` e `direcao-arte.test.py`.
Os testes da interface v1 que dependiam de arquivos já removidos estão em
`tests/legacy-v1/` e não são gate da versão atual. Para ver a saúde de uma
instalação viva, use o `/api/status` e o log do LaunchAgent acima.

## Limites conhecidos

- O acompanhador mostra **VivioMed e Rabisco**, as duas contas que o
  bridge atual do Instagram atende. WebDiet ainda existe no servidor e em
  workflows, mas não tem conta conectada nem aparece no painel.
- Muse, Manus, Grok e Claude são entregas/handoffs: o app registra, mostra
  e copia o pedido, mas só a IA local executa texto dentro dele. As outras
  IAs precisam de um agente externo que pegue o pedido.
- O preview do editor renderiza no canvas do próprio painel; o que sai
  publicado é a imagem renderizada. Foto nova, vídeo e modelo novo pedem
  produção, por desenho.
- Análises dependem do feed do Instagram; sem rede/token o painel mantém o
  último dado guardado e diz que a leitura está velha.
- A checagem de repetição é textual contra o feed e o histórico local
  (legenda, primeira linha, título). Story publicado fora do app não
  aparece no feed do Graph e não é detectado; peça publicada pelo app
  continua marcada localmente.
- O app é para o Mac local; não há acesso por celular nem servidor público.
