# Changelog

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
