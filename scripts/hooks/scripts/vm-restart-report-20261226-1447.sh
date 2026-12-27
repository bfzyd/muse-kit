#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"
marker="$HOME/workspace/vm-restart-test/marker.txt"
before="$(sed -n 's/^before_boot_id=//p' "$marker" 2>/dev/null | head -n1 || true)"
start_epoch="$(sed -n 's/^start_epoch=//p' "$marker" 2>/dev/null | head -n1 || true)"
current="$(cat /proc/sys/kernel/random/boot_id)"
if [ -n "$before" ] && [ -n "$start_epoch" ] && [ "$current" != "$before" ]; then
  detected_epoch="$(date +%s.%3N)"
  detected_time="$(TZ=Asia/Shanghai date '+%Y-%m-%d %H:%M:%S.%3N %Z')"
  disable_after_run
  wake "vm restart detected: boot_id changed" "{\"before_boot_id\":\"$before\",\"after_boot_id\":\"$current\",\"detected_epoch\":$detected_epoch,\"detected_time\":\"$detected_time\"}"
else
  silent "boot_id unchanged or reboot not started yet" "{\"current_boot_id\":\"$current\"}"
fi