// status relay: POST /push (secret header) stores JSON in R2;
// GET /status/<token> returns it. Everything else 404.
function timingSafeEqual(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "POST" && url.pathname === "/push") {
      if (!timingSafeEqual(request.headers.get("x-push-secret") || "", env.PUSH_SECRET || "")) {
        return new Response("not found", { status: 404 });
      }
      let body;
      try {
        body = await request.json();
      } catch {
        return new Response("bad json", { status: 400 });
      }
      await env.STATUS_R2.put("status.json", JSON.stringify(body), {
        httpMetadata: { contentType: "application/json" },
      });
      return new Response(JSON.stringify({ ok: true }), {
        headers: { "content-type": "application/json" },
      });
    }
    if (request.method === "GET" && url.pathname.startsWith("/status/")) {
      const token = url.pathname.slice("/status/".length);
      if (!timingSafeEqual(token, env.STATUS_TOKEN || "")) {
        return new Response("not found", { status: 404 });
      }
      const obj = await env.STATUS_R2.get("status.json");
      if (!obj) return new Response("{}", { headers: { "content-type": "application/json" } });
      return new Response(obj.body, {
        headers: { "content-type": "application/json", "cache-control": "no-store" },
      });
    }
    return new Response("not found", { status: 404 });
  },
};
