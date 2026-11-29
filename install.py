#!/usr/bin/env python3
"""Install or update the game-marketing skills for Claude Code and/or Codex.

    python3 install.py                       # install for both clients (refuses to overwrite)
    python3 install.py --update              # replace installed copies; old copies are backed up
    python3 install.py --target claude       # only Claude Code (~/.claude/skills)
    python3 install.py --delivery-root D:/Marketing_Game   # fix the delivery folder (else chosen per OS on first use)
    python3 install.py --dry-run

Skills are copied from ./skills/<name>. Backups go to <skills-dir>/.game-marketing-backup/<timestamp>/.
An existing game-marketing/delivery.json (the user's delivery folder) is carried over on --update.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "skills"
NAMES = ("game-marketing", "game-images", "game-video")


def default_root() -> Path:
    sys.path.insert(0, str(SOURCE / "game-marketing" / "scripts"))
    import deliver  # noqa: E402  (local module)
    return deliver.default_delivery_root()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", choices=("codex", "claude", "both"), default="both")
    ap.add_argument("--codex-dir", type=Path, default=Path.home() / ".agents" / "skills")
    ap.add_argument("--claude-dir", type=Path, default=Path.home() / ".claude" / "skills")
    ap.add_argument("--update", action="store_true", help="replace existing installed copies (backed up first)")
    ap.add_argument("--delivery-root", help="delivery folder for finished media, or 'auto' for the per-OS default")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    roots = []
    if args.target in ("codex", "both"):
        roots.append(args.codex_dir.expanduser().resolve())
    if args.target in ("claude", "both"):
        roots.append(args.claude_dir.expanduser().resolve())
    roots = list(dict.fromkeys(roots))
    targets = [(SOURCE / name, root / name) for root in roots for name in NAMES]

    for src, dst in targets:
        if not (src / "SKILL.md").is_file():
            ap.error(f"missing source skill: {src}")
        if dst == src or src in dst.parents or dst in src.parents:
            ap.error(f"installation target overlaps the source: {dst}")
        if (dst.exists() or dst.is_symlink()) and not args.update:
            ap.error(f"nothing installed; {dst} already exists (use --update to replace it)")

    delivery = None
    if args.delivery_root:
        delivery = default_root() if args.delivery_root == "auto" else Path(args.delivery_root).expanduser().resolve()

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    verb = "Would" if args.dry_run else ""
    for src, dst in targets:
        kept = None
        if dst.exists() or dst.is_symlink():
            cfg = dst / "delivery.json"
            kept = cfg.read_text(encoding="utf-8") if cfg.is_file() else None
            backup = dst.parent / ".game-marketing-backup" / stamp / dst.name
            print(f"{verb or 'Backing'}{' back' if verb else ''} up: {dst} -> {backup}")
            if not args.dry_run:
                backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(dst), str(backup))
        print(f"{verb + ' install' if verb else 'Installing'}: {dst}")
        if not args.dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "delivery.json"))
            if dst.name == "game-marketing":
                if delivery is not None:
                    (dst / "delivery.json").write_text(json.dumps({"delivery_root": str(delivery)}) + "\n", encoding="utf-8")
                elif kept:
                    (dst / "delivery.json").write_text(kept, encoding="utf-8")

    where = delivery or "chosen automatically on first delivery: " + str(default_root())
    print(f"\nDelivery folder: {where}")
    print("Start a new Claude Code / Codex session so the skills are loaded.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
