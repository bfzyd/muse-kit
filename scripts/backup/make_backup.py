#!/usr/bin/env python3
"""Muse superset backup packager.

Layout inside the zip (official-export-like, plus home/):
  manifest.json
  Conversation.txt            all chats, official line format
  conversations/<chat_id>.txt per-chat append-only records
  home/                       MEMORY/USER/SOUL/IDENTITY/AGENTS/... + memory/ + config picks
  workspace/                  goals, your_files, user uploads, custom connectors/skills, media
  files/                      index of user-facing files (content lives under workspace/)
  mail/<id>.json              Muse Mail, one JSON per message

Secret gate: scans included text files for plaintext-secret patterns.
On a hit that is not resolved in state.json (secret_exclude_paths /
secret_allow_paths), exits 2 listing paths only and writes no zip.
Never prints secret values.
"""
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
WS = os.path.join(HOME, "workspace")
BACKUP_DIR = os.path.join(WS, "backup")
STATE_PATH = os.path.join(BACKUP_DIR, "state.json")
OUT_DIR = os.path.join(BACKUP_DIR, "out")
CONV_DIR = os.path.join(BACKUP_DIR, "conversations")
MAIL_DIR = os.path.join(BACKUP_DIR, "mail")

EXCLUDE_DIRS = {
    ".hatch-browser", "node_modules", ".git", "__pycache__", ".cache",
    ".venv", "venv", ".next", "dist-cache",
}
# workspace-relative prefixes excluded entirely (caches / snapshots / own output)
EXCLUDE_WS_PREFIXES = (
    "backup/out",
    "agents",            # agent run snapshots
    ".hatch-browser",
    ".content-migrations",
    "system",            # runtime copy of system prompt, not user data
    "scheduler",
)
EXCLUDE_SUFFIXES = (".pyc", ".pyo", ".lock", ".tmp", ".swp")
HOME_FILES = [
    "MEMORY.md", "USER.md", "SOUL.md", "IDENTITY.md", "AGENTS.md",
    "TOOLS.md", "HEARTBEAT.md", "PROACTIVE_PREFERENCES.md",
]
HOME_CONFIG_FILES = ["config/skills.yaml", "config/home.yaml"]
HOME_DIRS = ["memory", "dreams", "hooks", "subscriptions"]

SECRET_PATTERNS = {
    "private_key_header": re.compile(
        rb"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED |PGP )?PRIVATE KEY(?: BLOCK)?-----"),
    "openai_like_sk": re.compile(rb"\bsk-[A-Za-z0-9_-]{20,}"),
    "stripe_key": re.compile(rb"\b[rs]k_(?:live|test)_[A-Za-z0-9]{16,}"),
    "github_token": re.compile(rb"\b(?:ghp|gho|ghu|ghs|ghr|github_pat)_[A-Za-z0-9_]{20,}"),
    "aws_key": re.compile(rb"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "jwt": re.compile(rb"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}"),
    "proxy_share_link": re.compile(rb"\b(?:vmess|vless|trojan|ss|hysteria2|hy2|tuic)://[A-Za-z0-9+/=_@.:%#-]{20,}"),
    "telegram_bot_token": re.compile(rb"\b\d{8,10}:[A-Za-z0-9_-]{35}\b"),
    "google_api_key": re.compile(rb"\bAIza[0-9A-Za-z_-]{35}\b"),
    "slack_token": re.compile(rb"\bxox[baprs]-[A-Za-z0-9-]{10,}"),
    "bearer_token": re.compile(rb"(?i)authorization\s*[:=]\s*[\"']?bearer\s+[A-Za-z0-9._-]{20,}"),
    "api_key_assign": re.compile(
        rb"(?i)[\"']?(?:api[_-]?key|api[_-]?token|secret[_-]?key|private[_-]?key|"
        rb"token|secret|password|passwd|access[_-]?token|auth[_-]?token)[\"']?"
        rb"\s*[:=]\s*[\"'][^\"'<][^\"']{11,}[\"']"),
    # unquoted assignment (yaml / .env style); value must look token-like
    "api_key_assign_unquoted": re.compile(
        rb"(?im)^\s*(?:export\s+)?[A-Za-z0-9_]*?(?:api[_-]?key|api[_-]?token|"
        rb"client[_-]?secret|secret|password|passwd|access[_-]?token|auth[_-]?token|"
        rb"private[_-]?key)[A-Za-z0-9_]*\s*[:=]\s*"
        rb"(?=[A-Za-z0-9._\-+/=]*[A-Za-z])[A-Za-z0-9._\-+/=]{16,}\s*$"),
    "url_with_token_param": re.compile(
        rb"https?://[^\s\"'<>]+[?&](?:token|key|secret|password|access_token|"
        rb"api_key|apikey|auth|sig|signature)=[^\s\"'&<>]{8,}"),
    "url_userinfo_password": re.compile(
        rb"https?://[^\s\"'<>/:@]+:[^\s\"'<>@]{8,}@[^\s\"'<>]+"),
    # Chinese-labelled secret followed by a long token-like value
    # (e.g. a push key pasted into a chat transcript; missed 2026-12-28)
    "cn_labelled_secret": re.compile(
        r"(?i)(?:推送密钥|推送key|密钥|令牌|密码|口令)[^\n/]{0,12}"
        r"[A-Za-z0-9._\-+=]{24,}".encode()),
    # QQ client authorization codes are 16 chars, below the generic floor
    "cn_auth_code": re.compile(
        r"授权码[^\n/]{0,12}[A-Za-z0-9]{16,}".encode()),
    # proxy-node credential fields in yaml configs (uuid/password/psk with a value)
    "yaml_credential_field": re.compile(
        rb"(?im)^\s*-?\s*(?:uuid\s*:\s*[\"']?[0-9a-fA-F-]{8,}"
        rb"|(?:password|psk|privatekey|private_key|preshared_key)\s*:\s*"
        rb"[\"']?[^\s\"'#<>()\[\]{},;]{8,})"),
    # subscription / provider URLs in yaml (query string carries the credential)
    "yaml_url_with_query": re.compile(
        rb"(?m)^\s*-?\s*url\s*:\s*[\"']?https?://[^\s\"']+\?[^\s\"']+"),
}
BINARY_SUFFIXES = {
    ".jpg", ".jpeg", ".png", ".webp", ".gif", ".mp4", ".webm", ".mp3",
    ".wav", ".zip", ".pdf", ".bin", ".ico", ".woff", ".woff2",
}


def load_state():
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH, encoding="utf-8") as f:
            state = json.load(f)
        if not isinstance(state, dict):
            raise ValueError("state.json root is not an object")
        for key in ("chats", "conversation_coverage"):
            if key in state and not isinstance(state[key], dict):
                raise ValueError(f"state.json {key} is not an object")
        for key in ("secret_exclude_paths", "secret_allow_paths"):
            v = state.get(key, [])
            if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
                raise ValueError(f"state.json {key} must be a list of strings")
        return state
    return {}


def save_state(state):
    os.makedirs(BACKUP_DIR, exist_ok=True)
    tmp = f"{STATE_PATH}.tmp-{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STATE_PATH)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect():
    """Return list of (arcname, abspath)."""
    entries = []

    walk_errors = []

    def add_tree(src, arc_prefix, skip_prefixes=()):
        if not os.path.isdir(src):
            return
        for root, dirs, files in os.walk(
                src, onerror=lambda e: walk_errors.append(str(e))):
            dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
            rel_root = os.path.relpath(root, src)
            for name in files:
                if name.endswith(EXCLUDE_SUFFIXES):
                    continue
                if os.path.islink(os.path.join(root, name)):
                    continue  # symlink: target packed at its real path
                if not os.path.isfile(os.path.join(root, name)):
                    continue  # socket/fifo/device
                rel = name if rel_root == "." else os.path.join(rel_root, name)
                rel_posix = rel.replace(os.sep, "/")
                if any(rel_posix == p or rel_posix.startswith(p + "/")
                       for p in skip_prefixes):
                    continue
                entries.append((f"{arc_prefix}/{rel_posix}",
                                os.path.join(root, name)))

    if not os.path.isdir(WS):
        raise RuntimeError(f"workspace dir missing: {WS}")
    for name in HOME_FILES + HOME_CONFIG_FILES:
        p = os.path.join(HOME, name)
        if os.path.isfile(p):
            entries.append((f"home/{name}", p))
    for name in HOME_DIRS:
        add_tree(os.path.join(HOME, name), f"home/{name}")
    # user decision 2026-12-30: plaintext secrets included for instant
    # revive (private Drive); SSH keys live outside workspace
    add_tree(os.path.join(HOME, ".ssh"), "home/.ssh")
    add_tree(WS, "workspace", skip_prefixes=EXCLUDE_WS_PREFIXES)
    # conversations + mail staging live under workspace/backup; they are
    # re-added at zip root below, so drop the workspace copies to avoid dupes
    entries = [(a, p) for a, p in entries
               if not a.startswith("workspace/backup/conversations/")
               and not a.startswith("workspace/backup/mail/")]
    if os.path.isdir(CONV_DIR):
        for name in sorted(os.listdir(CONV_DIR)):
            path = os.path.join(CONV_DIR, name)
            if name.endswith(".txt") and os.path.isfile(path) \
                    and not os.path.islink(path):
                entries.append((f"conversations/{name}", path))
    if os.path.isdir(MAIL_DIR):
        for name in sorted(os.listdir(MAIL_DIR)):
            path = os.path.join(MAIL_DIR, name)
            if name.endswith(".json") and os.path.isfile(path) \
                    and not os.path.islink(path):
                entries.append((f"mail/{name}", path))
    if walk_errors:
        raise RuntimeError(f"unreadable dirs during collect: {walk_errors[:5]}")
    return entries


def refresh_mail():
    """Page through Muse Mail, one JSON per message. Returns count or None.

    Writes into a temp staging dir and swaps it into MAIL_DIR only after
    the full pagination completes, so a later failure (secret gate, zip
    write, crash) never leaves half-deleted staging behind."""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    tmp_dir = f"{MAIL_DIR}.tmp-{os.getpid()}"
    shutil.rmtree(tmp_dir, ignore_errors=True)
    os.makedirs(tmp_dir)
    after = None
    seen = 0
    seen_cursors = set()
    pages = 0
    try:
        while True:
            pages += 1
            if pages > 1000:
                print("mail refresh failed: too many pages", file=sys.stderr)
                return None
            cmd = ["/opt/hatch/bin/muse-mail", "messages", "list", "--limit", "100"]
            if after:
                cmd += ["--after", after]
            try:
                out = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            except Exception as e:
                print(f"mail refresh failed: {e}", file=sys.stderr)
                return None
            if out.returncode != 0:
                print(f"mail refresh failed: rc={out.returncode}", file=sys.stderr)
                return None
            try:
                data = json.loads(out.stdout)
                msgs = data["data"]
                if not isinstance(msgs, list):
                    raise ValueError("data is not a list")
            except Exception as e:
                print(f"mail refresh failed: bad response: {e}", file=sys.stderr)
                return None
            for msg in msgs:
                if not isinstance(msg, dict) or msg.get("id") in (None, ""):
                    print("mail refresh failed: message without id", file=sys.stderr)
                    return None
                mid = str(msg.get("id"))
                if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", mid) or ".." in mid:
                    print("mail refresh failed: unsafe message id", file=sys.stderr)
                    return None
                with open(os.path.join(tmp_dir, f"{mid}.json"), "w",
                          encoding="utf-8") as f:
                    json.dump(msg, f, ensure_ascii=False, indent=2)
                seen += 1
            after = ((data.get("paging") or {}).get("cursors") or {}).get("after")
            if not after:
                if len(msgs) >= 100:
                    # Full page but no cursor: pagination is incomplete,
                    # treating this as the end would drop older mail.
                    print("mail refresh failed: full page without cursor",
                          file=sys.stderr)
                    return None
                break
            if after in seen_cursors:
                print("mail refresh failed: cursor not advancing", file=sys.stderr)
                return None
            seen_cursors.add(after)
        existing = os.path.isdir(MAIL_DIR) and any(
            n.endswith(".json") for n in os.listdir(MAIL_DIR))
        if seen == 0 and existing:
            # empty result against non-empty staging is likelier a server/
            # auth hiccup than a truly emptied mailbox; fail closed
            print("mail refresh failed: empty result, staging kept", file=sys.stderr)
            return None
        if seen == 0:
            print("mail refresh: empty mailbox (no staging yet)", file=sys.stderr)
        # Atomic-ish swap: old staging survives until the new one is in place.
        old_dir = f"{MAIL_DIR}.old-{os.getpid()}"
        shutil.rmtree(old_dir, ignore_errors=True)
        if os.path.isdir(MAIL_DIR):
            os.rename(MAIL_DIR, old_dir)
        try:
            os.rename(tmp_dir, MAIL_DIR)
        except OSError:
            if os.path.isdir(old_dir) and not os.path.isdir(MAIL_DIR):
                os.rename(old_dir, MAIL_DIR)
            raise
        shutil.rmtree(old_dir, ignore_errors=True)
        return seen
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

def secret_scan(entries, state):
    """Return (blocking_hits, excluded, allowed). Paths only, never values."""
    exclude = set(state.get("secret_exclude_paths", []))
    allow = set(state.get("secret_allow_paths", []))
    allow_all = bool(state.get("secret_allow_all"))
    blocking, excluded, allowed = [], [], []

    def resolve(arc, path, hits):
        rel_home = os.path.relpath(path, HOME).replace(os.sep, "/")
        if any(rel_home == p or rel_home.startswith(p + "/")
               or arc == p or arc.startswith(p + "/") for p in exclude):
            excluded.append((arc, hits))
        elif allow_all or any(rel_home == p or rel_home.startswith(p + "/")
                              or arc == p or arc.startswith(p + "/") for p in allow):
            allowed.append((arc, hits))
        else:
            blocking.append((arc, hits))
    for arc, path in entries:
        hits = set()
        # secret carried in the filename itself lands in zip + manifest
        name_blob = (arc + "\n" + os.path.relpath(path, HOME)).encode()
        hits.update(name for name, pat in SECRET_PATTERNS.items()
                    if pat.search(name_blob))
        if os.path.splitext(path)[1].lower() in BINARY_SUFFIXES:
            # disguised text (renamed .png/.bin) still gets scanned
            try:
                with open(path, "rb") as f:
                    head = f.read(65536)
            except OSError:
                head = b""
            printable = sum(1 for b in head if 9 <= b <= 13 or 32 <= b < 127)
            if not head or b"\x00" in head or printable / len(head) < 0.9:
                if hits:
                    resolve(arc, path, sorted(hits))
                elif not head and os.path.getsize(path) > 0:
                    resolve(arc, path, ["unreadable"])
                continue
        try:
            # stream in chunks with overlap so >8MB text is still scanned
            tail = b""
            with open(path, "rb") as f:
                while True:
                    chunk = f.read(1 << 20)
                    if not chunk:
                        break
                    blob = tail + chunk
                    hits.update(name for name, pat in SECRET_PATTERNS.items()
                                if pat.search(blob))
                    tail = blob[-8192:]
                    start = len(blob) - len(tail)
                    if tail and start > 0 and blob[start-1:start] != b"\n":
                        # tail begins mid-line; prefix a non-space char so
                        # (?m)^ patterns cannot false-positive at position 0
                        tail = b"x" + tail
        except OSError:
            resolve(arc, path, ["unreadable"])
            continue
        if hits:
            resolve(arc, path, sorted(hits))
    return blocking, excluded, allowed


def safe_label(arc):
    """Path for manifest/stdout: redact if the filename itself matches a
    secret pattern, so an excluded secret-in-filename never leaks via logs."""
    if any(pat.search(arc.encode()) for pat in SECRET_PATTERNS.values()):
        return "<redacted:" + hashlib.sha256(arc.encode()).hexdigest()[:12] + ">"
    return arc


def scan_bytes(label, blob, state):
    """Secret-gate dynamically generated zip members (manifest etc.).

    Returns list of hit pattern names; empty when clean or allow-all."""
    if state.get("secret_allow_all"):
        return []
    return sorted(name for name, pat in SECRET_PATTERNS.items()
                  if pat.search(blob))


def _write_zip(zip_path, restore, manifest, conversation_txt,
               files_index, entries):
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED,
                         compresslevel=6) as z:
        if restore:
            z.write(restore, "RESTORE.md")
        z.writestr("manifest.json",
                   json.dumps(manifest, ensure_ascii=False, indent=2))
        z.writestr("Conversation.txt", conversation_txt)
        z.writestr("files/README.txt",
                   "User-facing files are stored once, under "
                   "workspace/your_files/ and workspace/user/.\n"
                   "See files/index.json and manifest.json user_files_index.\n")
        z.writestr("files/index.json",
                   json.dumps(files_index, ensure_ascii=False, indent=2))
        for arc, path in entries:
            z.write(path, arc)


_lock_fd = None


def main():
    global _lock_fd
    os.makedirs(BACKUP_DIR, exist_ok=True)
    _lock_fd = open(os.path.join(BACKUP_DIR, ".make_backup.lock"), "w")
    try:
        fcntl.flock(_lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("STEP_FAILED: another backup is already running", file=sys.stderr)
        return 3
    try:
        state = load_state()
    except Exception as e:
        print(f"STEP_FAILED: state load: {e}", file=sys.stderr)
        return 3
    mail_count = refresh_mail()
    if mail_count is None:
        print("STEP_FAILED: mail refresh", file=sys.stderr)
        return 3

    try:
        entries = collect()
    except Exception as e:
        print(f"STEP_FAILED: collect: {e}", file=sys.stderr)
        return 4
    blocking, excluded, allowed = secret_scan(entries, state)
    if blocking:
        print("SECRET_GATE: plaintext-secret patterns found, no zip written:",
              file=sys.stderr)
        for arc, hits in blocking:
            print(f"  {safe_label(arc)}  [{','.join(hits)}]", file=sys.stderr)
        print("Resolve via state.json secret_exclude_paths / "
              "secret_allow_paths after user decision.", file=sys.stderr)
        return 2
    excluded_arcs = {arc for arc, _ in excluded}
    entries = [(a, p) for a, p in entries if a not in excluded_arcs]

    now = datetime.now().astimezone()
    stamp = now.strftime("%Y-%m-%d-%H%M%S")
    zip_name = f"muse-backup-{stamp}.zip"
    os.makedirs(OUT_DIR, exist_ok=True)
    zip_path = os.path.join(OUT_DIR, zip_name)

    # Conversation.txt: per-chat records concatenated with headers
    conv_parts = []
    conv_meta = state.get("chats", {})
    if os.path.isdir(CONV_DIR):
        for name in sorted(os.listdir(CONV_DIR)):
            if not name.endswith(".txt"):
                continue
            if os.path.islink(os.path.join(CONV_DIR, name)):
                continue  # collect() skips symlinks; aggregate must too
            if f"conversations/{name}" in excluded_arcs:
                continue  # secret-excluded: keep out of the aggregate too
            chat_id = name[:-4]
            meta = conv_meta.get(chat_id)
            label = meta.get("name", chat_id) if isinstance(meta, dict) else chat_id
            if any(pat.search(str(label).encode())
                   for pat in SECRET_PATTERNS.values()):
                label = chat_id
            if any(pat.search(chat_id.encode())
                   for pat in SECRET_PATTERNS.values()):
                label = safe_label(chat_id)
                chat_id = label
            with open(os.path.join(CONV_DIR, name), encoding="utf-8") as f:
                conv_parts.append(f"===== {label} ({chat_id}) =====\n{f.read()}")
    conversation_txt = "\n".join(conv_parts)

    files_index = []
    for arc, path in entries:
        if arc.startswith(("workspace/your_files/", "workspace/user/")):
            files_index.append({"path": safe_label(arc), "size": os.path.getsize(path),
                                "sha256": sha256(path)})
    mail_index = []
    entry_arcs = {a for a, _ in entries}
    if os.path.isdir(MAIL_DIR):
        for name in sorted(os.listdir(MAIL_DIR)):
            if not name.endswith(".json"):
                continue
            if os.path.islink(os.path.join(MAIL_DIR, name)):
                continue
            if f"mail/{name}" in excluded_arcs or f"mail/{name}" not in entry_arcs:
                continue
            try:
                with open(os.path.join(MAIL_DIR, name), encoding="utf-8") as f:
                    m = json.load(f)
                mail_index.append({
                    "id": m.get("id"), "thread_id": m.get("thread_id"),
                    "direction": m.get("direction"),
                    "created_at": m.get("created_at"),
                    "subject": m.get("subject"), "file": f"mail/{name}",
                })
            except Exception:
                mail_index.append({"file": f"mail/{name}", "unreadable": True})

    manifest = {
        "format": "muse-superset-backup-v1",
        "generated_at": now.isoformat(),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "structure": ["RESTORE.md", "manifest.json", "Conversation.txt", "conversations/",
                      "home/", "workspace/", "files/", "mail/"],
        "conversation_coverage": state.get("conversation_coverage", {}),
        "chats": conv_meta,
        "files": [{"path": safe_label(a), "size": os.path.getsize(p), "sha256": sha256(p)}
                  for a, p in entries],
        "user_files_index": files_index,
        "mail": mail_index,
        "mail_count_refreshed": mail_count,
        "exclusions": {
            "dirs": sorted(EXCLUDE_DIRS),
            "workspace_prefixes": list(EXCLUDE_WS_PREFIXES),
            "secret_excluded": [safe_label(a) for a, _ in excluded],
            "secret_allowed_by_user": [safe_label(a) for a, _ in allowed],
        },
        "notes": [
            "Superset of the official export: adds home/ memory+persona files,",
            "goal data, custom connector/skill config and generated media under",
            "workspace/. Per user decision 2026-12-30 plaintext secret files are",
            "included for instant revive (private Drive, never share this zip);",
            "connector API keys/OAuth/Secure Vault logins are platform-side and",
            "still need re-entry. Secret gate is allow-all per user decision.",
            "files/ holds an index; file content is under workspace/your_files",
            "and workspace/user to avoid duplicating bytes.",
            "space_data: workspace/spaces is included when present; sidebar app",
            "data managed outside the workspace is not reachable from files.",
        ],
    }

    restore = os.path.join(BACKUP_DIR, "RESTORE.md")
    if not os.path.isfile(restore) or os.path.islink(restore):
        print("STEP_FAILED: RESTORE.md missing; refusing zip without restore doc",
              file=sys.stderr)
        return 4
    rb, rexcluded, _ = secret_scan([("RESTORE.md", restore)], state)
    if rb or rexcluded:
        print("SECRET_GATE: RESTORE.md hits secret gate or is secret-excluded; "
              "fix RESTORE.md/state before backing up", file=sys.stderr)
        return 2
    # Dynamically generated members must pass the same gate as files.
    for label, blob in (
            ("manifest.json",
             json.dumps(manifest, ensure_ascii=False).encode()),
            ("Conversation.txt", conversation_txt.encode()),
            ("files/index.json",
             json.dumps(files_index, ensure_ascii=False).encode())):
        hits = scan_bytes(label, blob, state)
        if hits:
            print(f"SECRET_GATE: generated {label} [{','.join(hits)}], no zip written",
                  file=sys.stderr)
            return 2
    tmp_zip = f"{zip_path}.tmp-{os.getpid()}"
    try:
        _write_zip(tmp_zip, restore,
                   manifest, conversation_txt, files_index, entries)
    except Exception as e:
        if os.path.exists(tmp_zip):
            os.remove(tmp_zip)
        print(f"STEP_FAILED: zip write: {e}", file=sys.stderr)
        return 4
    try:
        os.replace(tmp_zip, zip_path)
        with zipfile.ZipFile(zip_path) as z:
            bad = z.testzip()
            names = z.namelist()
    except Exception as e:
        for p in (tmp_zip, zip_path):
            if os.path.exists(p):
                os.remove(p)
        print(f"STEP_FAILED: zip verify: {e}", file=sys.stderr)
        return 4
    if bad:
        os.remove(zip_path)
        print(f"STEP_FAILED: zip verify, bad entry {safe_label(bad)}", file=sys.stderr)
        return 4

    size = os.path.getsize(zip_path)
    state["last_backup"] = {
        "zip_name": zip_name, "zip_path": zip_path, "size": size,
        "file_count": len(names), "at": now.isoformat(),
    }
    try:
        save_state(state)
    except Exception as e:
        # Do not leave an unrecorded zip where the uploader would pick it up.
        os.replace(zip_path, zip_path + ".unrecorded")
        print(f"STEP_FAILED: save_state: {e}; zip renamed .unrecorded",
              file=sys.stderr)
        return 4
    print(json.dumps({"zip_path": zip_path, "zip_name": zip_name,
                      "size": size, "file_count": len(names),
                      "mail_count": mail_count,
                      "secret_excluded": [safe_label(a) for a, _ in excluded],
                      "secret_allowed": [safe_label(a) for a, _ in allowed]},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
