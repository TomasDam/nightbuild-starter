import json
import subprocess
import sys
from pathlib import Path

from nightbuild.cli import main
from nightbuild.runner import run_sprint


def _init_repo(repo: Path) -> None:
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "Test Builder"], cwd=repo, check=True)
    (repo / "app.py").write_text("print('hello')\n", encoding="utf-8")
    subprocess.run(["git", "add", "app.py"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)


def test_dry_run_generates_plan_without_creating_worktree(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo(repo)
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "todo.md").write_text("- [ ] Add health endpoint\n", encoding="utf-8")

    result = run_sprint(repo_path=repo, notes_dir=notes, dry_run=True)
    assert result.status == "dry-run"
    assert result.task.title == "Add health endpoint"
    assert not (repo / ".nightbuild-worktrees").exists()


def test_run_sprint_executes_agent_writes_spec_and_report(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo(repo)
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "todo.md").write_text("- [ ] Build status check\n", encoding="utf-8")

    # Simulated local CLI agent script that edits a file inside the isolated worktree
    agent_cmd = (
        f'"{sys.executable}" -c "from pathlib import Path; '
        "Path('status.txt').write_text('ok\\n', encoding='utf-8')\""
    )
    result = run_sprint(
        repo_path=repo,
        notes_dir=notes,
        agent_cmd=agent_cmd,
        timeout_seconds=30,
        dry_run=False,
    )
    assert result.status == "completed"
    assert result.worktree_path is not None
    assert (result.worktree_path / "SPEC.md").exists()
    assert (result.worktree_path / "NOTES.md").exists()
    assert (result.worktree_path / "REPORT.md").exists()
    assert (result.worktree_path / "status.txt").read_text(encoding="utf-8") == "ok\n"
    assert not (repo / "status.txt").exists()


def test_cli_mine_json_output(tmp_path, capsys):
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "tasks.md").write_text("- [ ] Ship CLI docs\n", encoding="utf-8")

    exit_code = main(["mine", str(notes), "--json"])
    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert len(payload) == 1
    assert payload[0]["title"] == "Ship CLI docs"


def test_run_sprint_rejects_git_push(tmp_path):
    import pytest

    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo(repo)
    with pytest.raises(RuntimeError, match="git push"):
        run_sprint(
            repo_path=repo,
            task_override="Verify push block",
            agent_cmd="git push origin main",
            dry_run=False,
        )

