#!/usr/bin/env python3
"""Prepare a Unity project for the kit: Unity-MCP plugin, capture package and MCP client configuration.

    python3 integrations/unity/setup_unity.py /path/to/MyUnityGame            # everything below
    python3 integrations/unity/setup_unity.py /path/to/MyUnityGame --dry-run  # only show what would change
    python3 integrations/unity/setup_unity.py /path/to/MyUnityGame --no-capture-package --no-codex

What it does (every step is idempotent, so run it again at any time):

1. Packages/manifest.json: adds the OpenUPM scoped registry (scopes com.ivanmurzak, extensions.unity) and the
   Unity-MCP plugin `com.ivanmurzak.unity.mcp` at the latest OpenUPM version (an existing version is kept unless
   --upgrade). Adds this kit's capture package from its git URL unless --no-capture-package.
2. Claude Code: writes the `ai-game-developer` server into the project's `.mcp.json` (local stdio server that the
   plugin ships under Library/mcp-server/<platform>/), using the port from the plugin's
   UserSettings/AI-Game-Developer-Config.json. An existing `ai-game-developer` entry is never overwritten.
3. Codex: the same server in `<project>/.codex/config.toml` unless --no-codex.

The port and the server binary only exist after Unity has opened the project once with the plugin. If they are not
there yet, step 1 is still applied and the script tells you to open the project and run it again.
"""
from __future__ import annotations

import argparse
import json
import platform
import re
import sys
import urllib.request
from pathlib import Path

MCP_PACKAGE = "com.ivanmurzak.unity.mcp"
MCP_FALLBACK_VERSION = "1.16.0"
OPENUPM_URL = "https://package.openupm.com"
OPENUPM_SCOPES = ("com.ivanmurzak", "extensions.unity")
CAPTURE_PACKAGE = "com.gamemarketingkit.capture"
CAPTURE_URL = "https://gitlab.com/dauthangx/dreamy-auto-creative.git?path=/integrations/unity/MarketingCapture"
SERVER_NAME = "ai-game-developer"
PLUGIN_CONFIG = Path("UserSettings") / "AI-Game-Developer-Config.json"
INSTALLER_URL = "https://github.com/IvanMurzak/Unity-MCP/releases/latest/download/AI-Game-Dev-Installer.unitypackage"


def latest_mcp_version(timeout: float = 10.0) -> str:
    """Latest Unity-MCP version on OpenUPM (npm registry protocol); falls back to a known release offline."""
    try:
        with urllib.request.urlopen(f"{OPENUPM_URL}/{MCP_PACKAGE}", timeout=timeout) as r:
            return json.load(r)["dist-tags"]["latest"]
    except Exception:  # network, proxy, schema: never block setup on it
        return MCP_FALLBACK_VERSION


def runtime_id(system: str | None = None, machine: str | None = None) -> str:
    """Folder name of the plugin's MCP server build for this machine (win-x64, osx-arm64, linux-x64...)."""
    system = system or platform.system()
    m = (machine or platform.machine()).lower()
    arch = "arm64" if m in ("arm64", "aarch64") else "x86" if m in ("x86", "i386", "i686") else "x64"
    os_id = {"Windows": "win", "Darwin": "osx"}.get(system, "linux")
    return f"{os_id}-{arch}"


def server_binary(project: Path, system: str | None = None, machine: str | None = None) -> Path:
    exe = ".exe" if (system or platform.system()) == "Windows" else ""
    return project / "Library" / "mcp-server" / runtime_id(system, machine) / f"gamedev-mcp-server{exe}"


def plugin_port(project: Path) -> int | None:
    """Port of the local MCP server, read from the plugin's own settings (host such as http://localhost:20158)."""
    cfg = project / PLUGIN_CONFIG
    if not cfg.is_file():
        return None
    try:
        host = json.loads(cfg.read_text(encoding="utf-8")).get("host", "")
    except (ValueError, OSError):
        return None
    m = re.search(r":(\d{2,5})(?:/|$)", host)
    return int(m.group(1)) if m else None


def update_manifest(manifest: dict, mcp_version: str, capture: bool, upgrade: bool) -> list[str]:
    """Mutate a parsed Packages/manifest.json; return human-readable changes."""
    changes: list[str] = []
    deps = manifest.setdefault("dependencies", {})
    if MCP_PACKAGE not in deps:
        deps[MCP_PACKAGE] = mcp_version
        changes.append(f"add {MCP_PACKAGE} {mcp_version}")
    elif upgrade and deps[MCP_PACKAGE] != mcp_version:
        changes.append(f"upgrade {MCP_PACKAGE} {deps[MCP_PACKAGE]} -> {mcp_version}")
        deps[MCP_PACKAGE] = mcp_version
    if capture and CAPTURE_PACKAGE not in deps:
        deps[CAPTURE_PACKAGE] = CAPTURE_URL
        changes.append(f"add {CAPTURE_PACKAGE} (git)")
    manifest["dependencies"] = dict(sorted(deps.items()))  # Unity keeps dependencies sorted

    registries = manifest.setdefault("scopedRegistries", [])
    reg = next((r for r in registries if r.get("url", "").rstrip("/") == OPENUPM_URL), None)
    if reg is None:
        registries.append({"name": "package.openupm.com", "url": OPENUPM_URL, "scopes": list(OPENUPM_SCOPES)})
        changes.append("add OpenUPM scoped registry")
    else:
        missing = [s for s in OPENUPM_SCOPES if s not in reg.setdefault("scopes", [])]
        if missing:
            reg["scopes"].extend(missing)
            changes.append("add OpenUPM scopes " + ", ".join(missing))
    return changes


def claude_entry(binary: Path, port: int) -> dict:
    return {"type": "stdio", "command": str(binary), "args": [f"port={port}", "client-transport=stdio"]}


def update_mcp_json(text: str | None, entry: dict) -> tuple[str | None, str]:
    """Return (new .mcp.json text or None if unchanged, message)."""
    data = json.loads(text) if text and text.strip() else {}
    servers = data.setdefault("mcpServers", {})
    if SERVER_NAME in servers:
        return None, f".mcp.json already has '{SERVER_NAME}' (kept)"
    servers[SERVER_NAME] = entry
    return json.dumps(data, indent=2) + "\n", f".mcp.json: add '{SERVER_NAME}'"


def toml_str(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def update_codex_toml(text: str | None, binary: Path, port: int) -> tuple[str | None, str]:
    text = text or ""
    if re.search(rf"(?m)^\[mcp_servers\.{re.escape(SERVER_NAME)}\]", text):
        return None, f".codex/config.toml already has '{SERVER_NAME}' (kept)"
    block = (
        f"[mcp_servers.{SERVER_NAME}]\n"
        "enabled = true\n"
        f"command = {toml_str(str(binary))}\n"
        f'args = ["port={port}", "client-transport=stdio"]\n'
        "tool_timeout_sec = 300\n"
    )
    sep = "" if not text else ("\n" if text.endswith("\n") else "\n\n")
    return text + sep + block, f".codex/config.toml: add '{SERVER_NAME}'"


def write(path: Path, text: str, dry: bool) -> None:
    if not dry:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", type=Path, help="Unity project folder (contains Assets/ and Packages/)")
    ap.add_argument("--mcp-version", help="Unity-MCP version (default: latest on OpenUPM)")
    ap.add_argument("--upgrade", action="store_true", help="also change an already installed Unity-MCP version")
    ap.add_argument("--no-capture-package", action="store_true", help="do not add the kit's capture package")
    ap.add_argument("--no-claude", action="store_true", help="do not write .mcp.json")
    ap.add_argument("--no-codex", action="store_true", help="do not write .codex/config.toml")
    ap.add_argument("--port", type=int, help="MCP server port (default: read from the plugin settings)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    project = args.project.expanduser().resolve()
    manifest_path = project / "Packages" / "manifest.json"
    if not (project / "Assets").is_dir() or not manifest_path.is_file():
        ap.error(f"not a Unity project (needs Assets/ and Packages/manifest.json): {project}")
    if " " in str(project):
        print(f"warning: Unity-MCP does not support spaces in the project path: {project}")
    tag = "[dry run] " if args.dry_run else ""

    print("== Unity packages")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    version = args.mcp_version or (manifest.get("dependencies", {}).get(MCP_PACKAGE) if not args.upgrade else None) \
        or latest_mcp_version()
    changes = update_manifest(manifest, version, not args.no_capture_package, args.upgrade)
    if changes:
        write(manifest_path, json.dumps(manifest, indent=2) + "\n", args.dry_run)
        for c in changes:
            print(f"  {tag}{c}")
    else:
        print("  manifest.json already up to date")

    print("== MCP clients")
    port = args.port or plugin_port(project)
    binary = server_binary(project)
    if port is None or not binary.is_file():
        print("  The plugin has not run yet (no port or server binary). Open the project in Unity, wait for the")
        print("  'AI Game Developer' window/package import to finish, then run this script again.")
        print(f"  Plugin installer, if the Package Manager route fails: {INSTALLER_URL}")
        return 0
    if not args.no_claude:
        path = project / ".mcp.json"
        new, msg = update_mcp_json(path.read_text(encoding="utf-8") if path.is_file() else None, claude_entry(binary, port))
        if new:
            write(path, new, args.dry_run)
        print(f"  {tag if new else ''}{msg}")
    if not args.no_codex:
        path = project / ".codex" / "config.toml"
        new, msg = update_codex_toml(path.read_text(encoding="utf-8") if path.is_file() else None, binary, port)
        if new:
            write(path, new, args.dry_run)
        print(f"  {tag if new else ''}{msg}")
    print(f"\nDone. Start Claude Code in {project} and run /mcp: '{SERVER_NAME}' must show as connected.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
