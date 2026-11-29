const SESSION_SECONDS = 30 * 24 * 60 * 60;
const PBKDF2_ITERATIONS = 260000;
const USERNAME_RE = /^[A-Za-z0-9_]{3,24}$/;

const json = (data, status = 200, headers = {}) => new Response(JSON.stringify(data), {
  status,
  headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", ...headers },
});

function cookieValue(request, name) {
  const prefix = `${name}=`;
  return (request.headers.get("Cookie") || "").split(";").map(x => x.trim()).find(x => x.startsWith(prefix))?.slice(prefix.length) || "";
}

function toHex(bytes) {
  return [...new Uint8Array(bytes)].map(value => value.toString(16).padStart(2, "0")).join("");
}

function fromHex(value) {
  return Uint8Array.from(value.match(/.{2}/g) || [], part => parseInt(part, 16));
}

async function passwordHash(password, saltHex) {
  const salt = saltHex ? fromHex(saltHex) : crypto.getRandomValues(new Uint8Array(16));
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(password), "PBKDF2", false, ["deriveBits"]);
  const bits = await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt, iterations: PBKDF2_ITERATIONS }, key, 256);
  return { salt: toHex(salt), hash: toHex(bits) };
}

async function sha256(value) {
  return toHex(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value)));
}

async function currentUser(request, env) {
  const token = cookieValue(request, "soidab_session");
  if (!token) return null;
  return env.DB.prepare(
    "SELECT users.id, users.username FROM sessions JOIN users ON users.id=sessions.user_id WHERE sessions.token_hash=? AND sessions.expires_at>?"
  ).bind(await sha256(token), Math.floor(Date.now() / 1000)).first();
}

async function makeSession(userId, env) {
  const token = toHex(crypto.getRandomValues(new Uint8Array(32)));
  const expires = Math.floor(Date.now() / 1000) + SESSION_SECONDS;
  await env.DB.prepare("DELETE FROM sessions WHERE expires_at<=?").bind(Math.floor(Date.now() / 1000)).run();
  await env.DB.prepare("INSERT INTO sessions(token_hash,user_id,expires_at) VALUES(?,?,?)")
    .bind(await sha256(token), userId, expires).run();
  return `soidab_session=${token}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=${SESSION_SECONDS}`;
}

async function readBody(request) {
  const length = Number(request.headers.get("Content-Length") || 0);
  if (length > 16384) throw new Error("Päringu sisu on liiga suur.");
  const value = await request.json();
  if (!value || typeof value !== "object" || Array.isArray(value)) throw new Error("Vigane päring.");
  return value;
}

async function handle(request, env) {
  const path = new URL(request.url).pathname;
  const method = request.method;
  if (path === "/api/health" && method === "GET") return json({ ok: true });

  if (path === "/api/me" && method === "GET") {
    const user = await currentUser(request, env);
    return user ? json({ user: { id: user.id, username: user.username } }) : json({ error: "Logi sisse." }, 401);
  }

  if (path === "/api/favorites" && method === "GET") {
    const user = await currentUser(request, env);
    if (!user) return json({ error: "Logi sisse, et näha oma lemmikuid." }, 401);
    const result = await env.DB.prepare("SELECT stop_id AS id,name,lat,lon,code,description AS 'desc' FROM favorites WHERE user_id=? ORDER BY created_at,name")
      .bind(user.id).all();
    return json({ favorites: result.results || [] });
  }

  if (path === "/api/auth/logout" && method === "POST") {
    const token = cookieValue(request, "soidab_session");
    if (token) await env.DB.prepare("DELETE FROM sessions WHERE token_hash=?").bind(await sha256(token)).run();
    return json({ ok: true }, 200, { "Set-Cookie": "soidab_session=; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=0" });
  }

  if ((path === "/api/auth/register" || path === "/api/auth/login") && method === "POST") {
    let body;
    try { body = await readBody(request); } catch (error) { return json({ error: error.message || "Vigane päring." }, 400); }
    const username = String(body.username || "").trim();
    const password = body.password;
    if (path.endsWith("register")) {
      if (!USERNAME_RE.test(username)) return json({ error: "Kasutajanimi peab olema 3–24 märki: tähed, numbrid või alakriips." }, 400);
      if (typeof password !== "string" || password.length < 8 || password.length > 128) return json({ error: "Parool peab olema 8–128 märki pikk." }, 400);
      const hashed = await passwordHash(password);
      try {
        const result = await env.DB.prepare("INSERT INTO users(username,username_key,password_salt,password_hash,created_at) VALUES(?,?,?,?,?)")
          .bind(username, username.toLowerCase(), hashed.salt, hashed.hash, Math.floor(Date.now() / 1000)).run();
        const userId = Number(result.meta.last_row_id);
        return json({ user: { id: userId, username } }, 201, { "Set-Cookie": await makeSession(userId, env) });
      } catch {
        return json({ error: "See kasutajanimi on juba kasutusel." }, 409);
      }
    }
    if (typeof password !== "string" || password.length > 128) return json({ error: "Kasutajanimi või parool on vale." }, 401);
    const user = await env.DB.prepare("SELECT id,username,password_salt,password_hash FROM users WHERE username_key=?")
      .bind(username.toLowerCase()).first();
    if (!user) return json({ error: "Kasutajanimi või parool on vale." }, 401);
    const candidate = await passwordHash(password, user.password_salt);
    const a = fromHex(candidate.hash), b = fromHex(user.password_hash);
    let diff = a.length ^ b.length;
    for (let i = 0; i < Math.min(a.length, b.length); i++) diff |= a[i] ^ b[i];
    if (diff !== 0) return json({ error: "Kasutajanimi või parool on vale." }, 401);
    return json({ user: { id: user.id, username: user.username } }, 200, { "Set-Cookie": await makeSession(user.id, env) });
  }

  if (path === "/api/favorites" && (method === "POST" || method === "DELETE")) {
    const user = await currentUser(request, env);
    if (!user) return json({ error: "Logi sisse, et lemmikpeatusi muuta." }, 401);
    let body;
    try { body = await readBody(request); } catch (error) { return json({ error: error.message || "Vigane päring." }, 400); }
    const favorite = body.favorite && typeof body.favorite === "object" ? body.favorite : {};
    const stopId = String(favorite.id || "").slice(0, 200);
    if (!stopId) return json({ error: "Peatuse ID puudub." }, 400);
    if (method === "DELETE") {
      await env.DB.prepare("DELETE FROM favorites WHERE user_id=? AND stop_id=?").bind(user.id, stopId).run();
      return json({ ok: true });
    }
    const name = String(favorite.name || "").slice(0, 200);
    const lat = Number(favorite.lat), lon = Number(favorite.lon);
    if (!name || !Number.isFinite(lat) || !Number.isFinite(lon) || lat < -90 || lat > 90 || lon < -180 || lon > 180) {
      return json({ error: "Peatuse andmed on vigased." }, 400);
    }
    await env.DB.prepare(`INSERT INTO favorites(user_id,stop_id,name,lat,lon,code,description,created_at)
      VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(user_id,stop_id) DO UPDATE SET name=excluded.name,lat=excluded.lat,lon=excluded.lon,code=excluded.code,description=excluded.description`)
      .bind(user.id, stopId, name, lat, lon, String(favorite.code || "").slice(0, 80) || null,
        String(favorite.desc || "").slice(0, 300) || null, Math.floor(Date.now() / 1000)).run();
    return json({ ok: true });
  }

  return json({ error: "Ei leitud." }, 404);
}

export async function onRequest(context) {
  try {
    return await handle(context.request, context.env);
  } catch {
    return json({ error: "Serveri või andmebaasi viga. Proovi mõne hetke pärast uuesti." }, 500);
  }
}

