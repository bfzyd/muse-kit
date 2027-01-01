# Meta Direct Connect DNS

## Read the current setup before touching it

- Take the Gateway hostname, the override address, the covered domain list and the report destination from memory and local config. Do not copy those values into this skill, and do not print them back unless the user asks.

- Keep the A-record override rule enabled for the Meta family domains the user has approved, with no AAAA rule. Phone testing on 2026-12-31 showed the app connection layer relies on IPv4, and enabling only an IPv6 rule broke direct connection outright with no IPv6 or UDP connection lines in the phone proxy log, so the IPv6 rule was deleted at the user's request. AAAA queries in the Gateway log are the phone resolver asking, not proof the app connects over IPv6. Do not recreate an IPv6 rule without the user asking for a new phone test. Add a domain only when the user asks or a check shows an app hostname the rule misses, and verify the addition the same way as the rest.

- Remember that the DNS override only changes what address a name resolves to. Whether traffic goes direct or through a node is still decided by the phone proxy routing, so a working override with the group set to a node still sends traffic through that node.

## Keep the override on A records only

- Limit the enabled override to A records, expressed as a query type condition on the rule. Never override every record type, and never put IPv4 and IPv6 override addresses in one policy. On 2026-12-31 a combined policy split correctly over DoH, A returning only IPv4 and AAAA only IPv6, but broke direct connection outright on the phone. Phone behaviour decides, not the DoH check.

- Preserve the HTTPS records untouched, since they carry the alpn h3 marker the apps need to choose QUIC. On 2026-12-30 the first deployment overrode all record types, the h3 marker disappeared, the apps fell back to TCP and timed out. Limiting the rule to A records fixed it the same session.

- Verify after any rule change with DoH queries against the user's Gateway hostname, asking for A, HTTPS and AAAA on a few covered names such as muse.ai, graph.facebook.com and the Muse app hostname recorded in memory. The A answer should be the IPv4 override addresses, the HTTPS answer should still advertise h3, and AAAA returning real Meta IPv6 addresses is expected with no IPv6 rule, not a failure.

- Repair a dead override address from verified candidates as below, then repeat those checks. Do not pin addresses in a hosts section anywhere, since edge addresses change and a pin expires silently.

## Choose and test replacement addresses

- Source candidates from answers other people publish through their own Gateway DoH and from the edge segment pattern recorded in memory, where each block carries the same address tail for the main family names. Treat web lists and candidate lists from another model as untested input, since a list tested on 2026-12-31 mostly timed out or served the wrong certificate.

- Keep the address tail that serves the family names. Neighbouring tails in the same block can answer fast yet present a certificate for other names, and a tail that looks dedicated to one app hostname on paper must not replace a working main tail on that theory alone. On 2026-12-31 an outside analysis urged splitting the app hostname to its dedicated tail, while the phone was already carrying real traffic to the main tail, so the working setup stayed.

- Rank candidates by the region order the user set: Hong Kong first, then Macau and Taiwan, then Japan, Korea and Singapore, then elsewhere. Read the region from the reverse DNS name where it carries a city code, and say plainly that picking by region is candidate selection, not a guarantee of speed.

- Judge liveness from the sandbox and latency only from the phone. A sandbox probe tries each address twice before calling it dead and proves nothing about the phone route, while the phone test that settled it on 2026-12-31 was a terminal curl forced to HTTP/3 with the candidate pinned by resolve, reading protocol, status and handshake time per address. TCP ping and ICMP do not prove UDP or HTTP/3 works, and the edge deprioritises ICMP, so never rank candidates by ping alone.

- Report a replaced address to the user for a local phone test, and let that result decide whether it stays.

## Read the phone side correctly

- Keep the full Meta domain list in the phone proxy fake-ip filter, so those names resolve to real addresses instead of fake ones. Take the current list from the user's current config or the recorded list in memory, not from an older version.

- Compare an outside domain or routing list against the covered list before adding anything. Fetch the list, diff the root domains, and check each candidate actually resolves and belongs to the same edge family, skipping root domains with no resolution. Keep the fake-ip filter aligned with whatever is added, and treat an outside routing list compatibility with the direct exit as unverified until it is checked, since that question was left open on 2026-12-31 and the working group stayed.

- Read TCP and UDP lines by their bytes, not by an assumed protocol. On 2026-12-31 the phone connection list showed TCP to the override address carrying real upload and download with no UDP lines at all, while a forced HTTP/3 phone test to the same address also succeeded, so neither a TCP line nor a missing UDP line alone proves the route broken or healthy. Do not call the DNS broken, add a TCP reject rule or rewrite the phone config over timeout lines while the apps chat normally. The user weighed a reject rule on 2026-12-30 and declined it, since it could cut off the node route he may need later.

- Interpret phone panel screenshots and pasted connection JSON yourself and give the plain conclusion. Do not send the user searching the panel by address prefix, since that search also matches connection IDs and buried the useful rows on 2026-12-31 until he was furious at the panel. Search by hostname when a search is unavoidable, and read the destination address field for what was actually dialled, since a resolved IPv6 address listed elsewhere in the record was never dialled.

- Discount stale evidence before concluding. Cached DNS answers and connections opened before a rule change keep working after it, and turning the IPv4 rule off does not disable IPv4, since names then resolve to real addresses the app still dials. A clean phone test closes existing connections and restarts the proxy and the app first, and when the user is fed up with testing, stop and restore the known working state instead of demanding one more round.

- Explain the policy in one plain sentence before any record type detail, such as these names are handed a nearby address instead of a far one and nothing else changes. The user said three times on 2026-12-31 that record type explanations did not land, and only the nearby route version did.

- Keep the phone routing group switchable between direct and a node instead of hard coding the covered domains to direct. The switch is the fallback when direct dies or an embedded page needs a node, and hard coding it would need a config edit and subscription refresh to recover.

- Expect embedded account and settings web pages to fail on the direct route, since they do not speak HTTP/3. Tell the user to switch that group to a node for those pages instead of debugging the DNS rule.

- Keep other direct connect tricks separate from this method. A DoH plus ECH attempt for a forum site failed on the phone on 2026-12-30 and was reverted, with the cause unproven. That path is ECH over TCP, not HTTP/3 over UDP, and a DNS address override alone does not fix it. Do not re-add it or propose copying this rule shape to it without new evidence the phone proxy passes HTTPS records through.

## Check claims before repeating them

- Verify account, region and registration claims against official rules before agreeing with them. A working direct connection for an existing account proves nothing about whether new accounts may register from the user's region, and community posts about this setup overstated that on 2026-12-30. Search the official supported regions and verification rules, then answer from those.

- Treat a borrowed Gateway hostname from another person as a reference to compare against, not as the user's own setup. Reading its answers can show what a working override returns, and the user's own rule still needs its own verification.

## Maintain it quietly

- Run the daily check the user asked for as a read only DoH check of the A and HTTPS answers plus a liveness probe that tries each address twice. That probe volume is negligible and does not get an address blocked. Stay silent while all are healthy.

- Do not revert a rule that was changed minutes before the check or that looks like a manual test, such as A records suddenly intercepted or a new IPv6 rule beside the settled one. On 2026-12-31 the daily check landed one minute after the user started forcing IPv6 by hand, and reporting what it found without touching the rule was right, since he had already restored the settled shape by the time he replied. Report the difference and ask, then recheck the live rule before saying anything about its current state.

- Fix first and report after when the check fails, within the repair the user already approved. Report to the destination named in memory, in plain words, saying what was found, what changed and how the recheck came out. Report a failure that cannot be fixed the same way instead of staying silent.

- Keep keys, tokens and subscription links out of every report, and change nothing on the phone routing as part of a DNS repair.

## Available connectors

- [Cloudflare Main](~/workspace/custom-connectors/custom.cloudflare-main/CONNECTOR.md) for changing the Gateway DNS rule on the user's main Cloudflare account through its helper.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Use the Muse auto approve mihomo skill when the failing piece is the sandbox daemon or its proxy rather than the phone direct route.

- Test a single raw host and port with the direct network probe skill when the question is plain reachability from the sandbox, and keep that result separate from what the phone sees.
