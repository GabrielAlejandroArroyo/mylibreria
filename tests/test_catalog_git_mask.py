from __future__ import annotations

from catalog_git_mask import enable_local_catalog_mask, is_ci


def test_enable_skip_worktree_skipped_on_ci(monkeypatch) -> None:
    monkeypatch.setenv("CI", "true")
    assert is_ci() is True
    enable_local_catalog_mask()  # no-op, must not call git


def test_is_ci_false_locally(monkeypatch) -> None:
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    assert is_ci() is False