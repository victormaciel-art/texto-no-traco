# Desempenho local · medições de 16/12/2026

M5 Max, 48 GB, modelo de texto Qwen4-35B-A3B no Splash e Draw Things
local. Todas as medições foram feitas no mesmo Mac, sem outro motor
pesado rodando.

## Texto (Splash)

| Fluxo | Antes | Depois |
|---|---|---|
| `/api/painel/sugerir`, 3 frases, prompt ~195 tokens | 2,2 s / 2,7 s / 4,5 s (thinking padrão, 300–700 tokens de raciocínio) | 0,46–0,63 s em estado quente, ~45 tokens de saída, sem raciocínio |
| Primeira chamada após subir o servidor | ~2,1 s | ~2,1 s (aquecimento do processo; não é o modelo) |
| Prompt sintético de 4.715 tokens, primeira vez | 1,01 s, cache 0 | 1,01 s, cache 0 (escreve o cache em disco) |
| O mesmo prompt depois de **reiniciar** o Splash | 1,01 s (cache em memória perdido) | 0,09 s, 4.704 tokens vindos do cache em disco |

O que mudou:

- sugestões curtas vão sem raciocínio (`reasoning_effort: none`); se o
  JSON vier torto, tentam uma vez com `low`. Posts completos da IA local
  usam `low`; o raciocínio padrão continua para agentes/chat;
- `max_tokens` específico (512 nas sugestões) em vez de 4096 em tudo;
- `splash_status` com cache de 0,5 s — antes o mesmo pedido fazia
  `/health` + `/v1/models` + `ps` duas ou três vezes;
- polling da subida em 0,5 s (era 2 s), sem perder os ~6 s de cold start
  real;
- Qwen quente por 30 min (`--idle-release 30m` igual ao vigia do app) e
  cache de prefixo persistente (`--persistent-cache`), que sobrevive a
  restart e acelera os prompts longos dos agentes OpenBot.

## Imagem

| Fluxo | Antes | Depois |
|---|---|---|
| `tinta_no_papel.py` em 1024×1280 (Numpy disponível) | 1,30–1,40 s | 0,39 s |
| Mesmo script em Python sem Numpy (fallback) | 1,30–1,40 s | 1,26 s (caminho antigo preservado) |
| Cópia da arte final para a raiz do app | segunda codificação PNG completa (0,3–0,8 s) | hardlink (custo de metadados) |
| `Range` de vídeo em `/midia/` | lia o arquivo inteiro a cada faixa | `seek` + leitura só da faixa pedida |

A saída do `tinta_no_papel.py` novo foi comparada pixel a pixel com a
versão anterior: nas 1.310.720 amostras, 129 pixels diferem (média de
0,0002/255; quase todos na borda da assinatura), sem mudança visível.
`direcao_arte.metricas` continua abaixo de 20 ms por imagem aquecida.

O que mudou:

- remap e mapa de relevo vetorizados com Numpy quando ele existe;
- assinatura também vetorizada;
- presets de modelo agora vão no payload (`flux3-rapido` usa
  `flux_3_klein_q8p.ckpt`, `krea2-retrato` usa `krea_2_turbo_q8p.ckpt`);
- com `guidance_scale` 1 o negativo não é codificado (sai vazio, sem
  herdar o negativo da tela); o próprio comentário do projeto já dizia
  que guidance 1 ignora negativo;
- workflows legados passam pela mesma fila `motor_pesado` e liberam o
  Qwen/Splash (não só o Ollama) antes do Draw Things;
- `garantir_drawthings` não espera 90 s por uma API que já sabe estar
  desligada: app aberto sem API é detectado em ~5 s (cache de falha de
  30 s) e a mensagem aponta Settings → Advanced → API Server.

### Draw Things nesta máquina

O **API Server do Draw Things está desligado** nas preferências do app
(porta 7860 não escuta), então a medição de geração abaixo é do
`draw-things-cli` disponível no Homebrew, que usa o
`flux_2_klein_4b_q8p.ckpt` instalado:

- 384×512, 4 passos: 7,11 s de geração incluindo carregamento;
- 896×1152, 8 passos: 16,4 s incluindo ~6 s de carregamento; 10,2 s de
  amostragem;
- o mesmo 384×512/4 passos com negativo longo foi 2,44 s contra 2,12 s
  sem negativo (o payload do app já sai sem negativo quando guidance é 1).

Com o API Server ligado e o modelo quente, o ganho esperado é o custo de
carregamento do CLI por imagem, além dos cortes de pós-processamento
acima. O app não usa `--weights auto` nem troca o modelo padrão por uma
variante menor: a prioridade foi manter o mesmo modelo/qualidade de
imagem que o projeto já calibrou.

## Como repetir

```sh
zsh tests/rodar.sh
python3 tests/bench-splash.py primeiro   # precisa do Splash ligado
```

O gate cobre os pontos de regressão (rota de sugestão, esforço, preset de
modelo, payload sem negativo, zumbi do Splash e fila segura).
