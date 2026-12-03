const { getGithubConfig, jsonError } = require("./github");

/**
 * GET — indica si hace falta PIN o token en Vercel (sin exponer valores).
 */
module.exports = async function handler(req, res) {
  if (req.method !== "GET") {
    return jsonError(res, 405, "method_not_allowed", "Usá GET");
  }
  const config = getGithubConfig();
  const pinRequired = Boolean((process.env.SUNO_COOKIE_UPLOAD_PIN || "").trim());
  return res.status(200).json({
    ok: true,
    dispatch_configured: Boolean(config.token),
    pin_required: pinRequired,
    upload_configured: Boolean(config.token),
  });
};