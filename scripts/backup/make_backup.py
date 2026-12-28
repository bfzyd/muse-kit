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
import hashlib
import json
import os
import re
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
    "private_key_header": re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "openai_like_sk": re.compile(rb"\bsk-[A-Za-z0-9_-]{20,}"),
    "github_token": re.compile(rb"\b(?:ghp|gho|github_pat)_[A-Za-z0-9_]{20,}"),
    "aws_key": re.compile(rb"\bAKIA[0-9A-Z]{16}\b"),
    "bearer_token": re.compile(rb"(?i)authorization\s*[:=]\s*[\"']?bearer\s+[A-Za-z0-9._-]{20,}"),
    "api_key_assign": re.compile(
        rb"(?i)(?:api[_-]?key|secret|password|passwd|access[_-]?token|auth[_-]?token)"
        rb"\s*[:=]\s*[\"'][^\"']{12,}[\"']"),
    "url_with_token_param": re.compile(
        rb"https?://[^\s\"'<>]+[?&](?:token|key|secret|password)=[^\s\"'&<>]{8,}"),
    # Chinese-labelled secret followed by a long token-like value
    # (e.g. a push key pasted into a chat transcript; missed 2026-12-28)
    "cn_labelled_secret": re.compile(
        r"(?:推送密钥|密钥|令牌)[^\n]{0,12}[A-Za-z0-9._\-]{24,}".encode()),
    # proxy-node credential fields in yaml configs (uuid/password/psk with a value)
    "yaml_credential_field": re.compile(
        rb"(?m)^\s*-?\s*(?:uuid|password|psk)\s*:\s*[\"']?[0-9a-fA-F-]{8,}"),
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
            return json.load(f)
    return {}


def save_state(state):
    os.makedirs(BACKUP_DIR, exist_ok=True)
    tmp = STATE_PATH + ".tmp"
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

    def add_tree(src, arc_prefix, skip_prefixes=()):
        if not os.path.isdir(src):
            return
        for root, dirs, files in os.walk(src):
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

    for name in HOME_FILES + HOME_CONFIG_FILES:
        p = os.path.join(HOME, name)
        if os.path.isfile(p):
            entries.append((f"home/{name}", p))
    for name in HOME_DIRS:
        add_tree(os.path.join(HOME, name), f"home/{name}")
    add_tree(WS, "workspace", skip_prefixes=EXCLUDE_WS_PREFIXES)
    # conversations + mail staging live under workspace/backup; they are
    # re-added at zip root below, so drop the workspace copies to avoid dupes
    entries = [(a, p) for a, p in entries
               if not a.startswith("workspace/backup/conversations/")
               and not a.startswith("workspace/backup/mail/")]
    if os.path.isdir(CONV_DIR):
        for name in sorted(os.listdir(CONV_DIR)):
            entries.append((f"conversations/{name}",
                            os.path.join(CONV_DIR, name)))
    if os.path.isdir(MAIL_DIR):
        for name in sorted(os.listdir(MAIL_DIR)):
            if name.endswith(".json"):
                entries.append((f"mail/{name}", os.path.join(MAIL_DIR, name)))
    return entries


def refresh_mail():
    """Page through Muse Mail, one JSON per message. Returns count or None on failure."""
    os.makedirs(MAIL_DIR, exist_ok=True)
    after = None
    seen = 0
    while True:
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
        data = json.loads(out.stdout)
        for msg in data.get("data", []):
            mid = str(msg.get("id"))
            with open(os.path.join(MAIL_DIR, f"{mid}.json"), "w",
                      encoding="utf-8") as f:
                json.dump(msg, f, ensure_ascii=False, indent=2)
            seen += 1
        after = (data.get("paging", {}).get("cursors", {}) or {}).get("after")
        if not after or not data.get("data"):
            break
    return seen


def secret_scan(entries, state):
    """Return (blocking_hits, excluded, allowed). Paths only, never values."""
    exclude = set(state.get("secret_exclude_paths", []))
    allow = set(state.get("secret_allow_paths", []))
    blocking, excluded, allowed = [], [], []
    for arc, path in entries:
        if os.path.splitext(path)[1].lower() in BINARY_SUFFIXES:
            continue
        try:
            if os.path.getsize(path) > 8_000_000:
                continue
            with open(path, "rb") as f:
                blob = f.read()
        except OSError:
            continue
        hits = [name for name, pat in SECRET_PATTERNS.items() if pat.search(blob)]
        if not hits:
            continue
        rel_home = os.path.relpath(path, HOME).replace(os.sep, "/")
        if any(rel_home == p or rel_home.startswith(p + "/")
               or arc == p or arc.startswith(p + "/") for p in exclude):
            excluded.append((arc, hits))
        elif rel_home in allow or arc in allow:
            allowed.append((arc, hits))
        else:
            blocking.append((arc, hits))
    return blocking, excluded, allowed


def main():
    state = load_state()
    mail_count = refresh_mail()
    if mail_count is None:
        print("STEP_FAILED: mail refresh", file=sys.stderr)
        return 3

    entries = collect()
    blocking, excluded, allowed = secret_scan(entries, state)
    if blocking:
        print("SECRET_GATE: plaintext-secret patterns found, no zip written:",
              file=sys.stderr)
        for arc, hits in blocking:
            print(f"  {arc}  [{','.join(hits)}]", file=sys.stderr)
        print("Resolve via state.json secret_exclude_paths / "
              "secret_allow_paths after user decision.", file=sys.stderr)
        return 2
    excluded_arcs = {arc for arc, _ in excluded}
    entries = [(a, p) for a, p in entries if a not in excluded_arcs]

    now = datetime.now().astimezone()
    stamp = now.strftime("%Y-%m-%d-%H%M")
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
            chat_id = name[:-4]
            label = conv_meta.get(chat_id, {}).get("name", chat_id)
            with open(os.path.join(CONV_DIR, name), encoding="utf-8") as f:
                conv_parts.append(f"===== {label} ({chat_id}) =====\n{f.read()}")
    conversation_txt = "\n".join(conv_parts)

    files_index = []
    for arc, path in entries:
        if arc.startswith(("workspace/your_files/", "workspace/user/")):
            files_index.append({"path": arc, "size": os.path.getsize(path),
                                "sha256": sha256(path)})
    mail_index = []
    if os.path.isdir(MAIL_DIR):
        for name in sorted(os.listdir(MAIL_DIR)):
            if not name.endswith(".json"):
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
        "files": [{"path": a, "size": os.path.getsize(p), "sha256": sha256(p)}
                  for a, p in entries],
        "user_files_index": files_index,
        "mail": mail_index,
        "mail_count_refreshed": mail_count,
        "exclusions": {
            "dirs": sorted(EXCLUDE_DIRS),
            "workspace_prefixes": list(EXCLUDE_WS_PREFIXES),
            "secret_excluded": [a for a, _ in excluded],
            "secret_allowed_by_user": [a for a, _ in allowed],
        },
        "notes": [
            "Superset of the official export: adds home/ memory+persona files,",
            "goal data, custom connector/skill config and generated media under",
            "workspace/. Secrets live in the Secure Vault and are not in files;",
            "any plaintext-secret hit blocks packaging (see secret gate).",
            "files/ holds an index; file content is under workspace/your_files",
            "and workspace/user to avoid duplicating bytes.",
            "space_data: workspace/spaces is included when present; sidebar app",
            "data managed outside the workspace is not reachable from files.",
        ],
    }

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED,
                         compresslevel=6) as z:
        restore = os.path.join(BACKUP_DIR, "RESTORE.md")
        if os.path.isfile(restore):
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

    # verify
    with zipfile.ZipFile(zip_path) as z:
        bad = z.testzip()
        names = z.namelist()
    if bad:
        print(f"STEP_FAILED: zip verify, bad entry {bad}", file=sys.stderr)
        return 4

    size = os.path.getsize(zip_path)
    state["last_backup"] = {
        "zip_name": zip_name, "zip_path": zip_path, "size": size,
        "file_count": len(names), "at": now.isoformat(),
    }
    save_state(state)
    print(json.dumps({"zip_path": zip_path, "zip_name": zip_name,
                      "size": size, "file_count": len(names),
                      "mail_count": mail_count,
                      "secret_excluded": [a for a, _ in excluded],
                      "secret_allowed": [a for a, _ in allowed]},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
