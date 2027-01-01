#!/usr/bin/env python3
"""Call the Cloudflare API (api.cloudflare.com) with the stored Global API Key.

Auth is the account email (X-Auth-Email, a non-secret identifier) plus the
stored key (X-Auth-Key). The key lives in the registered connection
``custom.cloudflare`` and reaches the request only as an authd surrogate;
it is never printed, stored in a file, or passed on the command line.

Usage:
  python3 cf.py GET /client/v4/accounts
  python3 cf.py GET /client/v4/accounts/<id>/workers/scripts/<your-worker>
  python3 cf.py PUT /client/v4/accounts/<id>/workers/scripts/<your-worker>/content \
      --file ~/workspace/<your-worker>/worker.js --metadata '{"main_module":"worker.js"}'
  python3 cf.py POST /client/v4/zones/<zone_id>/workers/routes \
      --json '{"pattern":"sub.example.com/*","script":"<your-worker>"}'

Prints the response body (JSON when possible). Exits non-zero on HTTP error.
"""
import argparse
import http.client
import json
import os
import secrets
import sys
import urllib.error
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request

BASE = "https://api.cloudflare.com"
AUTH_EMAIL = "<other-account>@gmail.com"  # Cloudflare account email (identifier, not a secret)
ALLOWED_HOSTS = ["api.cloudflare.com"]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def build_multipart(metadata, file_path):
    boundary = "----cfmultipart" + secrets.token_hex(12)
    parts = []
    parts.append(
        b"--" + boundary.encode() + b"\r\n"
        b'Content-Disposition: form-data; name="metadata"\r\n'
        b"Content-Type: application/json\r\n\r\n"
        + json.dumps(metadata).encode()
        + b"\r\n"
    )
    with open(file_path, "rb") as f:
        data = f.read()
    # Cloudflare treats the upload as an ES module only when the part is
    # typed application/javascript+module. Any other type fails validation
    # with "Main module must be an ES module".
    ctype = "application/javascript+module"
    module = str(metadata.get("main_module") or os.path.basename(file_path))
    filename = os.path.basename(file_path)
    if any(c in module + filename for c in '"\r\n'):
        raise ValueError("main_module/filename contains quote or newline")
    parts.append(
        b"--" + boundary.encode() + b"\r\n"
        + f'Content-Disposition: form-data; name="{module}"; filename="{filename}"\r\n'.encode()
        + b"Content-Type: " + ctype.encode() + b"\r\n\r\n"
        + data + b"\r\n"
    )
    parts.append(b"--" + boundary.encode() + b"--\r\n")
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", help="GET, POST, PUT, PATCH, DELETE")
    parser.add_argument("path", help="API path, e.g. /client/v4/accounts")
    parser.add_argument("--json", dest="json_body", default=None,
                        help="JSON request body")
    parser.add_argument("--file", default=None,
                        help="file to upload as multipart worker.js part")
    parser.add_argument("--metadata", default=None,
                        help="JSON metadata for multipart upload")
    args = parser.parse_args()

    if args.method.upper() not in ("GET", "POST", "PUT", "PATCH", "DELETE"):
        parser.error("method must be GET, POST, PUT, PATCH or DELETE")
    if not args.path.startswith("/") or args.path.startswith("//") \
            or any(ord(c) < 33 or c == "#" for c in args.path):
        parser.error("path must start with a single / and contain no spaces, control characters or #")
    if args.file and args.json_body is not None:
        parser.error("--file and --json are mutually exclusive")
    if args.metadata and not args.file:
        parser.error("--metadata requires --file")
    url = BASE + args.path
    body = None
    headers = {"X-Auth-Email": AUTH_EMAIL, "User-Agent": "Muse-CF-Helper/1.0",
               "Accept": "application/json"}
    if args.file:
        try:
            metadata = json.loads(args.metadata or "{}")
            if not isinstance(metadata, dict):
                raise ValueError("--metadata must be a JSON object")
            metadata.setdefault("main_module",
                                os.path.basename(os.path.expanduser(args.file)))
        except ValueError as e:
            parser.error(f"invalid --metadata JSON: {e}")
        try:
            body, ctype = build_multipart(metadata, os.path.expanduser(args.file))
        except (OSError, ValueError) as e:
            parser.error(f"cannot read --file: {e}")
        headers["Content-Type"] = ctype
    elif args.json_body is not None:
        body = args.json_body.encode()
        headers["Content-Type"] = "application/json"

    request = urllib.request.Request(url, data=body, method=args.method.upper(),
                                     headers=headers)
    try:
        add_surrogate_to_request(request, "custom.cloudflare",
                                 allowed_hosts=ALLOWED_HOSTS)
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=60) as r:
            raw = r.read(32 * 1024 * 1024 + 1)
    except urllib.error.HTTPError as e:
        raw = e.read(65536)
        sys.stderr.write(f"HTTP {e.code}\n")
        sys.stdout.write(raw.decode("utf-8", errors="replace"))
        return 1
    except (urllib.error.URLError, TimeoutError, RuntimeError, OSError, http.client.HTTPException) as e:
        sys.stderr.write(f"request failed: {e}; if this timed out, read current state before retrying a write\n")
        return 1
    if not raw.strip():
        return 0  # 2xx empty body (e.g. 204 DELETE) is success
    try:
        parsed = json.loads(raw)
        print(json.dumps(parsed, indent=2, ensure_ascii=False))
        if isinstance(parsed, dict) and parsed.get("success") is False:
            return 1
    except ValueError:
        sys.stdout.write(raw.decode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
