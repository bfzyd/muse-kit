#!/usr/bin/env bash
# MuseAutoApprove + mihomo idempotent self-heal.
# Restores systemd units from persistent copies, starts mihomo first,
# switches GLOBAL -> PROXY, then starts the auto-approve daemon.
# Respects manual stop (data/muse-daemon.stop) and login circuit breaker
# (data/LOGIN_BLOCKED): never force-starts the daemon in those states.
set -uo pipefail

SETUP_DIR="/home/<user>/workspace/autoapprove-setup"
REPO="/home/<user>/workspace/muse-team-kit"
DATA_DIR="$REPO/data"
UNITS=(muse-mihomo.service muse-auto-approve.service)
changed=0
fail=0
global_fail=0
backoff_active=0
started_daemon=0

# Permanent-exit backoff: daemon exit 2 (no credentials) / 75 (login blocked)
# will not fix itself in 100s; retry at most every 30min instead of looping.
perm_fail_backoff() {
  local status stamp now last
  status="$(systemctl show muse-auto-approve -p ExecMainStatus --value 2>/dev/null)"
  [ "$status" = "2" ] || [ "$status" = "75" ] || return 1
  stamp="/tmp/muse-heal-permfail.ts"
  now="$(date +%s)"; last="$(cat "$stamp" 2>/dev/null || echo 0)"
  if [ $((now - last)) -lt 1800 ]; then return 0; fi
  echo "$now" > "$stamp"; return 1
}

# Serialize concurrent heal runs (boot hook + watchdog can overlap).
exec 9>"/tmp/muse-heal.lock"
if ! flock -w 30 9; then
  echo "heal: another heal run holds the lock, skipping (state=skipped_locked)"
  exit 0
fi

# 1) Restore unit files if missing or different.
for u in "${UNITS[@]}"; do
  if ! cmp -s "$SETUP_DIR/$u" "/etc/systemd/system/$u" 2>/dev/null; then
    if cp "$SETUP_DIR/$u" "/etc/systemd/system/$u"; then
      changed=1
      echo "heal: restored unit $u (already-running process keeps old config until restart)"
    else
      echo "heal: FAILED to restore unit $u"
      fail=1
    fi
  elif [ "$(stat -c %a "$SETUP_DIR/$u" 2>/dev/null)" != "$(stat -c %a "/etc/systemd/system/$u" 2>/dev/null)" ]; then
    chmod --reference="$SETUP_DIR/$u" "/etc/systemd/system/$u" \
      && echo "heal: fixed unit mode $u" || fail=1
  fi
done
if [ "$changed" = 1 ]; then
  systemctl daemon-reload || fail=1
fi
for u in "${UNITS[@]}"; do
  if [ "$(systemctl is-enabled "$u" 2>/dev/null)" != "enabled" ]; then
    if systemctl enable "$u" >/dev/null 2>&1; then
      echo "heal: enabled $u"
    else
      echo "heal: FAILED to enable $u"
      fail=1
    fi
  fi
done

# 2) Start mihomo first.
if [ "$(systemctl is-active muse-mihomo 2>/dev/null)" != "active" ]; then
  systemctl start muse-mihomo && echo "heal: started muse-mihomo"
fi
# Wait for the controller, then switch GLOBAL -> PROXY and verify.
global_now=""
for _ in 1 2 3 4 5 6 7 8 9 10; do
  if curl -fsS --noproxy '*' -m 3 -X PUT -H 'Content-Type: application/json' \
       -d '{"name":"PROXY"}' http://127.0.0.1:9090/proxies/GLOBAL >/dev/null 2>&1; then
    global_now="$(curl -fsS --noproxy '*' -m 3 http://127.0.0.1:9090/proxies/GLOBAL 2>/dev/null \
      | python3 -c 'import json,sys; print(json.load(sys.stdin).get("now",""))' 2>/dev/null)"
    [ "$global_now" = "PROXY" ] && break
  fi
  sleep 2
done
if [ "$global_now" = "PROXY" ]; then
  echo "heal: GLOBAL=PROXY ok"
else
  echo "heal: GLOBAL switch failed (now=${global_now:-unknown})"
  global_fail=1
fi

# PROXY group must have a selected node, else daemon egress is undefined.
proxy_now=""
if [ "$global_now" = "PROXY" ]; then
  proxy_now="$(curl -fsS --noproxy '*' -m 3 http://127.0.0.1:9090/proxies/PROXY 2>/dev/null \
    | python3 -c 'import json,sys; print(json.load(sys.stdin).get("now",""))' 2>/dev/null)"
  if [ -z "$proxy_now" ]; then
    echo "heal: PROXY group has no selected node"
    global_now=""
    fail=1
  fi
fi

# 3) Start auto-approve unless manually stopped or login-blocked.
# Never start it while GLOBAL is not verified PROXY: it would connect
# through the wrong egress. (An already-running daemon is left alone.)
if [ "$global_now" != "PROXY" ]; then
  echo "heal: GLOBAL not PROXY, not starting muse-auto-approve"
elif [ -e "$DATA_DIR/muse-daemon.stop" ]; then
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
      case "$old_pid" in
        ''|*[!0-9]*)
          rm -f "$pid_file" && echo "heal: removed muse-daemon.pid (non-numeric pid)" ;;
        *)
          if [ ! -d "/proc/$old_pid" ]; then
            rm -f "$pid_file" && echo "heal: removed stale muse-daemon.pid (pid $old_pid dead)"
          else
            cmdline="$(tr '\0' ' ' < "/proc/$old_pid/cmdline" 2>/dev/null)"
            if [ -n "$cmdline" ]; then
              case "$cmdline" in
                *muse-daemon*) : ;;
                *) rm -f "$pid_file" && echo "heal: removed stale muse-daemon.pid (pid $old_pid is not the daemon)" ;;
              esac
            fi
          fi ;;
      esac
    fi
    if [ -e "$DATA_DIR/muse-daemon.stop" ] || [ -e "$DATA_DIR/LOGIN_BLOCKED" ]; then
      echo "heal: stop/blocked flag appeared, not starting muse-auto-approve"
    elif perm_fail_backoff; then
      backoff_active=1
      echo "heal: last exit was permanent (2/75), backing off retries to 30min"
    else
      if systemctl start muse-auto-approve; then
        started_daemon=1
        echo "heal: started muse-auto-approve"
      fi
    fi
    sleep 5
    # Race guard: a stop/blocked flag that appeared while we were starting
    # must win over the daemon we just started.
    if [ "$started_daemon" = 1 ] && { [ -e "$DATA_DIR/muse-daemon.stop" ] || [ -e "$DATA_DIR/LOGIN_BLOCKED" ]; }; then
      echo "heal: stop/blocked flag appeared after start, stopping muse-auto-approve"
      systemctl stop muse-auto-approve || fail=1
      started_daemon=0
    elif [ "$started_daemon" = 1 ] && [ "$(systemctl is-active muse-auto-approve 2>/dev/null)" = "active" ]; then
      sleep 2
      if [ "$(systemctl is-active muse-auto-approve 2>/dev/null)" != "active" ]; then
        echo "heal: muse-auto-approve died within seconds of start"
      fi
    fi
  fi
fi

# 4) Report final state.
echo "heal: muse-mihomo=$(systemctl is-active muse-mihomo 2>/dev/null) muse-auto-approve=$(systemctl is-active muse-auto-approve 2>/dev/null)"
if [ "$(systemctl is-active muse-mihomo 2>/dev/null)" != "active" ]; then fail=1; fi
if [ ! -e "$DATA_DIR/muse-daemon.stop" ] && [ ! -e "$DATA_DIR/LOGIN_BLOCKED" ] \
   && [ "$backoff_active" != 1 ] \
   && [ "$(systemctl is-active muse-auto-approve 2>/dev/null)" != "active" ]; then
  fail=1
fi
if [ -e "$DATA_DIR/LOGIN_BLOCKED" ]; then
  echo "heal: state=login_blocked (watchdog reports this separately, throttled)"
elif [ -e "$DATA_DIR/muse-daemon.stop" ]; then
  echo "heal: state=manual_stop"
elif [ "$backoff_active" = 1 ]; then
  echo "heal: state=perm_fail_backoff"
fi
global_final="$(curl -fsS --noproxy '*' -m 3 http://127.0.0.1:9090/proxies/GLOBAL 2>/dev/null \
  | python3 -c 'import json,sys; print(json.load(sys.stdin).get("now",""))' 2>/dev/null)"
if [ "$global_final" != "PROXY" ]; then
  echo "heal: GLOBAL final check failed (now=${global_final:-unknown})"
  fail=1
elif [ "$global_fail" = 1 ]; then
  echo "heal: GLOBAL recovered by final check, initial failure cleared"
fi
exit "$fail"
