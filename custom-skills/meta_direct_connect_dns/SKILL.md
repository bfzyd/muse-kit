# Meta Direct Connect DNS

## Read the current setup before touching it

- Take the Gateway hostname, the override address, the covered domain list and the report destination from memory and local config. Do not copy those values into this skill, and do not print them back unless the user asks.

- Keep the A-record override rule enabled for the Meta family domains the user has approved. No AAAA rule: the separate IPv6 rule was deleted on 2026-12-31 at the user's request after testing showed the app connection layer relies on IPv4. on 2026-12-31 the user enabled only the IPv6 rule and direct connection failed outright, with no IPv6 or UDP connection lines in the phone proxy log, so the app connection layer only uses IPv4. AAAA queries in the Gateway log are the phone resolver asking, not proof the app connects over IPv6. Do not recreate an IPv6 rule without the user asking for a new phone test. Add a domain only when the user asks or a check shows an app hostname the rule misses, and verify the addition the same way as the rest.

- Remember that the DNS override only changes what address a name resolves to. Whether traffic goes direct or through a node is still decided by the phone proxy routing, so a working override with the group set to a node still sends traffic through that node.

## Keep the override on A records only

- Limit the enabled override to A records, expressed as a query type condition on the rule. Never override every record type. Do not put IPv4 and IPv6 override addresses in one policy: on 2026-12-31 that split correctly over DoH (A returning only IPv4, AAAA only IPv6) but the user tested on the phone and direct connection broke outright, so the IPv6 addresses were moved to their own AAAA-only rule the same session, and the split setup worked because the app kept using IPv4. Phone behaviour decides, not the DoH check.

- Preserve the HTTPS records untouched, since they carry the alpn h3 marker the apps need to choose QUIC. On 2026-12-30 the first deployment overrode all record types, the h3 marker disappeared, the apps fell back to TCP and timed out, and limiting the rule to A records fixed it the same session; AAAA was tried alongside A on 2026-12-31 and the IPv6 rule was then deleted after the phone tests that session.

- Verify all three after any rule change with DoH queries against the user's Gateway hostname, asking for type A and type HTTPS on a few covered names such as muse.ai, graph.facebook.com and the Muse app hostname recorded in memory. The A answer should be the IPv4 override addresses and the HTTPS answer should still advertise h3. AAAA returning real Meta IPv6 addresses is expected with no IPv6 rule, not a failure.

- Repair a dead override address by moving to another working address in the same edge segment recorded in memory, then repeat the A and HTTPS checks. Do not pin addresses in a hosts section anywhere, since edge addresses change and a pin expires silently.

## Read the phone side correctly

- Keep the full Meta domain list in the phone proxy fake-ip filter, so those names resolve to real addresses instead of fake ones. Take the current list from the user's current config or the recorded list in memory, not from an older version.

- Treat TCP dial timeouts to the override address in the phone proxy log as expected while the apps chat normally. Direct traffic rides HTTP/3 over UDP, and the TCP attempts that still appear have nowhere to land. Do not call the DNS broken, add a TCP reject rule or rewrite the phone config over those lines. The user weighed a reject rule on 2026-12-30 and declined it, since it could cut off the node route he may need later.

- Expect embedded account and settings web pages to fail on the direct route, since they do not speak HTTP/3. Tell the user to switch that group to a node for those pages instead of debugging the DNS rule.

- Keep other direct connect tricks separate from this method. A DoH plus ECH attempt for a forum site failed on the phone on 2026-12-30 and was reverted, with the cause unproven. That path is ECH over TCP, not HTTP/3 over UDP, and a DNS address override alone does not fix it. Do not re-add it or propose copying this rule shape to it without new evidence the phone proxy passes HTTPS records through.

## Check claims before repeating them

- Verify account, region and registration claims against official rules before agreeing with them. A working direct connection for an existing account proves nothing about whether new accounts may register from the user's region, and community posts about this setup overstated that on 2026-12-30. Search the official supported regions and verification rules, then answer from those.

- Treat a borrowed Gateway hostname from another person as a reference to compare against, not as the user's own setup. Reading its answers can show what a working override returns, and the user's own rule still needs its own verification.

## Maintain it quietly

- Run the daily check the user asked for as a read only DoH check of the A and HTTPS answers. Stay silent while all are healthy.

- Fix first and report after when the check fails, within the repair the user already approved. Report to the destination named in memory, in plain words, saying what was found, what changed and how the recheck came out. Report a failure that cannot be fixed the same way instead of staying silent.

- Keep keys, tokens and subscription links out of every report, and change nothing on the phone routing as part of a DNS repair.

## Available connectors

- [Cloudflare Main](~/workspace/custom-connectors/custom.cloudflare-main/CONNECTOR.md) for changing the Gateway DNS rule on the user's main Cloudflare account through its helper.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Use the Muse auto approve mihomo skill when the failing piece is the sandbox daemon or its proxy rather than the phone direct route.

- Test a single raw host and port with the direct network probe skill when the question is plain reachability from the sandbox, and keep that result separate from what the phone sees.
