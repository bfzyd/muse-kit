#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"
old="54aab565-712c-47bb-9eda-1e63dd1fdc52"
cur="$(cat /proc/sys/kernel/random/boot_id)"
if [ "$cur" != "$old" ]; then
  disable_after_run
  wake "boot_id changed" "{\"old\":\"$old\",\"new\":\"$cur\"}"
else
  silent "not restarted yet" "{\"boot_id\":\"$cur\"}"
fi