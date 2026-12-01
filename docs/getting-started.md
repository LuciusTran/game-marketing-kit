# Getting started

Shortest path: one prompt with the kit link, the game link and your request, see
[run-from-links.md](run-from-links.md). The steps below are the manual route.

## 0. One-line install (recommended)

```bash
# macOS / Linux
curl -fsSL https://gitlab.com/dauthangx/dreamy-auto-creative/-/raw/main/install.sh | bash -s -- --unity-project ~/Projects/MyGame
```

```powershell
# Windows PowerShell
$env:GMK_UNITY_PROJECT = "D:\Projects\MyGame"; irm https://gitlab.com/dauthangx/dreamy-auto-creative/-/raw/main/install.ps1 | iex
```

This downloads the kit to `~/game-marketing-kit` (`GMK_DIR` to change), installs Python if needed, and runs
`bootstrap.py --all`, which covers steps 1–3 below. Leave out the Unity part if you have no Unity project yet. Then
open the project in Unity once and run `python3 ~/game-marketing-kit/integrations/unity/setup_unity.py <project>`
again to write the MCP configuration, and continue at [4. Ask](#4-ask).

## 1. Clone and bootstrap

```bash
git clone https://gitlab.com/dauthangx/dreamy-auto-creative.git
cd game-marketing-kit
python3 bootstrap.py --all
```

On Windows use `py bootstrap.py --all` (or `python`).

`bootstrap.py`:

1. checks Python 3.10+, Pillow 10.1+, numpy, ffmpeg, ffprobe and whether the Claude Code / Codex CLIs are on PATH;
2. with `--install-deps` installs Pillow and numpy for the current user and ffmpeg through winget / Homebrew /
   apt / dnf / pacman; with `--install-claude` runs the official Claude Code installer (`--all` = both);
3. runs `install.py --update` (if the skills already exist) so the three skills land in
   `~/.claude/skills/` and `~/.agents/skills/`, backing up older copies;
4. picks the delivery folder for this OS (or uses `--delivery-root`) and copies `HOW-TO-USE.md` into it;
5. prints what is still missing and how to install it.

Useful flags: `--check-only`, `--run-tests`, `--target claude|codex|both`, `--delivery-root D:/Marketing_Game`,
`--unity-project <dir>` (repeatable).

## 2. Install ffmpeg

Done by `bootstrap.py --install-deps` / `--all`. By hand:

| OS | Command |
|---|---|
| Windows | `winget install Gyan.FFmpeg` (or a build from gyan.dev with `bin` on PATH) |
| macOS | `brew install ffmpeg` |
| Debian / Ubuntu | `sudo apt install ffmpeg` |
| Fedora | `sudo dnf install ffmpeg` |

Check with `ffmpeg -version` and `ffprobe -version`.

## 3. Prepare the game

Step-by-step setup of Claude Code, Codex and Unity-MCP: [ai-tools-setup.md](ai-tools-setup.md).


- **Unity:** run `python3 integrations/unity/setup_unity.py <project>`, open the project in the Unity Editor, then run
  the script again (it adds Unity-MCP / AI Game Developer and writes `.mcp.json` so Claude Code can execute editor
  code). Keep exactly one editor open on the project. Optional: add the
  [capture package](unity-integration.md).
- **Other engines:** expose a way for the agent to run code or commands in the running game (CLI, remote console, MCP
  server) — see the [adapter contract](../skills/game-marketing/references/adapter-contract.md). Without one, supply
  real footage.

## 4. Ask

Start a **new** Claude Code session and type:

```text
/game-marketing /path/to/MyGame — make both
```

The agent writes `Marketing/project-profile.md`, a plan, captures, edits, checks and delivers to
`<delivery root>/<Game Name>/<Game Name>.zip`.

## 5. Update later

```bash
git pull
python3 install.py --update
```
