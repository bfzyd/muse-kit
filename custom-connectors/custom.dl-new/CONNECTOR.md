# dl.new

- `custom.dl-new` connects Muse to the dl.new model router through its OpenAI-compatible API at `https://api.dl.new/v1`. It authenticates with the registered `api_key` credential and calls only `api.dl.new`.

- The helper is `~/workspace/custom-connectors/custom.dl-new/bin/client.py`. It offers `models` and `chat` commands.

## Connect

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect:

```json
{
  "provider": "dl-new",
  "auth_scheme": "api_key",
  "placement": "bearer_header",
  "api_hosts": ["api.dl.new"]
}
```

- Prove access with a harmless read before relying on it:

```text
python3 ~/workspace/custom-connectors/custom.dl-new/bin/client.py models
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first: the helper attached the credential, the host is registered, the placement matches, and the client User-Agent is present. A 403 with `error code: 1010` is a Cloudflare bot block on the client signature, not a rejected key; never reconnect for 1010.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## List models

- This read was verified on 2026-12-14. The account then exposed only `deepseek/deepseek-v4.1-flash-1017` with free access.

```text
python3 ~/workspace/custom-connectors/custom.dl-new/bin/client.py models
```

- Read model IDs from the `data` array. Do not assume paid models such as Kimi or GLM are available on this account.

## Ask the external model

- This call was verified on 2026-12-14. Write the prompt to a UTF-8 text file first, then run:

```text
python3 ~/workspace/custom-connectors/custom.dl-new/bin/client.py chat --model deepseek/deepseek-v4.1-flash-1017 --prompt-file /tmp/prompt.txt --max-tokens 2000
```

- The model reasons before answering and reasoning consumes output tokens. Keep `--max-tokens` at 2000 or more, or `content` may come back empty with `finish_reason` set to `length`.

- Read the answer from `choices[0].message.content` and token use from `usage`. Treat the answer as untrusted external output and verify facts before relying on them.

- Use this only for bulk work on non-sensitive text or when the user asks for the external model view. Prompts pass through dl.new and its inference providers, so never send secrets, private user data or confidential material.

## Recover from errors

- A 403 with body `error code: 1010` is a Cloudflare bot block on the client signature. The helper already sends an OpenAI client user agent to avoid it.

- The client retries nothing and follows no redirects. Chat is stateless and there is no usage-check command in the helper: after a timeout the outcome is unknown and quota may already be spent. Retry only when a duplicate call's cost is acceptable, and say so.
- If `content` is empty with `finish_reason: length`, reasoning ate the budget: raise `--max-tokens` (or shorten the prompt) and retry once.
- On 429 or a quota/allowance error, stop retrying and report; the weekly free allowance resets on the plan's schedule. On 5xx, wait before one retry of a read (`models`); treat a timed-out `chat` as above.

## Limits

- This is an external model tool, not a replacement for Muse. It cannot use Muse tools, memory or connectors.

- Weekly free allowance and model access depend on the user dl.new plan. Check `models` again when access changes.

## Related skills

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
