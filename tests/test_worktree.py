import subprocess
from datetime import date
from pathlib import Path

from nightbuild.worktree import (
    build_branch_name,
    commit_checkpoint,
    create_worktree,
    list_worktrees,
    remove_worktree,
)


def _init_repo(repo: Path) -> None:
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "Test Builder"], cwd=repo, check=True)
    (repo / "README.md").write_text("# Demo\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)


def test_create_checkpoint_and_remove_worktree(tmp_path):
    repo = tmp_path / "demo-repo"
    repo.mkdir()
    _init_repo(repo)

    branch = build_branch_name("csv-export", day=date(2026, 12, 26))
    assert branch == "nightbuild/2026-12-26-csv-export"

    info = create_worktree(repo, "csv-export", day=date(2026, 12, 26))
    assert info.branch == branch
    assert info.path.exists()
    assert (info.path / "README.md").exists()

    (info.path / "SPEC.md").write_text("# Spec\n", encoding="utf-8")
    commit_sha = commit_checkpoint(info.path, "nightbuild: write spec")
    assert commit_sha is not None

    # Main working tree stays untouched
    assert not (repo / "SPEC.md").exists()
    assert any(w.branch == branch for w in list_worktrees(repo))

    remove_worktree(repo, info.path, branch=branch, force=True)
    assert not info.path.exists()
