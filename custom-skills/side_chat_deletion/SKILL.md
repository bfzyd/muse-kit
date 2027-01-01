# Side Chat Deletion

## Pin down the exact chat

- Load the `chat` namespace with `tool_search.load_tool_namespace` and check which functions this session actually has before promising a deletion. Tool availability varies by session type, and a scheduled cron worker was observed on 2026-12-16 to have only `chat.list`, `chat.read_messages` and `chat.send_message`, with no `chat.delete`.

- Call `chat.list` with `include_archived` set to true and match the target by its exact `chat_id` when the user gave one. When the user named only a title and several chats share similar titles, confirm which `chat_id` they mean before deleting anything.

- Skip reading the target chat's contents when the user asked for deletion without review, or marked it memory isolated. Deletion needs the ID, not the contents.

## Delete in a session that can

- Delete directly in the current chat when `chat.delete` is among the loaded functions and the target is not this chat itself (a chat cannot delete itself; hand that off per below), instead of delegating the deletion to a scheduled job or subagent whose session may not expose it.

- Treat a request to delete later with care. Do not schedule a cron whose body assumes `chat.delete` will be available to its worker. Either delete now with the user's agreement, or schedule only a reminder to the chat that can delete, and say plainly that the deletion itself still needs that step.

- Act on a handoff that reports the worker could not delete. When the receiving chat has `chat.delete`, perform the deletion there before reporting back, within the user's original deletion request. This includes a side chat asking to delete itself, since a chat with an active message cannot delete itself, observed on 2026-12-19.

- Tell the user plainly when neither this session nor a known handoff session exposes `chat.delete`, and offer the fallback of deleting it themselves in the app. Do not substitute archiving when the user asked for permanent deletion.

## Verify and report

- Call `chat.list` with `include_archived` set to true after deleting and confirm the exact `chat_id` is absent.

- Report only what was verified. Say the deletion completed when the delete call succeeded and the ID is absent. When the delete call never ran but the ID is already absent, say it is no longer in the list rather than claiming the deletion was performed.

- Keep the report to one short line naming the chat and the verified result, and record nothing from the deleted chat's contents.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Offer archiving first when the user is unsure the chat should go for good, since archiving is reversible and permanent deletion is not.

- Clean up any isolated memory or generated files tied to the chat before deleting it when the user asked for those to go too, then verify each removal separately.
