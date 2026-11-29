# Changelog

## 1.1.0

Automatic setup.

- One-line installers: `install.sh` (macOS/Linux, `curl | bash`) and `install.ps1` (Windows, `irm | iex`) download or
  update the kit, install Python when missing and run `bootstrap.py --all`.
- `bootstrap.py`: `--install-deps` now also installs ffmpeg (winget / Homebrew / apt / dnf / pacman);
  `--install-claude` runs the official Claude Code installer; `--all`; `--unity-project <dir>` (repeatable).
- `integrations/unity/setup_unity.py`: adds the OpenUPM registry, Unity-MCP (latest version) and the capture package
  to `Packages/manifest.json`, and writes the MCP server into `.mcp.json` (Claude Code) and `.codex/config.toml`
  (Codex) from the plugin's own port and server binary. Idempotent, `--dry-run`, never overwrites existing entries.
- CI: Unity setup tests on all three OSes, bash and PowerShell syntax checks for the installers.

## 1.0.0

First public release.

- Skills `game-marketing`, `game-video`, `game-images` for Claude Code and Codex.
- CPI playbook: 3-second hook rules, hook-first 30 s structure, batch testing, capture and edit recipes.
- `edit_video.py`: spec-driven trailer/CPI editor (shots, zoom, explosion shake, transitions, captions, mode tags,
  hand overlay on drag-in, end card, event-driven sound placement).
- `mix_audio.py` with 4x-oversampled true-peak limiting; `audit_audio_sync.py` (template correlation, narrow window,
  honest "unmeasured"); `hook_check.py`; `deliver.py` with per-OS delivery folder and zip packaging.
- `prepare_project.py` requires explicit width/height/fps; neutral review-policy template with a separate tactical
  example; evidence validator.
- Unity package `com.gamemarketingkit.capture`: capture session, pointer telemetry, UI hiding, step runner, editor
  window, samples.
- `bootstrap.py` machine setup, `install.py` with `--update` backups.
- Original hand-pointer artwork generated from code.
