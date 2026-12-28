#!/usr/bin/env python3
"""Collect auto-approve watchdog status and POST it to the status-relay
Worker. No credentials/subscription data in the payload, only health facts
and node names. Failures exit non-zero; callers use `|| true`.

v2 fields (script_version, daemon_started_at, connection, pending_count,
decision stats, node delay_ms, muse_probe, anomalies) are additive; all
v1 fields keep their original meaning. Unavailable values are null.

Account: $STATUS_ACCOUNT or status-account.txt next to this script,
default "dahao". Each account keeps its own status-push.secret.
`--dry-run` prints the payload instead of pushing."""
import json, math, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from collections import deque
from datetime import datetime, timezone, timedelta

BASE = os.path.expanduser("~/workspace/autoapprove-setup")
SECRET_FILE = os.path.join(BASE, "status-push.secret")
ACCOUNT_FILE = os.path.join(BASE, "status-account.txt")
DAEMON_LOG = os.path.expanduser("~/workspace/muse-team-kit/log/daemon-log.ndjson")
TEAM_KIT = os.path.expanduser("~/workspace/muse-team-kit")
WATCHDOG_LOG = os.path.expanduser("~/hooks/logs/autoapprove-watchdog.jsonl")
TZ8 = timezone(timedelta(hours=8))
PROOF = {"session_touch_ok", "connected", "subscribed_push", "reconnected",
         "pending_found", "decided"}
CONN_EVIDENCE = {"connected", "subscribed_push", "reconnected", "session_touch_ok"}

def account():
    a = (os.environ.get("STATUS_ACCOUNT") or "").strip()
    if not a:
        try:
            a = open(ACCOUNT_FILE).read().strip()
        except OSError:
            a = ""
    return a or "dahao"

def svc_active(name):
    try:
        out = subprocess.run(["systemctl", "is-active", name],
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() == "active"
    except Exception:
        return False

def proxies():
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open("http://127.0.0.1:9090/proxies", timeout=5) as r:
            return json.load(r).get("proxies") or {}
    except Exception:
        return {}

def daemon_events():
    """All parseable daemon log entries, oldest first."""
    out = []
    try:
        with open(DAEMON_LOG, encoding="utf-8", errors="replace") as f:
            lines = deque(f, maxlen=20000)
    except OSError:
        return out
    now_ms = time.time() * 1000
    for line in lines:
        try:
            d = json.loads(line)
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        ts = d.get("ts")
        if isinstance(ts, (int, float)) and not isinstance(ts, bool) \
                and math.isfinite(ts) and 0 < ts <= now_ms + 60_000:
            out.append(d)
    return out

def _redact(text):
    return re.sub(r"[A-Za-z0-9._\-]{24,}", "<redacted>", str(text))

def daemon_proof_age(events):
    latest = 0
    for d in events:
        if d.get("event") in PROOF:
            latest = max(latest, d["ts"])
    if not latest:
        return None
    return max(0, int(time.time() - latest / 1000))

def script_version():
    try:
        out = subprocess.run(["git", "-C", TEAM_KIT, "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, timeout=10)
        v = out.stdout.strip()
        return v or None
    except Exception:
        return None

def daemon_started_at():
    try:
        out = subprocess.run(
            ["systemctl", "show", "muse-auto-approve", "-p", "ActiveEnterTimestamp"],
            capture_output=True, text=True, timeout=10)
        for line in out.stdout.splitlines():
            if line.startswith("ActiveEnterTimestamp="):
                return line.split("=", 1)[1].strip() or None
    except Exception:
        pass
    return None

def connection(events, daemon_active):
    last_evidence = 0
    last_subscribed = 0
    last_reset = 0  # latest sigterm / daemon_start
    last_connected = 0
    for d in events:
        ev, ts = d.get("event"), d["ts"]
        if ev in CONN_EVIDENCE:
            last_evidence = max(last_evidence, ts)
        if ev == "subscribed_push":
            last_subscribed = max(last_subscribed, ts)
        if ev in ("sigterm", "daemon_start"):
            last_reset = max(last_reset, ts)
        if ev in ("connected", "reconnected"):
            last_connected = max(last_connected, ts)
    connected = bool(daemon_active and last_evidence > last_reset
                     and time.time() - last_evidence / 1000 < 12 * 60)
    subscribed = bool(last_subscribed and last_subscribed >= last_reset
                      and last_subscribed >= last_connected)
    return {
        "connected": connected,
        "subscribed": subscribed,
        "last_connected_at": (datetime.fromtimestamp(last_connected / 1000, TZ8)
                              .strftime("%H:%M:%S") if last_connected else None),
    }

def decision_stats(events):
    """Pending set + decision latency from today's daemon log."""
    today = datetime.now(TZ8).date()
    pending = set()
    first_seen = {}
    last_decision_ms = None
    today_decisions = 0
    latencies = []
    for d in events:
        ev = d.get("event")
        if ev in ("daemon_start", "sigterm"):
            pending.clear(); first_seen.clear()
        elif ev == "pending_found":
            for aid in d.get("ids") or []:
                pending.add(aid)
                first_seen.setdefault(aid, d["ts"])
        elif ev in ("decided", "decided_fallback"):
            if datetime.fromtimestamp(d["ts"] / 1000, TZ8).date() != today:
                pending.discard(d.get("approval_id"))
                continue
            today_decisions += 1
            aid = d.get("approval_id")
            pending.discard(aid)
            if aid in first_seen and d["ts"] >= first_seen[aid]:
                ms = int(d["ts"] - first_seen[aid])
                latencies.append(ms)
                last_decision_ms = ms
    cutoff = time.time() * 1000 - 30 * 60 * 1000
    pending = {a for a in pending if first_seen.get(a, 0) >= cutoff}
    return {
        "pending_count": len(pending),
        "last_decision_ms": last_decision_ms,
        "today_decisions": today_decisions,
        "today_avg_decision_ms": (int(sum(latencies) / len(latencies))
                                  if latencies else None),
    }

def muse_probe():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler(
        {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}))
    req = urllib.request.Request("https://muse.ai/",
                                 headers={"User-Agent": "Mozilla/5.0 (status-push)"})
    start = time.time()
    try:
        with opener.open(req, timeout=10) as r:
            status = r.status
    except urllib.error.HTTPError as e:
        status = e.code
    except Exception:
        return {"ok": False, "ms": None, "status": None}
    return {"ok": status < 400, "ms": int((time.time() - start) * 1000),
            "status": status}

def anomalies(events, limit=10):
    """Recent anomalies + auto-recovery timeline, newest last.
    Consecutive connect_retry runs fold into one entry with a count."""
    out = []
    retry_run = None  # [first_ts, count, last_error, last_ts]

    def flush_retry():
        nonlocal retry_run
        if retry_run:
            ts, count, err, _last = retry_run
            text = "connect_retry x%d" % count + (" " + err if err else "")
            out.append((retry_run[3], {"time": _hms(ts), "kind": "connect_retry",
                             "text": text[:80]}))
            retry_run = None

    for d in events:
        ev, ts = d.get("event"), d["ts"]
        if ev == "connect_retry":
            err = _redact(d.get("error") or "")[:40]
            if retry_run:
                retry_run[1] += 1
                retry_run[2] = err or retry_run[2]
                retry_run[3] = ts
            else:
                retry_run = [ts, 1, err, ts]
            continue
        if ev in ("heartbeat", "session_touch_ok"):
            flush_retry()
            continue
        flush_retry()
        if ev in ("decide_error", "stream_reconnect", "sigterm",
                  "reconnected", "daemon_start"):
            extra = _redact(d.get("error") or d.get("status") or "")[:40]
            out.append((ts, {"time": _hms(ts), "kind": ev,
                             "text": (ev + " " + extra).strip()[:80]}))
    flush_retry()
    try:
        with open(WATCHDOG_LOG, encoding="utf-8", errors="replace") as f:
            wlines = deque(f, maxlen=2000)
    except OSError:
        wlines = []
    for line in wlines:
        try:
            d = json.loads(line)
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        ts = d.get("started_at_ms")
        outcome = d.get("outcome") or ""
        reason = d.get("reason") or ""
        if not isinstance(ts, (int, float)) or not math.isfinite(ts) \
                or not 0 < ts <= time.time() * 1000 + 60_000:
            continue
        if outcome == "silent" and "healthy" in reason:
            continue
        out.append((ts, {"time": _hms(ts), "kind": "watchdog",
                         "text": ("%s %s" % (outcome, reason)).strip()[:80]}))
    out.sort(key=lambda x: x[0])
    return [item for _, item in out[-limit:]]

def _hms(ts_ms):
    return datetime.fromtimestamp(ts_ms / 1000, TZ8).strftime("%H:%M:%S")

def recent_logs(events, limit=20):
    """Recent meaningful events for the status page: daemon events
    (minus heartbeat spam) + watchdog check outcomes, newest last."""
    out = []
    for d in [e for e in events if e.get('event') not in ('session_touch_ok', 'heartbeat')][-300:]:
        ev = d.get("event") or ""
        if ev in ("session_touch_ok", "heartbeat"):
            continue
        extra = ""
        if d.get("status"):
            extra = " " + _redact(d["status"])
        elif d.get("error"):
            extra = " " + _redact(d["error"])[:40]
        out.append((d["ts"], {"time": _hms(d["ts"]), "source": "守护", "text": (ev + extra)[:80]}))
    try:
        with open(WATCHDOG_LOG, encoding="utf-8", errors="replace") as f:
            wlines = list(deque(f, maxlen=10))
    except OSError:
        wlines = []
    for line in wlines:
        try:
            d = json.loads(line)
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        ts = d.get("started_at_ms")
        if not isinstance(ts, (int, float)) or not math.isfinite(ts) \
                or not 0 < ts <= time.time() * 1000 + 60_000:
            continue
        out.append((ts, {"time": _hms(ts), "source": "巡检",
                    "text": _redact("%s %s" % (d.get("outcome", ""), d.get("reason", "")))}))
    out.sort(key=lambda x: x[0])
    return [item for _, item in out[-limit:]]

def build_payload():
    daemon = svc_active("muse-auto-approve")
    mihomo = svc_active("muse-mihomo")
    p = proxies()
    global_now = (p.get("GLOBAL") or {}).get("now")
    proxy_now = (p.get("PROXY") or {}).get("now")
    members = (p.get("PROXY") or {}).get("all") or []
    nodes = []
    for n in members:
        info = p.get(n) or {}
        alive = bool(info.get("alive"))
        delay = None
        history = info.get("history") or []
        if alive and history and isinstance(history[-1].get("delay"), (int, float)) \
                and history[-1]["delay"] > 0:
            delay = int(history[-1]["delay"])
        nodes.append({"name": n, "alive": alive, "delay_ms": delay})
    events = daemon_events()
    age = daemon_proof_age(events)
    selected_alive = any(n["alive"] for n in nodes if n["name"] == proxy_now)
    healthy = bool(daemon and mihomo and global_now == "PROXY"
                   and selected_alive
                   and age is not None and age < 12 * 60)
    payload = {
        "checked_at": datetime.now(TZ8).strftime("%Y-%m-%d %H:%M:%S"),
        "daemon_active": daemon,
        "mihomo_active": mihomo,
        "global_now": global_now,
        "proxy_now": proxy_now,
        "nodes": nodes,
        "daemon_last_proof_age_sec": age,
        "healthy": healthy,
        "recent_logs": recent_logs(events),
        "script_version": script_version(),
        "daemon_started_at": daemon_started_at(),
        "connection": connection(events, daemon),
        "muse_probe": muse_probe(),
        "anomalies": anomalies(events),
    }
    payload["login_blocked"] = os.path.exists(
        os.path.expanduser("~/workspace/muse-team-kit/data/LOGIN_BLOCKED"))
    payload.update(decision_stats(events))
    return payload

def main():
    payload = build_payload()
    if "--dry-run" in sys.argv[1:]:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    try:
        secret = open(SECRET_FILE).read().strip()
    except OSError as e:
        print(f"push failed: cannot read secret file: {e}", file=sys.stderr)
        return 1
    if os.stat(SECRET_FILE).st_mode & 0o077:
        print("push failed: secret file readable by group/other, chmod 600 it", file=sys.stderr)
        return 1
    if not secret or not re.fullmatch(r"[!-~]+", secret):
        print("push failed: secret file empty or invalid format", file=sys.stderr)
        return 1
    if not re.fullmatch(r"[A-Za-z0-9_-]+", account()):
        print("push failed: invalid account name", file=sys.stderr)
        return 1
    req = urllib.request.Request(
        "https://s.example.net/push/" + urllib.parse.quote(account(), safe=""),
        data=json.dumps(payload, ensure_ascii=False).encode(),
        method="POST",
        headers={"Content-Type": "application/json", "x-push-secret": secret,
                 "User-Agent": "Mozilla/5.0 (status-push)"})
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None  # never forward x-push-secret to another host
    opener = urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(req, timeout=15) as r:
            ok = r.status == 200
    except Exception as e:
        print(f"push failed: {e}", file=sys.stderr)
        return 1
    print("pushed healthy=%s nodes=%d" % (payload["healthy"], len(payload["nodes"])))
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
