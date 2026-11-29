# Video editing with `edit_video.py`

```bash
python3 skills/game-marketing/scripts/edit_video.py --spec Marketing/video/edits/cpi-01.json
```

The spec is JSON; paths are relative to the spec file. A complete example is in
[`examples/edit-spec.cpi.json`](../examples/edit-spec.cpi.json) and a trailer in
[`examples/edit-spec.trailer.json`](../examples/edit-spec.trailer.json).

## Top-level keys

| Key | Meaning |
|---|---|
| `output` | MP4 path; sidecars (`.contact.jpg`, `.mix.json`, `.audio-audit.json`, `.hook.json`, `.render.json`) are written next to it |
| `width`, `height`, `fps`, `total_frames` | Output format; frames are resized if a take has another size |
| `font` | TTF/OTF used for captions and the end card (use the game's licensed font) |
| `hand` | `drag` (hand only while items are dragged in), `all`, or `none` |
| `hand_width_px` | Hand size on screen |
| `shots` | Ordered list of shots (below) |
| `endcard` | Optional: `length`, `icon`, `title`, `button`, `transition_in` |
| `audio` | Optional: sound roots, bed, whooshes and event rules (below) |

## Shots

| Key | Meaning |
|---|---|
| `id` | Name used in reports |
| `run` | Capture run folder |
| `start`, `length` | Source frame range |
| `zoom` | `[start, end]` crop zoom (1 = full frame); keep ≤ 1.3 to stay sharp |
| `focus` | `[x, y]` crop centre, 0-1 |
| `transition_in` | `{"type": "cut|fade|flash|dip|zoomin|zoomout|whip|push", "frames": N}` |
| `caption`, `subcaption`, `mode`, `caption_y`, `caption_size` | Trailer overlays (leave out for CPI videos) |
| `visual_explosions` | Source frames of explosions that have no event (adds sound + audit cue) |
| `shake` | Override automatic shake frames (default: logged explosions) |
| `fit` | One shot may absorb the remaining frames so the timeline equals `total_frames` |

## Audio rules

```json
"audio": {
  "sound_roots": ["../../Assets"],
  "bed": {"clip": "menu_ambience", "gain_db": -21},
  "transition_whoosh": ["whoosh_01"],
  "visual_explosion_clip": "explosion_large_07",
  "rules": [
    {"event": "native_weapon_use", "clips_from_event": ["ShotSounds"], "gain_db": -6, "max_seconds": 1.4, "onset": "visual"},
    {"event": "native_weapon_hold", "asset": "Flamethrower", "clips": ["FlameThrower"], "loop_seconds": 0.5, "gain_db": -7},
    {"event": "native_damage", "clips": ["hit_01", "hit_02"], "gain_db": -10, "max_seconds": 0.6, "min_gap_frames": 4},
    {"event": "native_explosion", "clips": ["explosion_large_04"], "onset": "visual", "audit": true, "fade_out_s": 0.6},
    {"event": "native_use_nuke", "clips": ["atom_bomb"], "onset": "flash", "audit": true, "max_seconds": 7}
  ]
}
```

- Clips are looked up by file name (without extension) under `sound_roots`.
- `clips_from_event` reads the clip names the adapter logged with the event (`"clips": "ShotSounds=ak_01;..."`).
- `onset`: `logged` (event frame), `visual` (first frame with a strong pixel change at the event position), `flash`
  (first frame whose overall brightness jumps).
- `audit: true` gives the placement an id so `audit_audio_sync.py` measures it on the final file.

## Typical CPI timeline

```json
"shots": [
  {"id": "hook", "run": "...", "start": 482, "length": 90},
  {"id": "how-to-play", "run": "...", "start": 0, "length": 340, "transition_in": {"type": "flash", "frames": 6}},
  {"id": "escalation", "run": "...", "start": 150, "length": 160, "transition_in": {"type": "zoomin", "frames": 8}},
  {"id": "payoff", "run": "...", "start": 298, "length": 332, "transition_in": {"type": "whip", "frames": 8}, "fit": true}
]
```

Move the hook's `start` until `hook_check.py` passes (action by frame 2).
