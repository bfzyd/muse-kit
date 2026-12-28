#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"
old="<UUID>"
cur="$(cat /proc/sys/kernel/random/boot_id)"
if [ "$cur" != "$old" ]; then
  disable_after_run
  wake "boot_id changed" "{\"old\":\"$old\",\"new\":\"$cur\"}"
else
  silent "not restarted yet" "{\"boot_id\":\"$cur\"}"
fi