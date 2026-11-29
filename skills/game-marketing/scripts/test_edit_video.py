"""End-to-end synthetic test of edit_video.py (needs ffmpeg + ffprobe; skipped otherwise). Not game evidence."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
FF = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
FP = (str(Path(FF).with_name("ffprobe")) if FF and Path(FF).with_name("ffprobe").exists() else shutil.which("ffprobe")) if FF else None


def click(path, freq):
    sr = 48000
    t = np.arange(int(0.3 * sr)) / sr
    x = np.concatenate([np.zeros(1200), np.sin(2 * np.pi * freq * t) * np.exp(-t * 14) * 0.8])
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def make_run(root, n=60, size=(320, 180)):
    (root / "images").mkdir(parents=True)
    rows, events = [], []
    for f in range(n):
        im = Image.new("RGB", size, (40 + f, 60, 90))
        d = ImageDraw.Draw(im)
        d.rectangle((10 + f * 4, 100, 40 + f * 4, 140), fill=(250, 200, 60))
        if 30 <= f < 36:
            d.ellipse((150 - (f - 29) * 12, 60 - (f - 29) * 8, 170 + (f - 29) * 12, 80 + (f - 29) * 8), fill=(255, 120, 20))
        im.save(root / f"images/frame-{f:06d}.png")
        rows.append(dict(frame=f, time_s=f / 30, pointer=dict(visible=f < 20, tip_px=[30 + f * 5, 90], contact=5 <= f <= 15)))
    events += [dict(frame=5, type="native_drag_begin", asset="Box"), dict(frame=15, type="native_drag_release", asset="Box"),
               dict(id="gun1", frame=10, type="native_weapon_use", asset="Gun(Clone)", viewport=[0.3, 0.5], clips="ShotSounds=shot"),
               dict(id="boom1", frame=30, type="native_explosion", asset="TNT", viewport=[0.5, 0.6])]
    (root / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (root / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))


@unittest.skipUnless(FF and FP, "ffmpeg/ffprobe not available")
class EditVideoTests(unittest.TestCase):
    def test_spec_to_mp4_with_audio_checks_and_endcard(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("CREATIVE_TEST_TMP")) as tmp:
            tmp = Path(tmp)
            make_run(tmp / "runs/r1")
            (tmp / "sounds").mkdir()
            click(tmp / "sounds/shot.wav", 900); click(tmp / "sounds/boom.wav", 120); click(tmp / "sounds/whoosh.wav", 400); click(tmp / "sounds/bed.wav", 60)
            Image.new("RGBA", (64, 64), (200, 40, 40, 255)).save(tmp / "icon.png")
            spec = dict(output="out/test.mp4", width=320, height=180, fps=30, total_frames=90, hand="drag", hand_width_px=40,
                        shots=[dict(id="hook", run="runs/r1", start=28, length=20, zoom=[1.0, 1.1]),
                               dict(id="main", run="runs/r1", start=0, length=40, caption="TEST", transition_in=dict(type="whip", frames=6), fit=True)],
                        endcard=dict(length=24, icon="icon.png", title="GAME", button="PLAY", transition_in=dict(type="fade", frames=6)),
                        audio=dict(sound_roots=["sounds"], bed=dict(clip="bed", gain_db=-24), transition_whoosh=["whoosh"],
                                   rules=[dict(event="native_weapon_use", clips_from_event=["ShotSounds"], gain_db=-4, audit=True, onset="logged"),
                                          dict(event="native_explosion", clips=["boom"], gain_db=0, audit=True, onset="visual")]))
            (tmp / "spec.json").write_text(json.dumps(spec))
            r = subprocess.run([sys.executable, "-B", str(HERE / "edit_video.py"), "--spec", str(tmp / "spec.json"), "--ffmpeg", FF],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr[-2000:])
            out = tmp / "out/test.mp4"
            probe = json.loads(subprocess.run([FP, "-v", "error", "-count_frames", "-show_streams", "-of", "json", str(out)],
                                              capture_output=True, text=True, check=True).stdout)
            v = next(s for s in probe["streams"] if s["codec_type"] == "video")
            self.assertEqual(int(v["nb_read_frames"]), 90)
            self.assertTrue(any(s["codec_type"] == "audio" for s in probe["streams"]))
            for suffix in (".audio-audit.json", ".hook.json", ".contact.jpg", ".render.json", ".mix.json"):
                self.assertTrue(out.with_suffix(suffix).exists(), suffix)
            rec = json.loads(out.with_suffix(".render.json").read_text())
            self.assertEqual([t["id"] for t in rec["timeline"]], ["hook", "main", "endcard"])

    def test_timeline_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("CREATIVE_TEST_TMP")) as tmp:
            tmp = Path(tmp)
            make_run(tmp / "runs/r1")
            spec = dict(output="out/x.mp4", width=320, height=180, fps=30, total_frames=90, shots=[dict(id="a", run="runs/r1", start=0, length=40)])
            (tmp / "spec.json").write_text(json.dumps(spec))
            r = subprocess.run([sys.executable, "-B", str(HERE / "edit_video.py"), "--spec", str(tmp / "spec.json"), "--ffmpeg", FF, "--no-audio"],
                               capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("timeline", r.stderr + r.stdout)


if __name__ == "__main__":
    unittest.main()
