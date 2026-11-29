# Evidence contract v1

Use this contract when implementing a game's capture adapter or interpreting
`scripts/validate_evidence.py`. Numeric `schema_version: 1` is required. Python
uses only its standard library; final encoded-media verification additionally
requires an available `ffprobe` executable. No package installation or download
is performed by the validator.

```sh
python3 -B scripts/validate_evidence.py --manifest <run>/capture-manifest.json --policy <creative-workdir>/review-policy.json --output <run>/verification.json
# If ffprobe is not on PATH, append: --ffprobe /path/to/ffprobe
python3 -B scripts/test_validate_evidence.py
```

On a restricted host, set `CREATIVE_TEST_TMP` to an existing writable directory
before running tests. Every test uses and cleans its own temporary directory.
Tests use synthetic measurements and mock the media probe; they test validator
behavior, not a game's capture quality. Real-media integration must run ffprobe.

## Status and trust boundary

- `pass` / exit **0**: all applicable technical checks have measured results
  within the declared policy, and any required external disposition is present.
- `fail` / exit **1**: at least one check observed a violation.
- `incomplete` / exit **2**: missing files, unsupported/missing measurements,
  absent policies, unavailable ffprobe, or missing required external review.
- Individual checks use `pass`, `fail`, `not_measured`, or `not_applicable` and
  always include `observed` and `scope`. A known failure takes precedence over
  incomplete checks in the aggregate.

An applicable check with missing measurements is `not_measured`, including an
optional check. It cannot silently count as a pass. `not_applicable` requires an
explicit policy with `required: false`, `applicable: false`, and a specific
nonempty `reason`. Capture integrity cannot be waived. A required check cannot
be marked not applicable. Unknown check IDs stay `not_measured`.

This script consumes adapter measurements. It does not extract camera, object,
pointer, UI or sound-event measurements from pixels/audio, prove an adapter is
honest, or approve creative quality. `human_creative_review.status` always stays
`not_measured`. Human review of clarity, authentic appearance, pacing and final
playback remains separate. Do not summarize a synthetic or incomplete report as
“the game passed.” The report explicitly labels `synthetic: true` fixtures.

## Files and final-output timeline

All manifest path references resolve relative to the manifest's directory,
including external review evidence. Absolute paths work but are less portable.
Use UTF-8 JSON and JSONL (one object per nonempty line). Keep run artifacts
together in a new run directory. A run ID must be unique to the current capture;
never copy a prior completion marker to a new run.

Manifest fields:

```json
{
  "schema_version": 1,
  "run_id": "current-unique-run",
  "synthetic": false,
  "complete": true,
  "expected_frame_count": 600,
  "fps": 60,
  "width": 1080,
  "height": 1920,
  "frames": "frames.jsonl",
  "events": "events.jsonl",
  "audio_audit": "audio-audit.json",
  "source": {
    "run_id": "current-unique-run",
    "complete": true,
    "final_media": "final.mp4",
    "final_media_sha256": "64 hexadecimal characters computed from final.mp4"
  },
  "mechanics_fidelity": {"status": "not_measured"}
}
```

`source.complete` declares the complete frame and event inventory was exported,
not merely that recording started. `complete` is set only after final output and
audits exist. The validator compares run IDs across source, frames, events and
applicable audio audit; hashes the final file itself; and runs
`ffprobe -count_frames` to compare actual video frame count, dimensions and FPS
with the manifest. A missing/invalid media probe is incomplete. Variable frame
timing is unsupported in v1 and must be normalized to constant output FPS.

Frame indices are zero-based, contiguous and in file order from
`0` to `expected_frame_count - 1`. Every row's `time_s` equals `frame / fps`
within 1 microsecond. Width, height and FPS must match the final manifest.
Source ticks, engine update counts, source-video frame numbers and slow-motion
simulation frames are not output frame indices.

Trim, time-remap, crop, reframe and end-card composition change the final
timeline. Produce a new final manifest and correctly mapped measurements;
never pad a telemetry file by repeating gameplay values over a graphic card.
Use separate shots and justified per-check applicability for nongameplay
segments. Pixel measurements must correspond to the final canvas. Changing the
encoded file invalidates its old hash and decoded-audio audit.

`audio_audit` may be omitted for a silent clip when `audio_sync` is explicitly
not applicable. `events.jsonl` still exists and can be empty when no applicable
event-based check requires events. For any required event-based check, an empty
event inventory is not success.

## Per-frame adapter fields

Required on every row: `schema_version`, `run_id`, `frame`, `time_s`, `shot_id`,
`fps`, `width`, `height`. Optional `image` references an exported output-frame
image relative to **frames.jsonl's directory**; media review tools require that
field to build image contact sheets. The validator does not open those images.

Other fields are required when their check applies:

| Field | Measurement and meaning |
|---|---|
| `camera.position`, `camera.pivot` | Three finite world-coordinate numbers using one consistent coordinate space. |
| `camera.rotation_xyzw` | Actual rendered camera quaternion, unit length within 0.01; sign-equivalent quaternions are treated identically. |
| `camera.yaw_unwrapped_deg` | Continuous unwrapped yaw, not a value wrapped to 0–360 or -180–180. |
| `subjects` | Complete inventory of relevant subjects, each with stable `id`, semantic `role`, boolean `visible`, normalized `bbox: [x,y,width,height]`, and linear positive `camera_depth` when depth matters. |
| `sky_fraction` | Measured fraction of the final frame occupied by sky, from 0 to 1. |
| `ui` | Actual rendered opacity by named channel, e.g. `{"tutorial": 0.5}`. A helper tween variable is not a substitute for the composited channel. |
| `time_scale` | Actual applied simulation/playback time scale for this output frame. |
| `smoke.creative_count` | Count of visible creative-added smoke effects. Native gameplay FX remain separate (`native_effect_count` may be recorded). |
| `finger`, `routes` | State-aware measurements defined below. |

Normalized subject boxes use a top-left origin, x divided by output width and y
by output height. Keep the projected bounds **unclipped**, so cropping cannot
hide an edge violation. `visible` requires actual rendered visibility and
viewport intersection; a collider existing offscreen does not qualify. The
validator rejects visible boxes with no viewport intersection. Depth is distance
along the rendered camera's forward axis, not world z, screen y, or Euclidean
camera distance. The adapter must account for occlusion in `visible`; this script
cannot recover it from bounding boxes.

Every visible subject participates in pairwise overlap, including enemy-enemy
pairs. Intersection area is divided by the smaller box area. Margin and height
constraints apply only to the policy's designated `hero_role`. Large or partly
clipped background enemies are not subjected to hero framing rules.

Background placement is a **fraction of output frames**, not a fraction of
enemies. A frame qualifies when at least `min_background_enemies` visible,
viewport-intersecting enemies have greater camera depth than the declared hero
reference. `hero_depth_reference: "centroid"` uses the arithmetic mean depth of
visible heroes; `"furthest"` requires enemies behind every visible hero. The
report gives `qualifying_frame_count`, `total_frame_count` and their ratio.
Select the PLAN/GAME/other shots for which this composition is required.

## Camera continuity and deliberate cuts

Quaternion delta is `2 * acos(abs(dot(q0,q1)))` in degrees. Position delta is
camera displacement divided by the previous camera-to-pivot distance. Yaw speed
is the unwrapped-yaw difference divided by output time; the checked acceleration
proxy is the absolute change of successive yaw speeds in degrees/second.

Adjacent output frames are checked **across shot IDs**. Renaming a shot cannot
hide a camera jump. A deliberate cut needs an explicit policy entry:

```json
"permitted_cuts": [{"frame": 240, "reason": "Brief requires a hard cut to the result card."}]
```

This exempts the pair ending at frame 240 and the yaw-speed comparison across
that cut. It does not exempt other joins. A scope with no sufficient consecutive
measurements is `not_measured` rather than a zero-delta pass.

## Pointer and native route evidence

`finger.state` is one of `hidden`, `enter`, `hover`, `press`, `drag`, `lift`,
`glide`, `transit`, `exit`. `visible` must match the state. Every visible state supplies actual
`head_px: [x,y]`, the fingertip anchor in **final output pixels**. Steps use those
positions, including shot boundaries. Hidden directly to press/drag fails;
the start of a selected scope is treated as hidden, so include the gesture entry.
The media renderer's pointer instruction uses `tip_px`; evidence deliberately
uses `finger.head_px` for the actual observed anchor after composition. A planned
pointer instruction is not automatically an observed measurement.

An actor press provides `target_kind: "actor"`, `actor_id`, and actual projected
`actor_center_px`. A UI press provides `target_kind: "ui"` and the actual
`button_rect_px: [x,y,width,height]`. The validator checks center distance or
button containment only while pressing. Dragging away from an actor is expected.

The policy's `finger.thresholds.route_mode` controls route-specific evidence:

- `endpoint`: native game solves a route to one endpoint. The complete native
  solution may appear immediately and change as the endpoint moves. Do not apply
  freehand growth/press-length restrictions or replace this solution with a
  hand-drawn polyline.
- `freehand`: use only when the game's native mechanic is freehand drawing.
  `min_press_route_length_px` and `max_press_route_length_px` apply during actor
  press only; zero length is valid when the minimum is zero. Drag route length
  is not limited by the press constraint.
- `none`: a puzzle swap or UI action with no rendered route. Route inventory
  and route-head checks are not required. Pointer visibility transitions, step
  and press alignment are still measured.

For endpoint/freehand modes every selected frame includes `routes`, a complete
inventory of native routes (an empty array explicitly measures none). Each route
has `actor_id` and `rendered`. Rendered entries also have `head_source:
"rendered_path"`, `head_px` projected from the actual last rendered route point,
and measured `length_px`. Input targets, hidden planner commands and duplicated
guide curves are not rendered-route measurements. During drag, fingertip/head
distance is checked only against that actor's actually rendered route head.

Route lead is computed per actor as `first_press_frame - first_rendered_frame`:
positive means the route appeared early; negative means it appeared after press
and is allowed by the example maximum of zero. Explicit
`preexisting_route_actors` handles intentional routes present before the gesture.
An unexplained rendered route without a measured press fails. Keep the full
gesture and route history in the selected scope.

These metrics cannot prove native movement. For example, a fingertip aligned to
a fabricated path can pass a distance test while actors drive elsewhere. Review
native input/planner preservation, the rendered/native route at release, actual
movement against the native expected trajectory, and final endpoint error.
For a tile game, this means native swap input and the actual tile animation
trace. Do not claim the generic route geometry check verifies those mechanics.

## Event log and temporal checks

Every event has `schema_version`, current `run_id`, unique nonempty `id`, `type`,
integer output `frame`, and matching `shot_id`. Events must come from actual
game/rendered events, not intended timings alone. Applicable event inventories
must be complete; the script cannot discover a missing event from video pixels.

| Type | Additional fields and interpretation |
|---|---|
| `ui_fade` | `end_frame`, `channel`, `from`, `to`; explicit channel transition. |
| `time_ramp` | `end_frame`, `from`, `to`; explicit change of applied time scale. |
| `missile_launch` | Unique run-wide `missile_id`. |
| `missile_hit`, `missile_flares`, `missile_detonation` | Same `missile_id`; terminal resolution. |
| Game-specific sound cue | Any stable type listed in `audio_sync.thresholds.required_event_types`. |

Fade/ramp endpoints are inclusive. `min_frames` means at least that many changed
frame intervals between the endpoints, not merely an event window that long.
Values must reach declared endpoints within tolerance and progress monotonically.
Every declared UI channel needs an explicit event, and all events in scope are
checked. This catches a long “fade” window containing one abrupt opacity jump.

Each selected missile launch must resolve exactly once by hit, flares or
detonation within `timeout_frames`, even if it leaves the viewport. Offscreen,
missing or ambiguous terminal events cannot pass. A launch near the clip end is
still unresolved if its outcome is cut away. Complete event inventory remains
an adapter responsibility.

Smoke policy declares shot IDs explicitly and limits `max_creative_count` in
each frame, default zero for the tactical PLAN/GAME example. Native FX are not
silently removed or included in that creative-effect count.

## Decoded final audio audit

```json
{
  "schema_version": 1,
  "run_id": "current-unique-run",
  "complete": true,
  "decoded_final_audio": true,
  "final_media_sha256": "same SHA-256 as source.final_media_sha256",
  "events": [
    {"event_id": "launch-1", "visual_frame": 180, "audio_sample": 144400, "sample_rate": 48000}
  ]
}
```

Measure onset sample positions by decoding the **final muxed output** with its
presentation timeline aligned to video frame zero. Pre-encode WAV timing,
scheduler timestamps and requested clip offsets are insufficient. Account for
codec priming/timestamps when the decoding tool exposes them. The adapter must
identify actual cues; this script does not perform onset detection.

Delay in output frames is `audio_sample / sample_rate * fps - visual_frame`.
The example policy allows 0 through +1 frame. A different brief may explicitly
set different limits. Every required visual event needs exactly one audit row;
missing one row, empty required types or no measured events cannot pass. Every
listed audit event must reference an existing visual event, and the audit's
visual frame must agree. Extra asserted `status: "pass"` fields are ignored.

## Policy adaptation and external mechanics disposition

`prepare_project.py init` copies `assets/templates/review-policy.json` into the
creative workdir. That template is neutral: capture integrity and camera rotation
are required; every other check is declared `NOT CONFIGURED` (not applicable with a
reason). Enable the checks the brief needs and convert frame thresholds to the
output fps. `assets/examples/review-policy-tactical.json` keeps the original
tactical 60 FPS example (camera delta 6 degrees, position ratio 0.04, yaw-speed
change 60 degrees/second, overlap 0.15, hero margin 0.05, hero minimum height 0.06,
sky fraction 0.08, fades/ramps 6 frames, missile timeout 90 frames) for copying
individual checks. Do not impose tactical enemy, missile or route mechanics on a
puzzle, racing or other game. A declared `NOT CONFIGURED` check is a scope
statement, not a pass; report it as such.

Every check policy separates `required`, `applicable`, optional `shots` (default
`"all"`, or a nonempty shot-ID array), and `thresholds`. Unsupported checks need
an adapter or external review; an absence of telemetry is not a justification
for not applicable. Read each check's reported scope before interpreting it.

The template requires an external mechanics disposition.

Edited timelines: transition frames that blend two sources still need exactly one `shot_id`. Assign them consistently (for example to the outgoing shot) so that events and ramps (such as a UI fade that finishes during a transition) stay inside the shot whose frames carry them; list each blended frame in `permitted_cuts`. The manifest can carry:

```json
"mechanics_fidelity": {
  "status": "reviewed",
  "run_id": "current-unique-run",
  "reviewer": "named reviewer or independently validated adapter",
  "method": "Compared native input/planner behavior and actual actor/tile movement trace against the recorded native expected motion.",
  "evidence": ["native-baseline-review.json", "actual-motion-trace.jsonl"],
  "native_movement_preserved": true,
  "route_override_used": false,
  "actor_trace_compared": true
}
```

Use `status: "failed"` for a failed review. Missing identifiers, explicit
dispositions or referenced evidence files are incomplete. Native movement not
preserved, a route override, or no actual trace comparison fails this disposition
gate. A valid supplied review is labeled `externally_reviewed` and
`independently_verified_by_this_script: false`; the script checks its presence,
not the truth of its conclusions. Human creative review still stays unmeasured.

For a technical synthetic test with no game mechanics, policy may explicitly use
`mechanics_fidelity: {"required": false, "reason": "Synthetic code test only"}`.
Do not use that test exemption to deliver a real game without its required
authenticity review.

## Included examples

`assets/examples/` contains only four synthetic output-frame rows and matching
synthetic events/audit. `synthetic: true` and explicit fixture notes identify
them. The absent `synthetic-final.bin` and placeholder hash intentionally prevent
the examples from being delivered as a verified capture. Tiny fixtures do not
satisfy the production six-frame fade/ramp policy; unit tests deliberately use
two-frame thresholds. No real game has been captured or audited by these files.
