# Contributing

Thanks for improving the kit. It has three kinds of content, each with its own rules.

## 1. Skills (`skills/*/SKILL.md`, `references/*.md`)

- Keep `SKILL.md` short; put detail in `references/` and link it. Agents load references only when needed.
- Write instructions as rules with reasons, not as one game's story. Values from one project are examples, never
  universal thresholds.
- Never instruct the agent to fabricate gameplay, hide failures or skip disclosure of staging.
- English only. No machine paths, private repositories, company names or personal data.

## 2. Scripts (`skills/game-marketing/scripts/*.py`)

- Python 3.10+, standard library + Pillow + numpy; ffmpeg/ffprobe through `subprocess` argument lists (no shell).
- Every script has a module docstring that doubles as `--help`, never overwrites outputs silently, and exits non-zero
  on failure.
- Add or update a `test_*.py` next to the script. Media tests must skip cleanly when ffmpeg is missing. Tests use
  synthetic data and temporary folders (`CREATIVE_TEST_TMP` may point to a writable scratch folder).

## 3. Integrations (`integrations/*`)

- No dependency on any particular game. Game-specific actions belong in the game's own code via the public interfaces
  (`IMarketingStep` for Unity).
- Every temporary change must be restored on completion, failure and cancellation.

## Workflow

```bash
make test     # unit tests (Windows without make: py tools/run_tests.py)
make check    # repo checks
```

Open a pull request with the template filled in. Describe what you verified and what you could not (for example "not
tested on a real game").
