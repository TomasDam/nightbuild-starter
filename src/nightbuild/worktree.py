"""Isolated git worktree helper with no-push safety guardrails."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from datetime import date
from pathlib import Path

_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True)
class WorktreeInfo:
    """Metadata for an isolated nightbuild git worktree."""

    path: Path
    branch: str
    head: str = ""


def slugify_task(text: str, max_len: int = 42) -> str:
    """Convert a task title into a safe git branch slug."""
    slug = _NON_ALNUM_RE.sub("-", text.lower()).strip("-")
    if not slug:
        return "overnight-task"
    return slug[:max_len].strip("-") or "overnight-task"


def build_branch_name(slug: str, day: date | None = None) -> str:
    """Return a dated branch name under the nightbuild/ namespace."""
    stamp = (day or date.today()).isoformat()
    return f"nightbuild/{stamp}-{slugify_task(slug)}"


def _run_git(cwd: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    if args and args[0] == "push":
        raise RuntimeError("nightbuild refuses to run git push; review and merge locally.")
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        text=True,
        capture_output=True,
    )


def ensure_git_repo(repo_path: Path) -> Path:
    """Verify repo_path is inside a git repository with at least one commit."""
    resolved = Path(repo_path).resolve()
    _run_git(resolved, ["rev-parse", "--is-inside-work-tree"])
    _run_git(resolved, ["rev-parse", "--verify", "HEAD"])
    return resolved


def create_worktree(
    repo_path: Path,
    slug: str,
    worktree_root: Path | None = None,
    day: date | None = None,
) -> WorktreeInfo:
    """Create a fresh isolated git worktree and branch off HEAD."""
    repo = ensure_git_repo(repo_path)
    clean_slug = slugify_task(slug)
    branch = build_branch_name(clean_slug, day=day)
    base_dir = (worktree_root or (repo / ".nightbuild-worktrees")).resolve()
    base_dir.mkdir(parents=True, exist_ok=True)
    wt_path = (base_dir / clean_slug).resolve()

    if wt_path.exists():
        raise FileExistsError(f"Worktree directory already exists: {wt_path}")

    _run_git(repo, ["worktree", "add", "-b", branch, str(wt_path), "HEAD"])
    head = _run_git(wt_path, ["rev-parse", "--short", "HEAD"]).stdout.strip()
    return WorktreeInfo(path=wt_path, branch=branch, head=head)


def commit_checkpoint(worktree_path: Path, message: str) -> str | None:
    """Stage and commit local worktree changes if any exist."""
    wt = Path(worktree_path).resolve()
    status = _run_git(wt, ["status", "--porcelain"]).stdout.strip()
    if not status:
        return None
    _run_git(wt, ["add", "-A"])
    _run_git(wt, ["commit", "-m", message])
    return _run_git(wt, ["rev-parse", "--short", "HEAD"]).stdout.strip()


def diff_stat(repo_path: Path, base_ref: str, branch: str) -> str:
    """Return `git diff --stat` between base_ref and branch."""
    repo = ensure_git_repo(repo_path)
    return _run_git(repo, ["diff", "--stat", f"{base_ref}..{branch}"]).stdout.strip()


def list_worktrees(repo_path: Path) -> list[WorktreeInfo]:
    """List active git worktrees for repo_path."""
    repo = ensure_git_repo(repo_path)
    raw = _run_git(repo, ["worktree", "list", "--porcelain"]).stdout
    entries: list[WorktreeInfo] = []
    current_path: Path | None = None
    current_head = ""
    current_branch = ""

    def _flush() -> None:
        if current_path is not None:
            entries.append(
                WorktreeInfo(path=current_path, branch=current_branch, head=current_head)
            )

    for line in raw.splitlines():
        if not line.strip():
            _flush()
            current_path, current_head, current_branch = None, "", ""
            continue
        if line.startswith("worktree "):
            current_path = Path(line.split(" ", 1)[1]).resolve()
        elif line.startswith("HEAD "):
            current_head = line.split(" ", 1)[1][:7]
        elif line.startswith("branch refs/heads/"):
            current_branch = line.removeprefix("branch refs/heads/").strip()

    _flush()
    return entries


def remove_worktree(
    repo_path: Path,
    worktree_path: Path,
    branch: str | None = None,
    force: bool = False,
) -> None:
    """Remove a git worktree and optionally delete its local branch."""
    repo = ensure_git_repo(repo_path)
    args = ["worktree", "remove"]
    if force:
        args.append("--force")
    args.append(str(Path(worktree_path).resolve()))
    _run_git(repo, args)
    if branch:
        delete_flag = "-D" if force else "-d"
        _run_git(repo, ["branch", delete_flag, branch])
