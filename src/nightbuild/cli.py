"""Command-line entrypoint for nightbuild."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .miner import mine_tasks
from .runner import run_sprint
from .worktree import create_worktree, list_worktrees, remove_worktree


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nightbuild",
        description="Minimal overnight AI coding sprint runner using secret redaction and git worktrees.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    mine_p = sub.add_parser("mine", help="Scan Markdown notes for unchecked `- [ ]` tasks.")
    mine_p.add_argument("notes_dir", type=Path, help="Folder of Markdown notes.")
    mine_p.add_argument("--limit", type=int, default=10, help="Maximum tasks to display.")
    mine_p.add_argument("--json", action="store_true", dest="as_json", help="Print JSON output.")

    run_p = sub.add_parser("run", help="Run a spec-first sprint inside an isolated git worktree.")
    run_p.add_argument("repo_dir", type=Path, help="Target git repository path.")
    run_p.add_argument("--notes", type=Path, default=None, help="Markdown notes folder to mine.")
    run_p.add_argument("--task", type=str, default=None, help="Explicit task string (skips mining).")
    run_p.add_argument("--agent-cmd", type=str, default=None, help="Local CLI agent command to execute.")
    run_p.add_argument("--timeout", type=int, default=1200, help="Hard timeout in seconds (default: 1200).")
    run_p.add_argument("--dry-run", action="store_true", help="Preview selected task without touching git.")
    run_p.add_argument("--allow-api-env", action="store_true", help="Keep pay-as-you-go API env vars.")

    wt_p = sub.add_parser("worktree", help="Manage nightbuild git worktrees.")
    wt_sub = wt_p.add_subparsers(dest="wt_command", required=True)

    wt_create = wt_sub.add_parser("create", help="Create an isolated nightbuild worktree.")
    wt_create.add_argument("repo_dir", type=Path)
    wt_create.add_argument("slug", type=str)

    wt_list = wt_sub.add_parser("list", help="List git worktrees.")
    wt_list.add_argument("repo_dir", type=Path)

    wt_clean = wt_sub.add_parser("clean", help="Remove a nightbuild worktree and local branch.")
    wt_clean.add_argument("repo_dir", type=Path)
    wt_clean.add_argument("worktree_path", type=Path)
    wt_clean.add_argument("--branch", type=str, default=None)
    wt_clean.add_argument("--force", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and run the requested nightbuild command."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "mine":
        tasks = mine_tasks(args.notes_dir, limit=args.limit)
        if args.as_json:
            print(json.dumps([t.to_dict() for t in tasks], indent=2))
        else:
            for idx, item in enumerate(tasks, start=1):
                print(f"{idx}. [{item.slug}] {item.title} ({item.source_file}:{item.line_number})")
        return 0

    if args.command == "run":
        result = run_sprint(
            repo_path=args.repo_dir,
            notes_dir=args.notes,
            task_override=args.task,
            agent_cmd=args.agent_cmd,
            timeout_seconds=args.timeout,
            dry_run=args.dry_run,
            allow_api_env=args.allow_api_env,
        )
        print(f"status={result.status} task={result.task.title}")
        if result.branch:
            print(f"branch={result.branch}")
        if result.report_path:
            print(f"report={result.report_path}")
        return 0 if result.status in {"completed", "dry-run"} else 1

    if args.command == "worktree":
        if args.wt_command == "create":
            info = create_worktree(args.repo_dir, args.slug)
            print(f"created {info.branch} at {info.path}")
            return 0
        if args.wt_command == "list":
            for info in list_worktrees(args.repo_dir):
                print(f"{info.head}\t{info.branch or '(detached)'}\t{info.path}")
            return 0
        if args.wt_command == "clean":
            remove_worktree(args.repo_dir, args.worktree_path, branch=args.branch, force=args.force)
            print(f"removed {args.worktree_path}")
            return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
