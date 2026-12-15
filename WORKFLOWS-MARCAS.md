# Workflows dedicados por marca — VivioMed · WebDiet · Rabisco

Decisão do Victor, 2026-12-09: cada marca tem um workflow próprio, local,
de um toque no app da mesa (127.0.0.1:8765, cartão "Workflows das marcas"
no chat do Ême). O motor é `workflows_marcas.py`, ao lado do app; o
ajudante expõe `GET /api/workflow/catalogo` e
`POST /api/workflow/rabisco|viviomed|webdiet` (job com progresso visível:
desliga o Qwen, liga o Draw Things, gera, passa no gate, monta).

Regras dos três: Draw Things local (FLUX.3 [klein] destilado padrão, Cloud Compute OFF, API
127.0.0.1:7860), difusão nunca escreve texto nem assinatura, montagem com
fonte real, gate antes de mostrar (reprovou, gera outra base), um modelo
grande por vez, publicar só com o sim do Victor.

## Regra sem MCP (Victor, 2026-12-11)

VivioMed sempre, produzido local neste app. WebDiet é outro tema, só
quando ele pedir explicitamente. Nenhum assistente deve pedir para
reconectar WebDiet/MCP/convite para fazer peça VivioMed, gerar foto,
montar reel ou acompanhar produção, nem tratar estudo/legenda como
rascunho por falta de conector. Estudo é Europe PMC/PubMed direto,
foto é motor gráfico local, link é do app local, produção é
producao.html. Conexão só importa para publicar pelo servidor, numa
linha, sem bloquear produção.

## Rabisco — poesia visual (@vicmartellacci)

O que funcionou em 2026-12-09 (post da vela): **objeto mínimo num traço
simples + consequência gigante em rabisco denso + muito respiro**. Papel
off-white texturizado, traço preto solto, frase cursiva abaixo, assinatura
dele como asset transparente (`assets/assinatura-victor.png`): V fundo,
lacinho fechado no alto, curva horizontal curta, ponto vermelho separado.
Nunca desenhar a assinatura por código (ele chamou de "péssima") nem pedir
pra difusão inventar.

Rejeições que viraram regra do gate: sol pequeno limpo + rabisco genérico
é fraco e não expressa nada; preto derretendo tomando tudo é horror e não
é ele. O ponto certo é o meio: mínimo, forte, com vazio ao redor.

Biblioteca de conceitos (objeto → consequência): vela→sombra gigante,
semente→árvore enorme, linha→caminho, círculo que abre→estrada,
chave→porta de luz, gota→rio, fio→constelação, janela pequena→céu
inteiro, passarinho→voo enorme, copo→mar. A frase é sempre a dele, exata.

## VivioMed — ciência editorial (@vivio.med, padrão sempre)

Preto #121418 + lima #C6F432, Fraunces. Storytelling jornalístico:
manchete direta, fato primeiro. Foto editorial distinta por tela, gerada
local: close do objeto do tema, profundidade rasa, fundo limpo desfocado,
luz premium, respiro pro texto. Nunca gente sorrindo genérica, nunca cena
poluída, nunca imagem repetida. Sem entusiasmo excessivo nem clickbait;
manchete nunca promete mais que o estudo; pessoa primeiro na copy.
Formato sempre perguntado se ele não disser; intercalar carrossel, cartão,
texto e Reels, nunca o mesmo tipo duas vezes seguidas. O workflow cobre
carrossel científico, cartão e Reels no mesmo padrão visual (foto e gate
são os mesmos; a montagem de cada formato segue o app).

## WebDiet — ciência editorial (@webdiet.com.br, só quando ele pedir)

Grafite/cinza + coral. Mesmo rigor de foto editorial distinta por tela e
gate. Pauta científica com fonte e número na peça, sem prometer além do
estudo. WebDiet nunca é o padrão: só entra quando o Victor pede
explicitamente.

## Referências de 2026-12-09 à tarde (VivioMed e WebDiet)

Sim: as peças de hoje à tarde são referência de estilo dos dois workflows.
Layouts nomeados, escolhíveis por peça e variando entre peças:
**texto-atras** (camada tipográfica gigante atrás do sujeito/objeto
recortado, profundidade), **retrato-editorial** (close do objeto, fundo
limpo desfocado, luz premium), **cartao**, **carrossel** (imagem distinta
por tela) e **cena-video** (Reels no mesmo padrão).

Peças concretas citadas no motor (`REFERENCIAS_2026_12_09`): Cena1–Cena5
do vídeo de visão VivioMed, cartão TEAMS de força publicado, Reels
GLP-1/exercício, e o carrossel WebDiet Low-FODMAP/SII com 6 imagens
distintas aguardando aprovação. Gate confere foto distinta por tela
(hash) e texto que não estoura a moldura (`gate_texto`).

## Jornada de produção acompanhável — permanente (2026-12-10)

Pedido do Victor ao ver o reel da flor nascendo: "ao finalizar vamos fazer
isso". Ficou permanente e óbvio no app da mesa:

- Tela única: `http://127.0.0.1:8765/producao.html` — peça atual, etapa em
  linguagem simples, motor em uso, quadros intermediários e vídeo final
  tocável. Atualiza sozinha a cada 2 segundos.
- Onde ele toca: cartão "🎬 Acompanhar produção ao vivo" na home do app,
  logo abaixo das três marcas, e cartão "Produzindo seu vídeo" no chat do
  Ême, com link "abrir tela de produção ↗".
- Quem escreve o estado: `producao_estado.py` grava `producao-atual.json`
  a cada etapa REAL reportada pelo processo. Os três workflows
  (Rabisco, VivioMed, WebDiet, em `workflows_marcas.py`) e todo job do
  vigia (`~/IA-Local/jobs/watcher.py`, montagem de reel inclusa) escrevem
  ali. Nada fake: sem etapa inventada, sem barra que o processo não
  reportou.
- Regra para os motores: toda produção futura nasce acompanhável nessa
  tela, sem o Victor pedir. Produção nova = `producao_estado.comecar(...)`
  no início, `etapa(...)` a cada passo real, `concluir(...)` com imagem
  ou vídeo final.

## Imagem: clareza, pele, Brasil e modelos (Victor, 2026-12-11)

Vale pros três workflows e está alinhado com os bots do OpenBot, fonte
única em ~/OpenBot/Shared/CONTEXTO-ATUAL.md, indexada na base do Ême.
Imagem não pode restar dúvida da mensagem: quem só vê a foto identifica
o assunto em 2 segundos, objeto genérico reprova. Pele bem natural, sem
aspecto impecável de IA: textura, poros, linhas e imperfeições reais,
pele de boneca reprova. Contexto é Brasil: pessoas, ambientes, roupas,
farmácia, clínica, academia, rua e luz do Brasil, diversidade brasileira
real de pele, idade e corpo, sem cara de banco americano/europeu nem
sinalização em inglês; foto que parece gringa reprova e refaz.
Modelo padrão: FLUX.3 [klein] destilado, rápido 8 passos, capa 16
passos, Text Guidance 1, Shift 16. Krea 2 Turbo quando o retrato é a
peça e a pele natural manda, 8 passos, Shift 3. FLUX.2 [klein] 4B só
rascunho rápido. Pedido de imagem sempre completo: modelo, preset,
resolução retrato de entrega, seed registrada e os gates de clareza,
pele natural e Brasil. Todo post bom de imagem refina o motor local:
prompts finais, critérios e erros evitados vão pro padrão local.

## Sexta-feira: Top Medicine Trends (Victor, 2026-12-11)

Rotina editorial permanente da VivioMed: toda sexta-feira sai o Top
Medicine Trends, carrossel científico com as principais notícias
médicas da semana, número, fonte e ressalva em cada tela, fechamento
com as fontes. Capa padrão sempre a mesma: fundo neutro preto
#121418, TOP espaçado com fantasma vazado atrás, Medicine em Fraunces
branca, TRENDS com bloco limão #C6F432 e texto preto, selo com o
período da semana e subtítulo curto. A rotina de pautas prepara a
edição de sexta propondo as notícias da semana para aprovação do
Victor, sem criar agendamento novo sem o ok dele. Formato confirmado
antes de gerar, nada publica sem o ok dele, horário de sexta cedo
confirmado com ele se não estiver definido.
