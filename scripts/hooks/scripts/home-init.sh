#!/usr/bin/env bash
# home-init 开机钩子：平台每 100 秒轮询本脚本，用 /run（tmpfs，重启清零）标记
# 实现“每次启动恰好跑一次 ~/init.sh”。~/init.sh 必须可执行（700）才生效，
# 这是启用开关。失败不重试（started 先落盘），兜底由 autoapprove-watchdog 负责。
# 附带日志清理：每天第一次轮询时清掉昨天及更早的日志（hook+守护+自动审批），只保留今天。
set -uo pipefail
umask 077
source "${HATCH_HOOK_RUNTIME:?}"

if [ "${HATCH_HOOK_DRY_RUN:-0}" = "1" ]; then
  silent "dry-run" '{}'
  exit 0
fi

if [ ! -x /home/<user>/init.sh ]; then
  silent "waiting for init.sh" '{}'
  exit 0
fi

mkdir -p /run/hatch-home-init
exec 9>/run/hatch-home-init/lock
if ! flock -n 9; then
  silent "running" '{}'
  exit 0
fi

# 日志清理（每天只做一次）：保留今天（Asia/Shanghai 零点后）的日志行，删更早的。
clean_old_log() {
  local today state_file log_file
  today="$(TZ=Asia/Shanghai date +%F)"
  state_file="${HATCH_HOOK_STATE_DIR:-/home/<user>/hooks/state}/home-init-log-clean-date"
  [ "$(cat "$state_file" 2>/dev/null)" = "$today" ] && return 0
  mkdir -p "$(dirname "$state_file")" 2>/dev/null || true
  TZ=Asia/Shanghai python3 <<'PYEOF' || true
import json, time
lt = time.localtime()
midnight = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
cutoff = int(midnight * 1000)
# 每天只留今天：hook 日志 + 守护/自动审批日志（2026-12-22 用户定）
for path in ("/home/<user>/hooks/logs/home-init.jsonl",
             "/home/<user>/hooks/logs/autoapprove-watchdog.jsonl",
             "/home/<user>/workspace/muse-team-kit/log/daemon-log.ndjson",
             "/home/<user>/workspace/muse-team-kit/log/auto-approve-log.ndjson"):
    kept = []
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    d = json.loads(line)
                    ts = d.get("started_at_ms", d.get("ts", 0))
                except Exception:
                    continue
                if isinstance(ts, (int, float)) and ts >= cutoff:
                    kept.append(line if line.endswith("\n") else line + "\n")
        with open(path, "w", encoding="utf-8") as f:
            f.writelines(kept)
    except OSError:
        pass
PYEOF
  printf '%s' "$today" > "$state_file" 2>/dev/null || true
}
clean_old_log

if [ -e /run/hatch-home-init/started ]; then
  silent "already run" '{}'
  exit 0
fi

cd /home/<user>
{
  touch /run/hatch-home-init/started
  printf '\n[%s] init started\n' "$(date -Is)"
  /bin/bash ./init.sh 9>&- </dev/null && rc=0 || rc=$?
  printf '[%s] init exited: %s\n' "$(date -Is)" "$rc"
} >>/tmp/home-init.log 2>&1

silent "init done" '{}'
