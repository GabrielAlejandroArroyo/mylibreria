const { getGithubConfig, githubRepoFetch, jsonError } = require("./github");
const { normalizeCookie, isUatOnly, validateClerkSession } = require("./suno-cookie-lib");

function readBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    req.on("data", (chunk) => chunks.push(chunk));
    req.on("end", () => {
      try {
        const raw = Buffer.concat(chunks).toString("utf8") || "{}";
        resolve(JSON.parse(raw));
      } catch (exc) {
        reject(exc);
      }
    });
    req.on("error", reject);
  });
}

function checkUploadPin(req) {
  const expected = (process.env.SUNO_COOKIE_UPLOAD_PIN || "").trim();
  if (!expected) return true;
  const provided = String(req.headers["x-suno-upload-pin"] || "").trim();
  return provided.length > 0 && provided === expected;
}

async function putGithubSecret(config, secretValue) {
  const keyRes = await githubRepoFetch(config, "/actions/secrets/public-key");
  if (!keyRes.ok) {
    const text = await keyRes.text();
    return { ok: false, status: keyRes.status, detail: text.slice(0, 280) };
  }
  const keyData = await keyRes.json();
  let sodium;
  try {
    sodium = require("tweetsodium");
  } catch {
    return { ok: false, status: 500, detail: "tweetsodium no instalado en el deploy" };
  }
  const messageBytes = Buffer.from(secretValue);
  const keyBytes = Buffer.from(keyData.key, "base64");
  const encryptedBytes = sodium(messageBytes, keyBytes);
  const encrypted = Buffer.from(encryptedBytes).toString("base64");

  const putRes = await githubRepoFetch(config, "/actions/secrets/SUNO_COOKIE", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      encrypted_value: encrypted,
      key_id: keyData.key_id,
    }),
  });
  if (putRes.status === 204 || putRes.status === 201) {
    return { ok: true };
  }
  const text = await putRes.text();
  return { ok: false, status: putRes.status, detail: text.slice(0, 280) };
}

/**
 * POST { cookie } — valida sesión Clerk y sube SUNO_COOKIE a GitHub Actions.
 */
module.exports = async function handler(req, res) {
  if (req.method !== "POST") {
    return jsonError(res, 405, "method_not_allowed", "Usá POST");
  }

  if (!checkUploadPin(req)) {
    return jsonError(res, 401, "upload_pin_required", "Clave de subida incorrecta o ausente.");
  }

  const config = getGithubConfig();
  if (!config.token) {
    return jsonError(
      res,
      503,
      "upload_not_configured",
      "Configurá GITHUB_SYNC_DISPATCH_TOKEN en Vercel (PAT con actions:write y secrets:write).",
    );
  }

  let body;
  try {
    body = await readBody(req);
  } catch {
    return jsonError(res, 400, "invalid_json", "El cuerpo debe ser JSON { cookie }.");
  }

  const raw = String(body.cookie || "").trim();
  if (!raw) {
    return jsonError(res, 400, "missing_cookie", "Falta cookie.");
  }
  if (isUatOnly(raw)) {
    return jsonError(
      res,
      400,
      "uat_not_session",
      "__client_uat no es la sesión. En F12 elegí auth.suno.com y copiá __client (eyJ…).",
    );
  }

  const normalized = normalizeCookie(raw);
  if (!normalized.includes("__client=") || normalized.length < 40) {
    return jsonError(
      res,
      400,
      "invalid_format",
      "Formato inválido: necesitás __client=eyJ… desde auth.suno.com.",
    );
  }

  let clerk;
  try {
    clerk = await validateClerkSession(normalized);
  } catch (exc) {
    return jsonError(res, 502, "clerk_unreachable", String(exc.message || exc).slice(0, 200));
  }
  if (!clerk.ok) {
    return jsonError(
      res,
      400,
      clerk.error || "invalid_session",
      "La cookie no abre sesión en Suno. Logueate con Gmail y copiá de nuevo.",
    );
  }

  const uploaded = await putGithubSecret(config, normalized);
  if (!uploaded.ok) {
    const code = uploaded.status === 403 ? "github_forbidden" : "github_upload_failed";
    const hint =
      uploaded.status === 403
        ? "El PAT necesita permiso secrets:write en el repo."
        : uploaded.detail || "No se pudo subir el secret.";
    return jsonError(res, uploaded.status || 502, code, hint);
  }

  return res.status(200).json({
    ok: true,
    message: "secret_updated",
    session_id: clerk.session_id,
    user_id: clerk.user_id,
  });
};