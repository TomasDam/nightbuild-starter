"""Minimal overnight coding sprint runner inspired by OneNightChallenge.net."""

from .miner import TaskItem, mine_tasks
from .redactor import redact_secrets
from .runner import SprintResult, run_sprint
from .worktree import (
    WorktreeInfo,
    build_branch_name,
    commit_checkpoint,
    create_worktree,
    list_worktrees,
    remove_worktree,
    slugify_task,
)

__all__ = [
    "SprintResult",
    "TaskItem",
    "WorktreeInfo",
    "build_branch_name",
    "commit_checkpoint",
    "create_worktree",
    "list_worktrees",
    "mine_tasks",
    "redact_secrets",
    "remove_worktree",
    "run_sprint",
    "slugify_task",
]

__version__ = "0.1.0"
