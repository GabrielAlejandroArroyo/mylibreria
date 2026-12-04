"""Keep local Suno sync off git status; publishing stays in GitHub Actions."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

CATALOG_GIT_PATHS = (
    "catalogo.json",
    "catalogo.csv",
    "suno_library.json",
    "sync_estado.json",
    "karaoke_timings.json",
    "web/temas.json",
    "docs/temas.json",
    "docs/karaoke_timings.json",
)


def is_ci() -> bool:
    if os.environ.get("GITHUB_ACTIONS"):
        return True
    return os.environ.get("CI", "").lower() in {"1", "true", "yes"}


def git_ls_files() -> set[str]:
    proc = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files"],
        check=True,
        capture_output=True,
        text=True,
    )
    return {line.strip() for line in proc.stdout.splitlines() if line.strip()}


def update_skip_worktree(*, hide: bool) -> int:
    tracked = git_ls_files()
    flag = "--skip-worktree" if hide else "--no-skip-worktree"
    changed = 0
    for rel in CATALOG_GIT_PATHS:
        if rel not in tracked:
            continue
        subprocess.run(
            ["git", "-C", str(ROOT), "update-index", flag, rel],
            check=True,
            capture_output=True,
        )
        changed += 1
    for rel in sorted(tracked):
        if not rel.startswith("docs/audio/"):
            continue
        subprocess.run(
            ["git", "-C", str(ROOT), "update-index", flag, rel],
            check=True,
            capture_output=True,
        )
        changed += 1
    return changed


def enable_local_catalog_mask() -> None:
    if is_ci():
        return
    update_skip_worktree(hide=True)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Mask local catalog sync from git status (skip-worktree)",
    )
    parser.add_argument("--clear", action="store_true", help="Unset skip-worktree before git pull")
    args = parser.parse_args()
    n = update_skip_worktree(hide=not args.clear)
    verb = "hidden" if not args.clear else "restored"
    print(
        f"{verb} {n} tracked catalog path(s). "
        "Publish catalog via GitHub Actions / Vercel sync, not local commits on main.",
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.CalledProcessError as exc:
        err = exc.stderr.decode() if exc.stderr else str(exc)
        print(err, file=sys.stderr)
        raise SystemExit(1) from exc