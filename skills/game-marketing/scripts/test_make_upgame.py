"""Synthetic image tests for the "Up game" folder builder; no engine capture or target-game claim."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from PIL import Image

import make_upgame as up


def solid(path, size, color=(40, 120, 200), mode="RGB"):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new(mode, size, color if mode == "RGB" else color + (255,)).save(path)
    return path.name


class MakeUpgameTests(unittest.TestCase):
    def make_spec(self, root):
        solid(root / "icon.png", (1024, 1024), mode="RGBA")
        logo = Image.new("RGBA", (800, 400), (0, 0, 0, 0))
        logo.paste((250, 200, 40, 255), (100, 100, 700, 300))
        logo.save(root / "logo.png")
        shots = []
        for i, slug in enumerate(("01-big-battle", "02-victory"), 1):
            srcs = {}
            for wh in up.SCREENSHOT_SIZES:
                p = root / "caps" / up.size_name(wh) / f"{i}.png"
                solid(p, wh)
                srcs[up.size_name(wh)] = os.path.relpath(p, root)
            shots.append({"name": slug, "sources": srcs})
        for k in ("landscape", "square", "portrait"):
            solid(root / "art" / f"{k}.png", {"landscape": (1536, 1024), "square": (1024, 1024), "portrait": (1024, 1536)}[k])
        ad = {k: f"art/{k}.png" for k in ("landscape", "square", "portrait")}
        spec = {"game": "Test Game: Battle", "out": "Up game", "icon": "icon.png", "logo": "logo.png",
                "screenshots": shots, "banners": [{"art": "art/landscape.png"}, {"art": "art/landscape.png", "logo_side": "center"}],
                "ads": [ad, ad, ad]}
        (root / "upgame.json").write_text(json.dumps(spec), encoding="utf-8")
        return root / "upgame.json"

    def test_build_writes_studio_layout_with_exact_sizes(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("CREATIVE_TEST_TMP")) as temp:
            root = Path(temp)
            self.assertEqual(up.build(self.make_spec(root)), 0)
            out = root / "Up game"
            self.assertEqual(Image.open(out / "Icon_512x512.png").size, (512, 512))
            self.assertEqual(Image.open(out / "Banner_1024x500_v2.png").size, (1024, 500))
            self.assertEqual(Image.open(out / "Test_Game_Battle_Logo_Transparent.png").mode, "RGBA")
            self.assertEqual(Image.open(out / "Screenshot" / "2732x2048" / "02-victory.png").size, (2732, 2048))
            self.assertEqual(Image.open(out / "Ads" / "GG_ADS" / "1200x1500_GG_ADS_3.png").size, (1200, 1500))
            self.assertEqual(Image.open(out / "Ads" / "Mintgeral_ADS" / "720x1280_Mintgeral_ADS_1.png").mode, "RGB")
            self.assertEqual(up.check(out), [])

    def test_check_reports_missing_and_wrong_sizes(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("CREATIVE_TEST_TMP")) as temp:
            root = Path(temp)
            up.build(self.make_spec(root))
            out = root / "Up game"
            (out / "Banner_1024x500_v2.png").unlink()
            solid(out / "Ads" / "GG_ADS" / "1200x628_GG_ADS_2.png", (1200, 630))
            problems = up.check(out)
            self.assertIn("missing Banner_1024x500_v2.png", problems)
            self.assertTrue(any("1200x628_GG_ADS_2.png: 1200x630" in p for p in problems))

    def test_bad_screenshot_name_is_rejected(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("CREATIVE_TEST_TMP")) as temp:
            root = Path(temp)
            spec_path = self.make_spec(root)
            spec = json.loads(spec_path.read_text())
            spec["screenshots"][0]["name"] = "Big Battle"
            spec_path.write_text(json.dumps(spec))
            with self.assertRaises(SystemExit):
                up.build(spec_path)


if __name__ == "__main__":
    unittest.main()
