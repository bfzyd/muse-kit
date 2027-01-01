#!/usr/bin/env python3
"""Call the dl.new OpenAI-compatible API through the registered credential."""
import argparse
import http.client
import json
import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import DynamicCredentialError, add_surrogate_to_request, read_json_response

PROVIDER = "custom.dl-new"
HOST = "api.dl.new"
BASE = "https://api.dl.new/v1"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def call(method, path, payload=None, timeout=120):
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"User-Agent": "OpenAI/Python 1.0", "Accept": "application/json"}
    if data:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        add_surrogate_to_request(request, PROVIDER, allowed_hosts=[HOST])
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=timeout) as response:
            result = read_json_response(response)
        if isinstance(result, dict) and result.get("error"):
            print(json.dumps({"error": "api_error", "body": result["error"]}, ensure_ascii=False))
            sys.exit(1)
        return result
    except urllib.error.HTTPError as error:
        body = error.read(2000).decode("utf-8", "replace")
        print(json.dumps({"error": error.code, "body": body}, ensure_ascii=False))
        sys.exit(1)
    except DynamicCredentialError as error:
        print(json.dumps({"error": "credential", "detail": str(error)}, ensure_ascii=False))
        sys.exit(1)
    except (urllib.error.URLError, TimeoutError, RuntimeError, ValueError, OSError, http.client.HTTPException) as error:
        hint = "timeout may still have consumed quota; check before retrying" if isinstance(error, TimeoutError) else "request did not complete; check before retrying"
        print(json.dumps({"error": "request_failed", "detail": str(error), "hint": hint}, ensure_ascii=False))
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("models")
    chat = sub.add_parser("chat")
    chat.add_argument("--model", required=True)
    chat.add_argument("--prompt-file", required=True, help="UTF-8 text file with the user prompt")
    chat.add_argument("--system", default="")
    chat.add_argument("--max-tokens", type=int, default=2000)
    args = parser.parse_args()
    if getattr(args, "max_tokens", 1) < 1:
        parser.error("--max-tokens must be positive")

    if args.command == "models":
        print(json.dumps(call("GET", "/models", timeout=30), ensure_ascii=False))
        return

    try:
        with open(os.path.expanduser(args.prompt_file), encoding="utf-8") as handle:
            prompt = handle.read()
    except (OSError, UnicodeDecodeError) as error:
        print(json.dumps({"error": "prompt_file", "detail": str(error)}, ensure_ascii=False))
        return 1
    if not prompt.strip():
        print(json.dumps({"error": "prompt_file", "detail": "empty prompt"}, ensure_ascii=False))
        return 1
    messages = []
    if args.system:
        messages.append({"role": "system", "content": args.system})
    messages.append({"role": "user", "content": prompt})
    result = call("POST", "/chat/completions", {
        "model": args.model,
        "messages": messages,
        "max_tokens": args.max_tokens,
    })
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(main() or 0)
