#!/usr/bin/env python3
"""One-command setup on a new machine (Windows, macOS, Linux).

    python3 bootstrap.py                    # check, install skills for Claude Code + Codex, prepare delivery folder
    python3 bootstrap.py --install-deps     # also pip-install Pillow and numpy for the current user
    python3 bootstrap.py --check-only       # only report what is missing
    python3 bootstrap.py --run-tests        # run the kit self-tests afterwards
    python3 bootstrap.py --delivery-root D:/Marketing_Game

Nothing is deleted: existing skills are backed up by install.py --update, and an existing HOW-TO-USE.md in the
delivery folder is kept. Without --delivery-root the folder is chosen per OS (Windows: data drive with the most
free space, e.g. D:\\Marketing_Game; Linux: largest writable volume under /mnt or /media, else ~/Marketing_Game;
macOS: ~/Movies/Marketing_Game).
"""
from __future__ import annotations

import argparse
import importlib
import importlib.util
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILL = ROOT / "skills" / "game-marketing"


def report(ok: bool, label: str) -> bool:
    print(("  ok      " if ok else "  MISSING ") + label)
    return ok


def module_version(name: str):
    try:
        mod = importlib.import_module(name)
        return getattr(mod, "__version__", "?")
    except ImportError:
        return None


def ffmpeg_hint() -> str:
    return {
        "Windows": "winget install Gyan.FFmpeg   (or download from https://www.gyan.dev/ffmpeg/builds/ and add bin to PATH)",
        "Darwin": "brew install ffmpeg",
    }.get(platform.system(), "sudo apt install ffmpeg   (Debian/Ubuntu)   |   sudo dnf install ffmpeg   (Fedora)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", choices=("codex", "claude", "both"), default="both")
    ap.add_argument("--delivery-root")
    ap.add_argument("--install-deps", action="store_true")
    ap.add_argument("--check-only", action="store_true")
    ap.add_argument("--run-tests", action="store_true")
    args = ap.parse_args()

    print("== Machine check")
    missing = []
    if not report(sys.version_info >= (3, 10), f"Python {platform.python_version()} (3.10+ required)"):
        missing.append("python>=3.10")
    pil, npv = module_version("PIL"), module_version("numpy")
    pil_ok = bool(pil) and tuple(int(x) for x in pil.split(".")[:2] if x.isdigit()) >= (10, 1)
    if not report(pil_ok, f"Pillow {pil or '-'} (10.1+)"):
        missing.append("Pillow")
    if not report(bool(npv), f"numpy {npv or '-'}"):
        missing.append("numpy")
    if args.install_deps and not args.check_only and {"Pillow", "numpy"} & set(missing):
        need = [m for m in ("Pillow", "numpy") if m in missing]
        print("  installing: " + " ".join(need))
        subprocess.run([sys.executable, "-m", "pip", "install", "--user", *need], check=False)
        importlib.invalidate_caches()
        missing = [m for m in missing if not (m in need and importlib.util.find_spec("PIL" if m == "Pillow" else m))]
    for tool in ("ffmpeg", "ffprobe"):
        if not report(bool(shutil.which(tool)), tool):
            missing.append(tool)
    for client, exe in (("Claude Code", "claude"), ("Codex", "codex")):
        print(("  ok      " if shutil.which(exe) else "  absent  ") + f"{client} CLI ({exe})")

    if not args.check_only:
        print("\n== Install skills")
        cmd = [sys.executable, str(ROOT / "install.py"), "--target", args.target, "--delivery-root", args.delivery_root or "auto"]
        if any((d / "game-marketing").exists() for d in (Path.home() / ".claude/skills", Path.home() / ".agents/skills")):
            cmd.append("--update")
        if subprocess.run(cmd).returncode != 0:
            return 1
        sys.path.insert(0, str(SKILL / "scripts"))
        import deliver  # noqa: E402
        root = Path(args.delivery_root).expanduser() if args.delivery_root else deliver.default_delivery_root()
        root.mkdir(parents=True, exist_ok=True)
        guide = root / "HOW-TO-USE.md"
        if not guide.exists():
            shutil.copy2(SKILL / "assets" / "delivery-guide.md", guide)
            print(f"Created guide: {guide}")
        print(f"Delivery folder: {root}")
        if args.run_tests:
            print("\n== Self-tests")
            subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "scripts", "-p", "test_*.py"], cwd=SKILL)

    print("\n== Result")
    if missing:
        print("Still missing: " + ", ".join(missing))
        if {"Pillow", "numpy"} & set(missing):
            print(f"  {sys.executable} -m pip install --user Pillow numpy    (or rerun with --install-deps)")
        if {"ffmpeg", "ffprobe"} & set(missing):
            print("  ffmpeg: " + ffmpeg_hint())
    else:
        print("This machine has everything the kit needs.")
    if not args.check_only:
        print('Open a NEW Claude Code session and type:  /game-marketing <path to your game project> - make both')
    return 0


if __name__ == "__main__":
    sys.exit(main())
