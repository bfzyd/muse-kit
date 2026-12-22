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

function timingSafeEqual(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "POST" && (url.pathname === "/push" || url.pathname.startsWith("/push/"))) {
      const account = url.pathname === "/push" ? "dahao" : url.pathname.slice("/push/".length);
      const secretName = ACCOUNTS[account];
      if (!secretName || !timingSafeEqual(request.headers.get("x-push-secret") || "", env[secretName] || "")) {
        return new Response("not found", { status: 404 });
      }
      let body;
      try {
        body = await request.json();
      } catch {
        return new Response("bad json", { status: 400 });
      }
      body.account = account;
      await env.STATUS_R2.put(`status-${account}.json`, JSON.stringify(body), {
        httpMetadata: { contentType: "application/json" },
      });
      return new Response(JSON.stringify({ ok: true, account }), {
        headers: { "content-type": "application/json" },
      });
    }
    if (request.method === "GET" && url.pathname.startsWith("/status/")) {
      const token = url.pathname.slice("/status/".length);
      if (!timingSafeEqual(token, env.STATUS_TOKEN || "")) {
        return new Response("not found", { status: 404 });
      }
      const accounts = {};
      for (const account of Object.keys(ACCOUNTS)) {
        let obj = await env.STATUS_R2.get(`status-${account}.json`);
        if (!obj && account === "dahao") obj = await env.STATUS_R2.get("status.json");
        if (!obj) {
          accounts[account] = null;
          continue;
        }
        try {
          accounts[account] = JSON.parse(await obj.text());
        } catch {
          accounts[account] = null;
        }
      }
      return new Response(JSON.stringify({ accounts }), {
        headers: { "content-type": "application/json", "cache-control": "no-store" },
      });
    }
    return new Response("not found", { status: 404 });
  },
};
