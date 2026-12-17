#!/bin/bash
# Verifica a sintaxe de todo <script> inline das telas atuais e dos .js do app.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 - <<'PY'
import re
from pathlib import Path
paginas = ["painel.html", "index.html"]
blocos = 0
for nome in paginas:
    p = Path(nome)
    if not p.is_file():
        continue
    s = p.read_text(encoding="utf-8")
    for b in re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", s, re.S):
        Path(f"/tmp/tnt-block-{blocos}.js").write_text(b, encoding="utf-8")
        blocos += 1
print(blocos, "bloco(s) <script>")
PY
rm -f /tmp/tnt-block.js
for f in /tmp/tnt-block-*.js tests/*.js *.js; do
  [ -f "$f" ] || continue
  node --check "$f" || exit 1
done
echo "node --check OK"
