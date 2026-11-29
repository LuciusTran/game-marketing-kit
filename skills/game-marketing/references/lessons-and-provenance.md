# Lessons, provenance and evidence limits

These references distill an existing Unity capture workflow for adaptation to other games. They are instructions and lessons, not a tested target-game integration or a redistributable copy of the source game's art, music or capture implementation.

## Origin

The guidance was distilled from an earlier internal Unity creative-production workflow for a portrait, touch-driven tactics game (campaign brief, camera and finger guides, review notes, a limited test report and the capture code that implemented them). None of that project's files, art, audio or code ship with this kit; only the reusable lessons below do. A target project must supply its own scene, input adapters, cameras, UI hooks, effects, audio, assets and approved staging.

## Requirements, tactics and corrections

The original user required authentic gameplay feedback, readable visible interactions, continuous requested camera motion, coherent UI/lighting transitions and sound aligned to the actual picture. The exact map, actor roles, story beats, UI visibility, skin treatment, music style and delivery profile belonged to that campaign.

For another game, follow its active brief and discovered mechanics. The 1080 x 1920 / 60 fps numbers in [camera](camera-and-continuity.md), [gestures](gestures.md) and [audio](audio-sync.md) are a configurable tactical example. Do not turn a local radius, pitch, duration, game-unit tolerance, art-source restriction or approval sequence into a universal rule.

When source documents disagree, retain the chronology and authority of explicit corrections. The initial review blamed a pointer curve and encouraged a freehand solution. A later correction explained that the actual game only planned one destination and rejected that workaround. Some source code still contains the obsolete polyline injection; copying it would reproduce the defect.

## What the failures teach

| Observed issue | Reusable decision |
|---|---|
| Finger about 225 px below the route head | Inspect the game's touch offset and coordinate transforms; measure the actual rendered head. Command coordinates alone are insufficient. |
| Progressive route looked good but actors missed it by up to 24.5 and 23.6 game units | Validate input, displayed path, committed path and actual movement as one chain. Never force a freehand route into an endpoint mechanic. |
| Capture changed route opacity/width and hid reachability | Compare ordinary gameplay and creative press/mid-drag/release frames. Native styling is part of mechanic fidelity. |
| A low telephoto shot that worked for one enclosed subject failed for an open formation | Choose the rig from real scene geometry and the current subject relationship. Do not universalize a successful shot recipe. |
| Projected vehicles merged into an unreadable silhouette | Measure all relevant projected pairs, including opposing actors, and inspect at phone size. |
| Linear crane revealed an invalid horizon and froze simulation | Use a continuous path around a look target, retain simulation progression, and match the live gameplay pose at handoff. |
| Skill cards retired before the planned shared UI fade | Inspect native selection/submit tweens and effective visible state, not merely a parent alpha property. |
| Sun tracked camera yaw, changing shadows during orbit | Preserve environmental lighting and ramp only intended presentation changes. |
| Logical kill time preceded visible explosion | Spot sound to verified rendered FX and measure the final encoded output. |
| Numerical checks passed while the composition still missed its purpose | Keep semantic/visual acceptance and measured checks distinct. Report each requirement with evidence and coverage. |

## The source test was not an overall pass

The KB2 A/B tests each reported **28/28 implemented automatic checks**. That did not mean every brief requirement passed.

- Enemies intersected the viewport in **92/108 orbit frames**, but were actually in the requested background in only **16/108 frames**. At least half the orbit required **54/108**. The automatic pass summary did **not** include this background requirement. Later approval of the camera flight does not supply missing evidence for that metric.
- Finger alignment passed, but the later review rejected the injected route, altered styling and incorrect execution. The report's original claim that this was a valid route solution was superseded.
- The orbit used a user-approved radius/height exception for that scene. It is evidence that framing needed adaptation, not permission to change another project's brief without explanation.
- Magenta coverage was measured for the cinematic flight, not separately for planning/gameplay. Those portions were reported as not measured, with frame-sheet inspection instead.
- No camera source switch occurred, so camera-switch color comparison was not applicable; reporting zero error would have implied a test that did not happen.
- Full aftermath/end-card dissolve, slow-motion, kill/missile FX onset and several full-story outcomes were not exercised by the short tests. The presence of implementation code did not demonstrate them.
- Particle/frustum logging did not establish pixel-level visibility through occluders. The muzzle event was inspected in sheets; other effect types needed their own evidence.
- Audio onset was measured on decoded final AAC, but no subjective playback/listening review was performed. Loudness and correlation do not prove that the mix sounds good.
- A simulated guard audit exercised a detection branch; it was not an end-to-end real-projectile failure test.

## Reporting discipline for future work

For each active requirement, record **passed, failed, unmeasured, unexercised or not applicable**, its exact scope and supporting artifact/frame interval. Separate author intent, implemented behavior, observed output and user-approved exceptions. Keep original and revised evidence distinguishable.

Use small representative probes to expose integration problems before a full render: native gesture plus execution, the full camera flight and UI transition, and a visible effect with final encoded sound. Choose probes from the requested mechanics; the source campaign's exact test count is not a prescribed workflow.

Do not claim a target migration, realtime playback review, subjective listen, full-story acceptance or successful cleanup without observing it. The portable package helps another agent identify and validate these obligations; it does not supply that evidence in advance.


## Later lessons (landscape 2D physics sandbox with PVP, 30 fps)

- Script defaults silently produced 60 fps portrait workspaces; the init command now requires width, height and fps.
- A tactical policy used as the default template made unrelated games fail/incomplete; the template is now neutral and the tactical one is an example.
- Wide-shot ragdoll action reads poorly on phones. Capture with the game camera zoomed on the action (2x-ish) instead of relying on post crops; post crops above about 1.3x look soft.
- Staged fights need line-of-fire planning: put shooters on different heights or sides, stagger fire start times, and keep heavy weapons off small platforms, or allies hit each other and everyone dies in two seconds.
- Dense identical gunshots are hard to audit; use a narrow correlation window and report unmeasured cues instead of widening tolerances.
- Committing deliverables on a separate branch removed them from the working tree after switching back; copy to the delivery folder first.

## Later lessons (CPI batch, same game)

- A publisher CPI page was login-gated; the user's pasted notes were the source. Record what could not be read.
- First takes started with empty seconds (armies walking from far bases) and tiny characters; moving spawn points, closer cameras and native zoom-outs fixed it.
- A "set base health" API changed only the score field; the real health lived in the tower component. Verify staging changes on the object the game actually uses (log the value per frame).
- Hook in-points a few frames before the flash failed the frame-0 motion check; trimming to the first impact frame fixed it.
- A per-sample limiter at −1.5 dBFS measured +2 dBTP after AAC; a 4x-oversampled limiter with −6 dB ceiling gave −3 to −6 dBTP.
- Item names with spaces broke a space-separated step script; use `_` for spaces in step files.
