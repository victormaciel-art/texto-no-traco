# Reels conceitual — uma IA que entende o contexto médico

Visão, sem apresentar produto. Nenhuma tela de sistema, nenhum dado de paciente.
Formato: 1080×1920, 30 fps, ~35 s, sem música e sem voz no arquivo.
A narração é gravada depois, por cima, com calma. Cada tela fica tempo
suficiente pra ler e respirar.

## Cenas

### Cena 1 — 0:00 a 0:07
Narração: "Imagina uma IA que entende 100% do contexto médico."
Texto na tela: Uma IA que entende o *contexto* médico
Imagem: consultório escuro, mesa e cadeira vazias, um fio de luz lima
desenhando conexões no ar.

### Cena 2 — 0:07 a 0:14,5
Narração: "Que sabe a ciência por trás de cada decisão. Que lê o paciente
inteiro, não só a pergunta que você fez."
Texto na tela: Ela lê o paciente *inteiro*
Imagem: close editorial de exame impresso e estetoscópio sobre superfície
escura, luz lateral, fundo desfocado. Sem texto legível no papel.

### Cena 3 — 0:14,5 a 0:22
Narração: "Que sugere o caminho certo, e sabe dizer por que. E quando não
sabe, ela fala que não sabe."
Texto na tela: Sugere o caminho. E diz *por quê*.
Imagem: caminho de luz lima se abrindo numa bifurcação escura, um ramo
aceso e o outro apagando, sensação de decisão com critério.

### Cena 4 — 0:22 a 0:29
Narração: "Isso muda a consulta. Você volta a olhar pro paciente, e a
máquina cuida do resto."
Texto na tela: Você volta a olhar pro *paciente*
Imagem: médico de costas, em silhueta, olhando pra pessoa sentada à frente,
luz quente e suave entre os dois, ambiente escuro e calmo. Sem rosto
genérico sorrindo pra câmera.

### Cena 5 — 0:29 a 0:35,5
Narração: "Eu acho que a medicina vai pra aí. E quem entender isso
primeiro, sai na frente."
Texto na tela: A medicina vai pra *aí*
Imagem: horizonte escuro com uma linha de luz lima nascendo, como amanhecer
contido, muito espaço negativo pra fechar.

Assinatura na última tela: vivio med · @vivio.med

## Legenda do post

IA genérica responde pergunta.

O que eu imagino é outra coisa: uma IA que entende o contexto médico
inteiro, sabe a ciência por trás de cada decisão e tem coragem de dizer
quando não sabe.

Aí a consulta muda. O médico volta a olhar pro paciente.

Eu acho que a medicina vai pra aí.

#medicina #inteligenciaartificial #endocrinologia

## Como produzir (um passo só)

1. No Draw Things, gere as 5 imagens com os prompts de `PROMPTS.md`,
   tamanho 1080×1920 (ou o mais próximo que o modelo aceitar, ex. 832×1472),
   e salve como `cena1.png` até `cena5.png` em `~/IA-Local/saidas/ia-contexto/`.
2. Rode: `zsh ~/Projetos/texto-no-traco/video-ia-contexto/montar.sh`
   (ou de onde a pasta estiver). Sai
   `~/IA-Local/saidas/viviomed-ia-contexto-reels.mp4`, sem música e sem voz,
   pronto pra narrar por cima e adicionar a faixa no Instagram.
