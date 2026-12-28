# Telegram

- `custom.telegram` connects Muse to Telegram through the Bot API. It authenticates with the registered `api_key` credential and calls only `api.telegram.org`.

- Helpers live in `~/workspace/custom-connectors/custom.telegram/bin/`. `tg.py` calls any Bot API method. The bridge poller lives in `~/workspace/telegram-bridge/poll.py` and the relay runs as a cron job.

## Connect

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect:

```json
{
  "provider": "telegram",
  "auth_scheme": "api_key",
  "placement": "url_path_segment:/bot{}",
  "api_hosts": ["api.telegram.org"]
}
```

- The Bot API reads the token from the URL path as `/bot<token>/<method>`. The stored credential reaches requests only as a surrogate. The surrogate must stay unencoded in the path. Percent-encoding its colon breaks the egress swap and Telegram answers 404.

- Before the first change in a conversation, prove access with a harmless read:

```text
python3 ~/workspace/custom-connectors/custom.telegram/bin/tg.py getMe
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement and scopes match.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## Call any Bot API method

- `tg.py` takes a method name and an optional JSON body. It reads and it writes, so check the current state before retrying a change.

```text
python3 ~/workspace/custom-connectors/custom.telegram/bin/tg.py getMe
python3 ~/workspace/custom-connectors/custom.telegram/bin/tg.py getUpdates '{"timeout": 0}'
python3 ~/workspace/custom-connectors/custom.telegram/bin/tg.py sendMessage '{"chat_id": <chat_id>, "text": "hi"}'
```

- `getMe` returns the bot id, name and username. `getUpdates` returns queued updates with `update_id`, `message.chat.id` and `message.text`. `sendMessage` returns the sent message with its `message_id`.

- Pass `offset` to `getUpdates` to confirm updates and stop them coming back. The bridge state file keeps the offset. Never confirm an update before its message is handled.

## Relay messages from the user

- The bridge only serves the user chat id stored in `~/workspace/telegram-bridge/state.json` as `allowed_chat_id`. Messages from any other chat are ignored and never answered. The bot also receives spam from strangers, so never widen this filter without the user asking.

- `poll.py` fetches new updates, prints only the allowed chat messages as JSON and advances the stored offset past every update it saw (drain semantics: non-allowed/spam updates are confirmed away; allowed messages are printed for the caller to handle, so handle the printed output before the next poll). Run it once to drain a backlog before the cron starts.

```text
python3 ~/workspace/telegram-bridge/poll.py
```

- The cron job runs the same poll every 1 hour and handles new user messages. It replies on Telegram with `sendMessage` and stays quiet in the main chat unless something fails.

## Recover from errors

- 401 means the token is wrong or revoked. Reconnect with the details above and prove access with `getMe` before retrying.

- 404 on a method call means the URL path is wrong. Check that the surrogate stayed unencoded and that the method name is a real Bot API method.

- A dropped connection or a truncated response from Telegram means the server is briefly unreachable. Retry the same read. It is safe to retry `getUpdates` and `getMe`.

- After a failed or timed-out change, check the current state with a read before trying again, because the first request may have completed.

## Limits

- A bot only sees what Telegram delivers to it. In a private chat it sees the user messages. In a group it only sees messages that mention it or reply to it, unless privacy mode was disabled for the bot.

- A bot cannot act as the user. It cannot read the user personal chats or send messages as the user. It only sends as itself.

- Polling is not instant. Messages arrive on the next cron run, about an hour later.

## Related skills

- [Messaging](/opt/muse/skills/messaging/SKILL.md)

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
