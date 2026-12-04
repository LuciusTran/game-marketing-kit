#!/usr/bin/env python3
"""Build the studio "Up game" store/ads folder from screenshots, key art, the game logo and the app icon.

Layout (names and pixel sizes are fixed by the studio convention; see references/store-output.md):

    Up game/
      Icon_512x512.png
      Banner_1024x500.png
      Banner_1024x500_v2.png
      <Game_Name>_Logo_Transparent.png
      Screenshot/2208x1242/01-<slug>.png ...      (same file names in every size folder)
      Screenshot/2622x1206/...
      Screenshot/2732x2048/...
      Ads/GG_ADS/1200x1200_GG_ADS_<n>.png, 1200x1500_GG_ADS_<n>.png, 1200x628_GG_ADS_<n>.png
      Ads/Mintgeral_ADS/1200x627_Mintgeral_ADS_<n>.png, 512x512_Mintgeral_ADS_<n>.png, 720x1280_Mintgeral_ADS_<n>.png

    python3 scripts/make_upgame.py build upgame.json        # writes the folder named by "out"
    python3 scripts/make_upgame.py check "<path>/Up game"   # verifies names, sizes, no alpha (except the logo)

upgame.json (paths relative to the JSON file):
{
  "game": "Game Name",
  "out": "Up game",
  "icon": "Assets/Icon/AppIcon.png",
  "logo": "Assets/UI/logo.png",
  "screenshots": [ {"name": "01-big-battle", "sources": {"2208x1242": "caps/2208x1242/a.png", ...}}, ... ],
  "banners": [ {"art": "art/A_landscape.png", "logo_side": "left"}, {"art": "art/D_landscape.png", "logo_side": "center"} ],
  "ads": [ {"landscape": "art/A_landscape.png", "square": "art/A_square.png", "portrait": "art/A_portrait.png"}, ... ]
}
Each screenshot source should already be a native capture at that size; other sizes are cover-cropped and resampled
(reported as such). Key art is cover-cropped to each ad size, and the real logo is composited on top (never drawn).
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

try:
    from PIL import Image, ImageFilter
except ImportError:  # pragma: no cover
    sys.exit("Pillow is required: pip install pillow")

SCREENSHOT_SIZES = ((2208, 1242), (2622, 1206), (2732, 2048))
GG_ADS = ((1200, 1200), (1200, 1500), (1200, 628))
MINTEGRAL_ADS = ((1200, 627), (512, 512), (720, 1280))
ICON = (512, 512)
BANNER = (1024, 500)
SLUG = re.compile(r"^\d{2}-[a-z0-9]+(-[a-z0-9]+)*$")


def size_name(wh):
    return f"{wh[0]}x{wh[1]}"


def logo_file_name(game):
    return re.sub(r"[^A-Za-z0-9]+", "_", game).strip("_") + "_Logo_Transparent.png"


def expected_files(game, screenshot_names, ad_count):
    files = {"Icon_512x512.png": ICON, "Banner_1024x500.png": BANNER, "Banner_1024x500_v2.png": BANNER,
             logo_file_name(game): None}
    for wh in SCREENSHOT_SIZES:
        for n in screenshot_names:
            files[f"Screenshot/{size_name(wh)}/{n}.png"] = wh
    for i in range(1, ad_count + 1):
        for wh in GG_ADS:
            files[f"Ads/GG_ADS/{size_name(wh)}_GG_ADS_{i}.png"] = wh
        for wh in MINTEGRAL_ADS:
            files[f"Ads/Mintgeral_ADS/{size_name(wh)}_Mintgeral_ADS_{i}.png"] = wh
    return files


def cover(im, wh, anchor_y=0.5):
    """Scale to cover wh, then crop; anchor_y picks which part of the height survives (0 top, 1 bottom)."""
    w, h = wh
    s = max(w / im.width, h / im.height)
    nw, nh = max(w, round(im.width * s)), max(h, round(im.height * s))
    im = im.resize((nw, nh), Image.LANCZOS)
    x = (nw - w) // 2
    y = round((nh - h) * anchor_y)
    return im.crop((x, y, x + w, y + h))


def trim(logo):
    box = logo.getchannel("A").getbbox()
    return logo.crop(box) if box else logo


def paste_logo(canvas, logo, box):
    """Fit the logo into box (x, y, w, h) keeping aspect, with a soft shadow; returns the canvas."""
    x, y, bw, bh = box
    s = min(bw / logo.width, bh / logo.height)
    lw, lh = max(1, round(logo.width * s)), max(1, round(logo.height * s))
    lg = logo.resize((lw, lh), Image.LANCZOS)
    px, py = x + (bw - lw) // 2, y + (bh - lh) // 2
    pad = max(4, lh // 10)
    shadow = Image.new("RGBA", (lw + pad * 4, lh + pad * 4), (0, 0, 0, 0))
    alpha = lg.getchannel("A").point(lambda a: a * 0.55)
    shadow.paste((0, 0, 0, 255), (pad * 2, pad * 2 + pad // 2), alpha)
    shadow = shadow.filter(ImageFilter.GaussianBlur(pad))
    base = canvas.convert("RGBA")
    base.alpha_composite(shadow, (px - pad * 2, py - pad * 2))
    base.alpha_composite(lg, (px, py))
    return base.convert("RGB")


def logo_box(wh, side="top"):
    w, h = wh
    if side == "left":
        return (round(w * 0.04), round(h * 0.18), round(w * 0.46), round(h * 0.50))
    if side == "center":
        return (round(w * 0.22), round(h * 0.03), round(w * 0.56), round(h * 0.30))
    aspect = w / h
    if aspect > 1.4:      # wide
        return (round(w * 0.25), round(h * 0.035), round(w * 0.50), round(h * 0.27))
    if aspect < 0.8:      # tall
        return (round(w * 0.08), round(h * 0.04), round(w * 0.84), round(h * 0.17))
    return (round(w * 0.14), round(h * 0.04), round(w * 0.72), round(h * 0.22))


def save_rgb(im, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(path, optimize=True)


def build(spec_path):
    spec_path = Path(spec_path).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    root = spec_path.parent
    P = lambda p: (root / p).resolve()
    game = spec["game"]
    out = P(spec.get("out", "Up game"))
    notes = []

    icon = Image.open(P(spec["icon"])).convert("RGBA")
    flat = Image.new("RGBA", icon.size, (255, 255, 255, 255))
    flat.alpha_composite(icon)
    save_rgb(flat.resize(ICON, Image.LANCZOS), out / "Icon_512x512.png")

    logo = trim(Image.open(P(spec["logo"])).convert("RGBA"))
    out.mkdir(parents=True, exist_ok=True)
    logo.save(out / logo_file_name(game), optimize=True)

    names = []
    for shot in spec["screenshots"]:
        name = shot["name"]
        if not SLUG.match(name):
            raise SystemExit(f"screenshot name {name!r} must look like 01-short-slug")
        names.append(name)
        srcs = shot["sources"]
        for wh in SCREENSHOT_SIZES:
            key = size_name(wh)
            src = srcs.get(key) or next(iter(srcs.values()))
            im = Image.open(P(src)).convert("RGB")
            if im.size != wh:
                notes.append(f"{name} {key}: resampled from {im.width}x{im.height}")
                im = cover(im, wh)
            save_rgb(im, out / "Screenshot" / key / f"{name}.png")

    for i, b in enumerate(spec["banners"][:2]):
        art = Image.open(P(b["art"])).convert("RGB")
        im = cover(art, BANNER, b.get("anchor_y", 0.5))
        im = paste_logo(im, logo, logo_box(BANNER, b.get("logo_side", "left")))
        save_rgb(im, out / ("Banner_1024x500.png" if i == 0 else "Banner_1024x500_v2.png"))

    for i, ad in enumerate(spec["ads"], 1):
        def art_for(wh):
            a = wh[0] / wh[1]
            key = "landscape" if a > 1.25 else "portrait" if a < 0.85 else "square"
            return Image.open(P(ad.get(key) or ad["landscape"])).convert("RGB")
        for folder, sizes, tag in (("GG_ADS", GG_ADS, "GG_ADS"), ("Mintgeral_ADS", MINTEGRAL_ADS, "Mintgeral_ADS")):
            for wh in sizes:
                im = cover(art_for(wh), wh, ad.get("anchor_y", 0.5))
                im = paste_logo(im, logo, logo_box(wh))
                save_rgb(im, out / "Ads" / folder / f"{size_name(wh)}_{tag}_{i}.png")

    problems = check(out, game, names, len(spec["ads"]))
    report = {"out": str(out), "files": len(expected_files(game, names, len(spec["ads"]))), "notes": notes, "problems": problems}
    print(json.dumps(report, indent=1))
    return 1 if problems else 0


def check(folder, game=None, names=None, ad_count=None):
    folder = Path(folder)
    if game is None:
        logos = list(folder.glob("*_Logo_Transparent.png"))
        game = logos[0].name[: -len("_Logo_Transparent.png")] if logos else "Game"
    if names is None:
        first = folder / "Screenshot" / size_name(SCREENSHOT_SIZES[0])
        names = sorted(p.stem for p in first.glob("*.png")) if first.is_dir() else []
    if ad_count is None:
        ad_count = len(list((folder / "Ads" / "GG_ADS").glob("1200x1200_GG_ADS_*.png")))
    problems = []
    if not names:
        problems.append("no screenshots")
    if ad_count < 1:
        problems.append("no ads")
    for rel, wh in expected_files(game, names, ad_count).items():
        p = folder / rel
        if not p.is_file():
            problems.append(f"missing {rel}")
            continue
        with Image.open(p) as im:
            if wh and im.size != tuple(wh):
                problems.append(f"{rel}: {im.width}x{im.height}, expected {size_name(wh)}")
            if rel.endswith("_Logo_Transparent.png"):
                if im.mode != "RGBA":
                    problems.append(f"{rel}: logo must keep transparency (RGBA)")
            elif im.mode not in ("RGB", "P", "L"):
                problems.append(f"{rel}: has alpha ({im.mode}); store and ad images must be opaque")
    for n in names:
        if not SLUG.match(n):
            problems.append(f"screenshot name {n!r} must look like 01-short-slug")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("spec")
    c = sub.add_parser("check")
    c.add_argument("folder")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        return build(a.spec)
    problems = check(a.folder)
    print(json.dumps({"folder": a.folder, "problems": problems}, indent=1))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
