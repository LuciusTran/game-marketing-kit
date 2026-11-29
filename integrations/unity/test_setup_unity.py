"""Tests for setup_unity.py (python -m unittest discover -s integrations/unity -p "test_*.py")."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import setup_unity as su  # noqa: E402


def make_project(root: Path, manifest: dict | None = None) -> Path:
    (root / "Assets").mkdir(parents=True)
    (root / "Packages").mkdir()
    (root / "Packages" / "manifest.json").write_text(json.dumps(manifest or {"dependencies": {"com.unity.ugui": "2.0.0"}}))
    return root


def run(*argv: str) -> str:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        assert su.main(list(argv)) == 0
    return out.getvalue()


class ManifestTests(unittest.TestCase):
    def test_adds_registry_plugin_and_capture_sorted(self):
        m = {"dependencies": {"com.unity.ugui": "2.0.0"}}
        changes = su.update_manifest(m, "1.16.0", capture=True, upgrade=False)
        self.assertEqual(len(changes), 3)
        self.assertEqual(list(m["dependencies"]), sorted(m["dependencies"]))
        self.assertEqual(m["dependencies"][su.MCP_PACKAGE], "1.16.0")
        self.assertEqual(m["dependencies"][su.CAPTURE_PACKAGE], su.CAPTURE_URL)
        self.assertEqual(m["scopedRegistries"][0]["scopes"], list(su.OPENUPM_SCOPES))
        self.assertEqual(su.update_manifest(m, "1.16.0", capture=True, upgrade=False), [])  # idempotent

    def test_keeps_existing_version_and_merges_scopes(self):
        m = {"dependencies": {su.MCP_PACKAGE: "1.11.3"},
             "scopedRegistries": [{"name": "x", "url": su.OPENUPM_URL + "/", "scopes": ["com.ivanmurzak", "com.other"]}]}
        changes = su.update_manifest(m, "1.16.0", capture=False, upgrade=False)
        self.assertEqual(m["dependencies"][su.MCP_PACKAGE], "1.11.3")
        self.assertEqual(len(m["scopedRegistries"]), 1)
        self.assertEqual(m["scopedRegistries"][0]["scopes"], ["com.ivanmurzak", "com.other", "extensions.unity"])
        self.assertEqual(changes, ["add OpenUPM scopes extensions.unity"])
        su.update_manifest(m, "1.16.0", capture=False, upgrade=True)
        self.assertEqual(m["dependencies"][su.MCP_PACKAGE], "1.16.0")


class ClientConfigTests(unittest.TestCase):
    def test_runtime_ids(self):
        self.assertEqual(su.runtime_id("Windows", "AMD64"), "win-x64")
        self.assertEqual(su.runtime_id("Darwin", "arm64"), "osx-arm64")
        self.assertEqual(su.runtime_id("Linux", "x86_64"), "linux-x64")
        self.assertEqual(su.runtime_id("Linux", "aarch64"), "linux-arm64")
        self.assertTrue(str(su.server_binary(Path("p"), "Windows", "AMD64")).endswith("gamedev-mcp-server.exe"))

    def test_mcp_json_never_overwrites(self):
        entry = su.claude_entry(Path("srv"), 1234)
        text, _ = su.update_mcp_json(None, entry)
        self.assertEqual(json.loads(text)["mcpServers"][su.SERVER_NAME]["args"], ["port=1234", "client-transport=stdio"])
        self.assertIsNone(su.update_mcp_json(text, su.claude_entry(Path("other"), 1))[0])
        merged, _ = su.update_mcp_json('{"mcpServers": {"other": {}}}', entry)
        self.assertEqual(set(json.loads(merged)["mcpServers"]), {"other", su.SERVER_NAME})

    def test_codex_toml_appends_once_and_escapes(self):
        text, _ = su.update_codex_toml('model = "x"', Path("C:\\Game\\srv.exe"), 99)
        self.assertIn("[mcp_servers.ai-game-developer]", text)
        self.assertIn('command = "C:\\\\Game\\\\srv.exe"', text)
        self.assertTrue(text.startswith('model = "x"\n\n'))
        self.assertIsNone(su.update_codex_toml(text, Path("s"), 1)[0])


class EndToEndTests(unittest.TestCase):
    def test_before_and_after_first_unity_open(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = make_project(Path(tmp).resolve() / "Game")  # macOS /var -> /private/var, Windows 8.3 names
            out = run(str(project), "--mcp-version", "1.16.0", "--dry-run")
            self.assertIn("[dry run] add com.ivanmurzak.unity.mcp 1.16.0", out)
            self.assertNotIn(su.MCP_PACKAGE, (project / "Packages" / "manifest.json").read_text())

            out = run(str(project), "--mcp-version", "1.16.0")
            self.assertIn("Open the project in Unity", out)
            self.assertFalse((project / ".mcp.json").exists())

            (project / su.PLUGIN_CONFIG).parent.mkdir()
            (project / su.PLUGIN_CONFIG).write_text(json.dumps({"host": "http://localhost:20158"}))
            binary = su.server_binary(project)
            binary.parent.mkdir(parents=True)
            binary.write_text("")
            out = run(str(project))
            self.assertIn("manifest.json already up to date", out)
            cfg = json.loads((project / ".mcp.json").read_text())["mcpServers"][su.SERVER_NAME]
            self.assertEqual(cfg["command"], str(binary))
            self.assertEqual(cfg["args"][0], "port=20158")
            self.assertIn("port=20158", (project / ".codex" / "config.toml").read_text())
            self.assertIn("already has", run(str(project)))

    def test_rejects_non_unity_folder(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                su.main([tmp])


if __name__ == "__main__":
    unittest.main()
