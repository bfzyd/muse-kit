#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"
marker="$HOME/workspace/vm-restart-test/marker.txt"
old="$(sed -n 's/^boot_id=//p' "$marker" | head -1)"
cur="$(cat /proc/sys/kernel/random/boot_id)"
if [ -n "$old" ] && [ "$cur" != "$old" ]; then
  disable_after_run
  wake "boot_id changed after VM restart" "{\"old_boot_id\":\"$old\",\"new_boot_id\":\"$cur\",\"detected_at\":\"$(date -Is)\",\"detected_epoch\":$(date +%s.%N)}"
else
  silent "boot_id unchanged" "{\"boot_id\":\"$cur\"}"
fi