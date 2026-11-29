# Using the kit with OpenAI Codex

`install.py --target codex` (or `both`) copies the skills to `~/.agents/skills/`. Use `--codex-dir` if your Codex
setup reads skills from another folder (for example `$CODEX_HOME/skills`).

Invoke with `$game-marketing`, `$game-video` or `$game-images`:

```text
$game-marketing /path/to/MyGame — make both
```

Each skill folder contains `agents/openai.yaml` with its display metadata. The workflow, scripts and outputs are the
same as with Claude Code. Claude Code and Codex can alternate on the same project: both read
`Marketing/project-profile.md` and `Marketing/handoff.md` instead of chat history.
