/** Normalización y validación Clerk (Vercel serverless). */

const CLERK_BASE = "https://auth.suno.com";
const CLERK_JS = "5.117.0";

function sanitizeCookieRaw(raw) {
  let token = String(raw || "").trim().replace(/^\uFEFF/, "");
  token = token.replace(/\r/g, "").replace(/\n/g, "").trim();
  token = token.replace(/^["']|["']$/g, "");
  while (token.toUpperCase().startsWith("SUNO_COOKIE=")) {
    const idx = token.indexOf("=");
    token = idx >= 0 ? token.slice(idx + 1).trim() : "";
  }
  return token;
}

function normalizeCookie(raw) {
  const token = sanitizeCookieRaw(raw);
  if (!token) return "";
  if (token.includes(";") && token.includes("__client=")) {
    return token
      .split(";")
      .map((part) => part.trim())
      .filter((part) => part && part.includes("="))
      .join("; ");
  }
  if (token.includes("__client=")) {
    for (const part of token.split(";")) {
      const piece = part.trim();
      if (piece.startsWith("__client=")) return piece;
    }
  }
  if (token.startsWith("eyJ") || token.startsWith("__client=")) {
    return token.startsWith("__client=") ? token : `__client=${token}`;
  }
  return token;
}

function isUatOnly(raw) {
  const token = sanitizeCookieRaw(raw);
  if (!token) return false;
  if (/__client=eyj/i.test(token)) return false;
  const lower = token.toLowerCase();
  if (lower.includes("__client_uat") && !lower.includes("__client=eyj")) return true;
  return false;
}

async function validateClerkSession(cookieHeader) {
  const url = `${CLERK_BASE}/v1/client?_clerk_js_version=${CLERK_JS}`;
  const response = await fetch(url, {
    headers: {
      Cookie: cookieHeader,
      Origin: "https://suno.com",
      Referer: "https://suno.com/",
      "User-Agent":
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    },
  });
  if (!response.ok) {
    const text = (await response.text()).slice(0, 200);
    throw new Error(`clerk_http_${response.status}: ${text}`);
  }
  const data = await response.json();
  const sessions = data?.response?.sessions || [];
  const lastActive = String(data?.response?.last_active_session_id || "");
  if (!lastActive && sessions.length === 0) {
    return { ok: false, error: "no_active_session" };
  }
  if (!lastActive) {
    return { ok: false, error: "no_active_session_id" };
  }
  const active = sessions.find((s) => s.id === lastActive);
  const userId = active?.user?.id ? String(active.user.id) : "";
  return { ok: true, session_id: lastActive.slice(0, 12), user_id: userId.slice(0, 12) };
}

module.exports = {
  normalizeCookie,
  sanitizeCookieRaw,
  isUatOnly,
  validateClerkSession,
};