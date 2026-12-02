// İkimize Ait · notification sender (Supabase Edge Function)
//
// The page calls this with the signed-in person's own token and one of two actions:
//   {action:"key"}              → the public key a device needs to subscribe
//   {action:"notify", kind}     → tell the partner's devices that something happened
// The database scheduler calls it with its own secret:
//   {action:"remind"}   evening: whoever has not finished today's page
//   {action:"special"}  morning: anniversaries and every hundredth day together
//   {action:"sweep"}    night: remove stored pictures no record points at any more
//   {action:"selftest"} on demand: can this function write, read and remove a stored file?
// The words of a notification are chosen by the database (ia_push_plan), never by
// the caller, and each kind goes out at most once per person per day.
// Sending follows the Web Push standards: RFC 8291 (encryption) and RFC 8292 (VAPID).

const SUPABASE_URL = Deno.env.get("SUPABASE_URL");
const SERVICE_KEY = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
const CONTACT = Deno.env.get("IA_CONTACT") || "mailto:can.muhammed012@gmail.com";

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-client-info",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const reply = (status, body) =>
  new Response(JSON.stringify(body), { status, headers: { ...cors, "Content-Type": "application/json" } });

const encoder = new TextEncoder();
const toB64url = (bytes) => btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const fromB64url = (text) => Uint8Array.from(atob(text.replace(/-/g, "+").replace(/_/g, "/").replace(/=+$/, "")), (c) => c.charCodeAt(0));
const concat = (...parts) => {
  const out = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
  let at = 0;
  for (const p of parts) { out.set(p, at); at += p.length; }
  return out;
};

async function admin(fn, args = {}) {
  const response = await fetch(`${SUPABASE_URL}/rest/v1/rpc/${fn}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", apikey: SERVICE_KEY, Authorization: `Bearer ${SERVICE_KEY}` },
    body: JSON.stringify(args),
  });
  if (!response.ok) throw new Error(`${fn} ${response.status}`);
  const text = await response.text();
  return text ? JSON.parse(text) : null;
}

// The file storage service, with this function's own (server) key.
function storage(method, path, body, type) {
  return fetch(`${SUPABASE_URL}/storage/v1/object/ia-media${path}`, {
    method,
    headers: { apikey: SERVICE_KEY, Authorization: `Bearer ${SERVICE_KEY}`, ...(type ? { "Content-Type": type } : {}) },
    body,
  });
}

// The sender's own key pair is made on first use and kept in the database.
let cachedKeys = null;
async function vapidKeys() {
  if (cachedKeys) return cachedKeys;
  let keys = await admin("ia_vapid");
  if (!keys) {
    const pair = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
    const publicKey = toB64url(await crypto.subtle.exportKey("raw", pair.publicKey));
    const privateKey = await crypto.subtle.exportKey("jwk", pair.privateKey);
    keys = await admin("ia_vapid", { p_public: publicKey, p_private: privateKey });
  }
  cachedKeys = keys;
  return keys;
}

// RFC 8292: a short-lived signed statement of who is sending, bound to the push service.
async function vapidHeader(endpoint, keys, now = Date.now()) {
  const header = toB64url(encoder.encode(JSON.stringify({ typ: "JWT", alg: "ES256" })));
  const claims = toB64url(encoder.encode(JSON.stringify({
    aud: new URL(endpoint).origin,
    exp: Math.floor(now / 1000) + 12 * 3600,
    sub: CONTACT,
  })));
  const key = await crypto.subtle.importKey("jwk", keys.private, { name: "ECDSA", namedCurve: "P-256" }, false, ["sign"]);
  const signature = await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, key, encoder.encode(`${header}.${claims}`));
  return `vapid t=${header}.${claims}.${toB64url(signature)}, k=${keys.public}`;
}

async function hkdf(salt, ikm, info, length) {
  const key = await crypto.subtle.importKey("raw", ikm, "HKDF", false, ["deriveBits"]);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: "HKDF", hash: "SHA-256", salt, info }, key, length * 8));
}

// RFC 8291: encrypt one message so that only the subscribed device can read it.
// `fixed` lets a test supply the salt and sender key of the RFC's worked example.
async function encrypt(plaintext, p256dh, auth, fixed = {}) {
  const receiverPublic = fromB64url(p256dh);
  const authSecret = fromB64url(auth);
  const sender = fixed.keys || await crypto.subtle.generateKey({ name: "ECDH", namedCurve: "P-256" }, true, ["deriveBits"]);
  const senderPublic = new Uint8Array(await crypto.subtle.exportKey("raw", sender.publicKey));
  const receiverKey = await crypto.subtle.importKey("raw", receiverPublic, { name: "ECDH", namedCurve: "P-256" }, false, []);
  const shared = new Uint8Array(await crypto.subtle.deriveBits({ name: "ECDH", public: receiverKey }, sender.privateKey, 256));
  const ikm = await hkdf(authSecret, shared, concat(encoder.encode("WebPush: info\0"), receiverPublic, senderPublic), 32);
  const salt = fixed.salt || crypto.getRandomValues(new Uint8Array(16));
  const contentKey = await hkdf(salt, ikm, encoder.encode("Content-Encoding: aes128gcm\0"), 16);
  const nonce = await hkdf(salt, ikm, encoder.encode("Content-Encoding: nonce\0"), 12);
  const aes = await crypto.subtle.importKey("raw", contentKey, "AES-GCM", false, ["encrypt"]);
  const sealed = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv: nonce }, aes, concat(plaintext, new Uint8Array([2]))));
  const recordSize = new Uint8Array([0, 0, 16, 0]); // 4096
  return concat(salt, recordSize, new Uint8Array([senderPublic.length]), senderPublic, sealed);
}

async function deliver(target, message, keys) {
  const body = await encrypt(encoder.encode(JSON.stringify(message)), target.p256dh, target.auth);
  const response = await fetch(target.endpoint, {
    method: "POST",
    headers: {
      Authorization: await vapidHeader(target.endpoint, keys),
      "Content-Encoding": "aes128gcm",
      "Content-Type": "application/octet-stream",
      TTL: "86400",
      Urgency: "normal",
    },
    body,
  });
  // the device unsubscribed or the app was removed: forget it
  if (response.status === 404 || response.status === 410) await admin("ia_push_drop", { p_endpoint: target.endpoint });
  return response.status;
}

async function handler(request) {
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });
  if (request.method !== "POST") return reply(405, { error: "method" });
  try {
    const input = await request.json().catch(() => ({}));
    // a yes/no readiness check that reveals nothing: can this function reach its database?
    if (input.action === "health") {
      try { await admin("ia_vapid"); return reply(200, { ok: true }); } catch { return reply(200, { ok: false }); }
    }
    // the rounds started by the database scheduler, which proves itself with its own secret
    const scheduled = ["remind", "special", "sweep", "selftest"].includes(input.action);
    if (scheduled && (typeof input.secret !== "string" || !(await admin("ia_cron_ok", { p_secret: input.secret })))) return reply(401, { error: "auth" });
    if (input.action === "sweep") {
      const names = await admin("ia_store_orphans");
      if (!names.length) return reply(200, { removed: 0 });
      const response = await storage("DELETE", "", JSON.stringify({ prefixes: names }), "application/json");
      return reply(200, { removed: response.ok ? names.length : 0, status: response.status });
    }
    if (input.action === "selftest") {
      // a one-pixel picture goes in, is read back and removed again
      const name = `_selftest/${crypto.randomUUID()}.png`;
      const pixel = Uint8Array.from(atob("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="), (c) => c.charCodeAt(0));
      const put = await storage("POST", "/" + name, pixel, "image/png");
      const get = await storage("GET", "/" + name);
      const same = get.ok && (await get.arrayBuffer()).byteLength === pixel.length;
      const gone = await storage("DELETE", "", JSON.stringify({ prefixes: [name] }), "application/json");
      const after = await storage("GET", "/" + name);
      return reply(200, { put: put.status, get: get.status, same, removed: gone.status, after: after.status });
    }
    if (input.action === "remind" || input.action === "special") {
      const keys = await vapidKeys();
      const plans = await admin(input.action === "remind" ? "ia_remind_plan" : "ia_special_plan");
      let sent = 0;
      for (const plan of plans) {
        const message = { title: plan.title, body: plan.body, tag: plan.tag };
        const results = await Promise.allSettled(plan.targets.map((target) => deliver(target, message, keys)));
        sent += results.filter((r) => r.status === "fulfilled" && r.value >= 200 && r.value < 300).length;
      }
      return reply(200, { sent, people: plans.length });
    }
    const token = (request.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
    const who = await fetch(`${SUPABASE_URL}/auth/v1/user`, { headers: { apikey: SERVICE_KEY, Authorization: `Bearer ${token}` } });
    if (!who.ok) return reply(401, { error: "auth" });
    const user = await who.json();
    const keys = await vapidKeys();
    if (input.action === "key") return reply(200, { publicKey: keys.public });
    if (input.action !== "notify" || typeof input.kind !== "string") return reply(400, { error: "action" });
    const plan = await admin("ia_push_plan", { p_user: user.id, p_kind: input.kind });
    if (!plan.send) return reply(200, { sent: 0, why: plan.why });
    const message = { title: plan.title, body: plan.body, tag: plan.tag };
    const results = await Promise.allSettled(plan.targets.map((target) => deliver(target, message, keys)));
    const sent = results.filter((r) => r.status === "fulfilled" && r.value >= 200 && r.value < 300).length;
    return reply(200, { sent, devices: plan.targets.length, statuses: results.map((r) => r.status === "fulfilled" ? r.value : 0) });
  } catch (error) {
    console.error(error);
    return reply(500, { error: "server" });
  }
}

Deno.serve(handler);
