#!/bin/zsh
# Monta o Reels conceitual VivioMed com os 5 clipes animados do LTX.
# Uso: zsh montar-clipes.sh [--clipes pasta] [--saida arquivo.mp4]
set -e
cd "$(dirname "$0")"
python3 montar-clipes.py "$@"
