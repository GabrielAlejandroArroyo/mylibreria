const { getGithubConfig, githubRepoFetch, jsonError, WORKFLOW_FILE } = require("./github");

/**
 * GET ?since=ISO — estado del run de sync disparado desde la web.
 */
module.exports = async function handler(req, res) {
  if (req.method !== "GET") {
    return jsonError(res, 405, "method_not_allowed", "Usá GET");
  }

  const config = getGithubConfig();
  if (!config.token) {
    return jsonError(res, 503, "sync_not_configured", "Falta GITHUB_SYNC_DISPATCH_TOKEN en Vercel.");
  }

  const since = String(req.query?.since || "").trim();
  const createdFilter = since ? `&created=${encodeURIComponent(`>=${since}`)}` : "";
  const path = `/actions/workflows/${WORKFLOW_FILE}/runs?event=workflow_dispatch&per_page=10${createdFilter}`;

  const runsRes = await githubRepoFetch(config, path);
  if (!runsRes.ok) {
    const text = await runsRes.text();
    return jsonError(res, runsRes.status, "status_failed", text.slice(0, 280));
  }

  const data = await runsRes.json();
  const runs = data.workflow_runs || [];
  const run = runs[0];

  if (!run) {
    return res.status(200).json({
      ok: true,
      found: false,
      status: "pending",
      conclusion: null,
    });
  }

  return res.status(200).json({
    ok: true,
    found: true,
    status: run.status,
    conclusion: run.conclusion,
    html_url: run.html_url,
    created_at: run.created_at,
    updated_at: run.updated_at,
  });
};