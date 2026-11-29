# Capture run format

A run is a folder produced by an adapter for one take. The Python tools and the validator read it; the format is
defined in [`references/evidence-contract.md`](../skills/game-marketing/references/evidence-contract.md).

```text
runs/20261129T021637Z-9ec3884d0fee/
  capture-manifest.json     created by prepare_project.py new-run (complete=false until the take is finished)
  status.json               {"state": "capturing|complete|incomplete", "frames_written": N, ...}
  images/frame-000000.png   one PNG per output frame
  frames.jsonl              one JSON object per frame
  events.jsonl              one JSON object per native event
```

## frames.jsonl (one line per frame)

```json
{"schema_version":1,"run_id":"...","frame":12,"time_s":0.4,"shot_id":"cpi2","fps":30,"width":1920,"height":1080,
 "image":"images/frame-000012.png","time_scale":1.0,
 "camera":{"position":[6.8,2.7,-10],"rotation_xyzw":[0,0,0,1],"ortho_size":4.8},
 "pointer":{"state":"drag","visible":true,"tip_px":[812.5,430.0],"contact":true},
 "ui":{"hud":0.0}}
```

`pointer.tip_px` is in output pixels with a top-left origin. Extra fields (actors, budgets, health) are allowed.

## events.jsonl (one line per event)

```json
{"schema_version":1,"run_id":"...","id":"5f1c...","shot_id":"cpi2","frame":220,"time_s":7.333,
 "type":"native_explosion","asset":"TNT","world":[5.5,3.1],"viewport":[0.52,0.61]}
```

Common types used by the editor and sound rules:

| Type | Logged when |
|---|---|
| `native_drag_begin` / `native_drag_release` | An item is dragged from the catalog / dropped (drives the hand overlay window) |
| `native_select`, `ui_press`, `ui_release` | Object tapped, button pressed/released |
| `native_weapon_use` / `native_weapon_hold` | A weapon fires (single / continuous); include `"clips": "Field=clip;..."` |
| `native_damage`, `native_death` | Health dropped / actor died |
| `native_explosion`, `native_use_nuke` | Explosion callback / nuke triggered |
| `native_purchase_success` / `native_purchase_refused` | Store/card purchase result |
| `staging_*` | A staging change made by the adapter (reported) |
| `step_failed` | A scripted step could not run (never hidden) |
