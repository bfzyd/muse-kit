#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"
marker="$HOME/workspace/vm-restart-test/marker.txt"
if [[ ! -f "$marker" ]]; then
  silent "marker missing" '{}'
  exit 0
fi
old_boot_id="$(sed -n 's/^old_boot_id=//p' "$marker" | head -1)"
current_boot_id="$(cat /proc/sys/kernel/random/boot_id)"
if [[ -z "$old_boot_id" || "$current_boot_id" == "$old_boot_id" ]]; then
  silent "boot_id unchanged" "{\"boot_id\":\"$current_boot_id\"}"
  exit 0
fi
detected_epoch="$(date +%s.%N)"
detected_time="$(TZ=Asia/Shanghai date '+%F %T.%3N %Z')"
if [[ "${HATCH_HOOK_DRY_RUN:-0}" != "1" ]]; then
  {
    echo "detected_epoch=$detected_epoch"
    echo "detected_time=$detected_time"
    echo "new_boot_id=$current_boot_id"
  } >> "$marker"
fi
disable_after_run
wake "boot_id changed after VM reboot" "{\"old_boot_id\":\"$old_boot_id\",\"new_boot_id\":\"$current_boot_id\",\"detected_epoch\":$detected_epoch,\"detected_time\":\"$detected_time\"}"
