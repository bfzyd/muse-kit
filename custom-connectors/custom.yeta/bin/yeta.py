#!/usr/bin/env python3
"""Yeta API helper: models / chat / chat-file. Key via surrogate, never stored here."""
import http.client, json, os, sys, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import DynamicCredentialError, add_surrogate_to_request, read_json_response

BASE = "https://platform.yeta.ai/v1"
HOSTS = ["platform.yeta.ai"]
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")

def _request(path, body=None, accept="application/json"):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data,
                                 method="POST" if body is not None else "GET",
                                 headers={"Content-Type": "application/json",
                                          "Accept": accept, "User-Agent": UA})
    add_surrogate_to_request(req, "custom.yeta", allowed_hosts=HOSTS)
    return req

def call(method, path, body=None, timeout=300):
    """Return (status, parsed-or-text). Raises on transport/credential errors."""
    req = _request(path, body)
    req.method = method
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=timeout) as r:
            return r.status, read_json_response(r)
    except urllib.error.HTTPError as e:
        return e.code, e.read(8192).decode(errors="replace")[:2000]

def chat_file(model, path, out_path):
    with open(os.path.expanduser(path), encoding="utf-8") as f:
        prompt = f.read()
    req = _request("/chat/completions",
                   {"model": model, "reasoning_effort": "max", "stream": True,
                    "messages": [{"role": "user", "content": prompt}]},
                   accept="text/event-stream")
    parts, usage = [], None
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=900) as r:
        print(r.status)
        ctype = (r.headers.get("Content-Type") or "").lower()
        if "text/event-stream" not in ctype:
            # Non-SSE 200 (usually a JSON error/result): surface it instead
            # of writing an empty output file that looks like success.
            raw = r.read(65536).decode(errors="replace")
            try:
                parsed = json.loads(raw)
            except ValueError:
                parsed = raw[:2000]
            print(json.dumps({"ok": False, "error": "non-SSE response, output not written",
                              "content_type": ctype, "body": parsed}, ensure_ascii=False)[:4000])
            return 1
        for line in r:
            line = line.decode(errors="replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                chunk = json.loads(data)
            except ValueError:
                continue
            if not isinstance(chunk, dict):
                continue
            if chunk.get("usage"):
                usage = chunk["usage"]
            if chunk.get("error"):
                print(json.dumps({"ok": False, "error": chunk["error"]}, ensure_ascii=False)[:2000])
                return 1
            for ch in chunk.get("choices") or []:
                if not isinstance(ch, dict):
                    continue
                c = (ch.get("delta") or {}).get("content")
                if c:
                    parts.append(c)
    text = "".join(parts)
    if not text:
        print(json.dumps({"ok": False, "error": "empty streamed content, output not written",
                          "usage": usage}, ensure_ascii=False))
        return 1
    out = os.path.expanduser(out_path)
    tmp = f"{out}.tmp-{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, out)
    print(json.dumps(usage, ensure_ascii=False))
    print(text[:500])
    return 0

def main(argv):
    cmd = argv[1] if len(argv) > 1 else "models"
    try:
        if cmd == "models":
            if len(argv) > 2:
                print("usage: yeta.py models", file=sys.stderr); return 2
            status, out = call("GET", "/models", timeout=60)
            print(status)
            print(json.dumps(out, ensure_ascii=False)[:4000])
            return 0 if status < 400 else 1
        if cmd == "chat":
            if len(argv) != 4:
                print("usage: yeta.py chat <model> <prompt> (long/sensitive prompts: use chat-file)",
                      file=sys.stderr); return 2
            status, out = call("POST", "/chat/completions",
                               {"model": argv[2],
                                "messages": [{"role": "user", "content": argv[3]}]}, timeout=600)
            print(status)
            print(json.dumps(out, ensure_ascii=False)[:4000])
            if status >= 400:
                return 1
            if isinstance(out, dict) and out.get("error"):
                return 1
            return 0
        if cmd == "chat-file":
            if len(argv) != 5:
                print("usage: yeta.py chat-file <model> <in> <out>", file=sys.stderr); return 2
            return chat_file(argv[2], argv[3], argv[4])
        print("usage: yeta.py models | chat <model> <prompt> | chat-file <model> <in> <out>",
              file=sys.stderr)
        return 2
    except urllib.error.HTTPError as e:
        print(json.dumps({"ok": False, "status": e.code,
                          "error": e.read(8192).decode(errors="replace")[:2000]},
                         ensure_ascii=False))
        return 1
    except (urllib.error.URLError, TimeoutError, RuntimeError, ValueError, OSError,
            http.client.HTTPException, DynamicCredentialError) as e:
        print(json.dumps({"ok": False, "error": str(e),
                          "hint": "stateless call: outcome unknown, credit may have been spent; check usage before retrying"},
                         ensure_ascii=False))
        return 1

if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
