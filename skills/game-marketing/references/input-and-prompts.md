# Short prompts

A project path or repository URL plus the kind of output is enough:

```text
Use game-marketing: /path/to/Game — make images.
Use game-marketing: https://github.com/owner/game — make a video.
Use game-marketing: /path/to/Game — make both.
Use game-marketing: /path/to/Game — make 3 CPI videos and 1 trailer.
```

Claude Code: `/game-marketing`, `/game-images`, `/game-video`. Codex: `$game-marketing`, `$game-images`, `$game-video`.

The agent reads the project, fills the marketing profile, chooses defaults, writes the plan and produces the assets. Short additions steer it:

| Addition | Effect |
|---|---|
| `Vietnamese` / `in Japanese` | Caption and guide language |
| `30-second video` | Duration (CPI default is 30 s) |
| `9:16 portrait` | Output orientation for feed/short-video placements |
| `hide the UI` | Clean full-screen gameplay; the hand appears only while dragging items in |
| `use VIP characters`, `several maps` | Content selection |
| `stage freely, it only has to look good` | Authorizes staging (budgets, unlocks, scripted spawns); every change is reported |
| `remove <thing>` | Exclude an item, mode or broken object from the footage |
| `plan only` | Stop after the plan |

The link must be reachable and the game must run (or real footage must exist). A store page alone is only a reference; the agent asks for the missing source instead of inventing gameplay.
