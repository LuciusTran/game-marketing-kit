# Audio synchronized to the delivered picture

Use this reference for capture sound reconstruction, foley, retiming and final A/V validation. Music style, permitted sources, mix targets and sync tolerance come from the active brief. The tactical values below are examples rather than requirements for every game.

## Spot rendered events, not only logic events

Maintain distinct timestamps for logical actions and visible results. A death callback can precede the first explosion image; a fire callback can precede a visible muzzle flash. Log visible candidates after the relevant render step, with output frame, source time, actor, world/screen position, event type and evidence.

Particle count plus frustum intersection is a useful candidate detector, but does **not** prove that an effect is visible through occluders or contributes pixels. Confirm focal events on captured frames, or add suitable render-mask/image evidence. Preserve the distinction in the report. Do not call a logical callback a verified visual onset.

Spot important sounds against their corresponding picture:

- Fire/impact/explosion/launch: first visible muzzle flash, impact, fireball or launch effect.
- Touch: first visible contact; UI click: first pressed-button/card frame, not release unless that is the actual interaction design.
- Drag: starts with visible dragging, follows drag speed and stops at lift.
- Camera whoosh: follows actual camera movement and its speed; silent before the move.
- Continuous engines/motors: follow each subject's measured movement, including idle and deceleration.
- Flying projectiles: follow their on-screen position and stop/transition on their visible outcome.

Check both directions: every important visible action has its intended sound, and every emphasized spotted sound has supporting picture. Ambient beds and deliberately offscreen audio are separate, declared creative choices.

## Find the game's real sounds

Prefer the clip the game itself plays for that action: read the audio-clip fields of the component that fired (weapon, explosive, effect prefab) at capture time and log them with the event, then resolve the asset file in the project. Search prefab/asset references (e.g. Unity GUIDs) to see which effect uses which clip. Without a cleared music track, use only SFX and the game's own ambience/menu beds and say so in the report.

## Clean and place samples

Measure each sample's true onset and trim unintended leading silence before placement. Store original asset identity, trim amount, gain, pitch/rate processing, pan and intended output time. A file placed at the right timestamp can still produce a late transient because it begins with silence.

Choose samples consistent with the game's actions. Where many bullets form one audible burst, align the burst start to the first visible shot and sustain it for the observed burst; do not blindly play a large single-shot effect for every low-level event. Preserve tails over edit boundaries unless the transition intentionally interrupts them.

Derive screen pan from the source's horizontal position and update it for moving sources. Scale level and high-frequency content with apparent distance/size when suitable for the mix. Suppress or reduce offscreen events according to the brief; do not let an unseen source dominate a close cinematic view. Avoid abrupt pan or gain changes when visibility changes.

Drive loops/envelopes from measured subject, hand or camera motion, not a shot-name switch. Otherwise an engine can surge while its subject stands still, or a whoosh can start before the camera moves. Smooth envelopes without allowing an unintended early audible onset.

## Keep time mappings explicit

Record simulation time, captured-frame time and final edit time as different coordinates. Maintain one mapping through trims, speed ramps, holds, reverse segments and other edits. Apply that mapping consistently to visual events and continuous sound envelopes. Never infer final timestamps by multiplying all events by one factor when the edit contains variable speeds.

For slow motion, decide whether effects follow the picture's time scale with corresponding pitch changes or use dedicated designed slow variants. Keep music at its intended tempo unless the musical edit explicitly calls for a change. A variable speed ramp requires an integrated time mapping/resampling curve, not just reading the rate at the sound's first frame.

Choose the beat grid from the track and the desired story rhythm. Do not force a track into a convenient integer number of video frames at the cost of excessive tempo distortion. Make musical cuts at coherent phrase/bar boundaries, using short fades that avoid clicks. Keep deliberate pre-drop/end-card silence explicit in the edit rather than accidental missing audio.

## Tools in this kit

`scripts/mix_audio.py --spec mix.json --output mix.wav` builds the mix from an explicit list (`frame`, `file`, gain, pan, max length, rate, optional `id` and `visual_frame`), trims leading silence, loops beds and normalises loudness; it writes `mix.placements.json`. Encode/mux the video with that WAV (for example `review_media.py encode --audio mix.wav`), then run `scripts/audit_audio_sync.py --media final.mp4 --placements mix.placements.json --run-id <run> --output audio-audit.json`. Give `id`s only to the cues you want audited (focal shots, impacts, explosions). The audit correlates each placed sample with the decoded final audio in a narrow lag window and leaves low-confidence events unmeasured instead of guessing.

Dense rapid fire (the same clip every few frames) is the hard case: a wide search window locks onto the neighbouring shot (apparent error of about -1 frame), and overlapping hits lower correlation. Keep the window at about +/-2 frames and report unmeasured events honestly; do not widen tolerances to hide them.

## Verify the final encoded artifact

1. Encode/mux the delivery format, then decode **that final file's audio** for analysis. Include stream start time and edit offset; do not assume the intermediate WAV proves AAC/other encoded sync.
2. Locate the actual transient near each verified visual onset. Template correlation against the processed SFX can help in a mix; retain the score and review ambiguous matches instead of declaring them passed. Loud music or overlapping samples can produce false peaks.
3. Express delay in final output frames: `delayFrames = (audioOnsetSeconds - visualFrameTimeSeconds) * outputFps`. Use final video timestamps if frame rate is variable. Positive delay means sound arrives after picture.
4. Measure loudness and true peak on the delivered encoded file, plus any brief-specific dynamics/intro contrast. Check stereo playback, transitions, silence, tails, clipping and whether focal actions remain audible.
5. Produce sync sheets showing consecutive frames around important events and a waveform/onset marker, plus a machine-readable audit. Mark missing, early, late or unverified events explicitly.

Template alignment and numerical loudness do not replace listening. If playback/listening was unavailable, state that the mix was measured but not heard. If a test has no kill, projectile outcome or speed ramp, those branches remain unexercised even when their code exists.

## Configurable tactical example

| Item | Source campaign setting |
|---|---|
| Deliverable audio | Stereo, 48 kHz; AAC in MP4 |
| Important event onset | 0 to +1 output frame relative to verified visible onset; no early sound |
| Integrated loudness / true peak | Approximately -14 LUFS / at most -1 dBTP |
| Intro versus post-drop | Intro 10-12 dB lower by RMS; avoid an apparently silent opening |
| Music tempo adjustment | At most +/-5%; allow beat alignment within about one output frame |
| Kill emphasis | Brief-specific breathing space and 4-6 dB music duck for about 0.3 s; inspect audibility |
| Example musical transition crossfade | At least 20 ms, adjusted for waveform and musical phrase |

At 60 fps, one frame is about 16.67 ms; at 48 kHz that is 800 samples. These are **derived values**, not constants to embed in a portable renderer. Recompute them from the delivery settings.

Reuse or source music/SFX only within the current project's authorized scope and license terms; record source, license, attribution and processing. The source campaign's specific music and game sounds are not part of this skill kit. See [provenance and limits](lessons-and-provenance.md), and [gesture timing](gestures.md) for visible input phases.
