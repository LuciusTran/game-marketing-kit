#!/usr/bin/env python3
"""Run every test suite of the kit on any OS (the cross-platform equivalent of `make test`).

    python3 tools/run_tests.py            # skill scripts + Unity setup tests
    python3 tools/run_tests.py -q         # less output

On GitHub Actions each failing test is also reported as an `::error::` annotation with its traceback, so failures are
readable from the run summary without downloading logs.
"""
from __future__ import annotations

import io
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITES = (ROOT / "skills" / "game-marketing" / "scripts", ROOT / "integrations" / "unity")


def annotate(title: str, text: str) -> None:
    body = text.replace("%", "%25").replace("\r", "").replace("\n", "%0A")
    print(f"::error title={title.replace(':', ' ').replace(',', ' ')}::{body}")


def main() -> int:
    verbosity = 1 if "-q" in sys.argv else 2
    ok = True
    for suite_dir in SUITES:
        print(f"== {suite_dir.relative_to(ROOT).as_posix()}", flush=True)
        sys.path.insert(0, str(suite_dir))
        cwd = os.getcwd()
        os.chdir(suite_dir)
        try:
            suite = unittest.defaultTestLoader.discover(str(suite_dir), pattern="test_*.py", top_level_dir=str(suite_dir))
            stream = io.StringIO()
            result = unittest.TextTestRunner(stream=stream, verbosity=verbosity).run(suite)
            print(stream.getvalue(), flush=True)
        finally:
            os.chdir(cwd)
            sys.path.remove(str(suite_dir))
        if not result.wasSuccessful():
            ok = False
            if os.environ.get("GITHUB_ACTIONS") == "true":
                for test, trace in result.failures + result.errors:
                    annotate(f"{sys.platform} {test.id()}", trace[-3000:])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
