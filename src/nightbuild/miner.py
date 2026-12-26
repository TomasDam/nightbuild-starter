"""Markdown task miner for unchecked overnight sprint TODOs."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from pathlib import Path

from .redactor import redact_secrets
from .worktree import slugify_task

_IGNORED_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".nightbuild-worktrees"}
_TODO_RE = re.compile(r"^\s*[-*]\s+\[\s\]\s+(.+?)\s*$")


@dataclass(frozen=True)
class TaskItem:
    """A single redacted TODO mined from local Markdown notes."""

    title: str
    slug: str
    source_file: str
    line_number: int

    def to_dict(self) -> dict[str, object]:
        """Serialize task metadata for JSON CLI output."""
        return asdict(self)


def _iter_markdown_files(notes_dir: Path) -> list[Path]:
    files: list[Path] = []
    for path in sorted(notes_dir.rglob("*.md")):
        if any(part in _IGNORED_DIRS for part in path.parts):
            continue
        if path.is_file():
            files.append(path)
    return files


def mine_tasks(notes_dir: Path, limit: int | None = None) -> list[TaskItem]:
    """Scan a directory of Markdown files for unchecked `- [ ]` tasks."""
    root = Path(notes_dir).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Notes directory does not exist: {root}")

    tasks: list[TaskItem] = []
    for md_file in _iter_markdown_files(root):
        rel = md_file.relative_to(root).as_posix()
        for idx, line in enumerate(md_file.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            match = _TODO_RE.match(line)
            if not match:
                continue
            redacted_title = redact_secrets(match.group(1)).strip()
            if not redacted_title:
                continue
            tasks.append(
                TaskItem(
                    title=redacted_title,
                    slug=slugify_task(redacted_title),
                    source_file=rel,
                    line_number=idx,
                )
            )
            if limit is not None and len(tasks) >= limit:
                return tasks
    return tasks
