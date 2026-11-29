"""Synthetic tests for mix_audio.py, audit_audio_sync.py, deliver.py and the neutral policy template.
Audio tests need ffmpeg on PATH (or FFMPEG env) and are skipped otherwise; they never claim game evidence."""
import json, os, shutil, subprocess, sys, tempfile, unittest, wave
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
FF = os.environ.get('FFMPEG') or shutil.which('ffmpeg')


def write_click(path, sr=48000, freq=900.0, silence_s=0.05, dur_s=0.25):
    t = np.arange(int(dur_s * sr)) / sr
    burst = (np.sin(2 * np.pi * freq * t) * np.exp(-t * 18) * 0.8).astype(np.float32)
    x = np.concatenate([np.zeros(int(silence_s * sr), np.float32), burst])
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2')
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())


def run(*args):
    return subprocess.run([sys.executable, '-B', *map(str, args)], capture_output=True, text=True)


class TemplateTests(unittest.TestCase):
    def test_neutral_template_declares_every_unconfigured_check(self):
        policy = json.loads((SKILL / 'assets/templates/review-policy.json').read_text(encoding='utf-8'))
        self.assertTrue(policy['checks']['capture_integrity']['required'])
        for name, check in policy['checks'].items():
            if not check['applicable']:
                self.assertFalse(check['required'], name)
                self.assertTrue(check.get('reason'), name)
        self.assertIn('30 fps', policy['description'])


class DeliverTests(unittest.TestCase):
    def test_copies_into_game_folder_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('CREATIVE_TEST_TMP')) as temp:
            temp = Path(temp)
            (temp / 'src/store').mkdir(parents=True)
            (temp / 'src/final.mp4').write_bytes(b'video')
            (temp / 'src/store/01.png').write_bytes(b'png')
            root = temp / 'delivery'
            args = [HERE / 'deliver.py', '--game', 'My Game: Deluxe', '--root', root,
                    '--item', f"video={temp / 'src/final.mp4'}", '--item', f"store={temp / 'src/store'}"]
            r = run(*args)
            self.assertEqual(r.returncode, 0, r.stderr)
            dest = root / 'My Game Deluxe'
            self.assertEqual((dest / 'video/final.mp4').read_bytes(), b'video')
            self.assertEqual((dest / 'store/store/01.png').read_bytes(), b'png')
            self.assertEqual(len(json.loads((dest / 'delivery-manifest.json').read_text())['files']), 2)
            again = run(*args)
            self.assertEqual(again.returncode, 2)
            self.assertIn('existing files', again.stderr)
            z = run(HERE / 'deliver.py', '--game', 'My Game: Deluxe', '--root', root, '--zip')
            self.assertEqual(z.returncode, 0, z.stderr)
            import zipfile
            names = zipfile.ZipFile(dest / 'My Game Deluxe.zip').namelist()
            self.assertIn('My Game Deluxe/video/final.mp4', names)
            self.assertIn('My Game Deluxe/delivery-manifest.json', names)
            self.assertFalse(any(n.endswith('.zip') or n.endswith('.partial') for n in names))  # never contains itself
            self.assertTrue((root / 'HOW-TO-USE.md').is_file())
            (root / 'HOW-TO-USE.md').write_text('user edited')
            self.assertEqual(run(HERE / 'deliver.py', '--game', 'My Game: Deluxe', '--root', root, '--zip').returncode, 2)
            self.assertEqual(run(HERE / 'deliver.py', '--game', 'My Game: Deluxe', '--root', root, '--zip', '--overwrite').returncode, 0)
            self.assertEqual((root / 'HOW-TO-USE.md').read_text(), 'user edited')  # guide never replaced

    def test_root_resolution_order_and_per_os_defaults(self):
        sys.path.insert(0, str(HERE))
        import deliver
        env = dict(os.environ)
        try:
            env_root = Path(tempfile.gettempdir()) / 'env-root'
            os.environ['GAME_MARKETING_DELIVERY_ROOT'] = str(env_root)
            root, source = deliver.resolve_root(None, persist=False)
            self.assertEqual((root, source), (env_root, 'environment'))
            root, source = deliver.resolve_root(str(Path(tempfile.gettempdir()) / 'cli-root'), persist=False)
            self.assertEqual(source, 'argument')
        finally:
            os.environ.clear(); os.environ.update(env)
        self.assertEqual(deliver.default_delivery_root('Darwin'), Path.home() / 'Movies' / 'Marketing_Game')
        self.assertEqual(deliver.default_delivery_root('Windows').name, 'Marketing_Game')
        linux = deliver.default_delivery_root('Linux')
        self.assertEqual(linux.name, 'Marketing_Game')
        if os.name != 'nt':
            self.assertTrue(str(linux).startswith(('/mnt', '/media', '/run/media', str(Path.home()))))
        r = run(HERE / 'deliver.py', '--show-root')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('delivery_root', r.stdout)


@unittest.skipUnless(FF, 'ffmpeg not available')
class AudioRoundTripTests(unittest.TestCase):
    def test_mix_places_transients_on_frames_and_audit_measures_them(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('CREATIVE_TEST_TMP')) as temp:
            temp = Path(temp)
            write_click(temp / 'shot.wav', freq=900.0)
            write_click(temp / 'boom.wav', freq=140.0, dur_s=0.6)
            spec = dict(sample_rate=48000, fps=30, duration_frames=90, target_lufs=-16,
                        placements=[dict(id='a', file='shot.wav', frame=10), dict(id='b', file='boom.wav', frame=40, gain_db=-2),
                                    dict(id='c', file='shot.wav', frame=70, pan=0.5), dict(file='shot.wav', frame=75, gain_db=-12)])
            (temp / 'mix.json').write_text(json.dumps(spec))
            r = run(HERE / 'mix_audio.py', '--spec', temp / 'mix.json', '--output', temp / 'mix.wav', '--ffmpeg', FF)
            self.assertEqual(r.returncode, 0, r.stderr)
            rec = json.loads((temp / 'mix.placements.json').read_text())
            self.assertEqual(rec['placements'][0]['trimmed_leading_samples'] > 2000, True)  # 50 ms silence removed
            subprocess.run([FF, '-v', 'error', '-y', '-i', str(temp / 'mix.wav'), '-c:a', 'aac', '-b:a', '192k', str(temp / 'final.m4a')], check=True)
            r = run(HERE / 'audit_audio_sync.py', '--media', temp / 'final.m4a', '--placements', temp / 'mix.placements.json',
                    '--run-id', 'synthetic', '--output', temp / 'audit.json', '--ffmpeg', FF)
            self.assertEqual(r.returncode, 0, r.stderr)
            audit = json.loads((temp / 'audit.json').read_text())
            self.assertEqual(len(audit['diagnostics']), 3)  # the id-less placement is not audited
            for d in audit['diagnostics']:
                self.assertIn(d['status'], ('ok',), d)
                self.assertLessEqual(abs(d['delay_frames']), 1.0, d)


@unittest.skipUnless(FF, 'ffmpeg not available')
class HookCheckTests(unittest.TestCase):
    def test_static_opening_fails_and_moving_opening_passes(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('CREATIVE_TEST_TMP')) as temp:
            temp = Path(temp)
            moving = temp / 'moving.mp4'; static = temp / 'static.mp4'
            subprocess.run([FF, '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=size=640x360:rate=30', '-t', '3.5', '-pix_fmt', 'yuv420p', str(moving)], check=True)
            subprocess.run([FF, '-v', 'error', '-f', 'lavfi', '-i', 'color=c=gray:size=640x360:rate=30', '-t', '3.5', '-pix_fmt', 'yuv420p', str(static)], check=True)
            for video, expected in ((moving, True), (static, False)):
                r = run(HERE / 'hook_check.py', '--video', video, '--ffmpeg', FF)
                self.assertEqual(r.returncode, 0, r.stderr)
                rep = json.loads(video.with_suffix('.hook.json').read_text())
                self.assertEqual(rep['passed'], expected, rep['rules'])
                self.assertTrue(video.with_suffix('.hook.jpg').is_file())


if __name__ == '__main__':
    unittest.main()
