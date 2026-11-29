# Getting started

## 1. Clone and bootstrap

```bash
git clone https://github.com/LuciusTran/game-marketing-kit.git
cd game-marketing-kit
python3 bootstrap.py --install-deps
```

On Windows use `py bootstrap.py --install-deps` (or `python`).

`bootstrap.py`:

1. checks Python 3.10+, Pillow 10.1+, numpy, ffmpeg, ffprobe and whether the Claude Code / Codex CLIs are on PATH;
2. installs Pillow and numpy for the current user when `--install-deps` is given;
3. runs `install.py --update` (if the skills already exist) so the three skills land in
   `~/.claude/skills/` and `~/.agents/skills/`, backing up older copies;
4. picks the delivery folder for this OS (or uses `--delivery-root`) and copies `HOW-TO-USE.md` into it;
5. prints what is still missing and how to install it.

Useful flags: `--check-only`, `--run-tests`, `--target claude|codex|both`, `--delivery-root D:/Marketing_Game`.

## 2. Install ffmpeg

| OS | Command |
|---|---|
| Windows | `winget install Gyan.FFmpeg` (or a build from gyan.dev with `bin` on PATH) |
| macOS | `brew install ffmpeg` |
| Debian / Ubuntu | `sudo apt install ffmpeg` |
| Fedora | `sudo dnf install ffmpeg` |

Check with `ffmpeg -version` and `ffprobe -version`.

## 3. Prepare the game

Step-by-step setup of Claude Code, Codex and Unity-MCP: [ai-tools-setup.md](ai-tools-setup.md).


- **Unity:** open the project in the Unity Editor and install an MCP bridge (for example Unity-MCP / AI Game Developer)
  so Claude Code can execute editor code. Keep exactly one editor open on the project. Optional: add the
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
