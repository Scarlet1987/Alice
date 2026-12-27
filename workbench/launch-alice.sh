#!/bin/bash
# Alice cold start: model, then bridge, then browser.
# Log hygiene: keep one old log, cap growth at ~5 MB per log.
rotate_log() {
  local f="$1"
  if [ -f "$f" ] && [ "$(stat -c%s "$f" 2>/dev/null || echo 0)" -gt 5242880 ]; then
    mv -f "$f" "$f.1"
  fi
}
rotate_log "$HOME/alice-workbench/bridge/bridge.log"
rotate_log "$HOME/alice-workbench/bridge/ollama.log"
if ! curl -s -m 2 http://127.0.0.1:11434/api/tags >/dev/null; then
  OLLAMA_HOST=127.0.0.1:11434 setsid nohup ollama serve </dev/null >>"$HOME/alice-workbench/bridge/ollama.log" 2>&1 &
fi
if ! curl -s -m 2 http://127.0.0.1:8081/api/health >/dev/null; then
  setsid nohup python3 "$HOME/alice-workbench/bridge/alice_bridge.py" </dev/null >>"$HOME/alice-workbench/bridge/bridge.log" 2>&1 &
  for i in $(seq 1 20); do curl -s -m 1 http://127.0.0.1:8081/api/health >/dev/null && break; sleep 0.5; done
fi
[ "$1" = "--no-open" ] || setsid nohup xdg-open http://127.0.0.1:8081 </dev/null >/dev/null 2>&1 &
