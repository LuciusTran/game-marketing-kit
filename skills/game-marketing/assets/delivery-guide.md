# How to use the game marketing AI

This folder holds marketing deliverables, one sub-folder per game. They were produced by an AI agent (Claude Code or Codex) using the **game-marketing** skills.

## What is inside each game folder

```text
<Game Name>/
  <Game Name>.zip         <- the single file to share (contains everything below)
  README.md               <- what each file of this game is
  video/                  <- trailer, CPI videos (cpi-01 ...), review report
  video/previews/         <- contact sheets and first-3-seconds strips (.hook.jpg)
  store/                  <- store screenshots, feature graphic, icon, editable caption files
  delivery-manifest.json  <- file list with SHA-256 checksums
```

To share the work, send `<Game Name>.zip`. To change a caption, open the `.svg` file in `store/` (the font is included).

## Asking the AI for a new game

Open Claude Code (or Codex) and type one sentence:

```text
Use game-marketing: /path/to/GameProject — make both
Use game-marketing: /path/to/GameProject — make a video
Use game-marketing: /path/to/GameProject — make 3 CPI videos and 1 trailer
```

Useful additions in plain words:
- which feature to focus on ("focus on shooting and explosions, show both modes")
- "video with sound, smooth cinematic transitions"
- "hide the UI", "9:16 portrait", "30-second video", "plan only"
- "stage freely, it only has to look good": the AI may stage scenes (budgets, unlocks, scripted characters); every change is listed in the report
- "remove <something>": keep it out of the footage (for example a buggy object)

**CPI videos** are short ad test videos. About 80 % of viewers leave before second 3, so the first 3 seconds always show the strongest moment and must work without sound; then real gameplay shows how to play, with minimal editing. Each video in a batch tests a different hook. A hook rate (viewers who stay 3 s) of 30 %+ and an average watch time of 5-10 s are good benchmarks.

## Defaults

- Video: 15-second trailer, or 30-second CPI videos, 30 fps, in the game's orientation unless you ask for 9:16 or another format.
- Sound: the game's own sound effects. No music is added unless you provide licensed music.
- Store: 8 screenshots + feature graphic + icon for Google Play, in the game's language (English if unclear).
- No commits, pushes or store uploads unless you ask.

## Before you start

- Unity games: Unity `6000.4.12f1`. The AI first works in headless batch mode (`Unity -batchmode -nographics -quit -projectPath <project>`); if that fails it opens the Unity Editor normally by itself. You do not need to watch or use that window. Do not open the same project in a second editor while it works.
- The project path must be readable. A store link alone cannot replace real gameplay.
- Python 3.10+ and ffmpeg must be installed (run `python3 bootstrap.py --check-only` from the kit).

## Reviewing the result

- Look at `video/previews/*.contact.jpg` and `store/contact-sheet.jpg`.
- Read `video/review-report*.md`: what was measured, what was not, and what was staged.
- The AI measures sound but cannot listen. Watch and listen to every video before sending it.

## Updating the kit

From the kit folder: `python3 install.py --target both --update`. Old copies are backed up and the delivery folder setting is kept. Start a new AI session afterwards.

## Troubleshooting

- "Cannot connect to Unity": verify the requested project uses Unity `6000.4.12f1` and that the matching Unity executable is installed. The AI tries batch mode first and then a normal editor window; close any other editor that has the same project open, then ask it to retry.
- A video shows a game bug: ask to "drop that shot" or "fix that bug"; game fixes are made separately on the main branch when you ask.
- Nothing is ever overwritten silently; new versions get new names.
