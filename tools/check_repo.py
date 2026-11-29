#!/usr/bin/env python3
"""Repository checks run in CI (python3 tools/check_repo.py).

1. Every relative Markdown link (and #anchor) resolves.
2. Every skill has SKILL.md with YAML frontmatter containing `name` (matching its folder) and `description`.
3. Documentation is English: no Vietnamese diacritics in tracked text files.
4. No machine-specific absolute paths or private identifiers leak into the kit.
5. Python files compile; JSON files parse.
"""
from __future__ import annotations

import json
import py_compile
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = {".md", ".py", ".json", ".cs", ".yaml", ".yml", ".txt", ".toml", ".asmdef", ".sh", ".ps1"}
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv"}
VIETNAMESE = re.compile("[\u0103\u00e2\u0111\u00ea\u00f4\u01a1\u01b0\u1ea1\u1ea3\u1ea5\u1ea7\u1ea9\u1eab\u1ead\u1eaf\u1eb1\u1eb3\u1eb5\u1eb7\u1eb9\u1ebb\u1ebd\u1ebf\u1ec1\u1ec3\u1ec5\u1ec7\u1ec9\u1ecb\u1ecd\u1ecf\u1ed1\u1ed3\u1ed5\u1ed7\u1ed9\u1edb\u1edd\u1edf\u1ee1\u1ee3\u1ee5\u1ee7\u1ee9\u1eeb\u1eed\u1eef\u1ef1\u1ef3\u1ef5\u1ef7\u1ef9]", re.I)  # Vietnamese letters with diacritics
PRIVATE = re.compile(r"(/home/[a-z][\w.-]*/|/Users/[A-Za-z][\w.-]*/|C:\\\\Users\\\\[A-Za-z])")  # personal home paths


def files():
    for p in ROOT.rglob("*"):
        if p.is_file() and not (set(p.relative_to(ROOT).parts) & SKIP_DIRS):
            yield p


def slug(heading: str) -> str:
    return re.sub(r"[^a-z0-9 -]", "", heading.lower()).strip().replace(" ", "-")


def main() -> int:
    errors: list[str] = []
    for p in files():
        rel = p.relative_to(ROOT)
        if p.suffix in TEXT:
            text = p.read_text(encoding="utf-8")
            if VIETNAMESE.search(text):
                errors.append(f"{rel}: non-English (Vietnamese) text")
            if PRIVATE.search(text) and rel.name != "check_repo.py":
                errors.append(f"{rel}: machine-specific path: {PRIVATE.search(text).group(0)}")
        if p.suffix == ".md":
            text = p.read_text(encoding="utf-8")
            for target in re.findall(r"\]\(([^)\s]+)\)", text):
                if re.match(r"^(https?:|mailto:)", target):
                    continue
                path, _, anchor = target.partition("#")
                dest = (p.parent / path).resolve() if path else p
                if not dest.exists():
                    errors.append(f"{rel}: broken link {target}")
                elif anchor and dest.suffix == ".md":
                    heads = [slug(h) for h in re.findall(r"(?m)^#+ (.+)$", dest.read_text(encoding="utf-8"))]
                    if anchor not in heads:
                        errors.append(f"{rel}: missing anchor {target}")
        if p.suffix == ".py":
            try:
                py_compile.compile(str(p), doraise=True, cfile=None)
            except py_compile.PyCompileError as e:
                errors.append(f"{rel}: {e.msg}")
        if p.suffix in (".json", ".asmdef"):
            try:
                json.loads(p.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                errors.append(f"{rel}: invalid JSON ({e})")
    for skill in sorted((ROOT / "skills").iterdir()):
        md = skill / "SKILL.md"
        if not md.is_file():
            errors.append(f"{skill.name}: missing SKILL.md")
            continue
        m = re.match(r"^---\n(.*?)\n---\n", md.read_text(encoding="utf-8"), re.S)
        fields = dict(re.findall(r"(?m)^(\w+):\s*(.+)$", m.group(1))) if m else {}
        if fields.get("name") != skill.name:
            errors.append(f"{skill.name}: frontmatter name is {fields.get('name')!r}")
        if not fields.get("description"):
            errors.append(f"{skill.name}: frontmatter description missing")
    for e in errors:
        print("ERROR", e)
    print(f"{'FAILED' if errors else 'OK'}: {len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
