#!/usr/bin/env python3
"""List Fish Audio voice models.

Usage:
  python3 voices.py --page-size 20
  python3 voices.py --language zh --page-size 20
  python3 voices.py --self
  python3 voices.py --title "少女"
"""
import argparse
import http.client
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import DynamicCredentialError, add_surrogate_to_request, read_json_response


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def main():
    parser = argparse.ArgumentParser(description="List Fish Audio voice models")
    parser.add_argument("--page-size", type=int, default=20)
    parser.add_argument("--page-number", type=int, default=1)
    parser.add_argument("--language", default=None)
    parser.add_argument("--title", default=None)
    parser.add_argument("--tag", default=None)
    parser.add_argument("--sort-by", default="score", choices=["score", "task_count", "created_at"])
    parser.add_argument("--self", action="store_true", help="Only models owned by the account")
    args = parser.parse_args()
    if args.page_size < 1 or args.page_number < 1:
        parser.error("--page-size and --page-number must be positive")

    params = {
        "page_size": args.page_size,
        "page_number": args.page_number,
        "sort_by": args.sort_by,
    }
    if args.language:
        params["language"] = args.language
    if args.title:
        params["title"] = args.title
    if args.tag:
        params["tag"] = args.tag
    if args.self:
        params["self"] = "true"

    url = "https://api.fish.audio/model?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, method="GET")
    try:
        add_surrogate_to_request(request, "custom.fish-audio", allowed_hosts=["api.fish.audio"])
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=60) as response:
            data = read_json_response(response)
    except urllib.error.HTTPError as exc:
        detail = exc.read(4096).decode("utf-8", "replace")[:500]
        print(json.dumps({"ok": False, "status": exc.code, "error": detail}, ensure_ascii=False))
        return 1
    except (urllib.error.URLError, TimeoutError, RuntimeError, ValueError, OSError,
            http.client.HTTPException, DynamicCredentialError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1
    if not isinstance(data, dict):
        print(json.dumps({"ok": False, "error": "unexpected non-object response"}, ensure_ascii=False))
        return 1

    raw_items = data.get("items") or []
    if not isinstance(raw_items, list):
        print(json.dumps({"ok": False, "error": "unexpected items type in response"}, ensure_ascii=False))
        return 1
    items = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        items.append({
            "id": item.get("_id"),
            "title": item.get("title"),
            "description": str(item.get("description") or "")[:120],
            "languages": item.get("languages"),
            "tags": item.get("tags"),
            "task_count": item.get("task_count"),
            "like_count": item.get("like_count"),
            "visibility": item.get("visibility"),
            "state": item.get("state"),
        })
    print(json.dumps({"ok": True, "total": data.get("total"), "items": items}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
