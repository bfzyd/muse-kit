#!/usr/bin/env bash
# MuseAutoApprove + mihomo idempotent self-heal.
# Restores systemd units from persistent copies, starts mihomo first,
# switches GLOBAL -> PROXY, then starts the auto-approve daemon.
# Respects manual stop (data/muse-daemon.stop) and login circuit breaker
# (data/LOGIN_BLOCKED): never force-starts the daemon in those states.
set -uo pipefail

SETUP_DIR="/home/hatch/workspace/autoapprove-setup"
REPO="/home/hatch/workspace/muse-team-kit"
DATA_DIR="$REPO/data"
UNITS=(muse-mihomo.service muse-auto-approve.service)
changed=0
fail=0

# 1) Restore unit files if missing or different.
for u in "${UNITS[@]}"; do
  if ! cmp -s "$SETUP_DIR/$u" "/etc/systemd/system/$u" 2>/dev/null; then
    cp "$SETUP_DIR/$u" "/etc/systemd/system/$u" && changed=1
    echo "heal: restored unit $u"
  fi
done
if [ "$changed" = 1 ]; then
  systemctl daemon-reload
fi
for u in "${UNITS[@]}"; do
  if [ "$(systemctl is-enabled "$u" 2>/dev/null)" != "enabled" ]; then
    systemctl enable "$u" >/dev/null 2>&1 && echo "heal: enabled $u"
  fi
done

# 2) Start mihomo first.
if [ "$(systemctl is-active muse-mihomo 2>/dev/null)" != "active" ]; then
  systemctl start muse-mihomo && echo "heal: started muse-mihomo"
fi
# Wait for the controller, then switch GLOBAL -> PROXY and verify.
global_now=""
for _ in 1 2 3 4 5 6 7 8 9 10; do
  if curl -fsS -m 3 -X PUT -H 'Content-Type: application/json' \
       -d '{"name":"PROXY"}' http://127.0.0.1:9090/proxies/GLOBAL >/dev/null 2>&1; then
    global_now="$(curl -fsS -m 3 http://127.0.0.1:9090/proxies/GLOBAL 2>/dev/null \
      | python3 -c 'import json,sys; print(json.load(sys.stdin).get("now",""))' 2>/dev/null)"
    [ "$global_now" = "PROXY" ] && break
  fi
  sleep 2
done
if [ "$global_now" = "PROXY" ]; then
  echo "heal: GLOBAL=PROXY ok"
else
  echo "heal: GLOBAL switch failed (now=${global_now:-unknown})"
  fail=1
fi

# 3) Start auto-approve unless manually stopped or login-blocked.
if [ -e "$DATA_DIR/muse-daemon.stop" ]; then
  echo "heal: muse-daemon.stop present (manual stop), not starting muse-auto-approve"
elif [ -e "$DATA_DIR/LOGIN_BLOCKED" ]; then
  echo "heal: LOGIN_BLOCKED present (login circuit breaker), not starting muse-auto-approve"
else
  if [ "$(systemctl is-active muse-auto-approve 2>/dev/null)" != "active" ]; then
    # Clear a stale pid file left from before a reboot: the recorded pid may
    # have been reused by an unrelated process/thread (e.g. mihomo), which
    # the daemon's kill(pid,0) check would mistake for a running daemon.
    pid_file="$DATA_DIR/muse-daemon.pid"
    if [ -f "$pid_file" ]; then
      old_pid="$(cat "$pid_file" 2>/dev/null)"
      if [ -n "$old_pid" ] && ! tr '\0' ' ' < "/proc/$old_pid/cmdline" 2>/dev/null | grep -q 'muse-daemon'; then
        rm -f "$pid_file" && echo "heal: removed stale muse-daemon.pid (pid $old_pid is not the daemon)"
      fi
    fi
    systemctl start muse-auto-approve && echo "heal: started muse-auto-approve"
    sleep 5
  fi
fi

# 4) Report final state.
echo "heal: muse-mihomo=$(systemctl is-active muse-mihomo 2>/dev/null) muse-auto-approve=$(systemctl is-active muse-auto-approve 2>/dev/null)"
if [ "$(systemctl is-active muse-mihomo 2>/dev/null)" != "active" ]; then fail=1; fi
if [ ! -e "$DATA_DIR/muse-daemon.stop" ] && [ ! -e "$DATA_DIR/LOGIN_BLOCKED" ] \
   && [ "$(systemctl is-active muse-auto-approve 2>/dev/null)" != "active" ]; then
  fail=1
fi
exit "$fail"
