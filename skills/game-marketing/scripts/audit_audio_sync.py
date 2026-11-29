"""Measure sound-to-picture sync on the FINAL encoded file and write an evidence-contract audio audit.

For each placement (from mix_audio.py's `<mix>.placements.json`, or any list with id/file/visual_frame) the
first ~60 ms of the onset-trimmed source sample is cross-correlated with the decoded final audio inside a
narrow lag window around the visual frame. A narrow window matters: in dense rapid fire the identical
neighbouring shot is only a few frames away and a wide search locks onto it. Events whose best normalised
correlation is below --min-correlation are reported as unmeasured (left out of `events`, listed in
`unmeasured_events`) so the validator reports them as not measured instead of inventing a delay.

python3 scripts/audit_audio_sync.py --media final.mp4 --placements mix.placements.json --run-id RUN \
    --output audio-audit.json [--base DIR] [--window-frames 2] [--min-correlation 0.3] [--ffmpeg ffmpeg]
Only placements with an "id" are audited (use ids for focal cues; leave hits/ambience without ids).
"""
import argparse, hashlib, json, re, subprocess
from pathlib import Path
import numpy as np


def decode_mono(ffmpeg, path, sr, stream='0:a'):
    args = [ffmpeg, '-v', 'error', '-i', str(path)]
    if stream:
        args += ['-map', stream]
    raw = subprocess.run(args + ['-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def template(ffmpeg, path, sr, ms=60, threshold=0.03, preroll_s=0.002):
    c = decode_mono(ffmpeg, path, sr, stream=None)
    env = np.abs(c)
    on = max(0, int(np.argmax(env > env.max() * threshold)) - int(preroll_s * sr)) if env.max() > 0 else 0
    t = c[on:on + int(ms / 1000 * sr)]
    return t - t.mean()


def best_lag(x, tpl, centre, span, step=24):
    tn = np.linalg.norm(tpl) + 1e-9
    s0 = max(0, centre - span)
    seg = x[s0:centre + span + len(tpl)]
    best, lag = -1.0, 0

    def score(k):
        w = seg[k:k + len(tpl)]
        w = w - w.mean()
        return float(np.dot(w, tpl) / (tn * (np.linalg.norm(w) + 1e-9)))

    for k in range(0, max(1, len(seg) - len(tpl)), step):
        c = score(k)
        if c > best:
            best, lag = c, k
    for k in range(max(0, lag - step), min(len(seg) - len(tpl), lag + step)):
        c = score(k)
        if c > best:
            best, lag = c, k
    return s0 + lag, best


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--media', type=Path, required=True)
    ap.add_argument('--placements', type=Path, required=True)
    ap.add_argument('--run-id', required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--base', type=Path, help='directory that placement file paths are relative to (default: placements file dir)')
    ap.add_argument('--fps', type=float, help='output fps (default: from placements record)')
    ap.add_argument('--window-frames', type=float, default=2.0)
    ap.add_argument('--min-correlation', type=float, default=0.3)
    ap.add_argument('--min-delay', type=float, default=-0.5)
    ap.add_argument('--max-delay', type=float, default=1.0)
    ap.add_argument('--ffmpeg', default='ffmpeg')
    args = ap.parse_args()
    rec = json.loads(args.placements.read_text(encoding='utf-8'))
    items = rec['placements'] if isinstance(rec, dict) else rec
    fps = args.fps or float(rec['fps'])
    sr = 48000
    base = args.base or args.placements.resolve().parent
    x = decode_mono(args.ffmpeg, args.media, sr)
    sha = hashlib.sha256(args.media.read_bytes()).hexdigest()
    span = int(args.window_frames / fps * sr)
    cache, events, unmeasured, diag = {}, [], [], []
    for p in items:
        if not p.get('id'):
            continue
        if p['file'] not in cache:
            cache[p['file']] = template(args.ffmpeg, base / p['file'], sr)
        vf = p.get('visual_frame', p['frame'])
        centre = int(round(vf / fps * sr))
        sample, corr = best_lag(x, cache[p['file']], centre, span)
        delay = (sample / sr - vf / fps) * fps
        status = 'unmeasured' if corr < args.min_correlation else ('ok' if args.min_delay <= delay <= args.max_delay else ('early' if delay < args.min_delay else 'late'))
        diag.append(dict(event_id=p['id'], file=p['file'], visual_frame=vf, audio_sample=sample, delay_frames=round(delay, 3), correlation=round(corr, 3), status=status))
        if status == 'unmeasured':
            unmeasured.append(p['id'])
        else:
            events.append(dict(event_id=p['id'], visual_frame=vf, audio_sample=sample, sample_rate=sr))
    out = subprocess.run([args.ffmpeg, '-v', 'info', '-i', str(args.media), '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    li = re.findall(r'I:\s+(-?[\d.]+) LUFS', out); tp = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', out)
    audit = dict(schema_version=1, run_id=args.run_id, complete=True, decoded_final_audio=True, final_media_sha256=sha, events=events,
                 unmeasured_events=unmeasured, method=f'template correlation, +/-{args.window_frames} frame window, min correlation {args.min_correlation}',
                 loudness=dict(integrated_lufs=float(li[-1]) if li else None, true_peak_dbtp=float(tp[-1]) if tp else None),
                 diagnostics=diag, listening='not performed by this script')
    args.output.write_text(json.dumps(audit, indent=1), encoding='utf-8')
    summary = {s: sum(d['status'] == s for d in diag) for s in ('ok', 'early', 'late', 'unmeasured')}
    print(json.dumps(dict(output=str(args.output), audited=len(diag), **summary, loudness=audit['loudness']), indent=1))


if __name__ == '__main__':
    main()
