# Setting up the AI tools (Claude Code, Codex, Unity MCP)

The kit needs two things besides Python and ffmpeg:

1. an **AI coding agent** that loads the skills — Claude Code (recommended) or OpenAI Codex;
2. a **bridge into the running game** so the agent can play and record it — for Unity, an MCP server such as
   Unity-MCP ("AI Game Developer").

```mermaid
flowchart LR
    U[You] -->|/game-marketing ...| CC[Claude Code or Codex]
    CC -->|loads| SK[game-marketing skills]
    CC -->|MCP tools: run C#, Play mode,<br/>screenshots| MCP[Unity MCP server]
    MCP --> ED[Unity Editor<br/>with your game]
    CC -->|runs| PY[Python tools + ffmpeg]
    PY --> OUT[Delivery folder]
```

## Automatic setup

Everything on this page except signing in can be done by the installers:

| OS | Command |
|---|---|
| macOS / Linux | `curl -fsSL https://raw.githubusercontent.com/LuciusTran/game-marketing-kit/main/install.sh \| bash -s -- --unity-project ~/Projects/MyGame` |
| Windows (PowerShell) | `$env:GMK_UNITY_PROJECT = "D:\Projects\MyGame"; irm https://raw.githubusercontent.com/LuciusTran/game-marketing-kit/main/install.ps1 \| iex` |

| Step | Automatic? | Done by |
|---|---|---|
| Python 3.10+ | Windows (winget), macOS (Homebrew), Debian/Ubuntu/Fedora (sudo) | `install.sh` / `install.ps1` |
| Pillow, numpy | yes (`pip --user`) | `bootstrap.py --install-deps` |
| ffmpeg | yes: winget / brew / apt / dnf / pacman | `bootstrap.py --install-deps` |
| Claude Code | yes, official installer, when `claude` is missing | `bootstrap.py --install-claude` |
| Skills for Claude Code and Codex | yes | `install.py` (via bootstrap) |
| Delivery folder + `HOW-TO-USE.md` | yes, per OS | bootstrap |
| Unity-MCP plugin + OpenUPM registry | yes, written into `Packages/manifest.json` | `integrations/unity/setup_unity.py` |
| Kit capture package | yes (git URL; `--no-capture-package` to skip) | `setup_unity.py` |
| Claude Code MCP config (`.mcp.json`) | yes, after Unity has opened the project once | `setup_unity.py` (run again) |
| Codex MCP config (`.codex/config.toml`) | yes, after Unity has opened the project once | `setup_unity.py` (run again) |
| Codex CLI | no (optional): `npm install -g @openai/codex` | you |
| Signing in to Claude Code / Codex, opening Unity | no | you |

`bootstrap.py --all` is what the one-line installers run; `--unity-project` can be given several times. The Unity step
on its own:

```bash
python3 integrations/unity/setup_unity.py ~/Projects/MyGame --dry-run   # show the changes
python3 integrations/unity/setup_unity.py ~/Projects/MyGame             # apply; run again after opening Unity
```

It never overwrites an existing `ai-game-developer` entry, keeps an installed Unity-MCP version unless `--upgrade`,
and prints the plugin's installer link
(<https://github.com/IvanMurzak/Unity-MCP/releases/latest/download/AI-Game-Dev-Installer.unitypackage>) in case the
Package Manager route is blocked. The sections below describe the same steps by hand.

## 1. Claude Code

Official documentation: <https://docs.claude.com/en/docs/claude-code/overview>

| OS | Install |
|---|---|
| macOS / Linux / WSL | `curl -fsSL https://claude.ai/install.sh \| bash` |
| Windows (PowerShell) | `irm https://claude.ai/install.ps1 \| iex` |
| Any OS with Node.js 18+ | `npm install -g @anthropic-ai/claude-code` |

Run `claude` once in a terminal and sign in. Claude Code is also available in VS Code / JetBrains and as a desktop app;
all of them read skills from `~/.claude/skills/`, which is where `install.py` puts this kit.

Check: start a new session and type `/` — `game-marketing`, `game-video` and `game-images` appear in the command list.

## 2. OpenAI Codex (optional)

```bash
npm install -g @openai/codex
codex          # sign in
```

`install.py --target codex` (or `both`) copies the skills to `~/.agents/skills/`; pass `--codex-dir` if your Codex
reads skills elsewhere (for example `$CODEX_HOME/skills`). Invoke with `$game-marketing`.

## 3. Unity: AI Game Developer (Unity-MCP)

Project: <https://github.com/IvanMurzak/Unity-MCP>. It runs an MCP server next to the Unity Editor and exposes tools
such as *execute C# in the editor*, *read/modify scenes*, *run tests* and *take screenshots*. The kit uses it to enter
Play mode, set up scenes, drive gameplay and record takes.

### Install into the game project

Automatic: `python3 integrations/unity/setup_unity.py <project>` (see [Automatic setup](#automatic-setup)). By hand,
any of the routes in the Unity-MCP README:

- the **installer**: <https://github.com/IvanMurzak/Unity-MCP/releases/latest/download/AI-Game-Dev-Installer.unitypackage>
  — open it with the project loaded (double-click, or *Assets → Import Package → Custom Package*);
- **OpenUPM CLI**: `openupm add com.ivanmurzak.unity.mcp` in the project folder;
- **unity-mcp-cli** (Node.js 22.14+): `npx unity-mcp-cli install-plugin ./MyUnityProject`, then
  `npx unity-mcp-cli setup-mcp claude-code ./MyUnityProject`;
- **manifest**: scoped registry `https://package.openupm.com` with scopes `com.ivanmurzak` and `extensions.unity`, then
  add `com.ivanmurzak.unity.mcp` by name in the Package Manager.

Requirements: Unity 2022.3+, and **no spaces in the project path** (a Unity-MCP limitation; `setup_unity.py` warns).

Open the plugin window from the Unity menu (look for **AI Game Developer** / **Unity-MCP** under `Window` or
`Tools`). It shows the server status, the port and a ready-made client configuration.

### Connect Claude Code

`setup_unity.py` writes this for you. By hand, use the configuration the plugin window shows (its *Configure*
button can write it too). The local server the plugin ships runs over stdio:

```json
{
  "mcpServers": {
    "ai-game-developer": {
      "type": "stdio",
      "command": "<project>/Library/mcp-server/<platform>/gamedev-mcp-server",
      "args": ["port=<port>", "client-transport=stdio"]
    }
  }
}
```

`<platform>` is `win-x64`, `osx-arm64`, `osx-x64`, `linux-x64` or `linux-arm64` (`.exe` on Windows). For an HTTP
server on port `<port>`:

```bash
claude mcp add --transport http ai-game-developer http://localhost:<port>/mcp
```

or commit a project-level `.mcp.json` in the game repository:

```json
{
  "mcpServers": {
    "ai-game-developer": { "type": "http", "url": "http://localhost:<port>/mcp" }
  }
}
```

Start Claude Code **in the game project folder** (so `.mcp.json` is read) and run `/mcp`: the server must show as
connected. If it reports a connection failure, open the project in Unity, wait until compilation finishes and the
plugin shows the server running, then retry.

### Connect Codex

`setup_unity.py` writes `<project>/.codex/config.toml`:

```toml
[mcp_servers.ai-game-developer]
enabled = true
command = "<project>/Library/mcp-server/<platform>/gamedev-mcp-server"
args = ["port=<port>", "client-transport=stdio"]
tool_timeout_sec = 300
```

Codex also reads `~/.codex/config.toml`. For an HTTP server, a stdio bridge such as `mcp-remote` works with any Codex
version:

```toml
[mcp_servers.ai-game-developer]
command = "npx"
args = ["-y", "mcp-remote", "http://localhost:<port>/mcp"]
```

### Rules that keep captures reliable

- **One editor per project.** A second Unity instance on the same project cannot start; the agent uses the editor you
  already have open.
- Let the agent **enter and leave Play mode** itself; it snapshots and restores time scale, capture rate, camera, UI
  and language settings and never saves scenes.
- Keep the **Game view resolution** at the delivery size (for example 1920×1080, or 1080×1920 for portrait ads).
- If the game shows ads, tutorials or rating prompts on a timer, tell the agent; it postpones them during takes.
- Optional: add the kit's [capture package](unity-integration.md) for a ready-made recorder and step runner. Without
  it, the agent writes an equivalent temporary adapter and runs it through the MCP "execute C#" tool.

### What about "Unity AI" (Unity's own assistant)?

Unity's built-in AI assistant/generators are separate products. They are **not required** and the kit does not call
them. What the kit needs is an MCP bridge that lets an external agent execute editor code and control Play mode.
Other Unity MCP servers work too if they offer script execution and screenshots; adapters are plain C#.

## 4. Other engines

- **Godot / Unreal / custom engines:** use an MCP server or remote console for that engine that can run code in the
  editor or game, or expose a small HTTP/CLI hook. Implement the
  [adapter contract](../skills/game-marketing/references/adapter-contract.md) and write runs in the
  [run format](run-format.md); everything after capture (editing, sound, checks, delivery) is engine-independent.
- **No bridge at all:** give the agent real footage; it edits and checks it, and states what it could not verify.

## 5. Platform support

| Component | Windows 10/11 | macOS 13+ | Linux (Ubuntu 22.04+) |
|---|---|---|---|
| Python tools (`edit_video`, `mix_audio`, `audit_audio_sync`, `hook_check`, `deliver`, `validate_evidence`, `review_media`) | Yes | Yes | Yes |
| `bootstrap.py` / `install.py` | Yes (`py bootstrap.py`) | Yes | Yes |
| Default delivery folder | data drive, e.g. `D:\Marketing_Game` | `~/Movies/Marketing_Game` | largest data volume under `/mnt` or `/media`, else `~/Marketing_Game` |
| ffmpeg | `winget install Gyan.FFmpeg` | `brew install ffmpeg` | `sudo apt install ffmpeg` |
| Claude Code / Codex | Yes | Yes | Yes |
| Unity Editor + Unity-MCP | Yes | Yes | Yes |
| `make` shortcuts | use the commands in the Makefile directly (or Git Bash) | Yes | Yes |
| CI (GitHub Actions matrix) | Python 3.10 / 3.13, media tests skipped (no ffmpeg) | Python 3.10 / 3.13 with ffmpeg | Python 3.10 / 3.13 with ffmpeg |
