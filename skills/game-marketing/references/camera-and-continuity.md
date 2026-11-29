# Camera and continuity

Use this reference when planning cinematic inserts or transitions into real gameplay. The active brief determines the required shots, framing, UI and delivery format. Values below are a **configurable example from a 1080 x 1920, 60 fps tactical capture**, not universal limits for other games. See [provenance and known failures](lessons-and-provenance.md).

## Fit the camera to the game

Inspect an ordinary gameplay frame before designing a rig. Use the actual scene geometry, subject bounds, terrain height, gameplay camera pose, lens and framing logic. Do not substitute a generic set or infer scale from a previous game. A source guide assumed a 62-degree gameplay pitch; the actual scene used 76 degrees.

Choose shots for the information they reveal. A high view can show a formation separating and approaching targets; a low tracking shot can show one subject crossing a suitably detailed environment. A camera angle that worked for one subject in an enclosed corridor can expose empty terrain, skybox and overlapping silhouettes on an open map. Inspect the intended view at phone size before building a full take.

For a formation, derive the pivot from current subject bounds or a weighted centroid. Biasing toward targets can retain tactical context, but does not guarantee that targets remain in the background. Fit radius, height, lens and yaw jointly; increasing distance alone can make all subjects unreadably small. Discover the usable camera envelope from the real map, including occlusion and edges.

## Continuous gameplay-to-cinematic flight

When continuous motion is requested, build one connected movement:

1. **Swoop:** start at the exact rendered gameplay pose and FOV. Move around a look target toward the cinematic rig, letting the look target transition from the gameplay focus to the subject formation.
2. **Orbit:** continue the same yaw direction around the moving formation. Preserve the velocity established by the swoop. Adjust radius and height as the formation spreads.
3. **Crane:** continue around the look target while increasing elevation and blending toward the **current** gameplay framing. Read the destination each frame if gameplay framing tracks subjects or auto-zooms. Match the final pose and FOV before returning control.
4. **Aftermath:** reveal the gameplay result using the gameplay camera when that best connects the plan to its outcome. Blend the final picture into the end card rather than interrupting the action arbitrarily.

Represent the flight around its focus with radius, yaw and pitch. A straight position lerp plus rotation slerp can dip toward terrain and expose an invalid horizon. Use a continuous unwrapped yaw and curves whose end velocities match the next segment; easing every segment independently to zero causes visible hesitation. Check moving-focus velocity too, not only yaw.

Keep simulation advancing through the flight unless a freeze is part of the brief. Record simulation delta and presentation time separately. Smooth requested time-scale changes; if the edit retimes the picture, remap events and audio through that same curve ([audio synchronization](audio-sync.md)).

If switching cameras or capture paths, match pose, lens/projection, aspect, culling, clear mode, exposure, color pipeline and post processing. Compare the actual frames on either side of the handoff. A pose match alone does not prove a seamless handoff. If one camera renders the entire sequence, report the camera-switch test as **not applicable**.

## Presentation must move with the camera

Preserve the environment's lighting during an orbit. Rotating the sun with camera yaw makes shadows orbit the subjects. Blend lighting, ambient and post-processing settings over time only when the brief calls for a change; preserve the original settings for cleanup. Avoid flattening ambient light merely to brighten dark subjects.

Fade **all relevant UI**, including skill cards, action buttons, route displays, range indicators and health bars. Inventory their real presentation components: effective opacity can be the product of a Graphic, CanvasRenderer and several CanvasGroups. A parent fade cannot help a card that a native retirement tween has already hidden, moved offscreen, pooled or deactivated.

Observe native UI transitions on submit/selection. If a shared capture fade is required, retain the actual visible presentation until that fade completes, and temporarily coordinate or cancel only the competing presentation tween/layout. Keep game input and logic functioning, then restore every affected presentation state. Do not preserve a fake copy of gameplay routes to hide changes in actual order state. Keep routes visible long enough to connect the plan to execution, subject to the brief.

For an end card, ramp the desired blur/darkening and dissolve into its background; synchronize title/logo emphasis with the chosen hit point. Validate the actual full ending, because a short camera test cannot exercise this transition.

## Measure the rendered composition

Log each output frame, and relevant subframes when motion blur or fast travel can hide violations. State which samples each metric covers.

| Measurement | Method and interpretation |
|---|---|
| Subject bounds | Project actual renderer bounds or a render mask. Check near-plane/behind-camera cases explicitly. Report screen margins and apparent size for required subjects. |
| Pair overlap | For **every relevant pair**, including opposing actors, compute intersection area divided by the smaller projected box area. Centroid spacing and same-team-only checks miss merged silhouettes. Confirm visually because boxes overestimate some shapes. |
| Targets in background | Require a target to intersect the viewport **and** lie farther along the camera forward direction than the foreground formation; also review occlusion and prominence. Merely being visible is a different metric. |
| Map coverage | Inspect real geometry and low-resolution frames for edges and empty regions. For an opaque map, a temporary diagnostic render with a distinctive solid clear color can estimate uncovered area. Sky, transparency and intentional voids need game-specific interpretation. Restore render settings afterwards. |
| Motion continuity | Record pose, look target, FOV, yaw speed, change in yaw speed, view-angle delta and camera displacement normalized by focus distance. Mark intentional cuts so they are not mistaken for continuity defects. |
| Simulation continuity | Record simulation delta/time scale and actor movement. A moving camera over frozen gameplay is not a continuous gameplay transition. |
| Handoff | Record final position, orientation and lens error relative to the live gameplay camera; compare picture color when changing rendering paths. |

For background coverage, define the required target set and use a denominator of **all frames in the shot**, not only frames where the target is visible. A useful depth test is `dot(targetCenter - formationCenter, cameraForward) > depthTolerance`, accompanied by visible-target evidence. The depth test alone does not prove readable composition.

## Example tactical profile: configure before use

These were source-brief acceptance settings. Preserve them only when applicable to the current brief. Recompute frame durations for the selected frame rate; world-distance tolerances depend on game scale.

| Item | Source example |
|---|---|
| Swoop / orbit / crane | 0.4-0.8 s / 1.8-2.6 s / 0.8-1.2 s |
| Formation orbit lens / downward pitch | 38-55 degrees vertical FOV / 25-45 degrees |
| Orbit margin / subject height | At least 5% from edges / at least 6% of image height |
| All-pairs overlap | At most 0.15 of the smaller box |
| Empty clear-color region | At most 8%; no visible map edge |
| Orbit target background coverage | At least half of all orbit frames |
| Orbit yaw speed | Mean at least 40 degrees/s, peak at most 150 degrees/s; no reversal |
| Adjacent-frame continuity at 60 fps | View-angle delta at most 6 degrees; displacement at most 4% of focus distance; change in yaw speed at most 60 degrees/s |
| Final camera handoff | Position error below 0.05 game units; orientation error below 0.2 degrees |
| UI / time-scale / lighting ramps | At least 0.10 s / 0.10 s / 0.20 s |
| End-card dissolve | Approximately 0.17-0.25 s |
| Camera-switch color comparison | Mean absolute per-channel difference at most 3/255, interpreted alongside real scene motion |

Review a contact sheet at delivery size and at phone size, plus consecutive frames around each transition (the source used 12 frames at 60 fps). Readability, meaningful action and the requested relationship between foreground and background remain acceptance criteria even when numeric checks pass. The source camera test passed its implemented checks while achieving only **16/108 background frames, below the required 54**.
