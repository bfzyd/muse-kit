// status relay (multi-account): POST /push/<account> (per-account secret
// header) stores JSON in R2 as status-<account>.json; legacy POST /push
// is the dahao account. GET /status/<token> returns all accounts combined:
// { accounts: { dahao: {...}|null, fushou: {...}|null, zhixing: {...}|null } }
// Everything else 404.
const ACCOUNTS = {
  dahao: "PUSH_SECRET",
  fushou: "PUSH_SECRET_FUSHOU",
  zhixing: "PUSH_SECRET_ZHIXING",
};

const CORS = {
  "access-control-allow-origin": "*",
  "access-control-allow-methods": "GET, OPTIONS",
  "access-control-allow-headers": "content-type",
};

function parseCheckedAt(value) {
  // Idempotent: accept "YYYY-MM-DD HH:mm:ss" (legacy, +08:00), ISO with
  // offset, and ISO with Z without mangling an existing timezone.
  let s = String(value || "").trim().replace(" ", "T");
  if (!s) return NaN;
  if (!/(?:Z|[+-]\d{2}:?\d{2})$/.test(s)) s += "+08:00";
  return Date.parse(s);
}

function timingSafeEqual(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "OPTIONS" && url.pathname.startsWith("/status/")) {
      return new Response(null, { status: 204, headers: CORS });
    }
    if (request.method === "POST" && (url.pathname === "/push" || url.pathname.startsWith("/push/"))) {
      const account = url.pathname === "/push" ? "dahao" : url.pathname.slice("/push/".length);
      const secretName = Object.hasOwn(ACCOUNTS, account) ? ACCOUNTS[account] : null;
      const expected = secretName ? env[secretName] : null;
      if (!expected || !timingSafeEqual(request.headers.get("x-push-secret") || "", expected)) {
        return new Response("not found", { status: 404 });
      }
      const clen = Number(request.headers.get("content-length") || 0);
      if (clen > 262144) return new Response("too large", { status: 413 });
      let body;
      try {
        const text = await request.text();
        if (new TextEncoder().encode(text).byteLength > 262144) {
          return new Response("too large", { status: 413 });
        }
        body = JSON.parse(text);
      } catch {
        return new Response("bad json", { status: 400 });
      }
      if (!body || typeof body !== "object" || Array.isArray(body)
          || typeof body.checked_at !== "string" || typeof body.healthy !== "boolean") {
        return new Response("bad json", { status: 400 });
      }
      body.account = account;
      body.received_at = new Date().toISOString();
      await env.STATUS_R2.put(`status-${account}.json`, JSON.stringify(body), {
        httpMetadata: { contentType: "application/json" },
      });
      // Ring history (last 48 pushes) for the trend chart / history list.
      try {
        const histKey = `history-${account}.json`;
        const prev = await env.STATUS_R2.get(histKey);
        let history = [];
        if (prev) {
          const parsed = JSON.parse(await prev.text());
          if (Array.isArray(parsed)) history = parsed;
        }
        const selected = Array.isArray(body.nodes)
          ? body.nodes.find((n) => n && n.name === body.proxy_now) : null;
        history.push({
          checked_at: body.checked_at,
          received_at: body.received_at,
          healthy: body.healthy,
          proxy_now: body.proxy_now || null,
          delay_ms: selected && typeof selected.delay_ms === "number" ? selected.delay_ms : null,
          probe_ms: body.muse_probe && typeof body.muse_probe.ms === "number"
            ? body.muse_probe.ms : null,
          pending_count: typeof body.pending_count === "number" ? body.pending_count : null,
        });
        await env.STATUS_R2.put(histKey, JSON.stringify(history.slice(-48)), {
          httpMetadata: { contentType: "application/json" },
        });
      } catch {
        // History is best-effort; the latest-status write above already landed.
      }
      return new Response(JSON.stringify({ ok: true, account }), {
        headers: { "content-type": "application/json" },
      });
    }
    if (request.method === "GET" && url.pathname.startsWith("/status/")) {
      const token = url.pathname.slice("/status/".length);
      if (!env.STATUS_TOKEN || !timingSafeEqual(token, env.STATUS_TOKEN)) {
        return new Response("not found", { status: 404 });
      }
      const accounts = {};
      const history = {};
      for (const account of Object.keys(ACCOUNTS)) {
        try {
          const histObj = await env.STATUS_R2.get(`history-${account}.json`);
          const parsedHist = histObj ? JSON.parse(await histObj.text()) : [];
          history[account] = Array.isArray(parsedHist) ? parsedHist : [];
        } catch {
          history[account] = [];
        }
        let obj = await env.STATUS_R2.get(`status-${account}.json`);
        let legacy = false;
        if (!obj && account === "dahao") { obj = await env.STATUS_R2.get("status.json"); legacy = !!obj; }
        if (!obj) {
          accounts[account] = null;
          continue;
        }
        try {
          const parsed = JSON.parse(await obj.text());
          // Legacy key must not present stale state as current.
          const ts = legacy ? parseCheckedAt(parsed.checked_at) : NaN;
          accounts[account] = legacy && !(ts > Date.now() - 2 * 3600 * 1000) ? null : parsed;
        } catch {
          accounts[account] = null;
        }
      }
      return new Response(JSON.stringify({ accounts, history }), {
        headers: { "content-type": "application/json", "cache-control": "no-store", ...CORS },
      });
    }
    return new Response("not found", { status: 404 });
  },
};
