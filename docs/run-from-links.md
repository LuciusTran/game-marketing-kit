# Run from two links (one prompt)

This page is written for the agent. The user pastes one prompt that gives the kit link, the game repository link and
the request; the agent then follows these steps from start to finish in the same session, without asking the user to
install anything by hand that it can install itself.

Prompt to paste (fill in the last two lines):

```text
Clone or update the kit from the link below, then read docs/run-from-links.md in it and follow it from start to finish.
Kit: https://gitlab.com/dauthangx/dreamy-auto-creative.git
Game: <link to the game's Git repository>
Request: <what to make, e.g. "make both, Vietnamese" or "3 CPI videos and 1 trailer, 9:16 portrait">
```

Reply to the user in the language of their prompt. Use the user's own Git credentials; never ask for, print or store
a password or token. If a clone or push fails because of access, stop and tell the user to sign in to the Git host
(for example Git Credential Manager or a personal access token) and to check that they are a member of the repository.

## 1. Get or update the kit

The kit folder is `$GMK_DIR` when set, otherwise `~/game-marketing-kit` (`%USERPROFILE%\game-marketing-kit` on
Windows).

- Folder is a clone of the kit link: `git -C <kit> pull --ff-only`.
- Folder missing: `git clone <kit link> <kit>`.
- Folder exists but is something else: stop and ask.

## 2. Install what is missing

From the kit folder run `python3 bootstrap.py --all` (Windows: `py bootstrap.py --all`; if Python 3.10+ is missing,
run `install.sh` / `install.ps1` from the kit folder instead, which installs Python first). It installs Pillow,
numpy, ffmpeg and Claude Code when missing, installs or updates the three skills and prepares the delivery folder.
Read its summary. Install anything else it reports as missing when that can be done within the user's permission
scope; report what still cannot be installed and whether the request can continue without it.

## 3. Get the game and its branch

The game folder is `~/MarketingProjects/<repository name>` (`%USERPROFILE%\MarketingProjects\<repository name>` on
Windows), unless the user names another folder.

- Folder missing: `git clone <game link> <folder>`.
- Folder exists and its `origin` is the game link: `git -C <folder> fetch origin`.
- Folder exists with another remote: stop and ask.

Then switch to the `marketing` branch exactly as described in the kit's
[version control rules](../skills/game-marketing/references/common.md#version-control) (create it from
`build_android` when it does not exist). Do every later step inside the game folder, on that branch.

For a Unity project (it has `Assets/` and `ProjectSettings/ProjectVersion.txt`), read the editor version and find the
matching Unity executable (Unity Hub's install folder). If that version is missing and the Unity Hub CLI is
available, install it with the Hub in headless mode; otherwise tell the user which version to install. Follow
[Unity adaptation](../skills/game-marketing/references/unity-adaptation.md) for how Unity is launched. In short: batch mode first; if it fails, open the editor normally and continue
without asking. The user does not need to watch it.

## 4. Run the workflow

The skills were installed in step 2, but a session only lists skills that existed when it started, so the
`/game-marketing` command may not be available yet. Do not ask the user to restart: open the installed entry point
directly, `~/.claude/skills/game-marketing/SKILL.md` (Codex: `~/.agents/skills/game-marketing/SKILL.md`), and follow
it with the game folder as the project and the user's request as the requested output. Run its scripts from that
installed skill folder, as the skill says.

## 5. Finish

Deliver as the skill describes, then commit on `marketing` and push it to the game's remote
(`git push -u origin marketing`, which creates the branch there when it is missing). Report to the user:

- what was installed or updated, and anything still missing;
- the game folder, the branch and the pushed commit;
- the delivery archive path and size, and what was not checked.
