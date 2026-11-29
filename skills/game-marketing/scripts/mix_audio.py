"""Mix a game's own sound effects onto an edited video timeline from an explicit placement list.

The helper never decides *when* a sound happens: the adapter/editor supplies output frames that were spotted
on rendered pictures (see references/audio-sync.md). It decodes each file with ffmpeg, trims the sample's
leading silence so the transient lands on the requested frame, applies gain/pan/rate/length, adds optional
looping beds, normalises integrated loudness and soft-limits the peak. It writes the WAV plus a placement record
(`<out>.placements.json`) that scripts/audit_audio_sync.py uses to measure the final encoded file.

Spec (paths relative to the spec file):
{
  "sample_rate": 48000, "fps": 30, "duration_frames": 450,
  "target_lufs": -14.0, "peak_ceiling_db": -3.0, "tail_fade_s": 0.5,
  "beds": [{"file": "Audio/ambience.ogg", "gain_db": -20, "fade_in_s": 0.3}],
  "placements": [{"id": "shot-12", "file": "Audio/ak_01.ogg", "frame": 36, "gain_db": -4, "pan": -0.3,
                  "max_seconds": 1.5, "fade_out_s": 0.05, "rate": 1.0, "visual_frame": 36}]
}
python3 scripts/mix_audio.py --spec mix.json --output mix.wav [--ffmpeg /path/to/ffmpeg]
"""
import argparse, json, math, re, subprocess, sys
from pathlib import Path
import numpy as np


def decode(ffmpeg, path, sr):
    raw = subprocess.run([ffmpeg, '-v', 'error', '-i', str(path), '-ac', '2', '-ar', str(sr), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def trim_onset(a, sr, threshold=0.03, preroll_s=0.002):
    env = np.abs(a).max(1)
    if not len(env) or env.max() <= 0:
        return a, 0
    on = int(np.argmax(env > env.max() * threshold))
    on = max(0, on - int(preroll_s * sr))
    return a[on:], on


def loudness(ffmpeg, wav):
    out = subprocess.run([ffmpeg, '-v', 'info', '-i', str(wav), '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    integrated = re.findall(r'I:\s+(-?[\d.]+) LUFS', out)
    peak = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', out)
    return (float(integrated[-1]) if integrated else None), (float(peak[-1]) if peak else None)


def write_wav(ffmpeg, a, sr, path):
    subprocess.run([ffmpeg, '-v', 'error', '-y', '-f', 'f32le', '-ar', str(sr), '-ac', '2', '-i', '-', str(path)],
                   input=a.astype(np.float32).tobytes(), check=True)


def mix(spec, base, ffmpeg):
    sr, fps = int(spec.get('sample_rate', 48000)), float(spec['fps'])
    n = int(round(spec['duration_frames'] / fps * sr))
    out = np.zeros((n, 2), np.float32)
    cache, record = {}, []

    def clip(path):
        if path not in cache:
            cache[path] = trim_onset(decode(ffmpeg, base / path, sr), sr)
        return cache[path]

    for bed in spec.get('beds', []):
        a, _ = clip(bed['file'])
        if not len(a):
            continue
        a = np.tile(a, (int(math.ceil(n / len(a))), 1))[:n] * 10 ** (bed.get('gain_db', -20) / 20)
        fi = int(bed.get('fade_in_s', 0.3) * sr)
        if fi:
            a[:fi] *= np.linspace(0, 1, fi)[:, None]
        out += a
    for p in spec.get('placements', []):
        a, trimmed = clip(p['file'])
        rate = float(p.get('rate', 1.0))
        if rate != 1.0:
            idx = np.arange(0, len(a) - 1, rate)
            a = np.stack([np.interp(idx, np.arange(len(a)), a[:, c]) for c in (0, 1)], 1).astype(np.float32)
        if p.get('max_seconds'):
            a = a[:int(p['max_seconds'] * sr)].copy()
        else:
            a = a.copy()
        fo = int(p.get('fade_out_s', 0.05) * sr)
        if fo and len(a) > fo:
            a[-fo:] *= np.linspace(1, 0, fo)[:, None]
        pan = max(-1.0, min(1.0, float(p.get('pan', 0.0))))
        lg, rg = math.cos((pan + 1) * math.pi / 4) * math.sqrt(2), math.sin((pan + 1) * math.pi / 4) * math.sqrt(2)
        g = 10 ** (float(p.get('gain_db', 0.0)) / 20)
        s0 = int(round(p['frame'] / fps * sr))
        if s0 >= n:
            continue
        e0 = min(n, s0 + len(a))
        out[s0:e0, 0] += a[:e0 - s0, 0] * g * lg
        out[s0:e0, 1] += a[:e0 - s0, 1] * g * rg
        record.append(dict(id=p.get('id'), file=p['file'], frame=p['frame'], visual_frame=p.get('visual_frame', p['frame']),
                           start_sample=s0, trimmed_leading_samples=trimmed, gain_db=p.get('gain_db', 0.0), pan=pan, rate=rate))
    tail = int(spec.get('tail_fade_s', 0.5) * sr)
    if tail and n > tail:
        out[-tail:] *= np.linspace(1, 0, tail)[:, None]
    return out, record, sr


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--spec', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--ffmpeg', default='ffmpeg')
    ap.add_argument('--overwrite', action='store_true')
    args = ap.parse_args()
    if args.output.exists() and not args.overwrite:
        ap.exit(2, f'{args.output} exists; pass --overwrite\n')
    spec = json.loads(args.spec.read_text(encoding='utf-8'))
    out, record, sr = mix(spec, args.spec.resolve().parent, args.ffmpeg)
    pre = args.output.with_suffix('.premix.wav')
    write_wav(args.ffmpeg, out, sr, pre)
    i0, _ = loudness(args.ffmpeg, pre)
    target = float(spec.get('target_lufs', -14.0))
    gain = 10 ** ((target - i0) / 20) if i0 is not None and i0 > -70 else 1.0
    out = out * gain
    # True-peak-safe limiting: limit at 4x the sample rate (inter-sample peaks) with headroom for lossy
    # encoding. A per-sample clip at -1.5 dBFS still measured +2 dBTP after AAC on dense explosion mixes.
    ceil_db = float(spec.get('peak_ceiling_db', -3.0))
    write_wav(args.ffmpeg, out, sr, pre)
    subprocess.run([args.ffmpeg, '-v', 'error', '-y', '-i', str(pre), '-af',
                    f'aresample={sr * 4},alimiter=limit={10 ** (ceil_db / 20):.4f}:attack=0.5:release=40:level=disabled,aresample={sr}',
                    '-c:a', 'pcm_f32le', str(args.output)], check=True)
    pre.unlink()
    i1, tp1 = loudness(args.ffmpeg, args.output)
    info = dict(output=str(args.output), sample_rate=sr, fps=spec['fps'], premix_lufs=i0, applied_gain_db=20 * math.log10(gain),
                mix_lufs=i1, mix_peak_dbfs=tp1, placements=record,
                note='Mix WAV measured only; re-measure loudness and sync on the final encoded file with audit_audio_sync.py.')
    args.output.with_suffix('.placements.json').write_text(json.dumps(info, indent=1), encoding='utf-8')
    print(json.dumps({k: info[k] for k in ('output', 'premix_lufs', 'mix_lufs', 'mix_peak_dbfs')} | {'placements': len(record)}, indent=1))


if __name__ == '__main__':
    main()
