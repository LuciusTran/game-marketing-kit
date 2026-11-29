# Architecture

## Layers

```mermaid
flowchart TB
    subgraph Agent[Claude Code / Codex]
      S1[SKILL.md entry points] --> R[references/*.md<br/>rules, workflows, playbooks]
    end
    subgraph Game[Running game]
      BR[Editor bridge<br/>e.g. Unity-MCP] --> AD[Adapter<br/>steps calling native APIs]
      AD --> REC[Recorder<br/>frames + pointer + events]
    end
    subgraph Media[Python tools]
      EV[edit_video.py] --> MX[mix_audio.py]
      MX --> AU[audit_audio_sync.py]
      EV --> HK[hook_check.py]
      VA[validate_evidence.py]
      DL[deliver.py]
    end
    Agent -->|plans, writes adapter code| BR
    REC -->|runs/&lt;id&gt;/| EV
    AU --> VA
    HK --> DL
```

- **Skills** are Markdown instructions. `SKILL.md` stays short and routes to references that are read only when needed
  (progressive disclosure).
- **Adapters** are small, game-specific and temporary. They call the same methods the game's UI calls (drag from the
  catalog, tap a card, hold the fire button) so sounds, effects, physics and rules stay native.
- **Recorders** step game time by exactly `1/fps` per output frame, so encoding speed never changes gameplay timing.
- **Python tools** are deterministic, documented with `--help`, unit-tested and free of game-specific knowledge.
  Everything game-specific lives in JSON specs and step files inside the game project.

## Data flow

1. A take is a run folder: `images/frame-NNNNNN.png`, `frames.jsonl`, `events.jsonl`, `status.json`
   ([run format](run-format.md)).
2. An edit spec selects shots from one or more takes ([video editing](video-editing.md)).
3. The editor renders frames, builds sound placements from events and writes a mix spec.
4. `mix_audio.py` renders the WAV; ffmpeg muxes H.264 + AAC.
5. `audit_audio_sync.py` and `hook_check.py` measure the final file; `validate_evidence.py` checks a normalised final
   manifest against a review policy.
6. `deliver.py` copies and zips into the per-game delivery folder.

## Design decisions

| Decision | Reason |
|---|---|
| Real gameplay + native calls instead of animation | Ads and store pages must show the actual game; native calls keep effects/sound/rules true |
| Fixed capture time step | Reproducible takes; heavy frames (PNG) do not slow the simulation |
| Events logged at the source | Sound placement and sync audits use what actually happened, not intended timings |
| Visual onset detection | Logical callbacks can precede the visible flash; sound follows the picture |
| Narrow correlation window for sync audit | Dense identical shots would otherwise match a neighbour; unmeasured beats guessed |
| 4x-oversampled limiter with headroom | AAC encoding adds inter-sample peaks on dense explosion mixes |
| JSON specs for edits | Edits are reviewable, diffable and re-renderable |
| Per-OS delivery folder | Same experience on Windows (data drive), Linux (data volume) and macOS |
