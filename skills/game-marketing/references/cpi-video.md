# CPI test videos (user acquisition) — and how they differ from a trailer

Read this when the request mentions CPI, UA, ad creatives, hook rate, Facebook/Meta/TikTok/AppLovin ads, "video test", or a publisher batch such as "5 x 30 s CPI videos". Read [video workflow](video-workflow.md) first; this file changes the creative rules, not the capture/evidence rules.

Sources: publisher notes supplied by the user (a "5 x 30sec CPI Videos Guidelines — Midcore" brief from a mobile publisher, plus a team note on hook rate and playtime). The full publisher page was login-gated and not read; when the user supplies such a brief, its numbers override the defaults below. Record which brief was applied.

## Why the first 3 seconds decide everything

- About **80 % of viewers leave before 3 s**. Most CPI videos never get past 3 s of average watch time.
- **Hook rate** = share of viewers who watch at least 3 s. **30 %+ is good.**
- **Average playtime** (watch time): **5–10 s is a good benchmark.**
- So design the 3-second version first: *if this video were only 3 s long, what would it show, how, and why would that make someone install?* Everything after 3 s explains and convinces the viewers the hook already kept.
- Feeds usually autoplay **muted**: the hook must work with no sound. Still ship real game sound for viewers who unmute.

## Hard rules for CPI videos

1. **Real gameplay only.** Every frame comes from the actual game running; no fake mechanics, no features the game does not have, no pre-rendered cinematics presented as gameplay, no edited outcomes. Staging the *situation* (spawned objects, budgets, unlocked items) is allowed only with the user's permission and is reported; the *consequences* must be the game's own simulation.
2. **No elaborate editing.** Allowed: cuts/transitions that keep the gameplay flow continuous, and zoom (native camera or a moderate crop) where the action is too small to read. Avoid: heavy VFX overlays, glitch transitions, music-video cutting, long text cards, fake UI, slow logo intros.
3. **Frame 0 is already action.** No black frame, logo, menu, loading screen or static setup at the start. Something must be moving and readable in the very first frame (use the phone-size thumbnail of frame 0 as a test).
4. **Hook first, then explain.** Order: **visual hook (0–3 s)** → **how to play (the player's input and its result)** → **escalation / variety** → **payoff**. Moving the best visual moment to the front and then showing how you get there does two jobs: it hooks and it explains the gameplay clearly.
5. **Show the input.** A viewer must understand "I drag this / tap this and this happens". Two valid styles, chosen by the brief: (a) game UI visible and the hand on the real controls; (b) UI hidden for a clean full-screen view (many users prefer this) with the hand drawn only while dragging characters/items into the scene, starting beside the drop point. In both, the hand comes from recorded pointer telemetry of the real input, never painted freehand.
6. **Keep gameplay readable on a phone.** Subjects large enough at phone size; the camera close to the action; no tiny characters in a big empty arena.
7. **Text is minimal.** Optional one-line labels only if they help understanding; never cover the action; no rankings/awards/"best game" claims, no fake prices. Many networks add their own CTA button; an end card is optional and short (≤ 2 s) if the user or network wants one.
8. **One idea per video.** Each video tests one hook/scenario; do not cram every feature into every video.

## A batch is an experiment

- Publishers commonly ask for a **batch** (for example 5 slots × 30 s). Each slot should test a **different gameplay scenario or hook** (if the game has several hooks). After the first spend the ad network shifts budget to the best performer, so variety across the batch matters more than polishing one idea.
- Change one main variable per video: the hook moment, the mode/scenario, the character/weapon set, or the pacing. Keep the rest comparable.
- Name files with the studio convention (see the next section) and keep the hook id in the plan so results can be traced. Record per video: hook (what happens in 0–3 s and why it should stop the scroll), scenario, hypothesis, and the source capture.
- Defaults when the user does not specify: **5 videos × 30 s** for a publisher batch request, otherwise the count the user asks for; 30 fps; the game's native orientation (see below).

## Hook library (pick what the game really has)

- **Spectacle / destruction**: the biggest explosion, chain reaction, collapse.
- **Satisfying physics**: ragdolls flying, perfect hits, things breaking apart.
- **Power fantasy / escalation**: weak → overpowered, one unit → an army, pistol → nuke.
- **Conflict**: two sides clashing head-on; a near-loss turned into a win.
- **Variety**: rapid showcase of characters/weapons actually in the game.
- **Curiosity**: "what happens if…" setups with a real, visible answer.
- **Fail / near miss** (only if the game has real fail states).

## Structure template for 30 s

| Time | Purpose | Content |
|---|---|---|
| 0–3 s | Hook | Strongest real moment, already in motion at frame 0, readable muted |
| 3–10 s | How to play | Rewind to the start of that situation: UI visible, recorded hand taps/drags, immediate result |
| 10–22 s | Escalation | Bigger/more varied use of the same mechanic; one or two cuts or zooms that keep the flow |
| 22–30 s | Payoff | Win, destruction, or the hook moment reached "for real"; optional ≤ 2 s end frame |

The average viewer leaves around 5–10 s, so the gameplay explanation must already be clear by about 8 s.

## Orientation and formats

## Studio set: ratios and names

Deliver every CPI concept in three ratios from the same capture and the same edit spec (only `width`/`height` and `output` change):

| Ratio | Size | File name |
|---|---|---|
| 16x9 | 1920×1080 | `cpi_<GAME>_16x9_no<N>.mp4` |
| 9x16 | 1080×1920 | `cpi_<GAME>_9x16_no<N>.mp4` |
| 4x5 | 1080×1350 | `cpi_<GAME>_4x5_no<N>.mp4` |
| trailer | game orientation | `<GAME>_16x9_trailer.mp4` (or `_9x16_` for a portrait game) |

`<GAME>` is the game's short code as the studio folders already use it (initials such as `SS` or `bb`; ask once if none exists), and `<N>` counts up per concept (`no1`, `no2`, `no3`, then continue after the highest number already in the delivery folder). Upload into the game's `video/cpi` and `video/trailer` folders; never overwrite an existing file there.

**Reframing a landscape game to 9x16 or 4x5.** Capture the runs at a higher resolution (3840×2160 for a 1920×1080 master) so every output is a downscale: the master is the whole frame, 9x16 is a full-height 1215×2160 window, 4x5 a 1728×2160 window. `edit_video.py` reframes automatically when the output aspect differs from the capture: the window follows the recorded pointer during drags (the tray card and the drop both stay in view), otherwise the fight (`reframe_x: "action"`, the median position of recent native events), on a smooth spring. Captions shrink to fit, and the end card must lay out for portrait (logo within 92% of the width). Check the how-to beat in the narrow cut: the card being dragged, the drop and the FIGHT press must all be visible.

Capture and deliver in the game's native orientation first (default of this kit). Feed placements prefer 9:16 or 4:5; if the user asks for those, reframe a landscape game honestly (crop on the action with a native camera zoom, or letterbox) — never stretch, never fake a portrait UI. Record the platform specs used and their check date.

## Trailer versus CPI

| | CPI test video | Trailer / brand video |
|---|---|---|
| Goal | Installs at low cost; measured by hook rate, watch time, CPI/IPM | Present the game (store page, socials, publisher review) |
| Editing | Minimal: transitions for flow, zoom | Freer: titles, mode labels, montage rhythm, end card |
| Start | Action at frame 0 | Can open with a short title beat |
| Text | Minimal or none | Captions and title allowed |
| Gameplay | Real, continuous, input visible | Real footage, may be cinematic |

## Capture recipe that worked (adapt to the target)

- Drive the game with a **scripted step list** (frame → action: drag item to world point, tap object, hold use button N frames with aim drag, tap card, summon enemy, camera tween, follow front line). Each action calls the same game method the UI calls and logs an event; the adapter records frames, pointer telemetry and native events every frame. One script per scenario makes retakes cheap.
- Plan each scenario on a map probe screenshot: convert screen pixels to world units, place actors where the outcome stays in frame (e.g. a line on a ledge next to lava/acid so a blast throws them in, shooters on different heights so they do not hit allies).
- Use the game's camera: close (readable) while setting up, a short native zoom-out just before a big blast, follow the front line in team battles. Post crops above ~1.3x look soft.
- With permission, stage for spectacle and pace: spawn points moved to midfield so armies meet in 2–3 s, scripted enemy waves, big budgets, low enemy base health so the payoff (tower collapse/win) happens inside 30 s, temporarily unlocked characters/weapons, the game's ad-break or tutorial timers postponed. Report every staging change.
- Capture 20–40 s per scenario; the edit picks the hook from the strongest moment and trims walking/waiting.

## Edit recipe

Write one edit spec per video and render it with `scripts/edit_video.py` (see media-tools.md); the hook is simply the first shot.

- Hook = the strongest real moment cut so the action starts at frame 0–2 (check `hook_check.py`; move the in-point to the first flash/impact frame, not a few frames before it).
- Then rewind to the start of that situation, keep it continuous, and hide dead time with one or two transitions (flash on a blast, whip between angles, zoom-in into a closer shot). Trailer: more transition variety (dip, push, zoom) and captions.
- Dense explosion mixes overshoot after AAC: limit true peak with headroom (the kit's `mix_audio.py` limits at 4x sample rate; use a −4.5 to −6 dB ceiling when the final file still measures above −1 dBTP).

## Checks before delivery (in addition to the video workflow)

- `python3 scripts/hook_check.py --video <file.mp4>`: motion in frame 0, no static span in the first 3 s, phone-size strip of 0–3 s. Look at the strip: would you stop scrolling?
- Watch each video muted, at phone size: is the hook clear without sound, and is "how to play" clear by about 8 s?
- Confirm every shot is real gameplay of this build and that the input shown matches the recorded native input.
- Report per video: hook, scenario, staging used, sound, open issues. Do not claim hook rate or CPI performance; those come only from the live ad test.
