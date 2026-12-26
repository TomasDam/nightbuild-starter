from nightbuild.miner import mine_tasks


def test_mines_unchecked_markdown_todos_and_redacts_secrets(tmp_path):
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "backlog.md").write_text(
        "# Ideas\n"
        "- [x] Already shipped item\n"
        "- [ ] Add CSV export using key sk-proj-1234567890abcdefghij\n"
        "* [ ] Email digest to founder@example.com\n",
        encoding="utf-8",
    )
    ignored = notes / ".git"
    ignored.mkdir()
    (ignored / "hooks.md").write_text("- [ ] Ignore inside .git\n", encoding="utf-8")

    tasks = mine_tasks(notes)
    assert len(tasks) == 2
    assert tasks[0].title == "Add CSV export using key [redacted]"
    assert tasks[1].title == "Email digest to [redacted]"
    assert all("Ignore inside .git" not in t.title for t in tasks)
    assert tasks[0].slug == "add-csv-export-using-key-redacted"
