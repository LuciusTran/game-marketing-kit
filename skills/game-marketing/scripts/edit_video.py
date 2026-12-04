#!/usr/bin/env python3
"""Spec-driven editor for trailers and CPI ad videos built from real capture runs.

    python3 scripts/edit_video.py --spec edits/cpi-01.json [--ffmpeg ffmpeg] [--no-audio] [--no-checks]

A capture run is a folder written by a game adapter (see references/evidence-contract.md):
    <run>/images/frame-000000.png ...   rendered frames
    <run>/frames.jsonl                  one row per frame; optional "pointer": {"visible", "tip_px": [x, y], "contact"}
    <run>/events.jsonl                  native events: {"frame", "type", "asset", "viewport": [x, y], "clips": "..."}

The spec (paths are relative to the spec file unless absolute):
{
  "output": "../cpi/my-game-cpi-01-30s.mp4",
  "width": 1920, "height": 1080, "fps": 30, "total_frames": 900,
  "font": "../../Assets/Fonts/Title.ttf",              # captions/end card (optional)
  "hand": "drag",                                        # "drag" (only while dragging items in), "all" or "none"
  "hand_width_px": 150,
  "shots": [
    {"id": "hook", "run": "../runs/2026...", "start": 160, "length": 90, "zoom": [1.1, 1.2], "focus": [0.5, 0.8]},
    {"id": "main", "run": "...", "start": 0, "length": 400, "transition_in": {"type": "flash", "frames": 6},
     "caption": "BLOW IT UP", "subcaption": "...", "mode": "SANDBOX MODE", "visual_explosions": [317], "fit": true}
  ],
  "endcard": {"length": 60, "icon": "...png", "title": "GAME NAME", "button": "PLAY NOW", "transition_in": {"type": "fade", "frames": 12}},
  "audio": {
    "sound_roots": ["../../Assets"],                     # folders searched for clip names (any of .ogg .wav .mp3)
    "bed": {"clip": "menu_ambience", "gain_db": -21},
    "transition_whoosh": ["whoosh_01", "whoosh_02"],
    "visual_explosion_clip": "explosion_large_07",
    "rules": [
      {"event": "native_weapon_use", "clips_from_event": ["ShotSounds", "LaunchingSounds"], "gain_db": -6, "max_seconds": 1.4, "onset": "visual", "audit": false},
      {"event": "native_weapon_hold", "asset": "Flamethrower", "clips": ["FlameThrower"], "loop_seconds": 0.5, "gain_db": -7},
      {"event": "native_damage", "clips": ["hit_01", "hit_02"], "gain_db": -10, "max_seconds": 0.6, "min_gap_frames": 4},
      {"event": "native_explosion", "clips": ["explosion_large_04"], "gain_db": 0, "max_seconds": 3.2, "onset": "visual", "audit": true, "fade_out_s": 0.6},
      {"event": "native_use_nuke", "clips": ["atom_bomb"], "gain_db": 1, "max_seconds": 7, "onset": "flash", "audit": true, "fade_out_s": 1.5}
    ]
  }
}
Reframe: when the output aspect differs from the capture (a 9x16 or 4x5 cut from a 16:9 run), each shot shows a
full-height window of the source with the output's aspect; the window follows the recorded pointer while it is
visible (so the card and the drop stay in view), otherwise "reframe_x" (shot, then spec): "action" (default, the
median x of recent native events that carry a viewport, i.e. where the fight is) or a number (0.5 = centre), with
a smooth spring between them. Capture at a higher resolution (for example 3840x2160) so the window is downscaled,
never upscaled. Captions shrink to fit the width.
Shake is added automatically on native_explosion / native_use_nuke frames. Transitions: cut, fade, flash, dip,
zoomin, zoomout, whip, push. One shot may set "fit": true to absorb the remaining frames so the timeline hits
total_frames exactly. After encoding, the sibling scripts mix_audio.py, audit_audio_sync.py and hook_check.py run
on the final file; their reports sit next to the MP4.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent


class Editor:
    def __init__(self, spec_path: Path, ffmpeg: str):
        self.spec_path = spec_path.resolve()
        self.base = self.spec_path.parent
        self.spec = json.loads(self.spec_path.read_text(encoding="utf-8"))
        self.ff = ffmpeg
        s = self.spec
        self.W, self.H, self.FPS, self.TOTAL = s.get("width", 1920), s.get("height", 1080), s.get("fps", 30), s["total_frames"]
        self.out = self.path(s["output"])
        self.rng = random.Random(s.get("seed", 5))
        self.font_path = self.path(s["font"]) if s.get("font") else None
        self._fonts: dict[int, ImageFont.ImageFont] = {}
        self._cache: dict = {}
        self._end = None
        self.hand = Image.open(SKILL / "assets/hand-pointer.png").convert("RGBA")
        self.hand_meta = json.loads((SKILL / "assets/hand-pointer.json").read_text())
        self.hand_scale = s.get("hand_width_px", 150) / self.hand.width
        self.build_timeline()

    # ---------- helpers ----------
    def path(self, p: str) -> Path:
        q = Path(p)
        return q if q.is_absolute() else (self.base / q).resolve()

    def build_timeline(self):
        shots = [dict(x) for x in self.spec["shots"]]
        if self.spec.get("endcard"):
            ec = self.spec["endcard"]
            shots.append(dict(id="endcard", endcard=True, length=ec["length"], transition_in=ec.get("transition_in")))

        def place():
            t = 0
            for i, sh in enumerate(shots):
                sh["ov"] = (sh.get("transition_in") or {}).get("frames", 0) if i else 0
                sh["t0"] = t - sh["ov"] if i else 0
                t = sh["t0"] + sh["length"]
            return t

        t = place()
        fit = next((x for x in shots if x.get("fit")), None)
        if fit and t != self.TOTAL:
            fit["length"] += self.TOTAL - t
            t = place()
        if t != self.TOTAL:
            raise SystemExit(f"timeline is {t} frames, spec says total_frames={self.TOTAL}; adjust lengths or mark one shot fit")
        runs = {}
        for sh in shots:
            if sh.get("endcard"):
                continue
            sh["run_dir"] = self.path(sh["run"])
            n = len(list((sh["run_dir"] / "images").glob("frame-*.png")))
            if sh["start"] + sh["length"] > n:
                raise SystemExit(f"shot {sh['id']} needs frames up to {sh['start'] + sh['length']} but the run has {n}")
            key = str(sh["run_dir"])
            if key not in runs:
                runs[key] = dict(events=self._jsonl(sh["run_dir"] / "events.jsonl"),
                                 frames={r["frame"]: r for r in self._jsonl(sh["run_dir"] / "frames.jsonl")})
            sh["ev"], sh["fr"] = runs[key]["events"], runs[key]["frames"]
            sh["drag_wins"] = self._drag_windows(sh["ev"])
            sh.setdefault("shake", [e["frame"] for e in sh["ev"] if e["type"] in ("native_explosion", "native_use_nuke")])
        self.shots = shots
        self._reframe_paths()

    # ---------- reframe (output aspect differs from the capture) ----------
    def _source_size(self, sh):
        if "src_size" not in sh:
            with Image.open(sh["run_dir"] / f"images/frame-{sh['start']:06d}.png") as im:
                sh["src_size"] = im.size
        return sh["src_size"]

    def _reframe_paths(self):
        """Per shot, the left edge (source px) of a full-height window with the output aspect, or None when no reframe."""
        for sh in self.shots:
            if sh.get("endcard"):
                continue
            sw, shh = self._source_size(sh)
            ww = shh * self.W / self.H
            if ww >= sw - 0.5:
                sh["rf"] = None
                continue
            ww = min(ww, sw)
            target = sh.get("reframe_x", self.spec.get("reframe_x", "action"))
            # "action": follow the median x of native events with an on-screen viewport over the last half second
            by_frame = {}
            if target == "action":
                for e in sh["ev"]:
                    vp = e.get("viewport")
                    if vp and 0 <= vp[0] <= 1 and 0 <= vp[1] <= 1:
                        by_frame.setdefault(e["frame"], []).append(vp[0] * sw)
            xs, x, v = [], None, 0.0
            for local in range(sh["length"]):
                f = sh["start"] + local
                p = sh["fr"].get(f, {}).get("pointer")
                settle = 0.6
                if p and p.get("visible"):
                    want, settle = p["tip_px"][0], 0.35
                elif target == "action":
                    recent = [x_ for g in range(f - self.FPS // 2, f + 1) for x_ in by_frame.get(g, [])]
                    want = sorted(recent)[len(recent) // 2] if len(recent) >= 3 else (xs and xs[-1] + ww / 2 or sw / 2)
                else:
                    want = float(target) * sw
                want = min(max(want - ww / 2, 0), sw - ww)
                if x is None:
                    x = want
                # critically damped spring, so the window glides and never jumps
                k = 2 * math.pi / (settle * self.FPS)
                a = k * k * (want - x) - 2 * k * v
                v += a
                x += v
                x = min(max(x, 0), sw - ww)
                xs.append(x)
            sh["rf"] = (xs, ww, shh)

    @staticmethod
    def _jsonl(p: Path):
        return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []

    @staticmethod
    def _drag_windows(ev):
        wins, begin = [], None
        for e in ev:
            if e["type"] == "native_drag_begin":
                begin = e["frame"]
            elif e["type"] == "native_drag_release" and begin is not None:
                wins.append((begin - 8, e["frame"] + 4))
                begin = None
        return wins

    # ---------- picture ----------
    def src(self, sh, f):
        key = (str(sh["run_dir"]), f, id(sh) if sh.get("rf") else 0)
        if key not in self._cache:
            if len(self._cache) > 64:
                self._cache.clear()
            img = Image.open(sh["run_dir"] / f"images/frame-{f:06d}.png").convert("RGB")
            rf = sh.get("rf")
            if rf:
                x = rf[0][min(max(f - sh["start"], 0), len(rf[0]) - 1)]
                img = img.crop((round(x), 0, round(x + rf[1]), rf[2]))
            self._cache[key] = img if img.size == (self.W, self.H) else img.resize((self.W, self.H), Image.Resampling.LANCZOS)
        return self._cache[key]

    def crop_box(self, sh, local):
        W, H = self.W, self.H
        z0, z1 = sh.get("zoom", [1, 1])
        u = local / max(1, sh["length"] - 1)
        u = u * u * (3 - 2 * u)
        z = z0 + (z1 - z0) * u
        fx, fy = sh.get("focus", [0.5, 0.5])
        dx = dy = 0.0
        sf = sh["start"] + local
        for e in sh.get("shake", []):
            d = sf - e
            if 0 <= d < 14:
                a = 16 * math.exp(-d / 4.0)
                dx += a * math.sin(d * 2.7 + e)
                dy += a * math.cos(d * 3.1 + e * 0.7)
        cw, ch = W / z, H / z
        x0 = min(max(fx * W - cw * fx + dx / z, 0), W - cw)
        y0 = min(max(fy * H - ch * fy + dy / z, 0), H - ch)
        return x0, y0, cw, ch

    def draw_hand(self, img, tip, contact):
        k = self.hand_scale * (0.9 if contact else 1.0)
        h = self.hand.resize((int(self.hand.width * k), int(self.hand.height * k)), Image.Resampling.LANCZOS)
        ax, ay = self.hand_meta["anchor"]
        base = img.convert("RGBA")
        if contact:
            sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh).ellipse((tip[0] - 26, tip[1] - 12, tip[0] + 26, tip[1] + 12), fill=(0, 0, 0, 70))
            base = Image.alpha_composite(base, sh.filter(ImageFilter.GaussianBlur(6)))
        base.alpha_composite(h, (int(tip[0] - ax * k), int(tip[1] - ay * k)))
        return base.convert("RGB")

    def font(self, size):
        if size not in self._fonts:
            self._fonts[size] = ImageFont.truetype(str(self.font_path), size) if self.font_path else ImageFont.load_default(size)
        return self._fonts[size]

    def text(self, base, text, cx, cy, size, scale=1.0, alpha=1.0, fill=(255, 255, 255), stroke=(12, 22, 40)):
        size = max(8, int(size * scale))
        sw = max(3, size // 9)
        f = self.font(size)
        l, t, r, b = f.getbbox(text, stroke_width=sw)
        if r - l > self.W * 0.9:  # shrink to fit narrow (portrait) outputs
            size = max(8, int(size * self.W * 0.9 / (r - l)))
            sw = max(3, size // 9)
            f = self.font(size)
            l, t, r, b = f.getbbox(text, stroke_width=sw)
        layer = Image.new("RGBA", (r - l + 40, b - t + 40), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.text((26 - l, 28 - t), text, font=f, fill=(0, 0, 0, 130), stroke_width=sw, stroke_fill=(0, 0, 0, 130))
        d.text((20 - l, 20 - t), text, font=f, fill=fill + (255,), stroke_width=sw, stroke_fill=stroke + (255,))
        if alpha < 1:
            layer.putalpha(layer.getchannel("A").point(lambda a: int(a * alpha)))
        base.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))

    @staticmethod
    def pop(local, length, inn=7, out=6):
        if local < 0 or local >= length:
            return 0, 0
        if local < inn:
            u = local / inn
            return (0.55 + 0.6 * u if u < 0.75 else 1.0 + 0.15 * (1 - u) / 0.25), min(1, local / 3 + 0.2)
        if local >= length - out:
            return 1.0, max(0, (length - local) / out)
        return 1.0, 1.0

    def overlays(self, img, sh, local):
        if not sh.get("caption") and not sh.get("mode"):
            return img
        base = img.convert("RGBA")
        if sh.get("mode"):
            tag = sh["mode"]
            f = self.font(34)
            l, t, r, b = f.getbbox(tag)
            a = min(1, (local + 1) / 4)
            col = tuple(sh.get("mode_color", (0, 214, 255)))
            pill = Image.new("RGBA", (r - l + 56, 64), (0, 0, 0, 0))
            d = ImageDraw.Draw(pill)
            d.rounded_rectangle((0, 0, pill.width - 1, 63), 30, fill=(10, 24, 44, int(220 * a)), outline=col + (int(255 * a),), width=4)
            d.text((28 - l, 32 - (b + t) / 2), tag, font=f, fill=col + (int(255 * a),))
            base.alpha_composite(pill, (44, 40))
        if sh.get("caption"):
            i = self.shots.index(sh)
            nxt = self.shots[i + 1]["ov"] if i + 1 < len(self.shots) else 0
            sc, al = self.pop(local - 4, sh["length"] - 4 - nxt)
            if al > 0:
                y = sh.get("caption_y", int(self.H * 0.18))
                self.text(base, sh["caption"], self.W / 2, y, sh.get("caption_size", int(self.H * 0.104)), sc, al)
                if sh.get("subcaption"):
                    self.text(base, sh["subcaption"], self.W / 2, y + int(self.H * 0.093), int(self.H * 0.044), sc, al, fill=(255, 220, 90))
        return base.convert("RGB")

    def endcard(self, local):
        W, H = self.W, self.H
        ec = self.spec["endcard"]
        if self._end is None:
            last = self.shots[-2]
            bg = self.shot_frame(last, last["length"] - 1).filter(ImageFilter.GaussianBlur(18))
            self._end = Image.blend(bg, Image.new("RGB", (W, H), (8, 16, 32)), 0.55)
        img = self._end.copy().convert("RGBA")
        if ec.get("icon"):
            icon = Image.open(self.path(ec["icon"])).convert("RGBA")
            u = min(1, local / 8)
            e = 1 - (1 - u) ** 3
            sz = int(min(W, H) * 0.28 * (0.6 + 0.4 * e))
            ic = icon.resize((sz, sz), Image.Resampling.LANCZOS)
            m = Image.new("L", (sz, sz), 0)
            ImageDraw.Draw(m).rounded_rectangle((0, 0, sz - 1, sz - 1), sz // 5, fill=255)
            ic.putalpha(Image.fromarray(np.minimum(np.array(ic.getchannel("A")), np.array(m))))
            img.alpha_composite(ic, (W // 2 - sz // 2, int(H * 0.28) - sz // 2))
        sc, al = self.pop(local - 3, 10 ** 6)
        self.text(img, ec.get("title", ""), W / 2, H * 0.52, int(H * 0.096), sc, al)
        if ec.get("button"):
            sc2, al2 = self.pop(local - 9, 10 ** 6)
            if al2 > 0:
                pulse = 1 + 0.04 * math.sin(max(0, local - 16) * 0.45)
                bw, bh = int(W * 0.27 * sc2 * pulse), int(H * 0.118 * sc2 * pulse)
                btn = Image.new("RGBA", (bw + 20, bh + 20), (0, 0, 0, 0))
                ImageDraw.Draw(btn).rounded_rectangle((10, 10, bw + 10, bh + 10), bh // 2, fill=(70, 214, 40, int(255 * al2)),
                                                       outline=(255, 255, 255, int(255 * al2)), width=6)
                img.alpha_composite(btn, (W // 2 - btn.width // 2, int(H * 0.70) - btn.height // 2))
                self.text(img, ec["button"], W / 2, H * 0.70, int(H * 0.07), sc2 * pulse, al2, stroke=(20, 90, 10))
        return img.convert("RGB")

    def shot_frame(self, sh, local):
        if sh.get("endcard"):
            return self.endcard(local)
        local = min(max(local, 0), sh["length"] - 1)
        sf = sh["start"] + local
        x0, y0, cw, ch = self.crop_box(sh, local)
        img = self.src(sh, sf)
        if cw < self.W - 0.5 or x0 or y0:
            img = img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((self.W, self.H), Image.Resampling.LANCZOS)
        mode = self.spec.get("hand", "drag")
        p = sh["fr"].get(sf, {}).get("pointer")
        if mode != "none" and p and p.get("visible") and (mode == "all" or any(a <= sf <= b for a, b in sh["drag_wins"])):
            px, py = self._to_output(sh, local, p["tip_px"])
            tx = (px - x0) * self.W / cw
            ty = (py - y0) * self.H / ch
            img = self.draw_hand(img, (tx, ty), p.get("contact"))
        return self.overlays(img, sh, local)

    def _to_output(self, sh, local, pt):
        """Source pixel -> output pixel (before the shot's zoom crop)."""
        rf = sh.get("rf")
        sw, shh = self._source_size(sh)
        if rf:
            x = rf[0][min(max(local, 0), len(rf[0]) - 1)]
            s = self.H / rf[2]
            return (pt[0] - x) * s, pt[1] * s
        return pt[0] * self.W / sw, pt[1] * self.H / shh

    def zoom(self, img, z, cx=0.5, cy=0.5):
        cw, ch = self.W / z, self.H / z
        x0, y0 = cx * self.W - cw / 2, cy * self.H - ch / 2
        return img.transform((self.W, self.H), Image.Transform.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.Resampling.BILINEAR)

    @staticmethod
    def hblur(img, px):
        if px < 2:
            return img
        a = np.asarray(img).astype(np.float32)
        acc = np.zeros_like(a)
        n = 0
        for k in range(-int(px), int(px) + 1, max(1, int(px) // 6)):
            acc += np.roll(a, k, axis=1)
            n += 1
        return Image.fromarray((acc / n).astype(np.uint8))

    def radial(self, img, strength):
        if strength < 0.01:
            return img
        acc = np.asarray(img).astype(np.float32)
        n = 1
        for k in (1, 2, 3, 4):
            acc += np.asarray(self.zoom(img, 1 + strength * k * 0.03)).astype(np.float32)
            n += 1
        return Image.fromarray((acc / n).astype(np.uint8))

    def transition(self, kind, a, b, u):
        e = u * u * (3 - 2 * u)
        W, H = self.W, self.H
        if kind == "cut":
            return b
        if kind == "fade":
            return Image.blend(a, b, e)
        if kind in ("flash", "dip"):
            peak = 1 - abs(2 * u - 1)
            col = (255, 255, 255) if kind == "flash" else (0, 0, 0)
            return Image.blend(b if u >= 0.5 else a, Image.new("RGB", (W, H), col), min(1, peak * 1.15))
        if kind == "zoomin":
            return Image.blend(self.radial(self.zoom(a, 1 + 0.7 * e), e), self.radial(self.zoom(b, 1.3 - 0.3 * e), 1 - e), e)
        if kind == "zoomout":
            return Image.blend(self.zoom(a, max(1.0, 1.25 - 0.25 * e)), self.zoom(b, 1.0 + 0.25 * (1 - e)), e)
        if kind == "whip":
            off = int(W * e)
            c = Image.new("RGB", (W, H))
            c.paste(a, (-off, 0))
            c.paste(b, (W - off, 0))
            return self.hblur(c, 130 * math.sin(math.pi * u))
        if kind == "push":
            return Image.blend(self.zoom(a, 1 + 0.15 * e), self.zoom(b, 1.15 - 0.15 * e), e)
        raise SystemExit(f"unknown transition {kind}")

    def render(self, T):
        act = [s for s in self.shots if s["t0"] <= T < s["t0"] + s["length"]]
        cur = act[-1]
        b = self.shot_frame(cur, T - cur["t0"])
        if len(act) == 2 and cur["ov"]:
            prev = act[0]
            a = self.shot_frame(prev, T - prev["t0"])
            return self.transition(cur["transition_in"]["type"], a, b, (T - cur["t0"] + 0.5) / cur["ov"])
        return b

    # ---------- sound ----------
    def sound_index(self):
        roots = [self.path(r) for r in self.spec.get("audio", {}).get("sound_roots", [])]
        files = []
        for r in roots:
            files += [p for p in glob.glob(str(r / "**/*"), recursive=True) if re.search(r"\.(ogg|wav|mp3|flac)$", p, re.I)]
        self._sounds = {}
        for p in files:
            self._sounds.setdefault(os.path.splitext(os.path.basename(p))[0], p)

    def clip(self, name):
        p = self._sounds.get(name)
        if not p:
            raise SystemExit(f"sound '{name}' not found under audio.sound_roots")
        return os.path.relpath(p, self.out.parent)

    def weight(self, sh, local):
        w = 1.0
        if sh["ov"] and local < sh["ov"]:
            w = min(w, (local + 0.5) / sh["ov"])
        i = self.shots.index(sh)
        if i + 1 < len(self.shots) and self.shots[i + 1]["ov"] and local >= sh["length"] - self.shots[i + 1]["ov"]:
            w = min(w, (sh["length"] - local - 0.5) / self.shots[i + 1]["ov"])
        return max(w, 0.0)

    def visual_onset(self, sh, f, vp, look=4):
        if not vp:
            return f
        ssw, ssh = self._source_size(sh)
        x, y = self._to_output(sh, f - sh["start"], (vp[0] * ssw, (1 - vp[1]) * ssh))
        if not (0 <= x < self.W and 0 <= y < self.H):
            return f
        box = (int(max(0, x - 110)), int(max(0, y - 110)), int(min(self.W, x + 110)), int(min(self.H, y + 110)))
        prev = np.asarray(self.src(sh, max(0, f - 1)).convert("L").crop(box), np.float32)
        for k in range(f, f + look + 1):
            if not (sh["run_dir"] / f"images/frame-{k:06d}.png").exists():
                break
            cur = np.asarray(self.src(sh, k).convert("L").crop(box), np.float32)
            if float(np.abs(cur - prev).mean()) > 6.0:
                return k
            prev = cur
        return f

    def flash_onset(self, sh, f, look=10):
        base = float(np.asarray(self.src(sh, max(0, f - 1)).convert("L"), np.float32).mean())
        for k in range(f, f + look):
            if not (sh["run_dir"] / f"images/frame-{k:06d}.png").exists():
                break
            if float(np.asarray(self.src(sh, k).convert("L"), np.float32).mean()) > base + 12:
                return k
        return f

    def placements(self):
        audio = self.spec.get("audio", {})
        rules = audio.get("rules", [])
        out = []

        def add(name, T, gain, pan=0.0, maxs=None, uid=None, vf=None, fade=0.05):
            if 0 <= T < self.TOTAL:
                p = dict(file=self.clip(name), frame=int(T), gain_db=round(gain, 2), pan=round(max(-1, min(1, pan)), 3), fade_out_s=fade)
                if maxs:
                    p["max_seconds"] = maxs
                if uid:
                    p["id"], p["visual_frame"] = uid, int(vf if vf is not None else T)
                out.append(p)

        for sh in self.shots:
            if sh.get("endcard"):
                continue
            last = {}
            for e in sh["ev"]:
                f = e["frame"]
                local = f - sh["start"]
                if not (0 <= local < sh["length"]):
                    continue
                w = self.weight(sh, local)
                if w < 0.05:
                    continue
                asset = (e.get("asset") or "").replace("(Clone)", "").strip()
                rule = next((r for r in rules if r["event"] == e["type"] and (not r.get("asset") or r["asset"] in asset)), None)
                if not rule:
                    continue
                names = list(rule.get("clips", []))
                if rule.get("clips_from_event"):
                    names = [c.split("=", 1)[1] for c in (e.get("clips") or "").split(";")
                             if "=" in c and c.split("=", 1)[0] in rule["clips_from_event"]] or names
                if not names:
                    continue
                key = (rule["event"], asset)
                gap = rule.get("min_gap_frames", 0)
                if rule.get("loop_seconds"):
                    gap = max(gap, int(rule["loop_seconds"] * self.FPS) - 1)
                T = sh["t0"] + local
                if gap and T - last.get(key, -10 ** 6) < gap:
                    continue
                last[key] = T
                onset = rule.get("onset", "logged")
                k = self.visual_onset(sh, f, e.get("viewport")) if onset == "visual" else self.flash_onset(sh, f) if onset == "flash" else f
                Tk = sh["t0"] + (k - sh["start"])
                vp = e.get("viewport")
                x0, _, cw, _ = self.crop_box(sh, local)
                if vp:
                    ssw, ssh = self._source_size(sh)
                    vx = self._to_output(sh, local, (vp[0] * ssw, (1 - vp[1]) * ssh))[0]
                pan = (((vx - x0) / cw) - 0.5) * 1.2 if vp else 0.0
                maxs = rule.get("max_seconds") or (rule["loop_seconds"] + 0.08 if rule.get("loop_seconds") else None)
                add(self.rng.choice(names), Tk, 20 * math.log10(w) + rule.get("gain_db", 0) + self.rng.uniform(-1.0, 0.5), pan, maxs,
                    f"{sh['id']}-{e.get('id', f)}" if rule.get("audit") else None, Tk, rule.get("fade_out_s", 0.05))
            for vf in sh.get("visual_explosions", []):
                local = vf - sh["start"]
                if 0 <= local < sh["length"] and audio.get("visual_explosion_clip"):
                    T = sh["t0"] + local
                    add(audio["visual_explosion_clip"], T, 20 * math.log10(max(self.weight(sh, local), 0.05)), 0.0, 3.0, f"{sh['id']}-visual-{vf}", T, 0.6)
        whoosh = audio.get("transition_whoosh", [])
        for sh in self.shots[1:]:
            if whoosh and sh["ov"] and sh["transition_in"]["type"] in ("whip", "zoomin", "zoomout", "push"):
                add(self.rng.choice(whoosh), sh["t0"], -7, 0.0, 1.0)
        return out

    # ---------- run ----------
    def run(self, with_audio=True, with_checks=True):
        self.out.parent.mkdir(parents=True, exist_ok=True)
        work = self.out.parent / (self.out.stem + "-work")
        work.mkdir(exist_ok=True)
        mix_wav = work / "mix.wav"
        if with_audio and self.spec.get("audio"):
            self.sound_index()
            audio = self.spec["audio"]
            beds = [dict(file=self.clip(audio["bed"]["clip"]), gain_db=audio["bed"].get("gain_db", -21), fade_in_s=0.2)] if audio.get("bed") else []
            mix = dict(sample_rate=48000, fps=self.FPS, duration_frames=self.TOTAL, target_lufs=audio.get("target_lufs", -14.0),
                       peak_ceiling_db=audio.get("peak_ceiling_db", -6.0), tail_fade_s=0.4, beds=beds, placements=self.placements())
            mix_spec = self.out.with_suffix(".mix.json")
            mix_spec.write_text(json.dumps(mix, indent=1))
            for p in (mix_wav, mix_wav.with_suffix(".placements.json")):
                if p.exists():
                    p.unlink()
            subprocess.run([sys.executable, str(HERE / "mix_audio.py"), "--spec", str(mix_spec), "--output", str(mix_wav), "--ffmpeg", self.ff], check=True)
        pic = work / "picture.mp4"
        enc = subprocess.Popen([self.ff, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{self.W}x{self.H}", "-r", str(self.FPS),
                                "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", str(pic)], stdin=subprocess.PIPE)
        sheet = []
        for T in range(self.TOTAL):
            fr = self.render(T)
            enc.stdin.write(fr.tobytes())
            if T % self.FPS == 0:
                sheet.append(fr.resize((384, int(384 * self.H / self.W))))
        enc.stdin.close()
        if enc.wait() != 0:
            raise SystemExit("ffmpeg failed while encoding the picture")
        if self.out.exists():
            self.out.unlink()
        cmd = [self.ff, "-v", "error", "-y", "-i", str(pic)]
        if mix_wav.exists() and with_audio and self.spec.get("audio"):
            cmd += ["-i", str(mix_wav), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2"]
        cmd += ["-c:v", "copy", "-movflags", "+faststart", "-t", f"{self.TOTAL / self.FPS:.3f}", str(self.out)]
        subprocess.run(cmd, check=True)
        if sheet:
            th = sheet[0].height
            cs = Image.new("RGB", (384 * 6, th * math.ceil(len(sheet) / 6)))
            for i, c in enumerate(sheet):
                cs.paste(c, ((i % 6) * 384, (i // 6) * th))
            cs.save(self.out.with_suffix(".contact.jpg"), quality=88)
        if with_checks:
            if with_audio and self.spec.get("audio") and mix_wav.with_suffix(".placements.json").exists():
                subprocess.run([sys.executable, str(HERE / "audit_audio_sync.py"), "--media", str(self.out), "--placements", str(mix_wav.with_suffix(".placements.json")),
                                "--run-id", self.out.stem, "--output", str(self.out.with_suffix(".audio-audit.json")), "--base", str(self.out.parent),
                                "--ffmpeg", self.ff], check=True)
            subprocess.run([sys.executable, str(HERE / "hook_check.py"), "--video", str(self.out), "--ffmpeg", self.ff], check=True)
        rec = dict(output=str(self.out), sha256=hashlib.sha256(self.out.read_bytes()).hexdigest(), frames=self.TOTAL, fps=self.FPS,
                   size=[self.W, self.H], spec=str(self.spec_path),
                   timeline=[dict(id=s["id"], t0=s["t0"], length=s["length"], overlap_in=s["ov"], transition=(s.get("transition_in") or {}).get("type"),
                                  run=str(s.get("run_dir")) if not s.get("endcard") else None, source_start=s.get("start")) for s in self.shots])
        self.out.with_suffix(".render.json").write_text(json.dumps(rec, indent=1))
        return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec", type=Path, required=True)
    ap.add_argument("--ffmpeg", default=shutil.which("ffmpeg") or "ffmpeg")
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--no-checks", action="store_true")
    args = ap.parse_args()
    rec = Editor(args.spec, args.ffmpeg).run(with_audio=not args.no_audio, with_checks=not args.no_checks)
    print(json.dumps(dict(output=rec["output"], frames=rec["frames"], timeline=[(t["id"], t["t0"], t["length"]) for t in rec["timeline"]]), indent=1))


if __name__ == "__main__":
    main()
