# Prompts de movimento — LTX Desktop (image-to-video)

Um clipe por cena, a partir das imagens já geradas no Draw Things.
Configuração igual nas 5: imagem inicial `CenaN.png`, formato vertical
9:16, duração 6 segundos (aceita 5–7), movimento contínuo, sem texto.
Salvar cada clipe como `clipe1.mp4` … `clipe5.mp4` em
`~/IA-Local/saidas/ia-contexto-clipes/` (ou `Cena1.mp4`… em
`~/IA-Local/saidas`, a montagem aceita os dois).

Regra de ouro: a cena tem que VIVER. Luz se desenhando, câmera andando,
ambiente respirando. Nada de foto parada com zoom.

## Cena 1 — o fio de luz conecta
Imagem: `Cena1.png`
```
Cinematic slow dolly forward through a dark quiet medical consultation room at night, a thin thread of lime green light draws itself through the air above the desk, branching and connecting points of light one by one like a living network forming, soft particles drifting in the light, chairs and desk stay still and solid, premium editorial cinematography, shallow depth of field, deep black background, smooth continuous camera movement, no people, no text, no logos, no screens, no morphing furniture
```

## Cena 2 — o exame ganha vida
Imagem: `Cena2.png`
```
Slow cinematic push-in over a printed lab report and a stethoscope on a dark matte surface, a soft lime green light reflection travels slowly along the edge of the paper like a scan reading the page, dust particles floating in dramatic side light, paper and stethoscope remain perfectly still and anatomically correct, printed text stays blurred and unreadable, shallow depth of field, premium editorial cinematography, no people, no readable text, no logos, no warping objects
```

## Cena 3 — a bifurcação acende
Imagem: `Cena3.png`
```
A single path of lime green light flows forward through darkness like a river of light, camera gliding above it, the path reaches a fork and one branch ignites bright and keeps flowing while the other branch slowly fades to black, glowing particles rising along the chosen path, abstract cinematic scene, deep black background, smooth continuous forward motion, no people, no text, no signs, no logos
```

## Cena 4 — olhar pro paciente
Imagem: `Cena4.png`
```
Doctor seen from behind in soft silhouette seated across from a patient in a dark calm consultation room, camera slowly arcs a few degrees to the side revealing warm gentle light breathing between them, subtle natural stillness, heads and hands remain anatomically correct and almost motionless, faces never visible, no one looks at the camera, a faint lime green accent glows softly in the background, premium editorial cinematography, shallow depth of field, no text, no logos, no screens, no talking, no deformed hands
```

## Cena 5 — a linha nascendo
Imagem: `Cena5.png`
```
Dark horizon, a thin line of lime green light rises and draws itself across the frame like a restrained dawn being written, the glow gently intensifies and breathes, tiny particles of light drift upward into the deep black sky, camera very slowly tilts up following the light, vast negative space, minimal premium cinematic composition, smooth continuous motion, no people, no text, no logos
```

## Depois dos 5 clipes
Rodar uma linha só:
`zsh ~/Projetos/texto-no-traco/video-ia-contexto/montar-clipes.sh`
Sai `~/IA-Local/saidas/viviomed-ia-contexto-reels.mp4`, 1080×1920,
texto grande por cena, sem música e sem voz pra narrar por cima.
