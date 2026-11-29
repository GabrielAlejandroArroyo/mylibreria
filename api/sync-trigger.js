const { getGithubConfig, githubRepoFetch, jsonError, WORKFLOW_FILE } = require("./github");

/**
 * POST — dispara workflow_dispatch de Sincronizar Suno (cookie solo en GitHub Actions).
 */
module.exports = async function handler(req, res) {
  if (req.method !== "POST") {
    return jsonError(res, 405, "method_not_allowed", "Usá POST");
  }

  const config = getGithubConfig();
  if (!config.token) {
    return jsonError(
      res,
      503,
      "sync_not_configured",
      "Configurá GITHUB_SYNC_DISPATCH_TOKEN en Vercel (PAT con permiso actions:write).",
    );
  }

  const busy = await githubRepoFetch(
    config,
    `/actions/workflows/${WORKFLOW_FILE}/runs?status=in_progress&per_page=1`,
  );
  if (busy.ok) {
    const payload = await busy.json();
    if ((payload.total_count || 0) > 0) {
      const run = payload.workflow_runs?.[0];
      return res.status(429).json({
        ok: false,
        error: "sync_in_progress",
        detail: "Ya hay una sincronización en curso en GitHub.",
        html_url: run?.html_url || "",
      });
    }
  }

  const since = new Date().toISOString();
  const dispatch = await githubRepoFetch(
    config,
    `/actions/workflows/${WORKFLOW_FILE}/dispatches`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ref: "main",
        inputs: { skip_sync: "false" },
      }),
    },
  );

  if (dispatch.status === 204) {
    return res.status(200).json({ ok: true, since, message: "dispatch_ok" });
  }

  const text = await dispatch.text();
  return jsonError(
    res,
    dispatch.status || 502,
    "dispatch_failed",
    text.slice(0, 280) || `HTTP ${dispatch.status}`,
  );
};