#!/usr/bin/env python3
"""Moark (模力方舟) image generation helper.

Calls the OpenAI-compatible API at https://api.moark.com/v1 with the
credential registered as custom.moark (surrogate exchange; the real key
never appears in this file, arguments, or logs).
"""
import argparse
import base64
import http.client
import os
import binascii
import json
import pathlib
import random
import re
import sys
import urllib.error
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import DynamicCredentialError, add_surrogate_to_request, read_json_response

BASE = "https://api.moark.com/v1"
HOSTS = ["api.moark.com"]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def api_request(path, payload=None, timeout=180):
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        BASE + path,
        data=data,
        headers={"Content-Type": "application/json", "Accept": "application/json",
                 "User-Agent": "Muse-Moark-Helper/1.0"},
        method="POST" if payload is not None else "GET",
    )
    try:
        add_surrogate_to_request(request, "custom.moark", allowed_hosts=HOSTS)
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=timeout) as response:
            return read_json_response(response)
    except urllib.error.HTTPError as e:
        body = e.read(8192).decode("utf-8", "replace")[:2000]
        raise SystemExit(f"Moark API error HTTP {e.code}: {body}")
    except ValueError as e:
        raise SystemExit(f"Moark returned invalid JSON: {e}; quota may still have been spent, check before retrying")
    except (urllib.error.URLError, TimeoutError, RuntimeError, OSError,
            http.client.HTTPException, DynamicCredentialError) as e:
        raise SystemExit(f"Moark request failed: {e}; a timeout may still have consumed a generation, check before retrying")


def find_image(obj):
    """Return (kind, value) for b64_json or an image URL found in the response."""
    if isinstance(obj, dict):
        if obj.get("b64_json"):
            return ("b64", obj["b64_json"])
        url = obj.get("url") or obj.get("image")
        if isinstance(url, str) and url.startswith("http"):
            return ("url", url)
        for value in obj.values():
            found = find_image(value)
            if found:
                return found
    elif isinstance(obj, list):
        for value in obj:
            found = find_image(value)
            if found:
                return found
    return None


def cmd_models(args):
    result = api_request("/models", timeout=60)
    if not isinstance(result, dict) or not isinstance(result.get("data"), list):
        raise SystemExit("unexpected /models response: " + json.dumps(result)[:500])
    data = result["data"]
    ids = [m.get("id") for m in data if isinstance(m, dict)]
    print(json.dumps({"count": len(ids), "z-image-turbo": "z-image-turbo" in ids,
                      "sample": ids[:20]}, ensure_ascii=False))


def cmd_generate(args):
    if args.prompt and args.prompt_file:
        raise SystemExit("pass only one of --prompt / --prompt-file")
    width = args.width if args.width is not None else 1024
    height = args.height if args.height is not None else 1536
    if not (8 <= width <= 2048 and 8 <= height <= 2048):
        raise SystemExit("width/height must be within 8-2048")
    if args.steps < 1:
        raise SystemExit("--steps must be positive")
    # Default square size only when the caller gave neither size nor
    # width/height; explicit width/height must not be silently overridden.
    size = args.size
    if size is None and args.width is None and args.height is None:
        size = "2048x2048"
    if size and not re.fullmatch(r"\d+x\d+", size):
        raise SystemExit('--size must look like 1024x1024 or be "" to omit')
    prompt = args.prompt
    if args.prompt_file:
        try:
            prompt = pathlib.Path(args.prompt_file).expanduser().read_text(encoding="utf-8").strip()
        except OSError as e:
            raise SystemExit(f"unreadable prompt file: {e}")
    if not prompt:
        raise SystemExit("empty prompt")
    payload = {
        "model": args.model,
        "prompt": prompt,
        "n": 1,
        "width": width,
        "height": height,
        "steps": args.steps,
        "seed": args.seed if args.seed is not None else random.randint(0, 2**31 - 1),
    }
    # Sending size overrides width/height and forces that shape.
    if size:
        payload["size"] = size
    if args.negative_prompt:
        payload["negative_prompt"] = args.negative_prompt
    result = api_request("/images/generations", payload)
    found = find_image(result)
    if not found:
        raise SystemExit("no image in Moark response: " + json.dumps(result)[:1000])
    kind, value = found
    out = pathlib.Path(args.output).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    if kind == "b64":
        try:
            text = str(value).strip()
            if text.startswith("data:") and "," in text:
                text = text.split(",", 1)[1]
            raw = base64.b64decode("".join(text.split()), validate=True)
        except (binascii.Error, ValueError) as e:
            raise SystemExit(f"invalid b64 image in Moark response: {e}")
    else:
        # Image URL comes from the API response; only fetch https, no redirects.
        if not value.startswith("https://"):
            raise SystemExit("refusing non-https image URL from Moark response")
        try:
            request = urllib.request.Request(value, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.build_opener(NoRedirect()).open(request, timeout=120) as response:
                ctype = (response.headers.get("Content-Type") or "").lower()
                if ctype and not ctype.startswith(("image/", "application/octet-stream")):
                    raise SystemExit(f"image download returned non-image content-type: {ctype}")
                raw = response.read(64 * 1024 * 1024 + 1)
                if len(raw) > 64 * 1024 * 1024:
                    raise SystemExit("image download too large (>64MB)")
        except SystemExit:
            raise
        except (urllib.error.URLError, TimeoutError, RuntimeError, ValueError,
                OSError, http.client.HTTPException) as e:
            raise SystemExit(f"image download failed: {e}")
    if not raw:
        raise SystemExit("empty image data from Moark response")
    tmp = out.with_suffix(out.suffix + f".tmp-{os.getpid()}")
    try:
        tmp.write_bytes(raw)
        tmp.replace(out)
    except OSError as e:
        raise SystemExit(f"cannot write output {out}: {e}")
    print(json.dumps({"output": str(out), "bytes": out.stat().st_size,
                      "seed": payload["seed"], "model": args.model}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("models").set_defaults(func=cmd_models)
    gen = sub.add_parser("generate")
    gen.add_argument("--prompt", default="")
    gen.add_argument("--prompt-file", default="")
    gen.add_argument("--model", default="z-image-turbo")
    gen.add_argument("--width", type=int, default=None, help="default 1024")
    gen.add_argument("--height", type=int, default=None, help="default 1536")
    gen.add_argument("--size", default=None,
                     help='explicit size overrides width/height; default 2048x2048 only when neither width/height nor size is given; pass --size "" to omit')
    gen.add_argument("--steps", type=int, default=9)
    gen.add_argument("--seed", type=int, default=None)
    gen.add_argument("--negative-prompt", default="")
    gen.add_argument("--output", default=str(
        pathlib.Path.home() / "workspace/moark-output.png"))
    gen.set_defaults(func=cmd_generate)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
