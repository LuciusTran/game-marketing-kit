# Gestures and native route fidelity

Use this reference for visible touch, drag or cursor interactions. The invariant is **real input -> native game state -> native rendered feedback -> matching gameplay outcome**. The active brief determines the gesture style and permitted staging. The numeric profile below comes from one 1080 x 1920, 60 fps capture and must be adapted.

## Discover the interaction model first

Trace the game's actual pointer/input path, selection logic, coordinate conversions, reachability constraints, route solver, route renderer and execution logic. Capture an ordinary interaction without creative overrides at press, mid-drag and release. These frames are the baseline for route color, opacity, width, arrows, reachable area and selection feedback.

Distinguish native mechanics before animating the hand:

| Native mechanic | Correct capture behavior |
|---|---|
| Single destination planning | Move a pointer toward one reachable destination and let the game re-solve the entire path. The route may curve differently from the finger trajectory. Shape the plan through permitted start position, initial heading, destination and timing staging. |
| Freehand/progressive polyline input | Feed progressive pointer samples through the game's existing drawing input. Let the game own simplification, collision checks, route rendering and command creation. Measure progress against its actual accepted/rendered points. |
| Waypoint planning | Use the real waypoint-add/confirm actions in their actual order, including visible feedback required by the brief. |

A Catmull-Rom trajectory for the **hand** does not authorize writing that curve into the game's route. Do not inject a polyline, overwrite a planned path/order flag or display a route copy merely to make a gesture look correct. In the source endpoint-planning game, this workaround passed fingertip checks but produced actors moving roughly 24 game units away from the displayed route. The later corrected brief explicitly rejected it ([provenance](lessons-and-provenance.md)).

Check constraints before recording. An unreachable destination can leave the route head clamped at a boundary while the finger continues moving. A scenic route is not valid if execution cannot follow it. Use nonmutating route previews when available to compare permitted staging candidates.

## Anchor the pointer to observed feedback

Record separate values for the raw input coordinate, accepted game target, displayed route head and fingertip anchor. Document coordinate origin, resolution, viewport, canvas scale, camera and any screen-to-world conversion. Convert coordinate systems once at explicit boundaries.

Read the route head from the **actual renderer after it updates**, not from the command destination or a cached trajectory. For a LineRenderer, use the real terminal vertex and apply its transform when it uses local space. Adapt for meshes, splines or UI-rendered paths, including any displayed arrowhead offset. A hidden, disabled or empty path has no valid visible head; do not replace it with a convenient expected coordinate.

Some games intentionally lift the target above a touch point to avoid finger occlusion. Detect this before placing the overlay. Choose and report one approach appropriate to the brief:

- Temporarily set the capture presentation offset to zero if this preserves native mechanics; save and restore the original value on completion, cancellation and failure.
- Preserve the game offset and place the visual fingertip at the rendered head with a small, intentional occlusion allowance, while logging the real input separately. Report this as a presentation adjustment.

Do not copy the source game's private field name or hardcoded reference height. Re-measure on the target viewport and after any crop or resize. Save the fingertip anchor in asset metadata, transform it with every resize/rotation, then position the transformed anchor rather than the PNG corner or center.

## Make the gesture continuous

Use an explicit state sequence: enter -> hover -> press -> drag -> lift -> glide to the next action -> exit. Input down/move/up must occur at the matching visible phases. Do not trigger a selection change before the visible press. For UI, obtain the actual current button/card rect and press inside it; account for canvas scaling and layout motion.

A centripetal Catmull-Rom curve through a few screen-space control points works for hand motion. Extrapolate endpoints or handle coincident knots safely. Build a cumulative arc-length table and sample by traveled distance so uneven control-point spacing does not create accidental speed pulses. Apply a smooth acceleration/deceleration profile to that distance. Keep micro-motion small, smooth and tapered to zero at contact endpoints. Independent gestures need not be perfectly mirrored.

Use hover height, subtle scale and shadow changes to distinguish touch from lift. Keep the fingertip readable without covering the subject or action. Choose an existing project hand asset or create/source an asset according to the user's style and rights requirements; do not inherit the source campaign's particular art-source restrictions as a universal rule.

Native submit logic may automatically select the next actor or retire skill cards. Coordinate the hand timing with those observed transitions. For a requested fade, inspect the skill cards as well as the submit button; see [camera and UI continuity](camera-and-continuity.md). Do not disable gameplay logic to force a visual schedule.

## Evidence and configurable example thresholds

Record per output frame: frame/time, gesture state, actor/target ID, raw input, fingertip position, route-head validity and position, fingertip error, rendered route length, accepted destination and applicable UI rect. Also retain the actual committed route and sampled actor movement for outcome validation.

| Check | Source tactical example; tune to target game |
|---|---|
| Finger to real route head during drag | At most 40 px at 1080 x 1920 |
| Press near subject | Within 25 px of the chosen subject center, or use the actual hit region |
| Per-frame fingertip displacement | At most 60 px at 60 fps |
| Gesture speed profile | 0.10-0.15 s acceleration, 0.15-0.20 s deceleration, about 0.9-1.1 s total drag |
| Hand micro-motion | At most 5 px, 1.5-3 Hz, tapered at endpoints |
| Entry / press / lift / glide / exit | About 0.17-0.23 s / 0.067 s / 0.083 s / 0.17-0.27 s / 0.13-0.20 s |
| Submit-button preview | Visible at least 0.4 s before contact |
| Route consistency at release | Rendered route matches committed native path within 0.3 game units |
| Executed path consistency | Each actor stays within 1.0 game unit of its committed route; endpoint within 1.0 unit at turn end |

Pixel thresholds need deliberate scaling for resolution and aspect ratio; world tolerances need target-game scale and mechanics. Obstacle avoidance, dynamic targets or intentionally stochastic movement may require different outcome checks. Document that choice rather than claiming an unrelated source threshold passed.

Check that no new route appears before its actual press, except a pre-existing order explicitly requested by the brief. Check reachability, gesture-state continuity and the real button hit region. **For native freehand drawing only**, compare the growing route's accepted length with the traced input; do not impose this test on an endpoint solver whose whole curve is re-solved each frame.

Deliver press/mid-drag/release comparisons against ordinary gameplay, phone-size contact sheets and an enlarged route/fingertip sample. Validate execution after the planning segment, not only the attractive gesture. Synchronize touch, drag, lift and button sounds to visible phases using [audio synchronization](audio-sync.md).
