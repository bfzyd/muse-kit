#!/usr/bin/env python3
"""Moark (模力方舟) image generation helper.

Calls the OpenAI-compatible API at https://api.moark.com/v1 with the
credential registered as custom.moark (surrogate exchange; the real key
never appears in this file, arguments, or logs).
"""
import argparse
import base64
import binascii
import json
import pathlib
import random
import sys
import urllib.error
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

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
        headers={"Content-Type": "application/json"},
        method="POST" if payload is not None else "GET",
    )
    add_surrogate_to_request(request, "custom.moark", allowed_hosts=HOSTS)
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=timeout) as response:
            return read_json_response(response)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:2000]
        raise SystemExit(f"Moark API error HTTP {e.code}: {body}")
    except (urllib.error.URLError, TimeoutError, RuntimeError, ValueError) as e:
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
    if not (8 <= args.width <= 2048 and 8 <= args.height <= 2048):
        raise SystemExit("width/height must be within 8-2048")
    prompt = args.prompt
    if args.prompt_file:
        try:
            prompt = pathlib.Path(args.prompt_file).read_text(encoding="utf-8").strip()
        except OSError as e:
            raise SystemExit(f"unreadable prompt file: {e}")
    if not prompt:
        raise SystemExit("empty prompt")
    payload = {
        "model": args.model,
        "prompt": prompt,
        "n": 1,
        "width": args.width,
        "height": args.height,
        "steps": args.steps,
        "seed": args.seed if args.seed is not None else random.randint(0, 2**31 - 1),
    }
    # Sending size overrides width/height and forces that shape; omit it
    # (pass --size "") for non-square output.
    if args.size:
        payload["size"] = args.size
    if args.negative_prompt:
        payload["negative_prompt"] = args.negative_prompt
    result = api_request("/images/generations", payload)
    found = find_image(result)
    if not found:
        raise SystemExit("no image in Moark response: " + json.dumps(result)[:1000])
    kind, value = found
    out = pathlib.Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    if kind == "b64":
        try:
            raw = base64.b64decode(value, validate=True)
        except (binascii.Error, ValueError) as e:
            raise SystemExit(f"invalid b64 image in Moark response: {e}")
    else:
        # Image URL comes from the API response; only fetch https, no redirects.
        if not value.startswith("https://"):
            raise SystemExit("refusing non-https image URL from Moark response")
        request = urllib.request.Request(value, headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.build_opener(NoRedirect()).open(request, timeout=120) as response:
                raw = response.read()
        except (urllib.error.URLError, TimeoutError, RuntimeError) as e:
            raise SystemExit(f"image download failed: {e}")
    if not raw:
        raise SystemExit("empty image data from Moark response")
    tmp = out.with_suffix(out.suffix + ".tmp")
    tmp.write_bytes(raw)
    tmp.replace(out)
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
    gen.add_argument("--width", type=int, default=1024)
    gen.add_argument("--height", type=int, default=1536)
    gen.add_argument("--size", default="2048x2048",
                     help='pass --size "" to omit and use width/height')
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
