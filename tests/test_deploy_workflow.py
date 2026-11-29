from __future__ import annotations

from pathlib import Path


def test_deploy_workflow_exists_and_uses_vercel() -> None:
    path = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "deploy.yml"
    text = path.read_text(encoding="utf-8")
    assert "vercel build" in text
    assert "vercel deploy --prebuilt" in text
    assert "VERCEL_TOKEN" in text
    assert "branches: [main]" in text


def test_vercel_json_disables_git_integration() -> None:
    raw = (Path(__file__).resolve().parents[1] / "vercel.json").read_text(encoding="utf-8")
    assert '"deploymentEnabled": false' in raw