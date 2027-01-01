# Moark

- `custom.moark` connects Muse to Moark (模力方舟) through its OpenAI-compatible REST API at `https://api.moark.com/v1`. It authenticates with the registered `api_key` credential and calls only `api.moark.com`.

- The helper is `~/workspace/custom-connectors/custom.moark/bin/moark_image.py`. It lists models and generates images, saving the result to a local file.

## Connect

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect:

```json
{
  "provider": "moark",
  "auth_scheme": "api_key",
  "placement": "bearer_header",
  "api_hosts": ["api.moark.com"]
}
```

- Prove access with a harmless read before the first generation in a conversation:

```text
python3 ~/workspace/custom-connectors/custom.moark/bin/moark_image.py models
```

- The read prints the model count, whether `z-image-turbo` is available, and a sample of model ids. Verified 2026-12-15 with 183 models including `z-image-turbo`.

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement matches.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## Generate an image

- Generate one image with the `z-image-turbo` model and save it to a local PNG file. This spends one generation from the user's quota.

```text
python3 ~/workspace/custom-connectors/custom.moark/bin/moark_image.py generate --prompt-file <prompt.txt> --width 1024 --height 1536 --size "" --steps 9 --negative-prompt "<negative prompt>" --output <output.png>
```

- Pass the crafted prompt with `--prompt-file`, or a short prompt with `--prompt`. Width and height each accept 8 to 2048 (defaults 1024x1536). Sending an explicit `--size` overrides width/height and forces that shape, including custom squares like `--size 1024x1024`. The helper only defaults to `--size 2048x2048` when neither `--size` nor `--width`/`--height` is given, so explicit width/height (portrait 1024x1536, landscape 1536x1024) is never silently overridden; `--size ""` also omits size explicitly.

- Use `--steps 9`. More steps only slow this distilled turbo model down. Vary `--seed` between retries. Omit it for a random seed.

- The command prints one JSON line with the output path, byte size, seed and model. Verify the saved file's actual pixel size with `file <path>` when orientation matters. Verified 2026-12-15, a 1024 by 1536 PNG in about 13 seconds.

## Recover from errors

- An HTTP error prints the status code and the response body. Read the body before retrying, and do not resend the same request unchanged after a 401 or 403.

- After a failed or timed-out generation, a missing output file does not prove quota was not spent (the helper only writes on success) and there is no balance command in this connector: judge from the error response, retry at most once, and say the quota outcome is unknown.
- On 429/5xx/network failure the helper exits non-zero with the status/body; 429 or a quota error means stop and fall back (below), not reconnect.

- Repeated errors, quota or balance errors, or signs the free activity has ended mean the caller should fall back to the ImageFree skill and say so briefly.

## Limits

- This connector only lists models and generates images. It does not manage tokens, balance or other Moark models.

- The user reports a free allowance of 100 images per day as of 2026-12-15. Treat that figure as user-reported rather than verified, and do not burn generations on pointless probes.

## Related skills

- [Image Generation (Moark first, ImageFree fallback)](~/workspace/custom-skills/image_generation/SKILL.md)

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
