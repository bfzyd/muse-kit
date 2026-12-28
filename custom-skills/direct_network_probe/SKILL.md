# Direct Network Probe

## Batch the targets first

- Collect the small set of hosts and ports the user named for this test before running anything, and probe them in one `muse.exec` run. Each new destination can raise its own approval card, so one batched run pops the cards together instead of interrupting the user address by address.

- Keep proxy node testing out of that batching. When checking node alive state or scanning candidate nodes, test one node at a time and wait for its result, as the user directed on 2026-12-20, since bulk node tests flood them with approval cards.

- Expect the Direct network protocols setting to gate the probe. Each protocol row is Deny or Ask with no global Allow, and the approval card can remember one address for next time. External DNS on Ask is the exception and raises no per lookup card.

- Probe only the host and port the user gave for testing. Leave node credentials, subscription links and the rest of a node config out of the command and the report.

## Probe TCP and UDP correctly

- Call `connect()` on the UDP socket before sending, then `send()` and `recv()` on that connected socket. An unconnected `sendto()` was observed on 2026-12-18 to fail in the sandbox with Operation not permitted even when UDP was allowed, which reads exactly like UDP being switched off.

- Send a payload the target protocol actually answers, such as a DNS query to a resolver or a STUN binding request to a STUN server. Most UDP services drop input they do not understand.

- Keep the whole batch in one script shaped like this, with the real targets filled in. It resolves the target (first getaddrinfo result, IPv4 or IPv6), uses a short timeout, and records the result and elapsed time per target:

```python
import socket, time

def tcp(host, port, timeout=5):
    start = time.time()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return f"tcp {host}:{port} connected in {time.time()-start:.2f}s"
    except OSError as e:
        return f"tcp {host}:{port} {type(e).__name__} errno={e.errno} after {time.time()-start:.2f}s"

def udp(host, port, payload, timeout=5):
    start = time.time()
    try:
        family, _, _, _, sockaddr = socket.getaddrinfo(host, port, type=socket.SOCK_DGRAM)[0]
    except OSError as e:
        return f"udp {host}:{port} resolve {type(e).__name__} errno={e.errno}"
    s = socket.socket(family, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    try:
        s.connect(sockaddr)
        s.send(payload)
        data = s.recv(2048)
        return f"udp {host}:{port} replied {len(data)} bytes in {time.time()-start:.2f}s"
    except OSError as e:
        return f"udp {host}:{port} {type(e).__name__} errno={e.errno} after {time.time()-start:.2f}s"
    finally:
        s.close()
```

## Read the result before concluding

- Treat Operation not permitted or a turned off message as the permission setting saying no, not as the target being dead. Ask the user to switch that protocol row to Ask under Settings, Permissions, Direct network protocols, then rerun once.

- Treat a timeout as inconclusive, since filtering, a silent drop and a dead host all look the same. A connection refused can mean nothing listens on that port, and a Deny row also refuses quietly, so read it together with whether an approval card appeared.

- Treat a UDP reply as proof the path works. A connected UDP socket can also surface an ICMP port unreachable as ConnectionRefusedError on `recv()`, which at least proves the host answered.

- Cross check a surprising failure against a known good target with the same method before declaring a protocol disabled or a target dead.

- Avoid judging UDP by NTP on port 123. It timed out repeatedly on 2026-12-18 while DNS and STUN over UDP worked that day, so that port appears filtered on its own. Note plain UDP port 53 to some resolvers timed out on 2026-12-20 (see muse_auto_approve_mihomo) — UDP reachability is target/date dependent, retest before concluding.

- Report one short line per target with the verified result, and label timeouts and UDP silence as inconclusive rather than dead.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Add a protocol handshake after a TCP connect, such as reading a banner or starting TLS, when the question is whether the right service answers rather than whether the port opens.

- Ask the user to test from their own device when the sandbox route itself is in doubt, since a reachable result here says nothing about their local network or client.
