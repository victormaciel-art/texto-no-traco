#!/usr/bin/env python3
"""Monta o Reels conceitual VivioMed a partir de 5 clipes animados (LTX).

Cena de verdade: clipes image-to-video gerados no Mac, normalizados pra
1080x1920 30fps, crossfade suave, texto grande Fraunces com destaque lima.
Sem música e sem voz: a narração entra depois.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from montar import CENAS, CROSSFADE, FPS, H, W, fontes, overlay_texto  # noqa: E402


def duracao(clipe):
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_format", str(clipe)], capture_output=True, text=True)
    try:
        return float(json.loads(r.stdout)["format"]["duration"])
    except Exception:
        sys.exit(f"Não consegui ler a duração de {clipe}. O clipe abriu?")


def achar_clipes(pasta):
    pastas = [pasta, Path("~/IA-Local/saidas").expanduser()]
    clipes = []
    for i in range(1, 6):
        achados = [p / f"{nome}{i}{ext}" for p in pastas
                   for nome in ("clipe", "Clipe", "cena", "Cena")
                   for ext in (".mp4", ".mov", ".MP4", ".MOV")]
        achado = next((p for p in achados if p.is_file()), None)
        if not achado:
            sys.exit(f"Falta o clipe da cena {i}. Gere no LTX a partir de "
                     f"Cena{i}.png (prompt em PROMPTS-LTX.md) e salve como "
                     f"clipe{i}.mp4 em ~/IA-Local/saidas/ia-contexto-clipes/.")
        clipes.append(achado)
    return clipes


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--clipes", default="~/IA-Local/saidas/ia-contexto-clipes",
                    help="pasta com clipe1..clipe5 (mp4/mov)")
    ap.add_argument("--saida",
                    default="~/IA-Local/saidas/viviomed-ia-contexto-reels.mp4")
    ap.add_argument("--fontes", default=None, help="pasta das fontes")
    args = ap.parse_args()

    clipes = achar_clipes(Path(args.clipes).expanduser())
    duracoes = [duracao(c) for c in clipes]
    fonte_titulo, fonte_apoio = fontes(args.fontes)  # para se não achar

    saida = Path(args.saida).expanduser()
    saida.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        overlays = []
        for i, (texto, _) in enumerate(CENAS):
            caminho = Path(tmp) / f"texto{i}.png"
            overlay_texto(texto, caminho, fonte_titulo, fonte_apoio,
                          assinatura=(i == len(CENAS) - 1))
            overlays.append(caminho)

        entradas, filtros = [], []
        for i, clipe in enumerate(clipes):
            entradas += ["-i", str(clipe)]
            # normaliza: recorte central 9:16 sem distorcer, 1080x1920, 30fps
            filtros.append(
                f"[{i}:v]fps={FPS},"
                f"scale={W}:{H}:force_original_aspect_ratio=increase,"
                f"crop={W}:{H},format=yuv420p,settb=AVTB[v{i}]")
        acumulado = duracoes[0]
        atual = "v0"
        for i in range(1, len(clipes)):
            offset = acumulado - CROSSFADE
            filtros.append(
                f"[{atual}][v{i}]xfade=transition=fade:"
                f"duration={CROSSFADE}:offset={offset:.2f}[x{i}]")
            acumulado = offset + duracoes[i]
            atual = f"x{i}"
        for overlay in overlays:
            entradas += ["-loop", "1", "-t", f"{acumulado:.2f}",
                         "-i", str(overlay)]
        inicio = 0.0
        for i, dur in enumerate(duracoes):
            fim = inicio + dur - (CROSSFADE if i < len(clipes) - 1 else 0)
            filtros.append(
                f"[{len(clipes) + i}:v]format=rgba,"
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
        print("Montando", saida, f"({acumulado:.1f}s, clipes animados)…")
        resultado = subprocess.run(comando, capture_output=True, text=True)
        if resultado.returncode != 0:
            print(resultado.stderr[-3000:], file=sys.stderr)
            sys.exit("ffmpeg falhou; veja o erro acima.")
    print("Pronto:", saida)


if __name__ == "__main__":
    main()
