# Yeta

- `custom.yeta` connects Muse to Yeta through its OpenAI-compatible REST API at `https://platform.yeta.ai/v1`. It authenticates with the registered `api_key` credential and calls only `platform.yeta.ai`.

- The helper is `~/workspace/custom-connectors/custom.yeta/bin/yeta.py`. It lists models and runs chat completions.

- Send a browser-like User-Agent on every request. Without it Cloudflare returns 403 error 1010 before the API sees the key. Verified 2027-01-01.

## Connect

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect:

```json
{
  "provider": "yeta",
  "auth_scheme": "api_key",
  "placement": "bearer_header",
  "api_hosts": ["platform.yeta.ai"]
}
```

- Before the first change in a conversation, prove access with a harmless read:

```text
python3 ~/workspace/custom-connectors/custom.yeta/bin/yeta.py models
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered, that the placement matches, and that the User-Agent header is present.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## List models

- List the models the key can use. This reads only.

```text
python3 ~/workspace/custom-connectors/custom.yeta/bin/yeta.py models
```

- Read model ids from `data[].id`. Verified 2027-01-01 with 21 models, including `deepseek-v4.1-flash`, `deepseek-v4.1-flash-uncensored`, `glm-5.3-flash`, `glm-5.4`, `glm-5.4-abliterated`, `gpt-image-2`, `seedream-5.5-uncensored` and Seedance/Wan video models. The list changes, so read it live instead of trusting this snapshot.

## Chat

- Run one chat completion and print the raw JSON. This spends the user's Yeta credit. Prompts pass through the Yeta platform: never send secrets, private user data or confidential material unless the user explicitly asks. The prompt is a command-line argument, so for long or sensitive prompts use `chat-file <model> <in> <out>` (streaming, writes the reply to a file) instead of shell history.

```text
python3 ~/workspace/custom-connectors/custom.yeta/bin/yeta.py chat <model> <prompt>
```

- Read the reply from `choices[0].message.content` and usage from `usage`. Verified 2027-01-01 with `deepseek-v4.1-flash-uncensored`. Model ids visible in `models` include image/video models; being listed does not mean they work through `chat` (see Limits).

## Recover from errors

- 403 with `error code: 1010` means Cloudflare blocked the client signature; it is not an auth failure and reconnecting does not help. The helper already sends the browser-like User-Agent.
- Chat is stateless: after a timeout the outcome is unknown and credit may already be spent; `models` cannot prove whether a chat completed. Check usage before retrying, or retry only when a duplicate cost is acceptable. The helper exits non-zero on HTTP errors.
- On 429/quota errors stop and report; on 400 check the model id against a fresh `models` list; on 5xx wait before one retry. Empty `content` with `finish_reason: length` means raise the token budget or shorten the prompt.

## Limits

- Image generation (`POST /v1/images/generations`) and video generation (`POST /v1/videos`) are documented by Yeta but untested here. Add helper commands only after the user asks, since both spend credit.

- Anthropic-style `POST /v1/messages` and Responses `POST /v1/responses` are documented but untested here.

## Related skills

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
