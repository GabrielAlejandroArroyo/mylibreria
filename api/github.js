/** GitHub API helpers for Vercel serverless (token stays server-side). */

const DEFAULT_OWNER = "GabrielAlejandroArroyo";
const DEFAULT_REPO = "mylibreria";
const WORKFLOW_FILE = "sincronizar.yml";

function getGithubConfig() {
  const token = (process.env.GITHUB_SYNC_DISPATCH_TOKEN || "").trim();
  const owner = (process.env.GITHUB_REPO_OWNER || DEFAULT_OWNER).trim();
  const repo = (process.env.GITHUB_REPO_NAME || DEFAULT_REPO).trim();
  return { token, owner, repo, workflowFile: WORKFLOW_FILE };
}

function githubHeaders(token) {
  return {
    Authorization: `Bearer ${token}`,
    Accept: "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
  };
}

async function githubRepoFetch(config, path, options = {}) {
  const url = `https://api.github.com/repos/${config.owner}/${config.repo}${path}`;
  return fetch(url, {
    ...options,
    headers: {
      ...githubHeaders(config.token),
      ...(options.headers || {}),
    },
  });
}

function jsonError(res, status, error, detail) {
  return res.status(status).json({ ok: false, error, detail });
}

module.exports = {
  WORKFLOW_FILE,
  getGithubConfig,
  githubRepoFetch,
  jsonError,
};