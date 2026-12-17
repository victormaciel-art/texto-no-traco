#!/bin/zsh
# Liga o Ême sozinho no login do Mac (LaunchAgent), uma vez só.
# Depois disso http://127.0.0.1:8765/painel.html abre sempre,
# sem lembrar de rodar script nenhum. Se cair, o macOS religa.
# Uso: zsh instalar-eme-automatico.sh [--dry-run]
set -eu
APP="${0:A:h}"
PORTA=8765
# Mascote: decodifica do .b64 se o arquivo ainda não existir nesta cópia.
for f in museu-vivo.jpg museu-vivo.mp4; do
  [ -f "$APP/$f" ] || [ ! -f "$APP/$f.b64" ] || base64 -D -i "$APP/$f.b64" -o "$APP/$f" 2>/dev/null || base64 -d "$APP/$f.b64" > "$APP/$f"
done
LABEL="com.victor.eme-local"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOG="$HOME/IA-Local/logs/eme-local.log"
# Python com Pillow (montagem de Reels/Rabisco): o do ComfyUI, se existir.
PYTHON="$HOME/IA-Local/comfyui/.venv/bin/python"
[ -x "$PYTHON" ] || PYTHON="$(command -v python3)"

gerar_plist() {
  cat <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>$PYTHON</string>
    <string>$APP/agente-local.py</string>
    <string>--port</string><string>$PORTA</string>
    <string>--directory</string><string>$APP</string>
  </array>
  <key>WorkingDirectory</key><string>$APP</string>
  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key><string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string>
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>$LOG</string>
  <key>StandardErrorPath</key><string>$LOG</string>
</dict>
</plist>
PLIST
}

if [ "${1:-}" = "--dry-run" ]; then
  gerar_plist
  exit 0
fi

if [ ! -f "$APP/agente-local.py" ] || [ ! -f "$APP/painel.html" ]; then
  echo "Não achei agente-local.py/painel.html em $APP"
  echo "Rode este script de dentro da pasta do projeto texto-no-traco."
  exit 1
fi

mkdir -p "$HOME/Library/LaunchAgents" "$HOME/IA-Local/logs"
gerar_plist > "$PLIST"

# Troca qualquer servidor antigo segurando a porta (o LaunchAgent assume).
PID="$(lsof -ti "tcp:$PORTA" -sTCP:LISTEN 2>/dev/null || true)"
if [ -n "$PID" ]; then
  CMD="$(ps -p "$PID" -o command= 2>/dev/null || true)"
  case "$CMD" in
    *http.server*|*agente-local.py*) kill "$PID" 2>/dev/null || true; sleep 1 ;;
    *) echo "A porta $PORTA está ocupada por outro programa: $CMD"; exit 1 ;;
  esac
fi

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"

for i in 1 2 3 4 5 6 7 8 9 10; do
  if curl -s "http://127.0.0.1:$PORTA/api/status" | grep -q '"versao"'; then
    echo "Acompanhador ligado e automático no login: http://127.0.0.1:$PORTA/painel.html"
    open "http://127.0.0.1:$PORTA/painel.html?dock=v2.0"
    exit 0
  fi
  sleep 1
done
echo "Instalei o LaunchAgent, mas o Ême não respondeu em 10s."
echo "Veja o log: $LOG"
exit 1
