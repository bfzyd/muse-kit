#!/usr/bin/env python3
"""QQ Mail via IMAP/SMTP through the local mihomo proxy (127.0.0.1:7890).

Credential: ../qq-mail.secret (JSON {"email": "...", "auth_code": "..."}, mode 600).
The auth code is a QQ Mail client authorization code, never the QQ password.
It is excluded from the Drive backup (secret_exclude_paths) and from muse-kit
sync (.secret extension). Never print it.
"""
import argparse, email, imaplib, json, os, smtplib, socket, ssl, sys
from email.header import decode_header, make_header
from email.message import EmailMessage
from email.utils import parsedate_to_datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SECRET = os.path.join(HERE, "..", "qq-mail.secret")
PROXY = ("127.0.0.1", 7890)


def load_cred():
    if not os.path.exists(SECRET):
        sys.exit(json.dumps({"ok": False, "error": "qq-mail.secret not found; authorization code not set up yet"}))
    if os.stat(SECRET).st_mode & 0o077:
        sys.exit(json.dumps({"ok": False, "error": "qq-mail.secret permissions too open; chmod 600 it"}))
    try:
        with open(SECRET, encoding="utf-8") as f:
            c = json.load(f)
        return c["email"], c["auth_code"]
    except (OSError, ValueError, KeyError, TypeError):
        sys.exit(json.dumps({"ok": False, "error": "qq-mail.secret unreadable or missing email/auth_code"}))


def proxied_tls(host, port):
    s = socket.create_connection(PROXY, timeout=15)
    s.sendall(f"CONNECT {host}:{port} HTTP/1.1\r\nHost: {host}:{port}\r\n\r\n".encode())
    resp = b""
    while b"\r\n\r\n" not in resp:
        chunk = s.recv(4096)
        if not chunk:
            break
        resp += chunk
    first = resp.split(b"\r\n")[0].split()
    if len(first) < 2 or first[1] != b"200":
        raise RuntimeError(f"proxy CONNECT failed: {resp[:120]!r}")
    ctx = ssl.create_default_context()
    return ctx.wrap_socket(s, server_hostname=host)


class ProxiedIMAP(imaplib.IMAP4):
    def open(self, host, port, timeout=None):
        self.host, self.port = host, port
        self.sock = proxied_tls(host, port)
        self.file = self.sock.makefile("rb")


def imap_conn():
    user, code = load_cred()
    m = ProxiedIMAP("imap.qq.com", 993)
    m.login(user, code)
    return m


def smtp_conn():
    user, code = load_cred()
    sock = proxied_tls("smtp.qq.com", 465)
    s = smtplib.SMTP_SSL.__new__(smtplib.SMTP_SSL)
    smtplib.SMTP.__init__(s, timeout=30)
    s.sock = sock
    s.file = sock.makefile("rb")
    s._host = "smtp.qq.com"
    s.getreply()  # server greeting
    s.ehlo()
    s.login(user, code)
    return s, user


def hdr(msg, name):
    v = msg.get(name, "")
    try:
        return str(make_header(decode_header(v)))
    except Exception:
        return v


def summarize(raw):
    msg = email.message_from_bytes(raw)
    date = hdr(msg, "Date")
    try:
        date = parsedate_to_datetime(date).isoformat()
    except Exception:
        pass
    return {"from": hdr(msg, "From"), "to": hdr(msg, "To"),
            "subject": hdr(msg, "Subject"), "date": date}


def fetch_list(m, folder, limit, criteria="ALL"):
    typ, _ = m.select(f'"{folder}"', readonly=True)
    if typ != "OK":
        return {"ok": False, "error": f"cannot select folder {folder}", "folder": folder, "total": 0, "messages": []}
    typ, data = m.uid("search", None, criteria)
    uids = data[0].split() if data and data[0] else []
    out = []
    limit = max(0, limit)
    for uid in (uids[-limit:] if limit else [])[::-1]:
        typ, d = m.uid("fetch", uid, "(BODY.PEEK[HEADER.FIELDS (FROM TO SUBJECT DATE)])")
        raw = d[0][1] if d and isinstance(d[0], tuple) else b""
        item = summarize(raw)
        item["uid"] = uid.decode()
        out.append(item)
    return {"folder": folder, "total": len(uids), "messages": out}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    p = sub.add_parser("list"); p.add_argument("--folder", default="INBOX"); p.add_argument("--limit", type=int, default=20)
    p = sub.add_parser("search"); p.add_argument("keyword"); p.add_argument("--folder", default="INBOX"); p.add_argument("--limit", type=int, default=20)
    p = sub.add_parser("get"); p.add_argument("uid"); p.add_argument("--folder", default="INBOX")
    p = sub.add_parser("trash"); p.add_argument("uid", nargs="+"); p.add_argument("--folder", default="INBOX")
    p = sub.add_parser("move"); p.add_argument("uid"); p.add_argument("dest"); p.add_argument("--folder", default="INBOX")
    p = sub.add_parser("send"); p.add_argument("--to", required=True); p.add_argument("--subject", required=True); p.add_argument("--body-file", required=True)
    a = ap.parse_args()

    if a.cmd == "send":
        with open(a.body_file, encoding="utf-8") as fh:
            body_text = fh.read()
        s, user = smtp_conn()
        try:
            msg = EmailMessage()
            msg["From"], msg["To"], msg["Subject"] = user, a.to, a.subject
            msg.set_content(body_text)
            s.send_message(msg)
        finally:
            try: s.quit()
            except Exception: pass
        print(json.dumps({"ok": True, "sent_to": a.to, "subject": a.subject}, ensure_ascii=False))
        return

    m = imap_conn()
    try:
        if a.cmd == "check":
            typ, folders = m.list()
            names = [f.decode(errors="replace") for f in folders or []]
            m.select("INBOX", readonly=True)
            typ, data = m.uid("search", None, "ALL")
            total = len(data[0].split()) if data and data[0] else 0
            typ, data = m.uid("search", None, "UNSEEN")
            unseen = len(data[0].split()) if data and data[0] else 0
            print(json.dumps({"ok": True, "inbox_total": total, "inbox_unseen": unseen,
                              "folders": names}, ensure_ascii=False))
        elif a.cmd == "list":
            print(json.dumps(fetch_list(m, a.folder, a.limit), ensure_ascii=False))
        elif a.cmd == "search":
            # QQ IMAP SEARCH ignores criteria and returns everything; filter locally.
            res = fetch_list(m, a.folder, 100000)
            kw = a.keyword.lower()
            hits = [x for x in res["messages"]
                    if kw in x["subject"].lower() or kw in x["from"].lower()]
            res["matched"] = len(hits)
            res["messages"] = hits[:max(0, a.limit)]
            print(json.dumps(res, ensure_ascii=False))
        elif a.cmd == "get":
            typ, _ = m.select(f'"{a.folder}"', readonly=True)
            if typ != "OK":
                print(json.dumps({"ok": False, "error": f"cannot select folder {a.folder}"}, ensure_ascii=False)); return
            typ, d = m.uid("fetch", a.uid, "(BODY.PEEK[])")
            if typ != "OK" or not d or not isinstance(d[0], tuple):
                print(json.dumps({"ok": False, "error": f"uid {a.uid} not found in {a.folder}"}, ensure_ascii=False)); return
            raw = d[0][1]
            msg = email.message_from_bytes(raw)
            body = ""
            if msg.is_multipart():
                html = ""
                for part in msg.walk():
                    if part.get_content_disposition() == "attachment":
                        continue
                    if part.get_content_type() in ("text/plain", "text/html"):
                        text = (part.get_payload(decode=True) or b"").decode(
                            part.get_content_charset() or "utf-8", errors="replace")
                        if part.get_content_type() == "text/plain":
                            body = text; break
                        html = html or text
                body = body or html
            else:
                payload = msg.get_payload(decode=True)
                body = payload.decode(msg.get_content_charset() or "utf-8", errors="replace") if payload else ""
            out = summarize(raw); out["uid"] = a.uid; out["body"] = body[:20000]
            print(json.dumps(out, ensure_ascii=False))
        elif a.cmd in ("trash", "move"):
            dest = "Deleted Messages" if a.cmd == "trash" else a.dest
            uids = a.uid if isinstance(a.uid, list) else [a.uid]
            typ, _ = m.select(f'"{a.folder}"')
            if typ != "OK":
                print(json.dumps({"ok": False, "error": f"cannot select folder {a.folder}"}, ensure_ascii=False)); return
            failed = []
            for uid in uids:
                typ, _ = m.uid("copy", uid, f'"{dest}"')
                if typ != "OK" and a.cmd == "trash":
                    # QQ trash folder name fallback (trash only, never for move)
                    for alt in ("已删除", "Trash", "INBOX.Trash"):
                        typ, _ = m.uid("copy", uid, f'"{alt}"')
                        if typ == "OK":
                            dest = alt; break
                if typ == "OK":
                    typ, _ = m.uid("store", uid, "+FLAGS", "\\Deleted")
                    if typ != "OK":
                        failed.append(uid)
                else:
                    failed.append(uid)
            if len(failed) < len(uids):
                m.expunge()
            print(json.dumps({"ok": not failed, "moved_to": dest, "uids": uids, "failed": failed}, ensure_ascii=False))
    finally:
        try:
            m.logout()
        except Exception:
            pass


if __name__ == "__main__":
    main()
