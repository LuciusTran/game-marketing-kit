"""Synthetic filesystem tests; no engine capture or target-game claim."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from prepare_project import initialize, new_run


class PrepareProjectTests(unittest.TestCase):
    def test_portable_new_workspace_runs_and_no_overwrite(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('CREATIVE_TEST_TMP')) as temp:
            path = Path(temp) / 'Other game with spaces'
            initialize(path, 'Puzzle game', 'godot', 720, 1280, 30)
            (path / 'brief.md').write_text('user authored brief', encoding='utf-8')
            with self.assertRaises(FileExistsError):
                initialize(path, 'Different', 'unity', 1080, 1920, 60)
            self.assertEqual((path / 'brief.md').read_text(), 'user authored brief')
            first, second = new_run(path), new_run(path)
            self.assertNotEqual(first['run_id'], second['run_id'])
            manifest = json.loads((Path(first['directory']) / 'capture-manifest.json').read_text())
            self.assertFalse(manifest['complete'])
            self.assertFalse(manifest['synthetic'])
            self.assertIsNone(manifest['source']['final_media_sha256'])
            self.assertEqual(manifest['fps'], 30)
            self.assertEqual(manifest['run_id'], manifest['source']['run_id'])

    def test_dry_run_and_invalid_dimensions_write_nothing(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('CREATIVE_TEST_TMP')) as temp:
            path = Path(temp) / 'draft'
            initialize(path, 'Runner', 'unity', 1920, 1080, 60, True)
            self.assertFalse(path.exists())
            with self.assertRaises(ValueError):
                initialize(path, 'Runner', 'unity', 721, 1280, 60)
            self.assertFalse(path.exists())


if __name__ == '__main__':
    unittest.main()
