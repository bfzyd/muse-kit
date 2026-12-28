# Cloudflare

- `custom.cloudflare` connects Muse to the Cloudflare REST API at `api.cloudflare.com`. It authenticates with the stored Global API Key and calls only `api.cloudflare.com`.

- Helpers live in `~/workspace/custom-connectors/custom.cloudflare/bin/`. The helper `cf.py` calls any API path with the stored key and prints the response.

## Connect

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect:

```json
{
  "provider": "cloudflare",
  "auth_scheme": "api_key",
  "placement": "custom_header:X-Auth-Key",
  "api_hosts": ["api.cloudflare.com"]
}
```

- Cloudflare key auth also needs the account email header. The helper sends `X-Auth-Email` with the account email because it is an identifier and not a secret. Never record the key itself.

- Before the first change in a conversation, prove access with a harmless read:

```text
python3 ~/workspace/custom-connectors/custom.cloudflare/bin/cf.py GET /client/v4/accounts
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement and scopes match.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## List accounts

- This read proves the key works and returns the account id to use in later paths. The account is `<ACCOUNT_OR_ZONE_ID>` and belongs to the user.

```text
python3 ~/workspace/custom-connectors/custom.cloudflare/bin/cf.py GET /client/v4/accounts
```

- Read the `id` and `name` fields from the result. Use the id in every account scoped path.

## Deploy a Worker script

- This write replaces a Worker script's code without touching its bindings, routes or other settings. Use it to update the subscription Worker `<your-worker>` after rebuilding its code.

```text
python3 ~/workspace/custom-connectors/custom.cloudflare/bin/cf.py PUT /client/v4/accounts/<ACCOUNT_OR_ZONE_ID>/workers/scripts/<your-worker>/content --file ~/workspace/<your-worker>/worker.js --metadata '{"main_module":"worker.js"}'
```

- The helper types the uploaded file part as `application/javascript+module`. Cloudflare rejects the upload when the part has any other type.

- Read `success` and the new `modified_on` from the response. Then verify the live Worker answers, for example by fetching `https://sub.example.com/health` and checking it returns ok with the expected node count.

## Manage Workers routes and DNS records

- This operation is untested through this helper. The same calls were run through the OAuth connector earlier and worked.

- Create a route that sends a hostname to a Worker with a POST to the zone workers routes path. The zone `example.com` is `<ACCOUNT_OR_ZONE_ID>`.

```text
python3 ~/workspace/custom-connectors/custom.cloudflare/bin/cf.py POST /client/v4/zones/<ACCOUNT_OR_ZONE_ID>/workers/routes --json '{"pattern":"sub.example.com/*","script":"<your-worker>"}'
```

- Create a proxied DNS record with a POST to the zone DNS records path. A Worker route needs a DNS record for its hostname, and a dummy proxied A record is enough because the route intercepts the request.

```text
python3 ~/workspace/custom-connectors/custom.cloudflare/bin/cf.py POST /client/v4/zones/<ACCOUNT_OR_ZONE_ID>/dns_records --json '{"type":"A","name":"sub","content":"192.0.2.1","proxied":true,"ttl":1,"comment":"<your-worker> 订阅 Worker"}'
```

- Read `success` and the returned id (route id / DNS record id) from each response. Then verify the hostname answers before reporting success.

## Recover from errors

- Error 10021 with the message Main module must be an ES module means the uploaded file part had the wrong content type. The helper already forces the correct type, so do not change it and do not resend the same request unchanged.

- A 401 or 403 means the credential did not reach the request or the key is wrong. Check the helper attached the credential and the host is registered before anything else.

- After a failed or timed-out change, check the current state with a read before trying again, because the first request may have completed.

## Limits

- The `workers.dev` subdomain does not work on this account. Even a hello world Worker returns error 1101 on `*.<your-github-user>1.workers.dev`. Serve Workers through custom domain routes instead.

- The Global API Key has full access to the whole Cloudflare account. Use it only for the user's Cloudflare work.

- The system Cloudflare connector still exists and asks for fresh consent on each `api.execute`. Prefer this helper for routine Cloudflare work so the user is not asked again.

## Related skills

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
