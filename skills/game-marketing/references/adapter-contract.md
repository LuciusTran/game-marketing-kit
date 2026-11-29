# Target-game adapter

Read before implementing engine code. The portable boundary is **intent → native input → game simulation → rendered observation**. Bind to existing APIs rather than copying a previous game's internal classes or private field names.

## Discover before staging

Record these facts in `game-profile.json`:

| Capability | Evidence needed |
|---|---|
| Target | Repository/build, engine/version, scene/level, exact connector instance |
| Native mechanic | Real press/move/release/action entrypoints, selection and submission order |
| Motion | Endpoint solver vs native freehand vs direct control; reachable region, current direction, turn limits, actual trajectory |
| Presentation | Live game camera, projection/FOV/aspect, UI ownership, render pipeline, visible effects |
| Geometry | Actual terrain heights, scene extents, mesh bounds, safe view angles |
| Audio | Licensed sources, real event samples, effect-to-sound mapping |
| Scope | Authorized staging, editable files, saving/publishing boundaries, final-test stop |

Measure an ordinary gameplay sequence before capture modifications: select/press, mid-action and release/consequence. Preserve its routes, reachable-area display, movement timing and UI styling unless the brief explicitly permits a presentation change. A freehand-looking gesture may still target a single native endpoint; do not replace that solver with a polyline. Never move actors along a second hidden trajectory while displaying a captured copy of a different route.

## Adapter operations (language-independent)

These are responsibilities, not APIs assumed to exist:

```text
inspect_target() -> capabilities + project identity
snapshot_state() -> restoration record
mount_native_level_and_stage(authorized_profile)
invoke_native_input(action, output_frame)
step_simulation(sim_dt)                 # if deterministic stepping is supported
read_live_game_camera() -> pose/projection
apply_temporary_presentation(shot, t)    # camera/UI/skin only as authorized
render_and_observe() -> frame image + actual displayed state
observe_native_effects() -> visual-event IDs and first-rendered frames
audit_all_projectiles() -> launches/outcomes/timeouts
restore_state(record)                   # success, failure, cancellation
```

Do not claim fixed stepping when the engine only offers real-time capture. Record dropped/duplicated frames and timing uncertainty. Use output-frame time for editing; retain simulation time separately. When averaging subframes, define which sample measures pose and how visible-effect onset maps to the final averaged image.

## Runtime lifecycle

Allocate a new run directory. Start with `complete=false`, new `run_id`, no inherited success marker. Validate compilation/configuration before entering capture. Snapshot time settings, editor resolution, camera/control ownership, original material/skin references, UI alpha and input offsets. Each temporary change must have a restoration path.

Observe native submit ordering: a bot may already be committed when its submit event fires, or the final side's submit may start simulation immediately. Use the game's supported suppression/allowlist mechanism at the correct point; do not assume calling a method named Disarm has an effect. Verify resulting logical state and launches. Watch projectiles outside the frame too. Timeout limits are brief-specific; use simulation and presentation clocks deliberately, especially under slow motion.

Complete only after the last image and log are flushed, simulation stops as intended, and restoration is recorded. Retain failure reason and partial logs. Rendering a failed/incomplete capture as an approved take is prohibited. Avoid long blocking engine calls: arm/start, poll observable progress, then collect evidence.

## Engine choices

- **Unity:** use [unity-adaptation.md](unity-adaptation.md). Prefer installed MCP, editor API or an explicit editor utility. No baked dependency on `Full`, CodeDom, URP or particular vehicle classes.
- **Unreal:** identify the actual pawn/controller, input layer, game camera and sequence/movie capture pipeline. A Level Sequence may control presentation but must not replace gameplay consequences. Verify clock/tick ordering and UI capture inclusion.
- **Godot:** identify input dispatch, the active scene/camera, physics tick and viewport/image capture. Confirm transforms/projection and UI inclusion before mapping evidence.
- **Other engine / prerecorded footage:** use supported capture/export APIs. Do not promise runtime telemetry from video alone. Mark unavailable measures not measured and use a feasible review scope.

The latter engine notes are integration responsibilities, not tested implementations. Inspect the target version's actual API/docs before writing its adapter.

## Normalize evidence

Implement [evidence-contract.md](evidence-contract.md) at the boundary; never make the validator depend on proprietary game types. Normalize screen coordinates to top-left pixels and normalized boxes, define world units, quaternion order and depth convention. Keep actor/event identity stable. Measure routes from the real renderer and movement from actual actors, never from desired command coordinates alone.

At minimum, test one real action and its consequence before a full creative: input delivered, native visuals match the reference, resulting motion matches the displayed plan where applicable, current camera/UI is captured, visual event is observable, and all temporary state restores. This target-game probe is separate from the kit's synthetic helper tests.
