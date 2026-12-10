// API for saved models and decisions. Pages are static assets.
// Secrets (set in the Cloudflare dashboard): APP_PASSWORD, SUPABASE_SECRET_KEY.

const json = (body, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });

const TABLES = { models: "bml_models", decisions: "bml_decisions" };

async function sameText(a, b) {
  const hash = (t) => crypto.subtle.digest("SHA-256", new TextEncoder().encode(t));
  const [x, y] = await Promise.all([hash(a), hash(b)]);
  return crypto.subtle.timingSafeEqual(x, y);
}

function supabase(env, path, init = {}) {
  const key = env.SUPABASE_SECRET_KEY;
  const headers = { apikey: key, "content-type": "application/json", ...init.headers };
  if (key.startsWith("eyJ")) headers.authorization = `Bearer ${key}`;
  return fetch(`${env.SUPABASE_URL}/rest/v1/${path}`, { ...init, headers });
}

async function readAll(env, table) {
  const res = await supabase(env, `${table}?select=data`);
  if (!res.ok) throw new Error(`Supabase ${res.status}`);
  return (await res.json()).map((row) => row.data);
}

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);
    if (!pathname.startsWith("/api/")) return env.ASSETS.fetch(request);

    const storage = Boolean(env.SUPABASE_SECRET_KEY);
    const password = Boolean(env.APP_PASSWORD);
    const given = request.headers.get("x-app-password");
    let owner = false;
    if (given && password) {
      const ip = request.headers.get("cf-connecting-ip") || "unknown";
      owner = await sameText(decodeURIComponent(given), env.APP_PASSWORD);
      if (!owner) {
        const { success } = await env.LOGIN.limit({ key: ip });
        return json({ error: success ? "Wrong password" : "Too many attempts. Wait a minute." }, success ? 401 : 429);
      }
    }

    try {
      if (pathname === "/api/state" && request.method === "GET") {
        let models = [], decisions = [], error = "";
        if (storage) {
          try {
            models = await readAll(env, TABLES.models);
            if (owner) decisions = await readAll(env, TABLES.decisions);
          } catch (e) {
            error = e.message;
          }
        }
        if (!owner) models = models.filter((m) => m.layer === "public");
        return json({ owner, storage, password, error, models, decisions });
      }

      const kind = pathname.slice("/api/".length);
      if (request.method === "POST" && Object.hasOwn(TABLES, kind)) {
        if (!owner) return json({ error: "Sign in to save." }, 401);
        if (!storage) return json({ error: "Storage is not set up yet." }, 503);
        const text = await request.text();
        if (text.length > 50000) return json({ error: "Entry is too large." }, 413);
        const item = JSON.parse(text);
        if (!item || typeof item.id !== "string" || !item.id) return json({ error: "Missing id." }, 400);
        const res = await supabase(env, TABLES[kind], {
          method: "POST",
          headers: { prefer: "resolution=merge-duplicates" },
          body: JSON.stringify({ id: item.id, data: item }),
        });
        if (!res.ok) return json({ error: `Could not save (Supabase ${res.status}).` }, 502);
        return json({ ok: true });
      }
      return json({ error: "Not found" }, 404);
    } catch (e) {
      console.error(e);
      return json({ error: "Something went wrong." }, 500);
    }
  },
};
