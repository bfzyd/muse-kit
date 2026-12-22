# Paired Device Capability Probe

## Test before claiming

- Run the actual device command before saying a capability works or does not work. A setting name, a default assistant role or a permission toggle does not prove the action is available on that phone.

- Label anything not yet tested as untested. On 2026-12-21 a claim that being the default assistant meant SMS could be sent directly turned out wrong on the user's phone, where only a draft card the user taps to send was available.

- Separate the layers in the answer. Opening an app or link, reading device state, seeing the screen and operating inside another app are four different capabilities, and success at one proves nothing about the others.

- Treat a draft, a prepared card or an opened settings page as preparation, not completion. Say plainly which final tap or step still belongs to the user.

## Read live state and prove it

- Re-run the read each time the user asks again, and report the fresh value with its time. When the same error returns, quote the exact returned message once and say the state has not changed, instead of repeating the same explanation in the same words.

- Keep the source of each fact separate. Network state from the phone can show a VPN transport without showing a node name or exit address, and an exit address read through the phone browser is a different measurement from the app connection itself.

- State the split routing caveat when it matters. A browser exit in the expected region supports the app exit being there, but per app routing rules can send the two different ways, so do not present one as proof of the other.

- Answer a memory challenge with the check itself. Name what was just read, when, and what came from memory, and invite a change the user controls, such as switching a node and asking for a fresh read, when they want proof.

## Probe screen access honestly

- Check the assistant overlay state before promising a screenshot. Screen capture was observed on 2026-12-21 to need the assistant session open over another app, and chatting inside the full-screen app returned a refusal naming that condition.

- Do not treat floating window permission, the use screenshot setting or the default assistant role as substitutes for that overlay state. All three were on in the observed case and capture still refused.

- Check who owns the wake gesture before sending the user through settings. Some OEM skins bind the corner swipe, navigation bar and power key wake routes to the vendor assistant even when another assistant is the Android default, and turning the vendor routes off can leave no wake route at all.

- Do not keep retesting the same refused state on your own after the boundary is established. Retest when the user changes something and asks again, and otherwise offer the working route, such as opening the app remotely and having the user send a screenshot.

## Respect local address limits

- Test a phone local address before promising to read it. The in-app browser was observed on 2026-12-21 refusing navigation to a 127.0.0.1 control port twice, while the cloud browser would reach its own machine rather than the phone.

- Report that refusal as a browser limit, not as the local service being down. Ask the user to open the address in their own phone browser and share what it shows when that is the only route left.

- Keep local service responses private by default. Report status and shape, and leave secrets, tokens, subscription links and node credentials out of chat even when a local page displays them.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Pair remote opening with a user screenshot when screen capture is refused. Muse opens the exact app, link or settings page, the user captures it, and the next step is decided from the image.

- Read a harmless live value the user can check, such as battery or network transport, alongside a repeated refusal. A fresh matching value shows the device link is live even when the requested capability is blocked.
