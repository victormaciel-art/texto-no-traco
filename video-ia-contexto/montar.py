#!/usr/bin/env python3
"""Monta o Reels conceitual VivioMed a partir de 5 imagens locais.

1080x1920, 30 fps, push-in lento por cena, crossfade suave, texto com
fonte real (Fraunces/DM Sans), preto #121418 e lima #C6F432.
Sem música e sem voz: a narração entra depois.
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
PRETO = (18, 20, 24)
LIMA = (198, 244, 50)
BRANCO = (244, 243, 239)
CROSSFADE = 0.8

# (texto na tela, duração em segundos) — *palavra* sai em lima
CENAS = [
    ("Uma IA que entende o *contexto* médico", 7.4),
    ("Ela lê o paciente *inteiro*", 7.9),
    ("Sugere o caminho. E diz *por quê*.", 7.9),
    ("Você volta a olhar pro *paciente*", 7.4),
    ("A medicina vai pra *aí*", 7.7),
]


def achar_fonte(nomes, pastas):
    for pasta in pastas:
        p = Path(pasta).expanduser()
        if not p.is_dir():
            continue
        for nome in nomes:
            achados = sorted(p.rglob(nome))
            if achados:
                return str(achados[0])
    return None


def fontes(pasta_extra=None):
    pastas = [pasta_extra] if pasta_extra else []
    pastas += [
        str(Path(__file__).resolve().parent / "fontes"),
        "~/Projetos/texto-no-traco/video-ia-contexto/fontes",
        "~/Projetos/texto-no-traco/fontes",
        "~/workspace/viviomed/fontes",
        "~/Library/Fonts",
        "/System/Library/Fonts",
        "/usr/share/fonts",
    ]
    titulo = achar_fonte(
        ["Fraunces-SemiBold.ttf", "Fraunces-Bold.ttf", "Fraunces*.ttf"], pastas)
    apoio = achar_fonte(
        ["DMSans-Regular.ttf", "DM*Sans*.ttf", "DejaVuSans.ttf"], pastas)
    if not titulo or not apoio:
        sys.exit("ERRO: Fraunces/DM Sans não encontradas. A montagem parou "
                 "pra não gerar texto minúsculo com fonte padrão. Coloque "
                 "Fraunces-SemiBold.ttf e DMSans-Regular.ttf na pasta "
                 "fontes/ ao lado deste script e rode de novo.")
    return titulo, apoio


def quebrar(draw, palavras, fonte, largura_max):
    linhas, atual = [], []
    for palavra in palavras:
        teste = " ".join(p for p, _ in atual + [palavra])
        if draw.textlength(teste, font=fonte) <= largura_max or not atual:
            atual.append(palavra)
        else:
            linhas.append(atual)
            atual = [palavra]
    if atual:
        linhas.append(atual)
    return linhas


def overlay_texto(texto, caminho, fonte_titulo, fonte_apoio, assinatura=False):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # faixa escura suave na base pra leitura, sem tapar a foto
    for y in range(H - 760, H):
        alpha = int(190 * (y - (H - 760)) / 760)
        draw.line([(0, y), (W, y)], fill=PRETO + (alpha,))
    if not fonte_titulo or not fonte_apoio:
        sys.exit("ERRO: fonte não encontrada; texto nunca sai minúsculo.")
    fonte = ImageFont.truetype(fonte_titulo, 104)
    palavras = []
    for bruto in texto.split():
        destaque = bruto.startswith("*")
        palavras.append((bruto.strip("*"), destaque))
    linhas = quebrar(draw, palavras, fonte, W - 180)
    altura_linha = 126
    y = H - 430 - altura_linha * (len(linhas) - 1)
    espaco = draw.textlength(" ", font=fonte)
    for linha in linhas:
        largura = sum(draw.textlength(p, font=fonte) for p, _ in linha) \
            + espaco * (len(linha) - 1)
        x = (W - largura) / 2
        for palavra, destaque in linha:
            draw.text((x, y), palavra, font=fonte,
                      fill=(LIMA if destaque else BRANCO) + (255,))
            x += draw.textlength(palavra, font=fonte) + espaco
        y += altura_linha
    if assinatura:
        fonte_ass = ImageFont.truetype(fonte_apoio, 44)
        texto_ass = "vivio med  ·  @vivio.med"
        largura = draw.textlength(texto_ass, font=fonte_ass)
        draw.text(((W - largura) / 2, H - 190), texto_ass, font=fonte_ass,
                  fill=BRANCO + (230,))
    img.save(caminho)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--imagens", default="~/IA-Local/saidas/ia-contexto",
                    help="pasta com cena1..cena5 (png/jpg)")
    ap.add_argument("--saida",
                    default="~/IA-Local/saidas/viviomed-ia-contexto-reels.mp4")
    ap.add_argument("--fontes", default=None, help="pasta das fontes")
    args = ap.parse_args()

    pasta = Path(args.imagens).expanduser()
    if not pasta.is_dir():
        pasta = Path("~/IA-Local/saidas").expanduser()
    imagens = []
    for i in range(1, 6):
        achadas = [p / f"{nome}{i}{ext}"
                   for p in (pasta, Path("~/IA-Local/saidas").expanduser())
                   for nome in ("cena", "Cena")
                   for ext in (".png", ".jpg", ".jpeg")]
        achada = next((p for p in achadas if p.is_file()), None)
        if not achada:
            sys.exit(f"Falta a imagem da cena {i} em {pasta} "
                     f"(esperado cena{i}.png). Gere no Draw Things com os "
                     "prompts de PROMPTS.md.")
        imagens.append(achada)

    saida = Path(args.saida).expanduser()
    saida.parent.mkdir(parents=True, exist_ok=True)
    fonte_titulo, fonte_apoio = fontes(args.fontes)

    with tempfile.TemporaryDirectory() as tmp:
        overlays = []
        for i, (texto, _) in enumerate(CENAS):
            caminho = Path(tmp) / f"texto{i}.png"
            overlay_texto(texto, caminho, fonte_titulo, fonte_apoio,
                          assinatura=(i == len(CENAS) - 1))
            overlays.append(caminho)

        # recorte central 9:16 sem distorcer, seja qual for o tamanho gerado
        preparadas = []
        for i, imagem in enumerate(imagens):
            foto = Image.open(imagem).convert("RGB")
            alvo = W / H
            if foto.width / foto.height > alvo:
                largura = int(foto.height * alvo)
                x = (foto.width - largura) // 2
                foto = foto.crop((x, 0, x + largura, foto.height))
            else:
                altura = int(foto.width / alvo)
                y = (foto.height - altura) // 2
                foto = foto.crop((0, y, foto.width, y + altura))
            caminho = Path(tmp) / f"cena{i}.png"
            foto.resize((W, H), Image.LANCZOS).save(caminho)
            preparadas.append(caminho)

        entradas, filtros = [], []
        for i, (imagem, (_, duracao)) in enumerate(zip(preparadas, CENAS)):
            entradas += ["-loop", "1", "-t", str(duracao), "-i", str(imagem)]
            # push-in lento e contínuo: a imagem cresce de 1,00 a 1,08 na cena
            # e o corte central fica fixo (scale por quadro, sem zoompan)
            filtros.append(
                f"[{i}:v]fps={FPS},"
                f"scale=w='ceil({W}*(1+0.08*t/{duracao})/2)*2':"
                f"h='ceil({H}*(1+0.08*t/{duracao})/2)*2':eval=frame,"
                f"crop={W}:{H},format=yuv420p,settb=AVTB[v{i}]")
        # crossfades encadeados
        acumulado = CENAS[0][1]
        atual = "v0"
        for i in range(1, len(CENAS)):
            offset = acumulado - CROSSFADE
            filtros.append(
                f"[{atual}][v{i}]xfade=transition=fade:"
                f"duration={CROSSFADE}:offset={offset:.2f}[x{i}]")
            acumulado = offset + CENAS[i][1]
            atual = f"x{i}"
        # textos sobem com fade, um por cena, sobre o vídeo já cruzado
        for overlay in overlays:
            entradas += ["-loop", "1", "-t", f"{acumulado:.2f}", "-i", str(overlay)]
        inicio = 0.0
        for i, (_, duracao) in enumerate(CENAS):
            fim = inicio + duracao - (CROSSFADE if i < len(CENAS) - 1 else 0)
            filtros.append(
                f"[{len(CENAS) + i}:v]format=rgba,"
                f"fade=t=in:st={inicio + 0.4:.2f}:d=0.7:alpha=1,"
                f"fade=t=out:st={max(inicio + 0.5, fim - 0.7):.2f}:d=0.7:alpha=1[t{i}]")
            filtros.append(
                f"[{atual}][t{i}]overlay=0:0:"
                f"enable='between(t,{inicio:.2f},{fim:.2f})'[o{i}]")
            atual = f"o{i}"
            inicio = fim

        comando = ["ffmpeg", "-y", *entradas,
                   "-filter_complex", ";".join(filtros),
                   "-map", f"[{atual}]", "-r", str(FPS),
                   "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                   "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                   "-an", str(saida)]
        print("Montando", saida, f"({acumulado:.1f}s)…")
        resultado = subprocess.run(comando, capture_output=True, text=True)
        if resultado.returncode != 0:
            print(resultado.stderr[-3000:], file=sys.stderr)
            sys.exit("ffmpeg falhou; veja o erro acima.")
    print("Pronto:", saida)


if __name__ == "__main__":
    main()
