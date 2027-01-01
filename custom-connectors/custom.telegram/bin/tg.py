#!/usr/bin/env python3
"""Telegram Bot API helper using the stored custom.telegram credential.

Usage:
  python3 tg.py <method> [json-body]

Examples:
  python3 tg.py getMe
  python3 tg.py getUpdates '{"timeout": 0}'
  python3 tg.py sendMessage '{"chat_id": 123456, "text": "hi"}'

The bot token lives in the registered connection custom.telegram and is
never in this file. The token is sent only as a surrogate in the URL path
(/bot<token>/METHOD), which is where the Bot API reads it.
"""
import http.client
import json
import math
import re
import sys
import urllib.error
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import dynamic_credential_entry, read_json_response

API_HOST = "api.telegram.org"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def bot_url(method):
    """Build https://api.telegram.org/bot<surrogate>/<method>.

    The surrogate must stay unencoded in the path: url_with_surrogate_
    path_segment percent-encodes its ':' and the egress swap then misses,
    so Telegram sees a bogus token (404). A ':' is legal in a path segment.
    """
    entry = dynamic_credential_entry("custom.telegram")
    surrogate = str(entry["surrogate"]).strip()
    if not surrogate or not re.fullmatch(r"[A-Za-z0-9:_\-.~]+", surrogate):
        raise RuntimeError("credential surrogate has unexpected characters; refusing to build URL")
    return f"https://{API_HOST}/bot{surrogate}/{method}"


def main():
    if len(sys.argv) > 3:
        print("usage: tg.py <method> [json-body]", file=sys.stderr)
        return 2
    if len(sys.argv) < 2:
        print("usage: tg.py <method> [json-body]", file=sys.stderr)
        return 2
    method = sys.argv[1]
    if not re.fullmatch(r"[A-Za-z]+", method):
        print("invalid method name", file=sys.stderr)
        return 2
    try:
        body = json.loads(sys.argv[2]) if len(sys.argv) > 2 else None
    except ValueError as e:
        print(f"invalid JSON body: {e}", file=sys.stderr)
        return 2
    try:
        url = bot_url(method)
    except Exception as e:
        print(json.dumps({"ok": False, "error": f"credential unavailable: {e}"}, ensure_ascii=False))
        return 1
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method="POST")
    if data is not None:
        request.add_header("Content-Type", "application/json")
    # The surrogate is already in the URL path; do not call
    # add_surrogate_to_request for url_path_segment credentials.
    timeout = 30
    if isinstance(body, dict) and isinstance(body.get("timeout"), (int, float)) \
            and math.isfinite(body["timeout"]):
        timeout = min(3600, max(30, int(body["timeout"]) + 10))
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=timeout) as response:
            result = read_json_response(response)
    except urllib.error.HTTPError as e:
        print(json.dumps({"ok": False, "status": e.code, "error": e.read(4096).decode("utf-8", "replace")[:500]}, ensure_ascii=False))
        return 1
    except (urllib.error.URLError, TimeoutError, RuntimeError, ValueError, OSError, http.client.HTTPException) as e:
        detail = re.sub(r'bot[^/\s]+', 'bot<redacted>', str(e))
        print(json.dumps({"ok": False, "error": detail}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0 if isinstance(result, dict) and result.get("ok") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
