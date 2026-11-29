"""SYNTHETIC helper tests. Passing these does not verify any real game capture."""
import array
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import wave

from PIL import Image, ImageDraw

import review_media as media


class SyntheticMediaTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="synthetic-media-", dir=os.environ.get("CREATIVE_TEST_TMP"))
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()  # macOS /var -> /private/var, Windows RUNNER~1 short names

    def capture(self, count=24, fps=24):
        images_dir = self.root / "recorded" / "images"
        images_dir.mkdir(parents=True)
        frames = []
        for index in range(count):
            image = Image.new("RGB", (96, 128), (20 + index % 60, 80, 130))
            ImageDraw.Draw(image).rectangle((index % 60, 30, index % 60 + 14, 60), fill=(210, 160, 25))
            image.save(images_dir / f"{index:04d}.png")
            frames.append({"frame": index, "run_id": "synthetic-test-run", "shot": "synthetic-shot",
                           "image": f"images/{index:04d}.png"})
        self.frames_path = images_dir.parent / "frames.jsonl"
        self.write_frames(frames)
        manifest = {"schema_version": 1, "run_id": "synthetic-test-run", "synthetic": True,
                    "complete": True, "expected_frame_count": count, "fps": fps, "width": 96, "height": 128,
                    "frames": "recorded/frames.jsonl", "source": {"complete": True, "run_id": "synthetic-test-run"}}
        self.manifest_path = self.root / "capture-manifest.json"
        media.write_json(self.manifest_path, manifest)
        return self.manifest_path, frames, manifest

    def write_frames(self, frames):
        self.frames_path.write_text("".join(json.dumps(frame) + "\n" for frame in frames), encoding="utf-8")

    def args(self, command, *extra):
        return media.parser().parse_args([command, "--manifest", str(self.manifest_path), *map(str, extra)])

    def test_relative_paths_and_frame_validation(self):
        path, frames, manifest = self.capture(3)
        capture = media.load_capture(path)
        self.assertEqual(capture.images[0], self.root / "recorded" / "images" / "0000.png")
        for mutation, message in ((lambda: frames[1].update(frame=7), "contiguous"),
                                  (lambda: frames[1].update(run_id="another-run"), "run_id")):
            originals = [dict(frame) for frame in frames]
            mutation()
            self.write_frames(frames)
            with self.assertRaisesRegex(media.MediaError, message):
                media.load_capture(path)
            frames = originals
        self.write_frames(frames[:-1])
        with self.assertRaisesRegex(media.MediaError, "expected 3 frames"):
            media.load_capture(path)
        self.write_frames(frames)
        manifest["source"]["run_id"] = "stale-run"
        media.write_json(path, manifest)
        with self.assertRaisesRegex(media.MediaError, "current run_id"):
            media.load_capture(path)

    def test_incomplete_and_wrong_image_dimensions_are_rejected(self):
        path, _, manifest = self.capture(1)
        manifest["complete"] = False
        media.write_json(path, manifest)
        with self.assertRaisesRegex(media.MediaError, "incomplete"):
            media.load_capture(path)
        manifest["complete"] = True
        media.write_json(path, manifest)
        Image.new("RGB", (20, 20)).save(self.root / "recorded/images/0000.png")
        with self.assertRaisesRegex(media.MediaError, "dimensions"):
            media.load_capture(path)

    def test_output_collision_cannot_be_overridden(self):
        path, _, manifest = self.capture(1)
        source = self.root / "source.mp4"
        source.write_bytes(b"synthetic protected source, not a playable clip")
        manifest["source"].update(final_media=source.name, final_media_sha256=media.sha256(source))
        media.write_json(path, manifest)
        capture = media.load_capture(path)
        with self.assertRaisesRegex(media.MediaError, "collides"):
            media.ensure_outputs([source], capture.protected, overwrite=True)
        with self.assertRaisesRegex(media.MediaError, "collides"):
            media.ensure_outputs([capture.images[0]], capture.protected, overwrite=True)
        existing = self.root / "generated.mp4"
        existing.write_bytes(b"previous synthetic output")
        with self.assertRaisesRegex(media.MediaError, "exists"):
            media.ensure_outputs([existing], capture.protected)
        self.assertEqual(media.ensure_outputs([existing], capture.protected, True), [existing])

    def test_dissolve_reaches_exact_card_then_holds(self):
        path, _, _ = self.capture(12)
        card_path = self.root / "card.png"
        card = Image.new("RGB", (96, 128), (13, 17, 29))
        card.save(card_path)
        args = self.args("encode", "--output", self.root / "unused.mp4", "--first-frame", 2,
                         "--last-frame", 10, "--end-card", card_path,
                         "--dissolve-frames", 4, "--end-card-frames", 3)
        render = media.Render(media.load_capture(path), args)
        self.assertEqual(render.count, 11)
        self.assertNotEqual(render.frame(6).tobytes(), card.tobytes())
        for index in (7, 8, 9, 10):
            self.assertEqual(render.frame(index).tobytes(), card.tobytes())
        args.dissolve_frames = 9
        with self.assertRaisesRegex(media.MediaError, "exceeds"):
            media.Render(media.load_capture(path), args)

    def test_actual_bundled_hand_anchor_under_scale_and_rotation(self):
        """Real bundled sprite + synthetic calibration mark; no gameplay claim."""
        hand = media.Hand(media.ASSETS / "hand-pointer.png", media.ASSETS / "hand-pointer.json", 0.245)
        metadata = media.read_json(media.ASSETS / "hand-pointer.json")
        self.assertEqual(metadata["anchor"], [108, 27])
        self.assertEqual(metadata["canvas"], [340, 440])
        anchor = hand.anchor
        tip = (167, 93)
        actual_scale = 400 * hand.width_fraction * 1.2 / hand.opaque_width
        matrix = media.pointer_affine(anchor, tip, actual_scale, 31)
        self.assertAlmostEqual(matrix[0] * tip[0] + matrix[1] * tip[1] + matrix[2], anchor[0])
        self.assertAlmostEqual(matrix[3] * tip[0] + matrix[4] * tip[1] + matrix[5], anchor[1])
        radius = max(6, round(10 / actual_scale))
        ImageDraw.Draw(hand.image).ellipse((anchor[0] - radius, anchor[1] - radius,
                                           anchor[0] + radius, anchor[1] + radius), fill=(255, 0, 255, 255))
        composed = hand.composite(Image.new("RGB", (400, 500), (20, 20, 20)),
                                  {"visible": True, "tip_px": list(tip), "scale": 1.2, "angle_deg": 31, "contact": True})
        red, green, blue = composed.getpixel(tip)
        self.assertGreater(red, 245)
        self.assertLess(green, 10)
        self.assertGreater(blue, 245)
        transit = hand.composite(Image.new("RGB", (400, 500), (20, 20, 20)),
                                 {"state": "transit", "tip_px": list(tip), "scale": 1.2, "angle_deg": 31, "contact": True})
        self.assertEqual(transit.tobytes(), composed.tobytes())
        untouched = Image.new("RGB", (400, 500), (20, 20, 20))
        self.assertEqual(hand.composite(untouched, {"visible": False}).tobytes(), untouched.tobytes())

    def test_paginated_sheets_and_exact_join_window(self):
        self.capture(40, 8)
        output = self.root / "sheets"
        args = self.args("sheets", "--out-dir", output, "--sample-fps", 8,
                         "--thumb-width", 96, "--columns", 3, "--joins", 20)
        metadata = media.read_json(media.sheets(args))
        self.assertEqual(len(metadata["sheets"]), 5)  # Four contact pages, one join page.
        join = metadata["sheets"][-1]
        self.assertEqual(join["output_frames"], list(range(14, 26)))
        for sheet in metadata["sheets"]:
            self.assertLessEqual(len(sheet["output_frames"]), 12)
            with Image.open(output / sheet["file"]) as image:
                self.assertLessEqual(image.height, 4 * (128 + 40 + 8) + 8)
        with self.assertRaisesRegex(media.MediaError, "exists"):
            media.sheets(args)
        args.joins = [2]
        with self.assertRaisesRegex(media.MediaError, "lacks 12"):
            media.sheets(args)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg and ffprobe required")
    def test_real_encoded_bytes_match_final_evidence_timeline(self):
        from validate_evidence import CHECKS, validate

        path, frames, manifest = self.capture(24, 30)
        output = self.root / "synthetic-final.mp4"
        media.encode(self.args("encode", "--output", output))
        for frame in frames:
            frame.update(schema_version=1, time_s=frame["frame"] / 30, shot_id="synthetic-shot", fps=30, width=96, height=128)
        self.write_frames(frames)
        (self.root / "events.jsonl").write_text("", encoding="utf-8")
        manifest["events"] = "events.jsonl"
        manifest["source"].update(final_media=output.name, final_media_sha256=media.sha256(output))
        media.write_json(path, manifest)
        specs = {check: {"required": False, "applicable": False, "reason": "Synthetic capture-only media integration"}
                 for check in CHECKS}
        specs["capture_integrity"] = {"required": True, "applicable": True, "shots": "all", "thresholds": {}}
        policy = self.root / "policy.json"
        media.write_json(policy, {"schema_version": 1, "checks": specs,
                                  "mechanics_fidelity": {"required": False, "reason": "Synthetic media fixture"}})

        def integrity():
            return next(check for check in validate(path, policy)["checks"] if check["id"] == "capture_integrity")

        check = integrity()
        self.assertEqual(check["status"], "pass", check)
        self.assertEqual(check["observed"]["encoded_media"]["frame_count"], 24)
        self.assertIn("ffprobe", check["observed"]["encoded_media"]["method"])
        for key, changed, encoded_key in (("width", 98, "width"), ("fps", 60, "fps")):
            changed_manifest = json.loads(json.dumps(manifest))
            changed_frames = json.loads(json.dumps(frames))
            changed_manifest[key] = changed
            for frame in changed_frames:
                frame[key] = changed
                frame["time_s"] = frame["frame"] / changed_manifest["fps"]
            media.write_json(path, changed_manifest)
            self.write_frames(changed_frames)
            check = integrity()
            self.assertEqual(check["status"], "fail", check)
            self.assertTrue(any(f"Final encoded {encoded_key}" in reason for reason in check["violations"]))
        manifest["expected_frame_count"] = 25
        frames.append(dict(frames[-1], frame=24, time_s=24 / 30))
        media.write_json(path, manifest)
        self.write_frames(frames)
        check = integrity()
        self.assertEqual(check["status"], "fail", check)
        self.assertTrue(any("Final encoded frame_count" in reason for reason in check["violations"]))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg and ffprobe required")
    def test_encode_selected_interval_card_and_short_audio_preserves_duration(self):
        self.capture(24, 24)
        audio_path = self.root / "short-mix.wav"
        with wave.open(str(audio_path), "wb") as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(48000)
            samples = array.array("h", (round(10000 * math.sin(2 * math.pi * 440 * index / 48000))
                                       for index in range(6000)))
            audio.writeframes(samples.tobytes())
        card = self.root / "card.png"
        Image.new("RGB", (96, 128), (20, 25, 30)).save(card)
        output = self.root / "synthetic-output.mp4"
        args = self.args("encode", "--output", output, "--audio", audio_path,
                         "--first-frame", 2, "--last-frame", 20, "--end-card", card,
                         "--dissolve-frames", 4, "--end-card-frames", 6)
        metadata = media.read_json(media.encode(args))
        video = next(stream for stream in metadata["ffprobe"]["streams"] if stream["codec_type"] == "video")
        audio = next(stream for stream in metadata["ffprobe"]["streams"] if stream["codec_type"] == "audio")
        self.assertEqual(int(video["nb_read_frames"]), 24)
        self.assertAlmostEqual(float(video["duration"]), 1, places=3)
        self.assertGreaterEqual(float(audio["duration"]), 0.99)
        self.assertEqual((audio["codec_name"], audio["channels"], int(audio["sample_rate"])), ("aac", 2, 48000))
        self.assertEqual(metadata["source_interval"], {"first_frame": 2, "last_frame_exclusive": 20})
        self.assertEqual(metadata["timeline_mapping"]["dissolve"]["output_first_frame"], 14)
        self.assertEqual(metadata["timeline_mapping"]["hold"],
                         {"output_first_frame": 18, "output_last_frame_exclusive": 24,
                          "source_frame": None, "presentation_only": True})
        self.assertEqual(metadata["output_sha256"], media.sha256(output))
        self.assertTrue(metadata["synthetic"])
        decoded = subprocess.run(["ffmpeg", "-v", "error", "-i", str(output), "-map", "0:a:0", "-f", "s16le",
                                  "-ac", "1", "-ar", "48000", "pipe:1"], capture_output=True, check=True)
        pcm = array.array("h")
        pcm.frombytes(decoded.stdout)
        self.assertGreater(len(pcm), 47000)
        self.assertGreater(max(abs(value) for value in pcm[:3000]), 1000)
        self.assertLess(max(abs(value) for value in pcm[24000:45000]), 20)
        with self.assertRaisesRegex(media.MediaError, "exists"):
            media.encode(args)
        args.overwrite = True
        media.encode(args)


if __name__ == "__main__":
    unittest.main(verbosity=2)
