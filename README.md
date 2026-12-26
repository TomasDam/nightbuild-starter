# nightbuild-starter

A minimal, zero-dependency Python CLI overnight coding sprint runner with local secret redaction and isolated `git worktree` execution.

Built as a stripped-down starter companion to the OneNightChallenge.net blueprint:
- **Full guide:** [Autonomous AI coding agents: overnight build blueprint](https://onenightchallenge.net/ai-coding/ai-coding-agents/autonomous-ai-coding-agents-overnight-blueprint/)
- **Free tools (AI Coding Cost Calculator + 6-Hour Sprint Planner):** [OneNightChallenge.net/tools/](https://onenightchallenge.net/tools/)

## Why this exists

Most overnight AI coding scripts break in one of two ways: they leak secrets from messy local notes, or they edit your `main` branch directly until a rate limit or timeout leaves half a broken working tree by morning.

`nightbuild-starter` keeps the core safety loop small enough to read in five minutes:

1. **Mine & redact (`miner.py`, `redactor.py`):** Scans a local folder of Markdown files for unchecked `- [ ]` tasks and scrubs API keys, bearer tokens, private key blocks, and emails to `[redacted]`.
2. **Isolate (`worktree.py`):** Creates a dedicated `nightbuild/YYYY-MM-DD-<slug>` branch inside `.nightbuild-worktrees/` so `main` stays untouched. Never invokes `git push`.
3. **Spec-first & timeout (`runner.py`):** Writes `SPEC.md` and `NOTES.md` before running your local CLI agent command with a hard timeout, strips pay-as-you-go API key environment variables by default, commits checkpoints locally, and writes a morning `REPORT.md` with exact review and merge commands.

Inspired by Erkam Yaman's [sleepytoken](https://github.com/erkamyaman/sleepytoken) (MIT).

## Requirements

- Python 3.11+
- `git` installed on `PATH`
- Zero third-party Python runtime dependencies (`pytest` for tests)

## Quick start

```bash
# Editable install (optional)
pip install -e ".[dev]"

# 1. Preview mined tasks with secrets scrubbed
nightbuild mine ./notes --limit 10

# 2. Dry-run an overnight sprint without touching git
nightbuild run . --notes ./notes --dry-run

# 3. Run inside an isolated git worktree with a local CLI agent
nightbuild run . --notes ./notes --agent-cmd "claude -p 'Read SPEC.md first and implement it'" --timeout 1200

# 4. Inspect or remove worktrees in the morning
nightbuild worktree list .
nightbuild worktree clean . .nightbuild-worktrees/add-health-endpoint --branch nightbuild/2026-12-26-add-health-endpoint
```

## Safety guardrails

- **No remote writes:** `worktree.py` and `runner.py` refuse `git push`. Merging into `main` stays a manual morning decision.
- **No accidental API bills:** `runner.py` strips `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `GOOGLE_API_KEY`, and `OPENROUTER_API_KEY` from the subprocess environment unless you pass `--allow-api-env`.
- **Untrusted note framing:** Mined TODOs are scrubbed locally before entering `SPEC.md`.

## Running tests

```bash
pytest -v
```

## Links & License

- Overnight architecture & 6-hour sprint walkthrough: [onenightchallenge.net/ai-coding/ai-coding-agents/autonomous-ai-coding-agents-overnight-blueprint/](https://onenightchallenge.net/ai-coding/ai-coding-agents/autonomous-ai-coding-agents-overnight-blueprint/)
- Estimate unused flat-rate coding quota before bed: [onenightchallenge.net/tools/](https://onenightchallenge.net/tools/)
- License: [MIT](LICENSE)
