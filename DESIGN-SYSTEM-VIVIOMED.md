# VivioMed — Design System

Sistema único para carrossel, cartão, texto no traço, story e Reels.
Tema real conferido no cofre do app em 2026-12-07 (com autorização do
Victor). **Grafite/coral/Fraunces-como-sistema são WebDiet, não VivioMed** —
não confundir. Jeito de contar: @ofitfeed (manchete jornalística, fato
primeiro). Tema VivioMed sempre; WebDiet só se o Victor pedir.

## Cores (tokens reais do tema)

Escuro (padrão):
| Token | Hex | Uso |
|---|---|---|
| bg | `#121418` | fundo preto |
| surface | `#1B1E24` | superfície |
| raised | `#262A31` | elevação |
| border | `#2E323A` | bordas |
| ink | `#F4F3EF` | texto |
| muted | `#9399A4` | texto de apoio |
| lima (acc) | `#C6F432` | acento: palavra-chave, pílulas, número gigante |
| med | `#8A909B` | cinza da marca |
| onAcc | `#121418` | texto sobre lima |

Claro: bg `#F4F3EF`, surface `#FFFFFF`, ink `#121418`, muted `#5B616C`,
acc `#5E8A00`, accT `#4A6E00`.

## Tipografia

- **Fraunces** nos títulos/manchetes (decisão do Victor, 2026-12-07:
  "Mantém Fraunces no preto" — mesmo o tema do app usando Geist).
  Regular na frase, bold na palavra-chave (em lima no escuro).
- **DM Sans** no corpo, etiquetas, @handle, fonte/crédito.
- Fontes locais em `~/workspace/viviomed/fontes/`.

## Componentes

- **Pílula de etiqueta**: fundo lima `#C6F432`, texto `#121418` em DM Sans
  bold caixa alta (ex.: "ESTUDO · NURSING RESEARCH 2026").
- **Manchete**: Fraunces, palavra-chave em lima. Uma ideia por tela.
- **Número gigante**: Fraunces bold em lima (coral é WebDiet, fora).
- **Foto**: editorial, close-up do objeto do tema, profundidade de campo
  rasa, fundo limpo, luz premium, espaço para o texto. Degradê para o
  preto `#121418` no pé. Crédito na arte quando a licença exige.
  Cada tela com a sua imagem, nenhuma repetida (Victor, 2026-12-07).
  Preto é a base, não a peça inteira: foto traz a vida do post, telas
  pretas entram para número e respiro (Victor, 2026-12-07: "Cadê a vida
  do post? Tudo muito black"). Notícia do dia pede chamado de urgência
  na pílula ("LILLY DIVULGOU HOJE").
- **Assinatura**: @vivio.med discreto; fonte citada no fechamento.

## Formatos

- Post 1080×1350 · Story/Reels 1080×1920 · Quadrado 1080×1080 (só texto).
- Layouts: Sobre a foto · Cartão · Faixa · Tipográfico.
- Intercalar o tipo (carrossel → cartão → texto), variar o visual.

## Reels / Story em movimento

- 1080×1920, 30 fps. Estrutura científica: capa (pílula + manchete) →
  o estudo → o achado (número lima) → o detalhe → ressalvas →
  fechamento com fonte e @vivio.med.
- **Tempo de leitura generoso** (Victor, 2026-12-07: "o tempo pra ler
  está muito rápido"): capa ~3,5 s, telas de texto 4,5–5,5 s conforme a
  quantidade de texto, fechamento ~4 s. Total ~24 s.
- Movimento delicado: push-in lento e contínuo na foto com pan suave
  alternando direção; texto entra subindo com fade, separado da foto;
  crossfade de 0,5 s. Nada de zoom tosco.
- **Música embutida**: trilha original calma (piano sintetizado próprio,
  sem licença) pode ir no arquivo. Música licenciada (Einaudi etc.) só
  entra pelo app do Instagram.

## Conteúdo (formato científico)

- Estudo recente (≤ ~6 meses), aberto na fonte real antes de escrever.
- Manchete com fato e número; ressalva honesta sempre.
- **Sem entusiasmo demais** (Victor, 2026-12-07): relevância calibrada —
  mecanismo em animal não é promessa clínica; manchete nunca promete mais
  do que o estudo entrega.
- Fonte citada: autores, revista, ano, DOI. Legenda como matéria curta,
  hashtags VivioMed, nunca @webdiet.com.br nem #webdiet.

## Crescimento orgânico — método Cami (@camilafalk), aprendido 2026-12-10 a pedido do Victor

Aplicar em toda peça VivioMed, sem furar as regras da casa (sem clickbait,
manchete nunca promete mais que o estudo, ressalva honesta, humanizer).

- **Regra Zero:** antes de criar, olhar os posts recentes e os sinais
  (salvamentos e compartilhamentos primeiro; depois views, comentários,
  likes), separando orgânico de impulsionado. Conta pequena: n pequeno,
  não concluir padrão de 1 post.
- **Otimização pro Algoritmo:** desenhar pra permanência, retenção,
  compartilhamento, salvamento, comentário espontâneo e replay. Ao
  entregar a peça ao Victor, explicar quais sinais foram otimizados e por quê.
- **Marketing de Intenção:** intenção clara antes da informação. Início
  desperta curiosidade, comunica benefício específico e puxa pra continuar.
  Não só informar: desejo, identificação ou curiosidade.
- **QMN (Qualidade Mínima de Nicho):** um desconhecido entenderia?
  Quem vê nunca ouviu falar do perfil: conexão em poucos segundos,
  linguagem simples, ritmo acelerado, exemplo concreto. Jargão só traduzido.
- **Proibido:** genérico, tendência sem estratégia, depender de seguidor
  atual, chamada artificial só pra gerar comentário.
- **Entrega:** Gancho → Estrutura → Explicação da Otimização.

### Leitura 2026-12-10 (n=7 posts, 33 seguidores)
Impulsionados lideram views (retatrutida Reels 669, Ozivy Reels 471,
tirzepatida carrossel 220). Orgânico: recuperação muscular carrossel 60
views/4 likes; "Comer rápido engorda?" 42 views e o único compartilhamento
orgânico; força depois dos 70, 28 views. Zero comentários em tudo.
Conta (30d): 1.746 views, 1.447 de não seguidores, 6 salvamentos,
1 compartilhamento. Repetir: notícia do dia com número, pergunta
identificável na capa, contraste simples, Reels pra descoberta, ressalva
que vira salvamento. Parar: capa que só informa, legenda longa sem gancho
de envio, post sem pergunta real pra responder.
