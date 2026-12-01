# Using the kit with Claude Code

## Invocation

Skills are discovered from `~/.claude/skills/`. In any session:

```text
/game-marketing <project path or repo URL> — make images | make a video | make both
/game-marketing <project> — make 3 CPI videos and 1 trailer
/game-video <project>
/game-images <project>
```

A natural sentence also works ("use game-marketing on ~/Projects/MyGame and make a trailer"). The request may be in any
language; captions default to the game's language, else English.

## Connecting the game (Unity example)

1. Install Unity-MCP (AI Game Developer) in the game project and open the project in the editor.
2. Register the MCP server with Claude Code — the package's setup window shows the endpoint; a project `.mcp.json`
   looks like:

   ```json
   { "mcpServers": { "ai-game-developer": { "type": "http", "url": "http://localhost:<port>/mcp" } } }
   ```

3. Start Claude Code **in the game project folder** (so the project `.mcp.json` is loaded) or in any folder with the
   server registered globally. If Claude reports the server failed to connect, open the editor, wait for the domain
   reload, and ask again.

The agent then executes C# in the editor (enter Play mode, open a mode, spawn, record), always restoring what it
changes.

## Steering phrases

| You say | Effect |
|---|---|
| `focus on <feature>` | Hooks and shots centre on that mechanic |
| `hide the UI` | HUD hidden through CanvasGroup alpha; the hand appears only while dragging items in |
| `show the UI` | UI visible; the hand presses the real controls |
| `9:16 portrait` / `1:1` / `16:9` | Output format; the agent reframes honestly instead of stretching |
| `30-second video` | Duration |
| `use VIP characters`, `use several maps` | Content selection |
| `stage freely, it only has to look good` | Authorises staging (budgets, unlocks, spawn points, scripted waves); all reported |
| `remove <thing>` | Exclude an object, mode or broken item |
| `plan only` | Stop after the plan |
| *(default)* | Work happens on a `marketing` branch created from `build_android`; when finished it is pushed to `marketing` on the remote (created there if missing) |

## What the agent writes in your project

```text
<game>/Marketing/project-profile.md     identity, approved scope, staging permissions
<game>/Marketing/handoff.md             where everything is; lets another agent continue
<game>/Marketing/video/runs/<run>/      capture takes (frames, frames.jsonl, events.jsonl)
<game>/Marketing/video/edits/*.json     edit specs
<game>/Marketing/video/...              rendered videos, reports, audits
<game>/StoreListing/                    store images, sources, plan, contact sheet
```

Nothing inside `Assets/` is modified for marketing unless you ask; scenes are never saved.

## Reviewing

Open the contact sheets (`*.contact.jpg`), the first-3-seconds strips (`*.hook.jpg`) and the review report. Then watch
and listen at phone size. Ask for changes in plain words ("the opening is too slow", "drop the shot with the
bug", "make the trailer 9:16").

## Tips

- Long sessions: the agent keeps state in `Marketing/handoff.md`, so a new session (or Codex) can continue.
- Large captures use disk space (PNG frames); delete old `runs/*/images` once you are happy.
- The agent cannot listen; you must.
