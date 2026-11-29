# Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Skill not found in Claude Code | Start a new session after installing; check `~/.claude/skills/game-marketing/SKILL.md` exists |
| `MCP server failed to connect` | Open the game project in the editor, wait for it to finish loading/compiling, then retry; confirm the endpoint in `.mcp.json` |
| Two editors fight over the project | Close the second instance; one editor per project |
| `ffmpeg not found` | Install ffmpeg (see Getting started) or pass `--ffmpeg /path/to/ffmpeg` |
| `prepare_project.py init` asks for width/height/fps | Intentional: pass the brief's format, e.g. `--width 1920 --height 1080 --fps 30` |
| Validator says `incomplete` | Some required measurement is missing (e.g. unmeasured sync cues, human mechanics review); read `verification.json` |
| Sync audit shows many `unmeasured` | Dense, identical repeated sounds (rapid fire); expected. Check the focal cues (explosions, big shots) |
| True peak above −1 dBTP after encoding | Lower `peak_ceiling_db` in the mix (e.g. −6) |
| `hook_check` fails | Move the hook shot's `start` to the first impact frame; avoid static openings |
| Picture looks soft | Crop zoom above ~1.3x; capture closer with the game camera instead |
| Characters too small on phones | Use a closer native camera during capture, or `9:16` capture for feed ads |
| An ad break/tutorial popup appears in a take | Postpone the game's timer through a staging step and restart the take |
| Delivery folder is on the wrong drive | `deliver.py --show-root`; fix with `install.py --update --delivery-root <dir>` or `GAME_MARKETING_DELIVERY_ROOT` |
