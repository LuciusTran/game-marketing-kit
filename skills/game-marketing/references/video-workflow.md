# Video workflow

Produce a reviewable gameplay creative using the target game's real mechanics. This kit supplies a workflow, an adapter contract, editable project templates, a hand overlay, media helpers and evidence validation. It does **not** contain a universal game controller or a ready-made Unity scene. Implement the small adapter against the actual project before capturing.

All script commands below run from the installed game-marketing skill root, not this references directory. The shared project profile at `<project>/Marketing/project-profile.md` is the source of game identity and approved scope. The JSON game-profile.json is the video adapter/capture configuration; keep it consistent with that shared profile. The policy template is neutral (only capture integrity and camera rotation enabled); enable and tune the checks the brief needs before capture. A tactical 60 fps example lives in `assets/examples/review-policy-tactical.json`.

Before running initialization, resolve orientation, dimensions and fps from common requirements and the current project. Pass `--width`, `--height` and `--fps` explicitly to `prepare_project.py init`; do not let script defaults override the resolved brief.

Video kinds: a **trailer** presents the game (titles, montage, end card allowed); **CPI/UA test videos** follow [cpi-video.md](cpi-video.md) (action at frame 0, hook in 0–3 s, real gameplay with visible input, minimal editing, one hook per video). Decide the kind(s) from the request before planning shots; CPI explanation shots need the game UI and the player's input visible, so capture them with UI on and record pointer positions.

## Start with the target game

1. Read the user's brief, latest reviews and project instructions. Inspect the live scene, input flow, camera, rendering pipeline, UI, audio and available capture tools. Select the requested project/instance explicitly. Record constraints and authorized staging in `game-profile.json`; ask only for material information not recoverable from the project.
2. Read [adapter-contract.md](adapter-contract.md). Identify the real mechanic: endpoint targeting, native freehand paths, direct joystick, taps, etc. Capture an unmodified gameplay reference before modifying presentation. A finger tracking a replacement line is not proof of real gameplay.
3. Create a workspace with `python3 scripts/prepare_project.py init <creative-workdir> --game-name "Game name" --engine unity --width <W> --height <H> --fps <F>` (all three are required; take them from the resolved brief, e.g. `--width 1920 --height 1080 --fps 30` for a landscape game). Fill `brief.md`, `game-profile.json`, `storyboard.json` and `review-policy.json`. Paths to scripts are relative to this skill directory, not the game repository. Initialization never overwrites files.
4. Choose the smallest useful probes for the requested scope: an input/action probe, a camera transition probe, and a subject-readability still are useful for touch-driven 3D games. They are not mandatory for every game. If the user sets a test count or review stop, honor it; do not continue into a full master after that stop.

## Build only what the project needs

- For input/touch footage, read [gestures.md](gestures.md). Preserve the native route solver, reachable region, movement and visual style. For non-touch games, omit the hand.
- For cinematic movement, read [camera-and-continuity.md](camera-and-continuity.md). Use actual terrain and mesh bounds; preserve position, view direction and velocity at joins. Camera radius and height are scene-dependent, not portable meter constants.
- For engine integration and cleanup, use [adapter-contract.md](adapter-contract.md); for Unity specifics, also read [unity-adaptation.md](unity-adaptation.md). Prefer the available engine connector/API/CLI. Do not assume a connector exists or switch to Computer Use against the user's preference.
- For synchronized audio, read [audio-sync.md](audio-sync.md). Time sounds from rendered visual effects and audit the **final encoded mix**, not only placement commands. `scripts/mix_audio.py` mixes the project's own SFX from an explicit placement list and `scripts/audit_audio_sync.py` measures the encoded result; supply your project's licensed music/SFX, none are bundled.
- Before accepting metrics, read [lessons-and-provenance.md](lessons-and-provenance.md). It records failures that passed earlier narrow automated checks and identifies obsolete source implementations.

Keep capture presentation changes temporary. Snapshot and restore time, camera, input offsets, UI, materials and editor resolution in normal completion and failure paths. Leave scenes/assets unsaved unless the user authorized saving. Do not infer permission to change game rules, commit, publish or install unrelated tools from a creative request.

## Capture, render, verify

Use `prepare_project.py new-run <creative-workdir>` to allocate a unique run and incomplete manifest. Finish the adapter and emit normalized evidence as specified in [evidence-contract.md](evidence-contract.md). Record every output frame, each relevant projectile even offscreen, real input/rendered route/movement, actual UI opacity, camera pose and visual-effect events. Supply explicit not-applicable reasons for mechanics absent from this game; absent logs are not passing evidence.

Use [media-tools.md](media-tools.md) for executable commands; multi-shot trailers and CPI videos are cut with `scripts/edit_video.py` from a JSON edit spec saved in the project. `review_media.py` encodes captured frames, optionally composites the supplied hand from explicit pointer telemetry, dissolves into a supplied end card and builds phone-size/contact/transition sheets. It does not invent gameplay or automatically compose a sound mix. After encoding, measure sync on that exact file and bind the audit to its hash.

```text
python3 scripts/validate_evidence.py --manifest <run>/capture-manifest.json --policy <creative-workdir>/review-policy.json --output <run>/verification.json
```

Resolve failures in the authorized scope. Missing mandatory measurements make the result incomplete. A synthetic fixture validates the helper, never the target game. Frame sheets do not prove real-time playback or subjective audio quality; report exactly what was inspected/listened to.

## Deliver and stop

After the checks, copy the finished media into the shared delivery folder when one is configured: `python3 scripts/deliver.py --game "<Game Name>" --item video=<final.mp4> --item video=<report.md> ... --zip`, which also produces the single `<Game Name>/<Game Name>.zip` to send (see [common requirements](common.md#delivery-folder)).

Deliver the requested media, editable storyboard/profile, logs, metric tables, transition/sync evidence and report using `assets/templates/review-report.md`. Separate numerical checks, native-mechanics fidelity, human creative review, approved exceptions, and untested branches. In particular, measure enemies **behind** the subject when the brief requires background composition; visibility alone is insufficient.

Honor the user's review boundary. Report remaining defects candidly even if automated checks are green. Keep approved shots and prior takes intact. Reuse the accepted adapter and parameters for later variants only within the user's requested scope.

Bundled tactical thresholds are examples from a portrait 60 fps project. Adjust applicability, pixel distances, time durations and world units to the target brief; do not silently relax an explicit user requirement to make tests pass.
