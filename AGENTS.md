# Working on this repository (instructions for coding agents)

This repo *is* a set of agent skills plus tools. When editing it:

- `skills/game-marketing/SKILL.md` is the entry point; keep it short and route to `references/`.
- Scripts in `skills/game-marketing/scripts/` must stay game-agnostic. Anything game-specific belongs in edit specs,
  step files or the game's own adapter code, never here.
- Run `make test` and `make check` before finishing. Media tests need ffmpeg; set `FFMPEG=/path/to/ffmpeg` if it is
  not on PATH.
- English only. Never add absolute machine paths, private repo names, game assets, captures or personal data.
- Do not change installer defaults that would overwrite users' installed skills without `--update`.
- The hand artwork is generated: edit `tools/make_hand_pointer.py`, then `make hand`.

To *use* the skills on a game, install them (`python3 install.py`) and open a new session; do not run the workflow
inside this repository.
