#!/bin/zsh
# Gate atual do acompanhador local: sintaxe, proxy do Instagram, piloto do
# painel (cancelar/restaurar + restart seguro), direção de arte e cofre.
set -eu
APP="${0:A:h}/.."
cd "$APP"
PY="${PYTHON:-/opt/homebrew/bin/python3.15}"
[ -x "$PY" ] || PY="$(command -v python3)"
PY="$PY" bash tests/check_js.sh
node tests/vault.test.js
"$PY" tests/painel-v2.test.py
"$PY" tests/local-fast.test.py
"$PY" tests/instagram-intel.test.py
"$PY" tests/proxy-instagram.test.py
"$PY" tests/direcao-arte.test.py
echo "Gate atual OK."
