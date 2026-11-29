# Frame rendering and review sheets

Use `scripts/review_media.py` after the target adapter has written a complete capture. The helper reads recorded images, uses explicit pointer telemetry, optionally transitions to a supplied end card, and encodes H.264 MP4. It neither drives the game nor invents gesture timing, paths, sounds, or measurement results.

Requirements: Python 3.10+, Pillow 10.1+, and `ffmpeg`/`ffprobe` on PATH with the `libx264` and AAC encoders. No font, music, SFX or game assets are assumed. Contact sheets use Pillow's built-in font. The supplied hand PNG and its JSON anchor metadata are bundled. The implementation was tested with Python 3.13.2, Pillow 11.1.0 and ffmpeg/ffprobe 9.0.1; the commands use ordinary subprocess argument lists, without shell interpretation.

## Rendering input

All command paths are relative to the current working directory. Run commands from the installed skill folder, or replace `scripts/review_media.py` with its actual path. JSON paths below use forward slashes for portability. The manifest's `frames` path is relative to the manifest; an image path is relative to the **JSONL file**, which may be in a different folder.

```json
{
  "schema_version": 1,
  "run_id": "<unique-current-run-id>",
  "synthetic": false,
  "complete": true,
  "expected_frame_count": 300,
  "fps": 30,
  "width": 720,
  "height": 1280,
  "frames": "recorded/frames.jsonl",
  "source": {
    "complete": true,
    "run_id": "<unique-current-run-id>"
  }
}
```

Each nonempty JSONL line describes one captured output frame. Indices must be integers contiguous from zero; every row must have the manifest's run ID. The complete row may also contain the target game's evidence fields. The media helper uses `shot` or, for compatibility with evidence rows, `shot_id`.

```json
{"frame":0,"run_id":"<unique-current-run-id>","shot":"opening","image":"images/frame-000000.png"}
```

All images must exist, decode successfully and have the declared dimensions. The helper validates the whole capture even when rendering an interval. It rejects incomplete sources, gaps, mixed run IDs and wrong frame counts. A `source.final_media` path is optional for an initial capture. If present it is relative to the manifest, must exist, and is protected from overwrite; `final_media_sha256`, if present, must match it. A hash without a media path is invalid. This supports rendering from a capture without claiming that a final deliverable already exists.

The intentionally incomplete synthetic examples bundled with the skill explain evidence fields; their nonexistent media/image files are not a renderable take. Helper tests create their own disposable images. `synthetic: true` is allowed for testing and propagated into output metadata; it is **not deployable gameplay evidence**. The validator labels synthetic reports explicitly; never use a synthetic technical pass to approve real delivery.

## Encode an MP4

```text
python3 scripts/review_media.py encode --manifest "<run>/capture-manifest.json" --output "<delivery>/creative.mp4"
python3 scripts/review_media.py encode --manifest "<run>/capture-manifest.json" --output "<delivery>/excerpt.mp4" --first-frame 60 --last-frame 240
python3 scripts/review_media.py encode --manifest "<run>/capture-manifest.json" --output "<delivery>/creative-with-card.mp4" --audio "<mix>/aligned-mix.wav" --end-card "<art>/end-card.png" --dissolve-frames 12 --end-card-frames 120
```

`--first-frame` is inclusive and `--last-frame` is exclusive. Resolution and constant frame rate come from the manifest. H.264 `yuv420p` requires even dimensions; the helper rejects odd dimensions instead of silently cropping or padding. It uses CRF 18 by default; `--crf` changes quality. `--ffmpeg` and `--ffprobe` can identify alternate installed executables.

The end card must already match the capture's dimensions. A dissolve replaces the selected source interval's last N frames; it does not add N frames. Those frames progressively blur/darken and blend into the supplied card. The final dissolve frame equals the card exactly. The hold then appends `--end-card-frames` copies of the card. N must be positive and no larger than the selected interval. For example, 255 selected frames, a 15-frame dissolve and a 45-frame hold produce 300 frames. Without `--end-card`, both end-card duration arguments are inactive.

The optional audio is **one already mixed track**, whose time zero must equal the rendered clip's time zero. Selecting a source interval does not automatically seek the audio: provide a mix prepared for that interval, including the intended end-card sounds. The helper resamples/encodes to stereo AAC at 48 kHz, pads a short track with silence and trims a long track to the full video duration. It performs no music/SFX mixing, beat analysis, visual-event detection or automatic sync repair. It does not use `-shortest`; a short WAV cannot truncate the video. Inspect the decoded final track as described in [audio-sync.md](audio-sync.md).

The helper checks the encoded frame count, frame rate, dimensions, codec, pixel format and video duration with ffprobe, plus full audio duration when supplied. It writes `<output>.metadata.json`, containing the output SHA-256, full ffprobe result, source run and interval, source/manifest references, render settings, hand/card hashes, and supplied audio hash/alignment. `timeline_mapping` gives the retained source range, exact dissolve and hold intervals, and whether the pointer was composited. This is a rendering record with `rendered_only_not_reviewed` status, never an approval or a claim of decoded audio sync.

Existing outputs and sidecars are refused unless `--overwrite` is explicit. Even with that flag, an output cannot collide with any input image, manifest, JSONL, source media, audio, end card, hand asset or another output, including existing hard links. Choose a new name when a prior final media file has become a protected source. Encoding uses a temporary MP4 and publishes it only after basic ffprobe validation.

## Recorded hand overlay

The overlay is optional. Omit `pointer` on frames without one, or set `visible` to false. For a visible hand:

```json
{"frame":42,"run_id":"<unique-current-run-id>","shot":"gesture","image":"images/frame-000042.png","pointer":{"state":"drag","visible":true,"tip_px":[244.5,610],"scale":1.0,"angle_deg":-8,"alpha":1.0,"contact":true}}
```

Coordinates are final-output pixels with origin at the top left and y increasing downward. Positive angles rotate clockwise. `scale` multiplies the base hand size; `alpha` ranges from 0 to 1. `contact` changes only the subtle shadow. None of these fields inject input into the game. Feed the native game separately and log its observed results.

If `visible` is omitted, an explicit state is required: `hidden` hides the hand; `enter`, `hover`, `press`, `drag`, `lift`, `glide`, `transit` and `exit` show it. `transit` is a visible alias with no special rendering behavior. There are no inferred transitions or durations. Visible rows require `tip_px`; scale, angle, alpha and contact default to 1, 0, 1 and false. The helper bounds scale to 0.001–8 and base width fraction to 0.001–1 to catch malformed inputs.

The PNG's logical anchor is `[108, 27]` on a `[340, 440]` canvas. The helper transforms that anchor through scaling and rotation so it lands at the recorded tip, including offscreen positions during entry/exit. A higher-resolution replacement with the same aspect ratio is supported by scaling logical canvas coordinates to raster pixels. The unrotated nontransparent bounding-box width defaults to 0.245 of output width, before the telemetry scale multiplier. Configure with `--hand-width-fraction`; use `--hand-image` and `--hand-metadata` together for another asset with matching `anchor` and `canvas`. `--no-pointer` explicitly disables compositing when the hand is already baked into captured images.

Do not bake a hand into the source and then apply the overlay again. Do not substitute this visual fingertip for independently measured native input, accepted target or rendered route head.

## Paginated contact and transition sheets

```text
python3 scripts/review_media.py sheets --manifest "<run>/capture-manifest.json" --out-dir "<review>/sheets" --sample-fps 4 --thumb-width 270 --columns 5 --joins 168 204 --join-window 12
```

The sheets use the **same frame compositor** as encoding. Pass the same interval, end card and hand arguments to both commands to inspect the same timeline. Their labels identify output frame/time, source frame and shot. They are pre-encode reviews, so inspect the decoded MP4 separately for codec artifacts, real-time playback and audio.

Ordinary contacts sample at the requested FPS (no higher than capture FPS) and paginate at four rows. With five columns, each page holds at most 20 thumbnails. Thumbnail widths are 40–640 pixels and columns 1–12. The default 270-pixel width is a phone-size inspection aid, not proof of playback on an actual device.

Each join is the output-frame index of the first frame of a new shot **in the rendered clip**, after interval selection. The default 12-frame window covers six frames before the join and six beginning at the join, consecutively and without sampling. A join at 168 shows 162–173. Missing context is an error; the helper does not repeat edge frames to fill a strip. Windows are bounded to 2–120 frames and paginated at four rows as needed. `sheets.metadata.json` records every displayed frame and image hash. Use separate output folders for variants to keep old pages from being mistaken for a current set.

## Spec-driven editing

`python3 scripts/edit_video.py --spec <edit>.json` cuts trailers and CPI videos from one or more capture runs: shots with crop zoom, automatic explosion shake, transitions (cut, fade, flash, dip, zoomin, zoomout, whip, push), captions and mode tags, a hand drawn from recorded pointer telemetry (only while items are dragged in by default), an end card, and sound placements built from logged events through spec rules. It then runs `mix_audio.py`, muxes AAC, and runs `audit_audio_sync.py` and `hook_check.py` on the final file. Keep game-specific choices (clip names, event rules, fonts) in the spec, not in the script.

## Sound mix, sync audit and delivery helpers

- `python3 scripts/mix_audio.py --spec mix.json --output mix.wav [--ffmpeg PATH]`: event-driven SFX mix from an explicit placement list; onset trimming, pan, gain, loops, loudness normalisation, true-peak limiting at 4x sample rate (`peak_ceiling_db`, default −3; lower it if the encoded file still exceeds −1 dBTP); writes `mix.placements.json`. It does not choose timings.
- `python3 scripts/audit_audio_sync.py --media final.mp4 --placements mix.placements.json --run-id RUN --output audio-audit.json`: decodes the final file, measures each `id` cue by template correlation in a +/-2 frame window, writes an evidence-contract audit (`events`, `unmeasured_events`, diagnostics, loudness).
- `python3 scripts/deliver.py --game "Game Name" --item video=final.mp4 --item store=StoreListing/google-play`: copies deliverables to `<delivery root>/<Game Name>/` with a manifest; `--zip` packs that folder into `<delivery root>/<Game Name>/<Game Name>.zip` (excluding itself) and tests the archive; creates `<delivery root>/HUONG-DAN-SU-DUNG.md` when missing; refuses to overwrite.

Tests: `python3 -B -m unittest discover -s scripts -p 'test_*.py'` (audio tests need ffmpeg; set `FFMPEG` to a non-PATH binary).

- `python3 scripts/hook_check.py --video ad.mp4`: first-3-second check for CPI videos (motion at frame 0, longest static span, phone-size strip `<video>.hook.jpg`).

## Final evidence and tests

The rendering input and the final encoded timeline can differ: selecting an interval renumbers output frames, and an end-card hold adds presentation-only frames. This helper **does not generate final normalized gameplay telemetry** for those changes. Retained frames map as `output_frame = source_frame - first_frame`; appended hold frames have no source frame and must be marked `presentation_only`. Dissolve frames retain their source mapping but their visual content has changed. Before binding the MP4 in delivery evidence, make the final manifest/JSONL describe the actual output-frame count and timing, preserve source-frame mappings, and mark hold/end-card portions with explicit applicability. Never bind 255 captured rows to a 300-frame final file as if they were the same timeline. Keep the capture manifest unchanged for provenance. Decoded final frames already contain the pointer and end-card compositing; never apply those effects again during final validation. Re-measure final-output effects and audit decoded audio against the final file hash; copying intended event times is not a sync measurement. An untrimmed render without an appended card keeps a direct one-to-one capture/output frame mapping and is the simplest initial verification pipeline; derived edits need their own correctly normalized output evidence.

Run the self-contained synthetic tests from the skill folder:

```text
python3 -m unittest discover -s scripts -p test_review_media.py -v
```

Tests require the bundled hand and Pillow; the encoding/integration tests additionally require ffmpeg/ffprobe and report a skip when unavailable. Fixtures live in a temporary directory and are cleaned up. Set `CREATIVE_TEST_TMP` to an existing writable temporary directory when the environment's default temporary folder is restricted. The tests check rejection of invalid captures and collisions, the actual hand-anchor transform, dissolve endpoint continuity, bounded consecutive join sheets, MP4 frame count/duration, and a short WAV's audible beginning plus silence through the full output. A real ffprobe integration also verifies that the evidence validator rejects a normalized manifest whose declared frame count, FPS or dimensions disagree with encoded bytes. These verify helper behavior only; they provide no proof of a real game's mechanics, visibility, camera quality or sound synchronization.
