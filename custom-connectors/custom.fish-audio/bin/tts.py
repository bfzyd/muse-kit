#!/usr/bin/env python3
"""Fish Audio text-to-speech helper.

Usage:
  python3 tts.py --text "你好" --out ~/workspace/fish-test.mp3
  python3 tts.py --text "你好" --out out.mp3 --reference-id <voice_model_id> --model s3-pro
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def main():
    parser = argparse.ArgumentParser(description="Fish Audio TTS")
    parser.add_argument("--text", required=True, help="Text to synthesize")
    parser.add_argument("--out", required=True, help="Output audio file path")
    parser.add_argument("--reference-id", default="<ACCOUNT_OR_ZONE_ID>", help="Voice model ID, default 御女茉莉; pass empty string for no voice model")
    parser.add_argument("--model", default="s3-pro-free", help="Model header, default s3-pro-free (free tier)")
    parser.add_argument("--format", default="mp3", choices=["mp3", "wav", "opus", "pcm"])
    parser.add_argument("--temperature", type=float, default=None, help="Sampling temperature, e.g. 0.7 default-ish, higher is more expressive")
    args = parser.parse_args()

    body = {"text": args.text, "format": args.format}
    if args.temperature is not None:
        body["temperature"] = args.temperature
    if args.reference_id:
        body["reference_id"] = args.reference_id

    request = urllib.request.Request(
        "https://api.fish.audio/v1/tts",
        data=json.dumps(body).encode("utf-8"),
        method="POST",
    )
    request.add_header("Content-Type", "application/json")
    if not args.model:
        print(json.dumps({"ok": False, "error": "empty --model would fall back to paid s3-pro; pass s3-pro-free explicitly"}, ensure_ascii=False))
        return 2
    request.add_header("model", args.model)
    add_surrogate_to_request(request, "custom.fish-audio", allowed_hosts=["api.fish.audio"])

    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=120) as response:
            audio = response.read()
            content_type = response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        print(json.dumps({"ok": False, "status": exc.code, "error": detail}, ensure_ascii=False))
        return 1
    except (urllib.error.URLError, TimeoutError, RuntimeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1
    if not audio:
        print(json.dumps({"ok": False, "error": "empty audio response", "content_type": content_type}, ensure_ascii=False))
        return 1

    out = os.path.expanduser(args.out)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(audio)
    print(json.dumps({"ok": True, "out": out, "bytes": len(audio), "content_type": content_type}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
