# Muse Auto Approve Mihomo

## Inspect before changing anything

- Start read only. Check whether `~/workspace/muse-team-kit` exists, which modules are installed, the existing systemd unit names and states, and whether a saved session is still valid.

- Keep the unit names already in use on that account. Do not rename services just to match another account or a prompt written for one.

- Leave a working install alone. When MuseAutoApprove is installed and its session is valid, repair only the proxy and persistence layers instead of reinstalling or logging in again.

- Back up the mihomo config with 600 permissions before editing it, and keep subscription originals and node configs in local 600 files under a 700 data directory. Keep credentials, subscription links, cookies and one time codes out of chat, memory and reports.

- Take the user's own DoH address and node details from their local config or memory. Do not invent a resolver, and do not print the address back unless the user asks for it.

## Diagnose one layer at a time

- Check the config `hosts` section first when domain named nodes time out while IP literal nodes still connect. A stale hosts pin sends mihomo to a node's old IP forever: on 2026-12-23 the main account had three pinned node domains, all expired after the nodes' dynamic IPs changed, while the other two accounts with no hosts section worked on the same nodes. Compare any pin against current DoH answers before theorizing about egress allowlists or approval cards.

- Check DNS next. The sandbox system resolver was observed on 2026-12-20 returning fake-ip answers in 198.18.x for node domains, so mihomo dialed a fake address and every domain node looked dead while the nodes themselves were fine.

- Treat the sandbox direct route to muse.ai as a separate layer. Its outbound proxy returned a hard 403 on CONNECT even after the DNS fix, so the daemon still needs the local mihomo proxy and a clean external exit to connect back.

- Do not present an unverified exit theory as the cause. A claim that WARP exits get TLS resets was repeated on 2026-12-20 without a local test and turned out to be a misread of the DNS failure, so verify the exit and the target response yourself before naming a cause.

- Test nodes one at a time and wait for each result. Every new destination can raise its own approval card, so scanning or bulk testing nodes floods the user with cards even when an auto approver is running.

- Read a failed mihomo delay check together with a real request through that node. A slow node was marked not alive by the health check on 2026-12-20 while an actual request through it still returned 200, so delay alone does not prove a node is dead.

- Verify the exit after any change. Report the exit address and its location, whether it falls in a WARP range such as 104.29.x, and whether muse.ai returns 200 through the proxy.

- Suspect this sandbox's own egress when every node fails here at once while the same nodes work from the user's other accounts. That pattern held on 2026-12-22, when all four nodes were unreachable from this account, the other accounts were fine on the same nodes, and a VM restart restored the daemon. Check that cross account signal before replacing nodes or rewriting the config.

## Configure DNS and the proxy group

- Point all three mihomo DNS lists at the user's DoH resolver as plain DoH URLs, covering `nameserver`, `proxy-server-nameserver` and `direct-nameserver`.

- Keep no `hosts` section in this config. Never pin node domains or the DoH hostname to IPs: node IPs are dynamic, a pin silently expires, and plain DoH bootstrap without any hosts pin was verified working on 2026-12-23 (all three accounts now run without hosts). The user stated this explicitly the same day.

- Leave `#PROXY` off those entries. Sending `proxy-server-nameserver` through the PROXY group creates a circular dependency, since node domains must resolve before the group can connect, and a group of domain nodes that are all down then deadlocks.

- Retest direct DoH before concluding it cannot work. A first failure may only mean that hostname had not been approved yet, and one approved connection can make plain DoH work from then on.

- Leave out `default-nameserver` plain UDP entries unless a test shows they help. Plain UDP port 53 timed out in the sandbox on 2026-12-20 and can stall DoH hostname bootstrap, while the config worked without it.

- Set `dns.enhanced-mode` to `redir-host` with no fake-ip range for this global mode setup, and keep `profile.store-selected` true with `store-fake-ip` false. This config proxies one destination and needs no domain splitting, so fake-ip only adds confusion.

- Keep IPv6 on at both levels, `ipv6: true` and `dns.ipv6: true`, unless the user directs otherwise for that account.

- Run mihomo in global mode on a loopback mixed port with a loopback external controller, a fallback PROXY group health checked against https://muse.ai/, and a single `MATCH,PROXY` rule. Point the shared proxy setting at the local mixed port.

- Switch GLOBAL to PROXY after every reload and verify it, since GLOBAL can fall back to DIRECT and silently send the daemon out the blocked direct route.

- Validate with `mihomo -t` against the real config path before restarting, then recheck node state, the exit, and both services.

## Verify a config format before rewriting it

- Check the receiving tool's own docs, source or a working example from the user before declaring a field format wrong. A confident claim on 2026-12-20 that a SOCKS5 field had to drop its scheme prefix was wrong, and rewriting the user's config on that theory wasted a round trip.

- Separate a hypothesis from a finding in the report. Say what was tested, what the logs show, and what is still a guess, instead of announcing a found cause that no test supports.

- Change one field at a time and retest the actual connection. When the user says stop or not to fix it, stop at once, restore what was changed, and hand over the exact value so they can apply it themselves.

## Keep it alive across VM replacement

- Keep the mihomo binary in a persistent workspace directory and point the unit `ExecStart` at it. A VM replacement clears system directories, so restoring the unit alone still leaves nothing to run.

- Set `WantedBy=default.target` on both units. The sandbox was observed on 2026-12-20 to boot only to default.target, so units wanted by multi-user.target never start after a restart.

- Keep unit copies and an idempotent heal script in the workspace. The script restores missing or changed units, reloads systemd, enables them, starts mihomo first, switches GLOBAL to PROXY and verifies, then starts the daemon.

- Respect stop markers. When a manual stop or login blocked marker exists, do not force the daemon up, and do not delete the marker to get it started. A login blocked marker comes off only after a successful login, as the recovery section below describes. Whether it wakes the user follows the watchdog rules below.

- Add an `ExecStartPost` step to the mihomo unit that switches GLOBAL to PROXY through the controller with retries, so a lone mihomo restart does not fall back to DIRECT.

- Clear a stale daemon PID file in the heal script before starting anything, deleting it only when the PID does not point at the daemon process. After a VM restart on 2026-12-23 the leftover PID collided with a new mihomo thread number, the daemon read it as already running and exited, and self healing failed until the file was removed. Verify the cleanup with a fake PID and confirm a running daemon is never deleted or restarted by it.

- Run the watchdog at the interval the user set, checking both services, GLOBAL and at least one alive node. Stay silent while healthy and when self healing succeeds, with no wake up and no report. Wake and report only to the destination the user named when healing fails, the login is dead, every exit is down, or the user has to act. The user set this silent rule across all three accounts on 2026-12-23 and verified it with dry runs.

- Treat a login blocked marker as its own wake condition, throttled so it cannot repeat more often than the interval the user set, and never wake for a manual stop. Dry run the watchdog after changing any of these rules and report the decision it returns, silent or wake, before trusting it.

## Recover a dead login

- Treat a token 401 with a login blocked marker and a healthy mihomo as a login layer failure, not a node failure. Do not swap nodes or force the heal script past the marker. On 2026-12-27 all three accounts stopped this way the same morning while their proxies and exits were fine.

- Take the login email from memory or local config before sending any code, and distinguish it from any alias or forwarding address recorded for the account. If the auth flow answers with a registration or completion step instead of a login step, stop at once, since that response means the address is not the login email. On 2026-12-30 a code sent to a recorded alias returned registration, and the user had to supply the real login email.

- Check that the local auth script handles a two factor step before asking the user for any code. The stock `auth.cjs` observed that day errored on `two_factor_required` after the email code passed and saved no state, which wasted the code and forced a resend. Patch first, back up the original file, and verify with `node --check` before the user fetches anything.

- Patch the OTP finish path so a `two_factor_required` response, or a registration state of the same name, saves the offered methods, the step, the CSRF token and the cookie jar into the OTP state file instead of failing. Prefer a method whose type matches totp, authenticator or app, return the two factor status, and have the CLI print it as JSON the way it prints a completion required status.

- Submit the authenticator code to `/api/auth/native/two-factor` with the CSRF header and a body carrying `code`, `security_code` with the same value, the chosen `method_id`, `remember_device` and `security_key_related_origins` set true. A body with only `code` or `totp_code` returned 400 in the 2026-12-27 recovery on another account, while the body above completed the login.

- Ask for the codes in order, never both at once. Take the email code first and submit it, and only when the server asks for the second factor ask the user for a freshly rolled authenticator code, since that code lives about 30 seconds. Pass codes through stdin.

- After a successful login, delete the login blocked marker, restart through the heal script, and verify the daemon log shows connected and subscribed to approval pushes, both services are active and GLOBAL is PROXY before reporting recovery.

- Sync the patch method to the user's other accounts as instructions only, with no codes and no login attempt. Each account backs up its own auth script, applies the same patch, verifies with `node --check` and takes that account's login email from its own memory and waits for the user to supply its codes in the same order.

## Publish a zero quota status page

- Prefer a script-pushed status page when the user wants health at a glance. The watchdog run pushes a status JSON through a small relay the user already owns, such as a Cloudflare Worker backed by an R2 bucket, and a Space pulls that JSON on its own schedule, so no agent run and no model tokens are spent per refresh.

- State the consumption plainly before building. Name what runs per refresh, what it costs on each side, and which parts still cost quota, such as building or editing the page.

- Read the node list from the PROXY group on every push instead of hardcoding names. Added, removed or renamed nodes then appear on the page after the next push with their alive state.

- Include recent log lines with heartbeat noise filtered out, and keep every log the page draws from on the same retention the user set. On 2026-12-21 the user set all watchdog related logs to keep only the current day.

- Dedupe pushed snapshots on content, not on timestamp alone. A same timestamp payload with new log lines was dropped as a duplicate on 2026-12-21, leaving the page without its log section even though the data layer held the lines.

- Verify the rendered page, not only the data pull. Open or refresh the Space and confirm each section you claim exists is actually visible, including recent logs, before telling the user it is done or that they need to scroll further.

- Keep push secrets and the status URL in local 600 files and out of chat and repositories. Sync the push script and relay source to the user's backup repository when they keep one, and say that the Space itself is a display layer that can be rebuilt from those scripts.

- Give each account its own push path and its own push secret when several accounts share one page, with the relay merging them on read. One account going stale or being compromised then does not overwrite or expose the others, and the page can show each account's own freshness.

- Deliver each account's push secret as a file the user uploads to that account, not as text through a Muse Network connection. Both other accounts refused secrets sent through the connection on 2026-12-22, and the setup only completed once the user placed the files himself.

- Migrate every account when the relay domain changes, then purge the old domain from push scripts, memory and templates so a later dispatch cannot resurrect it. Grep each account for the old domain and require zero residual hits, then run one true push per account and read back healthy state, node count and GLOBAL before calling the migration done. All three accounts completed this on 2026-12-24.

- Freeze the heartbeat at push time and label it as the last push, instead of recomputing age when the page opens. An hourly push otherwise reads as expired the moment someone opens the page between pushes, which the user flagged as a false alarm on 2026-12-22.

- Label a refresh control for what it actually does. Pulling the latest hourly push from the relay is not a live check, so name it that way and never ship a manual detection button that only re-reads stored data. A real on demand check needs a command channel back to each machine, which the user weighed and shelved on 2026-12-22 in favour of hourly data in the Space.

- Keep the data channel unchanged through a redesign. When the user brings an external design he likes, adopt the layout and theme and wire it to the same relay JSON, since a pretty page over stale or missing fields is worse than the plain one it replaced.

- Diagnose a stale account section from its push history before touching the page. A lagging section on 2026-12-22 traced to that account's VM and daemon having stopped and its patrol not running, and it recovered with a manual push plus the hourly schedule resuming, with no page change needed.

- Retest and push again before reporting nodes down from a status page seen right after a VM restart. The first health check round after a restart can mark working nodes not alive and leave the page showing a whole group down, as it did on 2026-12-30 when every Taiwan node showed down while all nine nodes then tested through.

- Read an anomaly entry together with its fallback result before calling it a fault. On 2026-12-29 the status page showed a run of errors that were only the first step of the fallback. The daemon tried a permanent allow on card types that offer no such option, the server returned an internal error, and the allow once fallback then approved every card. Check the log for the fallback approval before alarming the user or changing the daemon.

## Apply audit fixes without reversing settled choices

- Check every audit or outside model suggestion against the user's settled approval choices before applying it. A suggestion that sounds safer is not automatically an improvement for this daemon, whose job is to keep approvals moving without the user.

- Keep the decision failure fallback at allow once, whatever the intended decision was. On 2026-12-29 an audit change made a failed deny stay denied, and the user reversed it the same evening and said to allow directly. This fallback covers the daemon only and does not waive the user's own confirmation for payment or irreversible deletion.

- Keep a corrupt policy file on the default policy and keep running. The same audit made the daemon abort on a corrupt policy file, and the user reversed that too and said to run on the default. Do not reintroduce either reversal from a later audit without asking the user first.

- Put any other hardening suggestion that changes who gets approved, or that stops the daemon instead of letting it run, to the user in plain words before applying it. Apply the rest of an audit normally and verify each fix.

## Accept and report

- Confirm the daemon with its own checks in order, a config check, a dry run that connects, then the resident log showing connected and subscribed to approval pushes.

- Prove approval with a real card when the user asks to test approval. A health check alone does not answer that ask, as the user corrected on 2026-12-29. Raise a request with a harmless action such as an external TCP connection, watch the log move from `pending_found` to `decided` with an approved result, and clean up any test artifact the action created. A direct muse.ai attempt returns the hard 403 and raises no request, so it cannot serve as the test.

- Report in plain words first and briefly. Say what changed, whether it affects the user's own use, and whether it is actually better, then each node state, the current fallback exit and its location, whether muse.ai returned 200, and whether both services are active. Keep mechanism and jargon for after that or for when the user asks, and translate raw English status values instead of dropping them into the report as field and value pairs. Jargon dense reports drew what is this questions on both 2026-12-29 and 2026-12-30.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Websites

- [muse-team-kit](https://github.com/he1pu/muse-team-kit) for the install manual and module layout. Read its start file before a fresh install, and verify the local copy and version before running anything from it.

## Alternatives for better results

- Test a single raw host and port with the direct network probe skill when the question is plain reachability rather than the proxy chain.

- Ask the user for a fresh node or subscription when every node is down and no standing authorization covers finding replacements, instead of scanning on your own.
