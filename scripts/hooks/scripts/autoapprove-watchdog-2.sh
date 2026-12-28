#!/usr/bin/env bash
set -uo pipefail
source "$HATCH_HOOK_RUNTIME"

REPO="/home/<user>/workspace/muse-team-kit"
HEAL="/home/<user>/workspace/autoapprove-setup/heal.sh"
STATE_FILE="$HATCH_HOOK_STATE_DIR/last_fail_wake"
mkdir -p "$HATCH_HOOK_STATE_DIR"

# 每次巡检结束（任何退出路径）把状态推给 status-relay 中转，供状态空间拉取。
# 纯脚本推送零额度；失败不影响看门狗原有逻辑。
trap 'python3 /home/<user>/workspace/autoapprove-setup/push-status.py >/dev/null 2>&1 || true' EXIT

# 健康检查五项：mihomo 进程 / 守护进程 / GLOBAL=PROXY / 任一节点 alive /
# 守护真连接（日志心跳新鲜）。节点名单动态读 PROXY 组员，不写死名字，
# 增删改名自动跟随。真连接项防“进程活着但连接已断”的假活：
# session_touch_ok 约每 5 分钟一条，12 分钟内无任何连接证据即判不健康。
# 输出：m d g n c nodes_checked nodes_alive
check_health() {
  local mihomo_ok=0 daemon_ok=0 global_ok=0 node_ok=0 conn_ok=0 stopped=0
  local nodes_checked=0 nodes_alive=0
  [ "$(systemctl is-active muse-mihomo 2>/dev/null)" = "active" ] && mihomo_ok=1
  if [ -e "$REPO/data/muse-daemon.stop" ] || [ -e "$REPO/data/LOGIN_BLOCKED" ]; then
    stopped=1
    daemon_ok=1
    conn_ok=1
  elif [ "$(systemctl is-active muse-auto-approve 2>/dev/null)" = "active" ]; then
    daemon_ok=1
  fi
  if [ "$stopped" = "0" ] && [ "$daemon_ok" = "1" ]; then
    conn_ok="$(python3 - "$REPO/log/daemon-log.ndjson" <<'PY' 2>/dev/null || echo 0
import json, sys, time
proof = {"session_touch_ok", "connected", "subscribed_push", "reconnected",
         "pending_found", "decided", "daemon_start"}
latest = 0
try:
    with open(sys.argv[1], encoding="utf-8", errors="replace") as f:
        lines = f.readlines()[-200:]
except OSError:
    print(0)
    sys.exit()
for line in lines:
    try:
        d = json.loads(line)
    except Exception:
        continue
    if d.get("event") in proof and isinstance(d.get("ts"), (int, float)):
        latest = max(latest, d["ts"])
age_ms = time.time() * 1000 - latest
print(1 if latest and age_ms < 12 * 60 * 1000 else 0)
PY
)"
  fi
  local api
  api="$(curl -fsS -m 5 http://127.0.0.1:9090/proxies 2>/dev/null || true)"
  if [ -n "$api" ]; then
    read -r global_ok node_ok nodes_checked nodes_alive <<EOF
$(printf '%s' "$api" | python3 -c '
import json,sys
try:
    d=json.load(sys.stdin)["proxies"]
    g=1 if d.get("GLOBAL",{}).get("now")=="PROXY" else 0
    members=d.get("PROXY",{}).get("all") or []
    alive=sum(1 for x in members if d.get(x,{}).get("alive"))
    n=1 if alive>0 else 0
    print(g,n,len(members),alive)
except Exception:
    print(0,0,0,0)
' 2>/dev/null || echo "0 0 0 0")
EOF
  fi
  echo "$mihomo_ok $daemon_ok $global_ok $node_ok $conn_ok $nodes_checked $nodes_alive"
}

read -r m d g n c nc na <<<"$(check_health)"
payload="{\"mihomo\":$m,\"daemon\":$d,\"global_proxy\":$g,\"node_alive\":$n,\"connected\":$c,\"nodes_checked\":$nc,\"nodes_alive\":$na}"

# dry-run 只检查不自愈：不跑 heal、不重启、不动状态文件。
if [ "${HATCH_HOOK_DRY_RUN:-0}" = "1" ]; then
  if [ "$m$d$g$n$c" = "11111" ]; then
    silent "autoapprove healthy" "$payload"
  else
    silent "autoapprove unhealthy (dry-run, no heal)" "$payload"
  fi
  exit 0
fi

# 登录失效单独唤醒（静默口径的例外，与副手一致）；手动停机标记不唤醒。
if [ -e "$REPO/data/LOGIN_BLOCKED" ]; then
  now="$(date +%s)"; last=0
  [ -f "$STATE_FILE" ] && last="$(cat "$STATE_FILE" 2>/dev/null || echo 0)"
  if [ $((now - last)) -lt 1800 ]; then
    silent "autoapprove LOGIN_BLOCKED, wake rate-limited" "$payload"
    exit 0
  fi
  echo "$now" > "$STATE_FILE"
  wake "autoapprove LOGIN_BLOCKED, login invalid needs user" "$payload"
  exit 0
fi

if [ "$m$d$g$n$c" = "11111" ]; then
  rm -f "$STATE_FILE"
  silent "autoapprove healthy" "$payload"
  exit 0
fi

log "autoapprove unhealthy, running heal" "$payload"
heal_out="$(bash "$HEAL" 2>&1)"; heal_rc=$?
sleep 3
read -r m2 d2 g2 n2 c2 nc2 na2 <<<"$(check_health)"

# 假活兜底：进程在但连接心跳过期时 heal.sh 不会重启它，这里直接重启一次。
if [ "$c2" = "0" ] && [ "$d2" = "1" ] \
   && [ ! -e "$REPO/data/muse-daemon.stop" ] && [ ! -e "$REPO/data/LOGIN_BLOCKED" ]; then
  log "daemon alive but connection stale, restarting" "{\"connected\":$c2}"
  systemctl restart muse-auto-approve >/dev/null 2>&1 || true
  for _ in 1 2 3 4 5 6; do
    sleep 5
    read -r m2 d2 g2 n2 c2 nc2 na2 <<<"$(check_health)"
    [ "$c2" = "1" ] && break
  done
fi

if [ "$m2$d2$g2$n2$c2" = "11111" ]; then
  rm -f "$STATE_FILE"
  # 静默口径（2026-12-23 用户定，与执行号一致）：健康/自愈成功不唤醒不汇报，
  # 只有自愈后仍不健康（修不好/登录失效/出口全挂/需用户处理）才 wake。
  silent "autoapprove recovered by heal.sh (silent)" "{\"before\":\"$m$d$g$n$c\",\"after\":\"$m2$d2$g2$n2$c2\",\"heal_rc\":$heal_rc,\"nodes_checked\":$nc2,\"nodes_alive\":$na2}"
  exit 0
fi

now="$(date +%s)"
last=0
[ -f "$STATE_FILE" ] && last="$(cat "$STATE_FILE" 2>/dev/null || echo 0)"
if [ $((now - last)) -lt 1800 ]; then
  silent "autoapprove still unhealthy, failure wake rate-limited" "{\"after\":\"$m2$d2$g2$n2$c2\",\"heal_rc\":$heal_rc}"
  exit 0
fi
echo "$now" > "$STATE_FILE"
wake "autoapprove unhealthy, heal.sh did not recover" "{\"before\":\"$m$d$g$n$c\",\"after\":\"$m2$d2$g2$n2$c2\",\"heal_rc\":$heal_rc,\"nodes_checked\":$nc2,\"nodes_alive\":$na2}"
