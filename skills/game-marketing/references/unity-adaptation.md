# Unity adaptation

Use only for a Unity target. This kit intentionally ships no capture class from the original project: such a class imports game-specific planners, vehicles, bot systems, scene paths and render behavior, including a route override rejected in later review.

## Tool and project identity

Select the exact project instance requested; read its state, version and compilation status. This workflow targets Unity `6000.4.12f1` unless the project explicitly requires another version. When the workflow launches Unity, try headless batch mode first with the matching Unity executable: `-batchmode -nographics -quit -projectPath <project>`. If batch mode fails (Unity exits with errors, the step needs rendering or Play mode, for example frame capture, which `-nographics` cannot produce, or the bridge cannot connect), fall back without asking: launch the same executable normally, `-projectPath <project>` without `-batchmode`/`-nographics`, and do the work there through the editor bridge or `-executeMethod`. The user does not need to watch or touch that window; never use desktop control (clicks, keystrokes, desktop screenshots) on it. Keep one editor process per project: reuse an editor that already has the project open instead of starting another, and close an editor you started once the work is done. Record in the report which mode was used and why batch mode was not enough. Tool schemas and API availability can differ. Read installed tool documentation and local package APIs, or official version-specific documentation as needed. If no compatible headless automation is available, inspect project code and prepare an editor utility or documented capture procedure; clearly state that live capture cannot yet run. Do not invent a live connection.

Use the compiler supported by that bridge (some older bridges support only C# 6); that is a local capability, not a universal skill restriction. Never persistently change transport/editor preferences merely to get a tool working without considering existing scope. Restore temporary transport changes.

## Implementation structure

Prefer an editor-only capture assembly or `#if UNITY_EDITOR` entry point. Implement target-specific bindings behind a small adapter. Keep shot math, normalized telemetry and offline rendering independent from the game's components. Avoid edits to shipping gameplay solely for a capture convenience.

Inspect the real input pipeline and submit subscribers, including their event order. Use actual selection, movement/action input and submission. Private reflection names in another game are not an API. If a target has no supported call, document the specific integration seam and test it against normal gameplay.

Read the live gameplay camera at the engine's appropriate stage; it may reframe every frame. A late presentation pass can temporarily override pose, but restore the underlying pose for the native controller's next update. Confirm update/late-update/render/coroutine ordering empirically. Locking a planning frame is only a presentation choice if the brief allows it; keep the player's input ray consistent with the displayed camera.

Screen capture and a dedicated RenderTexture may differ in UI, post processing, aspect, camera stack and color conversion. Prefer a consistent render path for a continuous flight. Validate color at any real camera-source switch. Render sentinel-magenta coverage separately without mutating the deliverable camera or leaving debug materials/layers applied.

## Temporary presentation and cleanup

- Clone a painted skin/material via the game's skin system when available, mark temporary objects not to save, retain original references and restore them. Do not edit shared asset materials in place.
- Preserve the map's ambient/light setup unless explicitly staging it. Interpolate presentation weights; don't rotate the sun with camera yaw.
- Hide visual UI layers without disabling gameplay logic. Snapshot real effective alpha, including ancestors and CanvasRenderers. Native selection/submit transitions can retire card objects independently of an END TURN button; preserve the actual visible cards only for the fade, suppress their retirement tween if needed, then release them. Re-check their content and interaction state.
- Track actual UI control rectangles, not hardcoded screen guesses. Layout may move controls and affect a camera's reserved HUD space. Check before/after submit, not just before capture.
- Use fresh run paths. Guard screenshot code after Play ends. Restore `timeScale`, simulation/capture timestep, Game view resolution, run-in-background, camera, input offsets, skin, temporary objects and delegates on success/failure/cancel.
- Do not save the scene, map, material or runtime-created skin as a side effect of capture. Compare source-asset hashes when unchanged assets matter to the brief.

## Field notes from later Unity projects (verify against the target)

- An MCP `script-execute` style bridge can compile a small capture MonoBehaviour per call; pass the adapter files as includes, keep them outside `Assets/`, and drive capture with `Time.captureFramerate` + `ScreenCapture.CaptureScreenshotAsTexture()` after `WaitForEndOfFrame` so slow PNG writes do not change game time.
- The user's own Editor may already hold the project; never launch a second instance on the same project. Check the bridge's live project path first.
- Hide HUD for presentation by adding/setting a `CanvasGroup.alpha` on screen-space root canvases (snapshot and restore), not by disabling canvases or scripts; log the effective alpha per frame and a `ui_fade` event.
- Log shots from the native activation the game already broadcasts (for example a `Use`/`UseContinuous` message): a tiny listener component on each weapon catches every fire path, while one weapon base class's event usually misses others. Record the weapon's own audio-clip fields with the event.
- Use body (rigidbody) positions, not the root transform, for ragdoll actors; roots often stay at the spawn point.
- Drive cinematic framing through the game's own camera controller API (tween/zoom functions) so its clamps and late-update logic stay consistent; store and restore the original pose.
- Watch for timers that interrupt capture: interstitial/ad-break countdowns, tutorials, rating prompts. Use the game's debug hooks to postpone them during capture and record that.
- PlayerPrefs changed in Play mode live in the Editor's memory; restore them through the API (`DeleteKey`/`Set...` + `Save`) rather than only copying the prefs file back.
- Reproduce contextual UI exactly: if a tap selects an object and the game then shows use/fire buttons through an internal call, invoke that same call (not only the selection), or the buttons never appear. For a held fire button, call the button's own per-frame trigger so the weapon's fire rate is respected, and keep its pressed/aim state consistent.
- Staging fields: confirm which component really owns a value (e.g. base health inside the tower object vs a score mirror) before changing it.
- Store screenshots at fixed sizes (the Up game set: 2208×1242, 2622×1206, 2732×2048) must be rendered natively, not resized: give the adapter a resolution option (for example `res=2732x2048` among its arguments), point the game camera at a `RenderTexture` of that size, and capture with UI on. UI renders into that texture only from `Screen Space - Camera` canvases; switch `Screen Space - Overlay` roots to camera space for the still (and restore), or capture through the Game view set to the exact size. Let the safe area cover the whole frame, then run one batch capture per size and check every UI layout at 4:3 and at the very wide 2.17:1.
- Live captures can expose real game bugs (e.g. a mirrored vehicle whose joint anchors were flipped twice). Report them separately; fix them only on the user's request and outside the marketing branch.

## Minimum live proof

Compile with no unresolved errors; start a short native-input probe; observe frame output and actual outcome; end capture; confirm Play/paused state, restoration and scene dirtiness. Verify screenshot dimensions and framerate from the encoded file. Changes that compile are not proof that UI, motion, sound or cancellation works. Keep unexercised paths explicit.
