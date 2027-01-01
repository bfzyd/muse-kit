#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

OUT="$(python3 "$HOME/workspace/core-files-marker/marker.py" verify --stable 2>&1)" && STATUS=ok || STATUS=bad

if [ "$STATUS" = "ok" ]; then
  silent "稳定核心文件标记指纹正常" '{}'
  exit 0
fi

SIG="$(printf '%s' "$OUT" | sha256sum | cut -d' ' -f1)"
STATE_FILE="$HATCH_HOOK_STATE_DIR/last-anomaly"
if [ -f "$STATE_FILE" ] && [ "$(cat "$STATE_FILE")" = "$SIG" ]; then
  silent "同一异常已报告过，不重复吵" '{}'
  exit 0
fi

SNAP=""
if [ "${HATCH_HOOK_DRY_RUN:-0}" != "1" ]; then
  mkdir -p "$HATCH_HOOK_STATE_DIR"
  printf '%s' "$SIG" > "$STATE_FILE"
  SNAP="$HOME/workspace/core-files-marker/snapshots/$(date +%Y%m%d-%H%M%S)"
  mkdir -p "$SNAP"
  cp "$HOME/AGENTS.md" "$HOME/SOUL.md" "$HOME/IDENTITY.md" "$HOME/USER.md" "$HOME/TOOLS.md" "$HOME/HEARTBEAT.md" "$SNAP/" 2>/dev/null || true
  cp "$HOME/workspace/notes/craft-card.md" "$SNAP/craft-card.md" 2>/dev/null || true
  printf '%s\n' "$OUT" > "$SNAP/verify.txt"
fi

PAYLOAD="$(OUT="$OUT" SNAP="$SNAP" python3 -c 'import json,os; print(json.dumps({"detail":os.environ["OUT"],"snapshot":os.environ["SNAP"]},ensure_ascii=False))')"
log "core-files-anomaly" "$PAYLOAD"
wake "稳定核心文件标记或指纹异常" "$PAYLOAD"
