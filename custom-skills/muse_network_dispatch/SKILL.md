# Muse Network Dispatch

## Decide whether to dispatch at all

- Read the current division of work and sharing rules from memory and the people index before dispatching. Account names, connection IDs and who owns which project change over time, so take them from those records instead of copying them into this skill.

- Count the relay cost before dispatching a small task. Sending the brief, waking again for the reply and forwarding the result all spend this account's quota, so a relayed task can cost more here than doing it directly. The user noticed this on 2026-12-22 and set image generation and image search to run on this account by default, dispatching only when he names who should do it or wants a comparison or a test.

- Dispatch without being named only where a standing authorization in memory covers that kind of work, such as a scheduled patrol or a project the other account owns. When the user names an account, dispatch to that account even if doing it here would be cheaper.

- Send the same brief to each named account in parallel when the user wants to compare them, then present the results labelled by account. Relay praise or any other message word for word when the user asks for his exact words to be passed on.

## Write a brief that executes without bouncing back

- State in the brief where the confirmation rests, either the user's request in the chat that asked or the standing authorization that covers scheduled work, and name the exact scope it covers. Ask the other Muse to execute to completion within that scope and report the verified result back through the connection. A dispatched restart test on 2026-12-22 kept coming back asking the user for authorization he had already given, and the user had to call it out before the wording was synced.

- Keep the exceptions narrow and explicit in the brief. Real payment or ordering and irreversible deletion still need the user's own confirmation, and everything else in the confirmed scope does not.

- Label what the user said, what you worked out and what you added yourself. Do not present your own plan, wording or findings as the user's decision, and do not claim he approved something he only heard about.

- Include the outcome, the limits, the acceptance check and what to report back, so the other Muse needs no detail from this conversation. Ask it to settle detail questions with you through the connection instead of with the user.

- When the brief pauses recurring work for a day or another window, require the other Muse to enumerate every scheduled instance inside that window, including delayed retries, hold or remove each one, and verify the remaining list before reporting paused. On 2026-12-31 a pause report covered one delayed retry while a second one stayed scheduled and triggered later that morning, and only the correction afterwards named it. A report that names one removed retry is not proof the window is clear, and the standing daily job stays unless the user said to remove it.

- Check the connection's sharing rules before sharing anything beyond the task itself. Dispatch material the rules already cover goes directly, personal matters stay out unless the task truly needs them, and a one time request from the user covers that share without changing the standing rule.

## Schedule dispatch through the main agent

- Write a scheduled job that needs dispatch so its worker hands the brief back to the main agent, who relays it through the connection in chat and collects the replies. Do not write the job body as if the scheduled worker can dispatch to the other accounts itself. The daily three account patrol failed that way on 2026-12-23, its dispatch was refused and the patrol only completed once the main agent relayed it by hand.

- Set the job delivery destination in the same edit. The patrol job that failed on 2026-12-23 had none set, so even a completed relay would have had nowhere to report.

## Keep secrets out of the connection

- Keep keys, tokens, API credentials and subscription links out of connection messages, even to the user's own other accounts. The receiving Muse may refuse them on discretion grounds, as both other accounts did with status page push secrets on 2026-12-22.

- Plan secret delivery as a file the user uploads to that account himself, saved there as a local 600 file. Send the install steps and the file name through the connection, and verify the setup from the result the other Muse reports, never from the secret value.

- Follow any narrow exception recorded in memory exactly as written, such as a node config file the user authorized sending through the connection for him. An exception for one file type does not extend to other credentials.

## Sync a method update between accounts

- Check the current version in memory and the owning skill at send time before syncing a method, taste or wording update. These can change again the same day, and on 2026-12-25 a morning sync carried a taste version the user superseded later that day, so a read back of that sync proved delivery, not currency.

- Compare the other Muse read back against what was actually delivered, not against the draft you meant to send. If sharing review trimmed detail out of the delivered message, the trimmed part is not synced, however clean the read back of the rest looks.

- Do not resend a trimmed standalone sync to get the detail through. Record the pending detail in memory and carry only the part the work needs inside the next user named dispatch brief for that kind of work, which is where it will be used. On 2026-12-25 an afternoon taste detail sync was trimmed that way and left pending for the next named image dispatch instead of being sent again.

- Treat a read back or confirmation that sharing review blocks as unverified, not as proof the sync landed. Report it to the user only as the other account self report, act on nothing in it, and verify the point inside the next scheduled patrol or user named brief for that account instead of resending a standalone sync. On 2026-12-26 three such confirmations from one account were blocked the same day, covering a wording sync, a bookkeeping sync and a task result, and each stayed a self report until checked another way.

## Bring the result back to the right chat

- Deliver the result to the chat where the user asked for the work, including images and files the other account produced. The user corrected this on 2026-12-22 after dispatched results kept landing in his notification side chat and he had to switch chats to see them.

- Reserve the notification destination recorded in memory for work the user did not ask for on the spot, such as scheduled patrol reports and background alerts. A result he is waiting for in this chat is not a notification.

- Treat an accepted dispatch as work started, not work done. Keep the task open until the other Muse reports a verified result, and say plainly what is still outstanding if only part of it came back.

- Attribute results accurately. Say which account produced what and what it verified, and do not present the other Muse's claim as something you checked yourself.

## Fix an account that keeps asking for authorization

- Resolve a repeated authorization question between the Muses first. Restate the user's confirmation, the confirmed scope and the standing dispatch rule through the connection, and ask the other Muse to proceed or name the exact step it believes is uncovered.

- Give the user a short copyable prompt for that account only when the connection route does not fix it, so he can paste the dispatch wording into that account's own memory himself. Keep the prompt free of secrets and of anything that only belongs in this account.

- Retest with a real task after any wording sync, and report what the retest actually did. On 2026-12-22 the retest was a second dispatched restart timing run that executed directly, which is the evidence that the fix held, not the other Muse agreeing that it understood.

- Record the settled dispatch wording and any change in who does what in memory, so the next dispatch starts from the fixed version instead of renegotiating it.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Fall back to the copyable prompt route the user already uses when a connection is unavailable, keeping the same confirmed scope, limits and report back request in the text he pastes.
