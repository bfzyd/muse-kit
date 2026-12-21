#!/usr/bin/env python3
"""Collect auto-approve watchdog status and POST it to the status-relay
Worker. No credentials/subscription data in the payload, only health facts
and node names. Failures exit non-zero; callers use `|| true`."""
import json, os, subprocess, sys, time, urllib.request
from datetime import datetime, timezone, timedelta

BASE = os.path.expanduser("~/workspace/autoapprove-setup")
SECRET_FILE = os.path.join(BASE, "status-push.secret")
PUSH_URL = "https://s.example.com/push"
DAEMON_LOG = os.path.expanduser("~/workspace/muse-team-kit/log/daemon-log.ndjson")
PROOF = {"session_touch_ok", "connected", "subscribed_push", "reconnected",
         "pending_found", "decided", "daemon_start"}

def svc_active(name):
    try:
        out = subprocess.run(["systemctl", "is-active", name],
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() == "active"
    except Exception:
        return False

def proxies():
    try:
        with urllib.request.urlopen("http://127.0.0.1:9090/proxies", timeout=5) as r:
            return json.load(r).get("proxies") or {}
    except Exception:
        return {}

def daemon_proof_age():
    latest = 0
    try:
        with open(DAEMON_LOG, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()[-200:]
    except OSError:
        return None
    for line in lines:
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("event") in PROOF and isinstance(d.get("ts"), (int, float)):
            latest = max(latest, d["ts"])
    if not latest:
        return None
    return max(0, int(time.time() - latest / 1000))

def main():
    daemon = svc_active("muse-auto-approve")
    mihomo = svc_active("muse-mihomo")
    p = proxies()
    global_now = (p.get("GLOBAL") or {}).get("now")
    proxy_now = (p.get("PROXY") or {}).get("now")
    members = (p.get("PROXY") or {}).get("all") or []
    nodes = [{"name": n, "alive": bool((p.get(n) or {}).get("alive"))} for n in members]
    age = daemon_proof_age()
    healthy = bool(daemon and mihomo and global_now == "PROXY"
                   and any(n["alive"] for n in nodes)
                   and age is not None and age < 12 * 60)
    payload = {
        "checked_at": datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S"),
        "daemon_active": daemon,
        "mihomo_active": mihomo,
        "global_now": global_now,
        "proxy_now": proxy_now,
        "nodes": nodes,
        "daemon_last_proof_age_sec": age,
        "healthy": healthy,
    }
    secret = open(SECRET_FILE).read().strip()
    req = urllib.request.Request(
        PUSH_URL, data=json.dumps(payload, ensure_ascii=False).encode(),
        method="POST",
        headers={"Content-Type": "application/json", "x-push-secret": secret,
                 "User-Agent": "Mozilla/5.0 (status-push)"})
    with urllib.request.urlopen(req, timeout=15) as r:
        ok = r.status == 200
    print("pushed healthy=%s nodes=%d" % (healthy, len(nodes)))
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
