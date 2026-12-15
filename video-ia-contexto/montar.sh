#!/bin/zsh
# Monta o Reels conceitual VivioMed com as 5 imagens geradas no Draw Things.
# Uso: zsh montar.sh [--imagens pasta] [--saida arquivo.mp4]
set -e
cd "$(dirname "$0")"
python3 montar.py "$@"
