const { getGithubConfig, githubRepoFetch, jsonError, WORKFLOW_FILE } = require("./github");

function inferFailureHint(steps) {
  const byName = (name) => (steps || []).find((step) => step.name === name);
  const syncStep = byName("Sincronizar biblioteca Suno");
  const warnStep = byName("Aviso sin sesión Suno");
  if (syncStep?.conclusion === "failure") {
    return {
      failure_hint: "suno_cookie_expired",
      user_message:
        "La sesión Suno en GitHub expiró. En la web: Conectar Suno → pegá __client de auth.suno.com, o desde PC: .\\scripts\\push_suno_cookie_to_github.ps1.",
    };
  }
  if (warnStep?.conclusion === "success" && syncStep?.conclusion === "skipped") {
    return {
      failure_hint: "suno_cookie_missing",
      user_message:
        "Falta SUNO_COOKIE. En Vercel: Conectar Suno y subí la sesión; en PC: .\\scripts\\push_suno_cookie_to_github.ps1.",
    };
  }
  return {
    failure_hint: "workflow_failed",
    user_message: "La sync falló en GitHub. Revisá la pestaña Actions del repo.",
  };
}

async function failureDetails(config, runId) {
  const jobsRes = await githubRepoFetch(config, `/actions/runs/${runId}/jobs`);
  if (!jobsRes.ok) {
    return inferFailureHint([]);
  }
  const jobsData = await jobsRes.json();
  const steps = jobsData.jobs?.[0]?.steps || [];
  return inferFailureHint(steps);
}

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

  const payload = {
    ok: true,
    found: true,
    status: run.status,
    conclusion: run.conclusion,
    html_url: run.html_url,
    created_at: run.created_at,
    updated_at: run.updated_at,
    run_id: run.id,
  };

  if (run.status === "completed" && run.conclusion === "failure") {
    const hint = await failureDetails(config, run.id);
    Object.assign(payload, hint);
  }

  return res.status(200).json(payload);
};