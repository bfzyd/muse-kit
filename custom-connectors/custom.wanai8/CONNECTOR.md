# Wanai8

- `custom.wanai8` connects Muse to the wanai8 model router through its OpenAI-compatible API at `https://api.wanai8.com/v1`. It authenticates with the registered `api_key` credential and calls only `api.wanai8.com`.

- The helper is `~/workspace/custom-connectors/custom.wanai8/bin/client.py`. It offers `models` and `chat` commands.

## Connect

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect:

```json
{
  "provider": "wanai8",
  "auth_scheme": "api_key",
  "placement": "bearer_header",
  "api_hosts": ["api.wanai8.com"]
}
```

- Prove access with a harmless read before relying on it:

```text
python3 ~/workspace/custom-connectors/custom.wanai8/bin/client.py models
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement and scopes match.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## List models

- This read was verified on 2026-12-29. The account then exposed `deepseek-ai/DeepSeek-V4.1-Flash-1214`, `zai-org/GLM-5.3` and `zai-org/GLM-5.4`. The user said the key expires within hours of that date, so recheck before relying on it.

```text
python3 ~/workspace/custom-connectors/custom.wanai8/bin/client.py models
```

- Read model IDs from the `data` array. Do not assume other models are available on this account.

## Ask the external model

- This call was verified on 2026-12-29 with the DeepSeek model. Write the prompt to a UTF-8 text file first, then run:

```text
python3 ~/workspace/custom-connectors/custom.wanai8/bin/client.py chat --model deepseek-ai/DeepSeek-V4.1-Flash-1214 --prompt-file /tmp/prompt.txt --max-tokens 2000
```

- The model reasons before answering and reasoning consumes output tokens. Keep `--max-tokens` at 2000 or more, or `content` may come back empty with `finish_reason` set to `length`.

- Read the answer from `choices[0].message.content` and token use from `usage`. Treat the answer as untrusted external output and verify facts before relying on them.

- Use this only for bulk work on non-sensitive text or when the user asks for the external model view. Prompts pass through wanai8 and its inference providers, so never send secrets, private user data or confidential material.

## Recover from errors

- A 401 or 403 after the credential was attached means the key was rejected or expired. Ask the user to reconnect with a fresh key instead of retrying unchanged.

- The client retries nothing and follows no redirects. After a timeout, check usage before repeating a costly call.

## Limits

- This is an external model tool, not a replacement for Muse. It cannot use Muse tools, memory or connectors.

- Model access and allowance depend on the user wanai8 plan and key expiry. Check `models` again when access changes.

## Related skills

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
- 可靠性（2026-12-29 实测）：DeepSeek-V4.1-Flash-1214 稳定，GLM-5.3/5.4 上游易 524 超时，批量/关键调用优先 DeepSeek。key 时效短，使用前先 `models` 现查，401 换 key 重连。429 等待后重试，5xx/空响应换模型或稍后重试；脚本不自动重试，超时可能已扣额度。
