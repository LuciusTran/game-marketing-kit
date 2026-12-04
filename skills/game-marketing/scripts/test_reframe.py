"""Synthetic test of edit_video.py reframing (no ffmpeg needed). Not game evidence."""
import json
import os
import tempfile
import unittest
from pathlib import Path

from PIL import Image

import edit_video


class ReframeTests(unittest.TestCase):
    def make(self, root, size=(640, 360), n=40):
        run = root / "run"
        (run / "images").mkdir(parents=True)
        rows, events = [], []
        for f in range(n):
            im = Image.new("RGB", size, (30, 30, 30))
            im.paste((240, 40, 40), (500, 0, 520, 360))  # a red stripe at x 500-520 (the "fight")
            im.save(run / f"images/frame-{f:06d}.png")
            rows.append(dict(frame=f, pointer=dict(visible=f < 10, tip_px=[60, 300], contact=True)))
            events.append(dict(frame=f, type="native_cue", viewport=[510 / 640, 0.5]))
        (run / "frames.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
        (run / "events.jsonl").write_text("\n".join(json.dumps(e) for e in events))
        spec = dict(output="out.mp4", width=180, height=320, fps=30, total_frames=n, hand="none",
                    shots=[dict(id="a", run="run", start=0, length=n)])
        (root / "spec.json").write_text(json.dumps(spec))
        return edit_video.Editor(root / "spec.json", "ffmpeg")

    def test_window_follows_pointer_then_action_and_keeps_aspect(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("CREATIVE_TEST_TMP")) as temp:
            ed = self.make(Path(temp))
            sh = ed.shots[0]
            xs, ww, hh = sh["rf"]
            self.assertAlmostEqual(ww, 360 * 180 / 320)
            self.assertLess(xs[5], 60)                      # pointer at x=60: window at the left edge
            self.assertGreater(xs[-1] + ww, 520)            # later the red stripe (the action) is in view
            self.assertLess(xs[-1], 500)
            self.assertTrue(all(abs(b - a) < 60 for a, b in zip(xs, xs[1:])))  # glides, no jumps
            frame = ed.render(len(xs) - 1)
            self.assertEqual(frame.size, (180, 320))

    def test_same_aspect_has_no_window(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("CREATIVE_TEST_TMP")) as temp:
            root = Path(temp)
            ed = self.make(root)
            spec = json.loads((root / "spec.json").read_text())
            spec.update(width=320, height=180)
            (root / "spec.json").write_text(json.dumps(spec))
            ed = edit_video.Editor(root / "spec.json", "ffmpeg")
            self.assertIsNone(ed.shots[0]["rf"])


if __name__ == "__main__":
    unittest.main()
