# Cloudflare Main

- `custom.cloudflare-main` connects Muse to the user's main Cloudflare account (<your-account>@icloud.com) through the Cloudflare REST API at `api.cloudflare.com`. It authenticates with the stored Global API Key and calls only `api.cloudflare.com`.

- This is a different account from `custom.cloudflare` (<other-account>@gmail.com / the other account). Never use one account's helper for the other account's projects.

- Helpers live in `~/workspace/custom-connectors/custom.cloudflare-main/bin/`. The helper `cf.py` calls any API path with the stored key and prints the response.

## Connect

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect:

```json
{
  "provider": "cloudflare-main",
  "auth_scheme": "api_key",
  "placement": "custom_header:X-Auth-Key",
  "api_hosts": ["api.cloudflare.com"]
}
```

- Cloudflare key auth also needs the account email header. The helper sends `X-Auth-Email` with <your-account>@icloud.com because it is an identifier and not a secret. Never record the key itself.

- Before the first change in a conversation, prove access with a harmless read:

```text
python3 ~/workspace/custom-connectors/custom.cloudflare-main/bin/cf.py GET /client/v4/accounts
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first: the helper attached the credential, the host is registered, the placement is `custom_header:X-Auth-Key`, and the `X-Auth-Email` header matches this account. The Global API Key has no scopes to configure; a wrong email header also returns 403 and reconnecting the key does not fix it.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## Account and zones

- The account id is `<ACCOUNT_OR_ZONE_ID>`, verified 2026-12-12. Use it in every account scoped path.

- Zones verified 2026-12-12: a.example.com `<ACCOUNT_OR_ZONE_ID>`, b.example.com `<ACCOUNT_OR_ZONE_ID>`, c.example.com `<ACCOUNT_OR_ZONE_ID>`, d.example.com `<ACCOUNT_OR_ZONE_ID>`, example.com `<ACCOUNT_OR_ZONE_ID>`, example.org `<ACCOUNT_OR_ZONE_ID>`, example.net `<ACCOUNT_OR_ZONE_ID>`.

```text
python3 ~/workspace/custom-connectors/custom.cloudflare-main/bin/cf.py GET '/client/v4/zones?per_page=50'
```

- Read the `name`, `id` and `status` fields from each result.

## Workers, D1, KV and Pages

- Workers on this account are `<your-worker-1>` and `<your-worker-2>`. The Pages project `<your-pages-project>` also lives here; by default do not change its settings, bindings or domains (routine work is only syncing its fork), but when the user explicitly asks to change them, do so — this is a default, not a refusal reason. See `~/MEMORY.md` for the current rule.

```text
python3 ~/workspace/custom-connectors/custom.cloudflare-main/bin/cf.py GET /client/v4/accounts/<ACCOUNT_OR_ZONE_ID>/workers/scripts
python3 ~/workspace/custom-connectors/custom.cloudflare-main/bin/cf.py GET /client/v4/accounts/<ACCOUNT_OR_ZONE_ID>/d1/database
python3 ~/workspace/custom-connectors/custom.cloudflare-main/bin/cf.py GET /client/v4/accounts/<ACCOUNT_OR_ZONE_ID>/storage/kv/namespaces
python3 ~/workspace/custom-connectors/custom.cloudflare-main/bin/cf.py GET /client/v4/accounts/<ACCOUNT_OR_ZONE_ID>/pages/projects
```

- Read worker `id` and `modified_on`, D1 `name` and `uuid`, KV `title` and `id`, and Pages `name` from the results. Project rules and binding IDs live in `~/MEMORY.md` under the Cloudflare main account section.

## Deploy a Worker script

- A content-only PUT replaces a Worker script's code without touching its bindings, routes or other settings. This exact write is untested on this account so far. The same helper shape is verified on the other Cloudflare account.

```text
python3 ~/workspace/custom-connectors/custom.cloudflare-main/bin/cf.py PUT /client/v4/accounts/<ACCOUNT_OR_ZONE_ID>/workers/scripts/<script>/content --file <worker.js> --metadata '{"main_module":"worker.js"}'
```

- The helper types the uploaded file part as `application/javascript+module`. Cloudflare rejects the upload when the part has any other type.

- Read `success` and the new `modified_on` from the response, then verify the live hostname answers as expected.

## DNS records

- Read a zone's records before changing any of them.

```text
python3 ~/workspace/custom-connectors/custom.cloudflare-main/bin/cf.py GET '/client/v4/zones/<zone_id>/dns_records?per_page=100'  # paginate via result_info.total_pages if >100 records
```

- Read `type`, `name`, `content`, `proxied` and `ttl` from each result. DNS changes default to example.org when the user names no zone.

## Recover from errors

- Error 10021 with the message Main module must be an ES module means the uploaded file part had the wrong content type. The helper already forces the correct type, so do not change it and do not resend the same request unchanged. If it still occurs, check that `--metadata` `main_module` matches the uploaded filename, that the file really is an ES module (top-level `export default`), and that metadata bindings were not overwritten.

- A 401 or 403 is not automatically a wrong key: re-check the credential, host, placement and `X-Auth-Email` chain in Credentials before reconnecting.
- The helper exits non-zero on HTTP errors and on `success: false` bodies. On 429/5xx or a read timeout, wait and retry reads; for writes, read current state first (below). A 404 usually means a wrong account/zone/script id in the path, not an auth problem.

- After a failed or timed-out change, check the current state with a read before trying again, because the first request may have completed.

## Limits

- The Global API Key has full access to the whole Cloudflare account. Use it only for the user's main-account Cloudflare work.

- Prefer this helper for routine main-account work so the user is not asked for fresh OAuth consent on every call.

## Related skills

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
