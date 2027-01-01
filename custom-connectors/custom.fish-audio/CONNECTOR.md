# Fish Audio

- `custom.fish-audio` connects Muse to Fish Audio text-to-speech through its REST API. It authenticates with the registered `api_key` credential and calls only `api.fish.audio`.

- The helper is `~/workspace/custom-connectors/custom.fish-audio/bin/tts.py`. It posts text to `/v1/tts` and writes the returned audio bytes to a file.

- The helper `~/workspace/custom-connectors/custom.fish-audio/bin/voices.py` lists voice models from `GET /model`. Use `--language zh` for Chinese voices, `--title <term>` to search, and `--self` for models owned by the account. Each item `id` is the `reference_id` for speech generation.

## Connect

- Before the first TTS generation in a conversation, prove the key works with the read-only voice list (no generation cost): `python3 ~/workspace/custom-connectors/custom.fish-audio/bin/voices.py --page-size 1`.

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect:

```json
{
  "provider": "fish-audio",
  "auth_scheme": "api_key",
  "placement": "bearer_header",
  "api_hosts": ["api.fish.audio"]
}
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement and scopes match.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## Generate speech

- Use this to synthesize speech from text. It changes account usage and may spend API credits, so keep test text short.

```text
python3 ~/workspace/custom-connectors/custom.fish-audio/bin/tts.py --text "你好" --out ~/workspace/your_files/fish-audio-test.mp3
```

- The default voice is 御女茉莉 (`<ACCOUNT_OR_ZONE_ID>`), chosen by the user on 2026-12-16 (previously 嘉岚8.0 `<ACCOUNT_OR_ZONE_ID>`). Add `--reference-id <voice_model_id>` to use a different voice model, or `--reference-id ""` for no voice model. The model header defaults to `s3-pro-free`, the free tier of S3 Pro under fair-use limits. Only pass `--model s3-pro` when the user explicitly wants the paid model, because a missing model header falls back to paid `s3-pro`. Add `--format mp3|wav|opus|pcm` to choose the output format. `--temperature <float>` is optional (omitted by default; e.g. 0.7, higher is more expressive).

- The helper prints one JSON line with `ok`, `out`, `bytes` and `content_type` on success. On an HTTP error it prints `ok: false` with the status and a short error body.

- Verified on 2026-12-15 with the default `s3-pro-free` model and no reference ID (that predates the 2026-12-16 default-voice change above, so it does not verify the current default voice; the helper default `--reference-id` is the current default voice and `--reference-id ""` means no voice model). The test returned a 49737 byte MP3 at 128 kbps and 44.1 kHz. An earlier stored key returned HTTP 401 `Invalid Token` and was replaced through the reconnect flow.

## Recover from errors

- HTTP 401 `Invalid Token` means Fish Audio rejected the stored key. Check the placement is `bearer_header` and the host is `api.fish.audio`, then reconnect through `credentials.request_api_access` with the Connect details and `"reconnect": true` (the secure re-entry flow; never ask for the key in chat).

- TTS has no state-read endpoint, so after a failure or timeout the charge outcome is unknown and re-checking parameters cannot prove whether it billed. Check usage in the Fish Audio console if it matters, otherwise retry only when a duplicate charge is acceptable. The helper writes output atomically and refuses non-audio 200 responses.
- On 403/429/5xx or a network error the helper prints `ok: false` with the status/body and exits 1; 429 means wait, not reconnect. Empty `--model ""` is rejected by the helper: the helper default is `s3-pro-free`, but a request sent without any model header falls back server-side to paid `s3-pro`.

## Limits

- Only `/v1/tts` generation and `GET /model` voice listing are implemented. Voice cloning and streaming are not implemented.

## Related skills

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
