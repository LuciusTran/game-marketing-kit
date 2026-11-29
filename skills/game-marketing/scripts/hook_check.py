"""Check the first seconds of a CPI/ad video: is there action at frame 0 and no static stretch in the hook?

Decodes the first --seconds (default 3) at low resolution, measures per-frame motion (mean absolute
difference to the previous frame, 0-255 scale) and writes:
  <video>.hook.json  — first-moving frame, longest static span, motion per frame, pass/fail per rule
  <video>.hook.jpg   — phone-size strip of frames at 0, 0.5, 1 … s for a human "would I stop scrolling?" look
Rules (configurable): motion at frame 0..2 above --motion-threshold; no static span longer than --max-static-s.
It measures pixels only; it cannot judge appeal, readability or whether the gameplay is real.

python3 scripts/hook_check.py --video cpi-01.mp4 [--seconds 3] [--ffmpeg ffmpeg]
"""
import argparse, json, subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--video', type=Path, required=True)
    ap.add_argument('--seconds', type=float, default=3.0)
    ap.add_argument('--fps', type=float, default=30.0, help='analysis rate')
    ap.add_argument('--motion-threshold', type=float, default=1.5)
    ap.add_argument('--max-static-s', type=float, default=0.5)
    ap.add_argument('--ffmpeg', default='ffmpeg')
    args = ap.parse_args()
    w, h = 320, 180
    raw = subprocess.run([args.ffmpeg, '-v', 'error', '-i', str(args.video), '-t', str(args.seconds), '-vf',
                          f'fps={args.fps},scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
    if len(frames) < 2:
        raise SystemExit('video too short to analyse')
    gray = frames.astype(np.float32).mean(3)
    motion = [0.0] + [float(np.abs(gray[i] - gray[i - 1]).mean()) for i in range(1, len(gray))]
    moving = [m >= args.motion_threshold for m in motion]
    first_moving = next((i for i, m in enumerate(moving) if m and i > 0), None)
    longest, run_len = 0, 0
    for m in moving[1:]:
        run_len = 0 if m else run_len + 1
        longest = max(longest, run_len)
    rules = dict(action_at_start=first_moving is not None and first_moving <= 2,
                 no_static_span=longest / args.fps <= args.max_static_s,
                 not_black_start=float(frames[0].mean()) > 12)
    report = dict(video=str(args.video), seconds=args.seconds, analysis_fps=args.fps, first_moving_frame=first_moving,
                  longest_static_s=round(longest / args.fps, 3), frame0_mean_brightness=round(float(frames[0].mean()), 1),
                  motion=[round(m, 2) for m in motion], rules=rules, passed=all(rules.values()),
                  note='Pixel motion only; a human must judge whether the first 3 s would stop the scroll.')
    args.video.with_suffix('.hook.json').write_text(json.dumps(report, indent=1))
    picks = [int(round(t * args.fps)) for t in np.arange(0, args.seconds + 1e-6, 0.5) if int(round(t * args.fps)) < len(frames)]
    strip = Image.new('RGB', (w * len(picks), h + 22), (12, 12, 16))
    d = ImageDraw.Draw(strip)
    for k, i in enumerate(picks):
        strip.paste(Image.fromarray(frames[i]), (k * w, 22))
        d.text((k * w + 4, 4), f'{i / args.fps:.1f}s  motion {motion[i]:.1f}', fill=(255, 230, 90))
    strip.save(args.video.with_suffix('.hook.jpg'), quality=88)
    print(json.dumps({k: report[k] for k in ('first_moving_frame', 'longest_static_s', 'rules', 'passed')}, indent=1))


if __name__ == '__main__':
    main()
