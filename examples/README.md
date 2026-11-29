# Examples

| File | What it shows |
|---|---|
| `edit-spec.cpi.json` | A 30 s CPI video: hook, how-to-play, escalation, payoff; game sound rules; hand only on drag-in |
| `edit-spec.trailer.json` | A 30 s trailer: captions, mode tags, cinematic transitions, end card |
| `steps.cpi-explosives.txt` | A capture step script for a sandbox explosives scenario |
| `mix-spec.json` | A direct `mix_audio.py` placement list |

Paths are placeholders: point `run` at your capture runs, `sound_roots` at your game's audio folder and `font`/`icon`
at your game's licensed assets. Render with:

```bash
python3 skills/game-marketing/scripts/edit_video.py --spec <your-spec>.json
```
