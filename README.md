<div align="center">

# Game Marketing Kit

**Agent skills that turn a real game project into store screenshots, trailers and CPI ad videos — captured from actual gameplay, edited, mixed with the game's own sound, measured and delivered.**

Built for [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) and OpenAI Codex. Engine-agnostic workflow, with a ready-made Unity capture package.

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Unity](https://img.shields.io/badge/Unity-2022.3%2B-black)
![License](https://img.shields.io/badge/license-MIT-green)

</div>

---

```text
/game-marketing ~/Projects/MyGame — make 3 CPI videos and 1 trailer, hide the UI, 30 seconds
```

The agent reads the project, drives the running game through an editor bridge, records deterministic takes with a
pointer track and native event log, cuts hook-first CPI videos and a captioned trailer, places the game's real sound
effects on the logged events, checks sync / loudness / the first three seconds on the final MP4, writes a review
report and copies everything — zipped — into a per-game delivery folder.

## Contents

- [What you get](#what-you-get)
- [Quick start](#quick-start)
- [Platform support](#platform-support)
- [Using it with Claude Code](#using-it-with-claude-code)
- [How it works](#how-it-works)
- [Repository layout](#repository-layout)
- [The tools](#the-tools)
- [Unity integration](#unity-integration)
- [Delivery folder](#delivery-folder)
- [Quality checks](#quality-checks)
- [Rules the agent follows](#rules-the-agent-follows)
- [Requirements](#requirements)
- [Development](#development)
- [FAQ](#faq)
- [License](#license)

## What you get

| Output | Details |
|---|---|
| **CPI / UA test videos** | 30 s (default) hook-first ad videos: strongest real moment at frame 0, then how the game plays, minimal editing, one hook per video. See the [CPI playbook](docs/cpi-playbook.md). |
| **Trailer** | Montage across modes and maps with captions, mode tags, cinematic transitions (zoom, whip, flash, dip, push) and an end card. |
| **Store images** | Google Play / App Store screenshots from real captures, editable SVG captions in the game's font, feature graphic, icon, contact sheet; specs re-checked against the official pages at production time. |
| **Sound** | The game's own clips placed on logged events (each weapon's real shot sound, impacts, explosions), 4x-oversampled true-peak limiting, loudness normalised to about −14 LUFS. No music unless you supply licensed music. |
| **Evidence** | `frames.jsonl` / `events.jsonl` per take, render records, sync audit on the decoded AAC, hook check, validator report, review report listing every staging change. |
| **Delivery** | `<delivery root>/<Game Name>/` with `video/`, `store/`, a README, a checksum manifest and `<Game Name>.zip` ready to send. |

## Quick start

**One prompt, two links:** paste the prompt from [docs/run-from-links.md](docs/run-from-links.md) into Claude Code with
the game's repository link and your request; the agent installs what is missing, clones the game, works on a
`marketing` branch created from `build_android`, delivers and pushes that branch.

**One line — installs everything that can be installed automatically** (Python on Windows, Pillow, numpy, ffmpeg,
Claude Code, the three skills, the delivery folder and its guide):

| OS | Command |
|---|---|
| macOS / Linux | `curl -fsSL https://gitlab.com/dauthangx/dreamy-auto-creative/-/raw/main/install.sh \| bash` |
| Windows (PowerShell) | `irm https://gitlab.com/dauthangx/dreamy-auto-creative/-/raw/main/install.ps1 \| iex` |

Add a Unity project in the same step — the installer adds the Unity-MCP plugin and this kit's capture package to
`Packages/manifest.json` and writes the MCP server into `.mcp.json` (Claude Code) and `.codex/config.toml` (Codex):

```bash
# macOS / Linux
curl -fsSL https://gitlab.com/dauthangx/dreamy-auto-creative/-/raw/main/install.sh | bash -s -- --unity-project ~/Projects/MyGame
```

```powershell
# Windows
$env:GMK_UNITY_PROJECT = "D:\Projects\MyGame"; irm https://gitlab.com/dauthangx/dreamy-auto-creative/-/raw/main/install.ps1 | iex
```

Open the project in Unity once (the plugin downloads its MCP server and picks a port), then run the Unity step again
to finish the client configuration:

```bash
python3 ~/game-marketing-kit/integrations/unity/setup_unity.py ~/Projects/MyGame
```

The only steps left by hand: signing in to Claude Code the first time you run `claude`, and opening Unity.

**Or from a clone:**

```bash
git clone https://gitlab.com/dauthangx/dreamy-auto-creative.git
cd game-marketing-kit
python3 bootstrap.py --all               # checks the machine, installs Pillow/numpy/ffmpeg/Claude Code and the skills
python3 bootstrap.py --unity-project ~/Projects/MyGame   # optional: prepare a Unity project (Unity-MCP + MCP config)
```

`bootstrap.py` installs the three skills into `~/.claude/skills/` (Claude Code) and `~/.agents/skills/` (Codex), picks
a delivery folder for your OS and copies a `HOW-TO-USE.md` guide into it. With `--all` (or `--install-deps`) it also
installs **ffmpeg** through the system package manager; the manual commands are:

| OS | Command |
|---|---|
| Windows | `winget install Gyan.FFmpeg` |
| macOS | `brew install ffmpeg` |
| Debian / Ubuntu | `sudo apt install ffmpeg` |

New to Claude Code or Unity MCP? Follow **[docs/ai-tools-setup.md](docs/ai-tools-setup.md)** first (Claude Code, Codex,
Unity-MCP "AI Game Developer", MCP configuration, other engines).

Then open a **new** Claude Code session in any folder and ask:

```text
/game-marketing /path/to/MyGame — make both
```

Prefer manual control? `python3 install.py --help` installs or updates only the skills (`--update` backs up old copies,
`--target claude|codex|both`, `--delivery-root <dir>`).

## Platform support

| | Windows 10/11 | macOS 13+ | Linux |
|---|---|---|---|
| Skills in Claude Code / Codex | yes | yes | yes |
| Python tools + installer | yes (`py bootstrap.py`) | yes | yes |
| Unity Editor + Unity-MCP capture | yes | yes | yes |
| Default delivery folder | data drive, e.g. `D:\Marketing_Game` | `~/Movies/Marketing_Game` | data volume under `/mnt` or `/media`, else `~/Marketing_Game` |
| CI | GitHub Actions matrix | GitHub Actions matrix | GitHub Actions matrix |

Details and per-OS install commands: [docs/ai-tools-setup.md#5-platform-support](docs/ai-tools-setup.md#5-platform-support).

## Using it with Claude Code

1. **Open the game** in its editor. For Unity, run `setup_unity.py <project>` (or `--unity-project` in the installer)
   to add [Unity-MCP / AI Game Developer](https://github.com/IvanMurzak/Unity-MCP) and the
   [Unity capture package](integrations/unity/MarketingCapture), and keep the project open (one editor instance per
   project).
2. **Start Claude Code** (CLI, desktop or IDE) and invoke a skill:

   | Command | Does |
   |---|---|
   | `/game-marketing <project> — make images` | store screenshots + feature graphic + icon |
   | `/game-marketing <project> — make a video` | one trailer |
   | `/game-marketing <project> — make 3 CPI videos and 1 trailer` | a CPI batch plus a trailer |
   | `/game-video <project>` / `/game-images <project>` | direct entry points |

3. **Steer in plain words** — the agent records each instruction in the project's marketing profile:

   - `focus on shooting and explosions, show both modes`
   - `hide the UI` · `9:16 portrait` · `30-second video` · `use several maps`
   - `stage freely, it only has to look good` (authorises budgets, unlocks, scripted spawns — all reported)
   - `remove the car` · `plan only` · `Vietnamese captions`

4. **Review** the contact sheets, hook strips and `review-report*.md`, **watch and listen** to every video (the agent
   measures sound but cannot hear it), then send `<Game Name>.zip`.

Details: [docs/using-with-claude-code.md](docs/using-with-claude-code.md) · Tool setup: [docs/ai-tools-setup.md](docs/ai-tools-setup.md) · Codex: [docs/using-with-codex.md](docs/using-with-codex.md)

## How it works

```mermaid
flowchart LR
    A[Request<br/>path + output] --> B[Discover<br/>project profile, mechanics,<br/>orientation, fonts, sounds]
    B --> C[Plan<br/>brief, shots, hooks,<br/>store specs]
    C --> D[Capture<br/>editor bridge + adapter<br/>frames, pointer, events]
    D --> E[Edit<br/>edit_video.py<br/>cuts, zoom, transitions,<br/>captions, hand overlay]
    E --> F[Sound<br/>mix_audio.py<br/>game SFX on events]
    F --> G[Check<br/>audit_audio_sync.py<br/>hook_check.py<br/>validate_evidence.py]
    G --> H[Deliver<br/>deliver.py --zip<br/>per-game folder]
```

1. **Discover.** The agent reads the project (engine, orientation, input, camera, UI, fonts, audio clips, modes, maps)
   and writes `Marketing/project-profile.md`. Unknown facts stay explicit; nothing is invented.
2. **Plan.** A brief and storyboard per deliverable: hooks for CPI videos, shot list for the trailer, screenshot plan.
3. **Capture.** A small *adapter* drives the real game through the same methods its UI calls and records every
   output frame at a fixed time step (`captureFramerate`), the pointer for the hand overlay, camera pose, UI alpha and
   native events (shots with their audio clips, damage, deaths, explosions). Staging is temporary and restored.
4. **Edit.** `edit_video.py` cuts shots from one or more takes according to a JSON spec, crops/zooms, adds explosion
   shake, transitions, captions and the end card, and draws the hand only while items are dragged in.
5. **Sound.** Placements come from the logged events; `mix_audio.py` trims leading silence, pans by screen
   position, adds an ambience bed, normalises loudness and limits true peak.
6. **Check.** Sync is measured on the decoded final AAC; the first three seconds are checked for motion; the
   evidence validator checks frame counts, camera continuity, UI fades and declared cuts.
7. **Deliver.** `deliver.py` copies the media into the per-game folder and zips it.

Architecture details: [docs/architecture.md](docs/architecture.md)

## Repository layout

```text
game-marketing-kit/
├── install.sh / install.ps1        # one-line installers (download kit, then bootstrap --all)
├── bootstrap.py                    # one-command machine setup (deps check, install, delivery folder)
├── install.py                      # install/update skills for Claude Code and/or Codex
├── skills/
│   ├── game-marketing/             # main skill: workflow, references, scripts, templates, assets
│   │   ├── SKILL.md
│   │   ├── references/             # common rules, video/store workflows, CPI playbook, audio sync, Unity notes...
│   │   ├── scripts/                # edit_video, mix_audio, audit_audio_sync, hook_check, deliver, review_media,
│   │   │                           # validate_evidence, prepare_project (+ unit tests)
│   │   └── assets/                 # templates, synthetic examples, hand pointer, delivery guide
│   ├── game-video/                 # entry point for the video branch
│   └── game-images/                # entry point for the store-image branch
├── integrations/unity/MarketingCapture/   # UPM package: capture session, pointer, UI hiding, step runner
├── integrations/unity/setup_unity.py      # adds Unity-MCP + capture package, writes .mcp.json / .codex config
├── examples/                       # edit specs, step script, mix spec
├── docs/                           # guides
├── tools/                          # repo maintenance (hand artwork generator, repo checks)
└── .github/workflows/ci.yml        # tests on Linux/macOS/Windows
```

## The tools

All scripts live in `skills/game-marketing/scripts/`, run with Python 3.10+, and print `--help`.

| Script | Purpose |
|---|---|
| `prepare_project.py` | Create a creative workspace (`init --width --height --fps` are required) and unique capture runs (`new-run`). |
| `edit_video.py` | Spec-driven editor for trailers and CPI videos (shots, zoom, shake, transitions, captions, hand overlay, end card, sound placement). See [docs/video-editing.md](docs/video-editing.md). |
| `mix_audio.py` | Event-driven SFX mix from an explicit placement list; onset trimming, pan, beds, loudness, 4x true-peak limiter. |
| `audit_audio_sync.py` | Template-correlation sync audit on the final encoded file; low-confidence cues are reported as unmeasured. |
| `hook_check.py` | First-3-seconds check: motion at frame 0, no static span, phone-size strip. |
| `review_media.py` | Encode a capture run to MP4 (optional hand overlay, end-card dissolve, audio) and build contact/transition sheets. |
| `validate_evidence.py` | Validate a final manifest + frames/events + audio audit against a review policy. |
| `deliver.py` | Copy deliverables into `<root>/<Game Name>/`, write a checksum manifest, `--zip` an archive, print the root (`--show-root`). |

## Unity integration

Automatic: `python3 integrations/unity/setup_unity.py <UnityProject>` adds the
[Unity-MCP](https://github.com/IvanMurzak/Unity-MCP) plugin (OpenUPM, latest version) and the capture package below to
`Packages/manifest.json`, then configures the MCP server for Claude Code and Codex (`--dry-run` shows the changes).

[`integrations/unity/MarketingCapture`](integrations/unity/MarketingCapture) is a dependency-free UPM package:

```text
Package Manager → Add package from git URL →
https://gitlab.com/dauthangx/dreamy-auto-creative.git?path=/integrations/unity/MarketingCapture
```

- `MarketingCaptureSession` — deterministic recording of frames, `frames.jsonl`, `events.jsonl`, status, full
  restoration on completion/failure.
- `MarketingPointer` — pointer telemetry (glide, press, drag, lift) for the hand overlay.
- `UiPresentation` — hide screen-space UI with CanvasGroup alpha while gameplay logic keeps running.
- `IMarketingStep` — implement one class per game action (`drag`, `tap`, `fire`, `summon`...) that calls the
  game's own methods; schedule them in a plain-text step file (`120 drag Hero_A 4.2 2.4 12`).
- Editor window: **Tools → Game Marketing Kit → Capture Window**.

Guide: [docs/unity-integration.md](docs/unity-integration.md). Other engines follow the same
[adapter contract](skills/game-marketing/references/adapter-contract.md) and [run format](docs/run-format.md).

## Delivery folder

Finished work goes to `<delivery root>/<Game Name>/` and is zipped as `<Game Name>/<Game Name>.zip`. The root is
resolved in this order and saved after the first automatic choice:

1. `deliver.py --root <dir>`
2. `GAME_MARKETING_DELIVERY_ROOT` environment variable
3. `delivery.json` in the installed skill (`install.py --delivery-root <dir>`)
4. Automatic per OS:
   - **Windows** — the data drive with the most free space that is not the system drive, e.g. `D:\Marketing_Game`
     (falls back to `%USERPROFILE%\Documents\Marketing_Game`)
   - **Linux** — the largest writable data volume under `/mnt` or `/media`, e.g. `/mnt/data/Marketing_Game`
     (falls back to `~/Marketing_Game`)
   - **macOS** — `~/Movies/Marketing_Game`

`python3 skills/game-marketing/scripts/deliver.py --show-root` prints the folder that will be used.

## Quality checks

| Check | Tool | Typical target |
|---|---|---|
| Frame count, fps, size, codec of the final file | `validate_evidence.py`, ffprobe | exact |
| Sound-to-picture sync on decoded AAC | `audit_audio_sync.py` | −0.5…+1 frame; dense rapid fire is reported as unmeasured, never guessed |
| Loudness / true peak | `mix_audio.py`, ffmpeg `ebur128` | about −14 LUFS, below −1 dBTP |
| First 3 seconds | `hook_check.py` | motion by frame 2, no static span > 0.5 s |
| Camera continuity, UI fades, declared cuts | `validate_evidence.py` | per review policy |
| Human review | you | watch, listen, judge appeal |

Automated checks never replace watching and listening. Reports list what was measured, what was not, and why.

## Rules the agent follows

- **Real gameplay only.** Every frame comes from the running game. Staging the *situation* (budgets, unlocks,
  spawn points, scripted waves) needs your permission and is reported; *consequences* come from the game's own
  simulation.
- **No silent changes to your project.** Temporary changes are snapshot and restored; scenes and assets are not
  saved; nothing is committed, pushed, uploaded or published unless you ask.
- **Honest reporting.** Unmeasured, failed and untested items are listed as such.
- **Licensed assets only.** The game's own sounds and fonts; no third-party music unless you provide it.
- **Privacy.** Raw frames, logs and save snapshots stay out of commits; no personal data is sent to external services.

## Requirements

| Component | Version | Used for |
|---|---|---|
| Python | 3.10+ | all scripts |
| Pillow | 10.1+ | image composition, contact sheets |
| numpy | any recent | audio mixing, analysis |
| ffmpeg + ffprobe | 6+ recommended | encode, decode, loudness |
| Claude Code or Codex | current | running the skills |
| Engine bridge | e.g. Unity-MCP | live capture (otherwise supplied footage only) |

## Development

```bash
make test        # unit tests (audio/video tests are skipped without ffmpeg); Windows: py tools/run_tests.py
make check       # repository checks: links, skill frontmatter, English-only docs, no machine paths
make hand        # regenerate the hand-pointer artwork
```

Contributions are welcome — read [CONTRIBUTING.md](CONTRIBUTING.md). Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## FAQ

**Does it fake gameplay?** No. The skills refuse fabricated gameplay; staging is limited to setting up real
situations and is always disclosed.

**My game is landscape but the ad network wants 9:16.** Ask for `9:16 portrait`. The agent reframes honestly — a
portrait game view during capture or a letterboxed layout — and never stretches or fakes a portrait UI.

**No editor bridge?** The agent can work from real footage you supply, or stop with a capture plan and shot list.

**Can I use my own music?** Yes — provide a licensed track; it is mixed under the game's sound effects.

More: [docs/troubleshooting.md](docs/troubleshooting.md)

## License

[MIT](LICENSE). The hand-pointer artwork is generated by `tools/make_hand_pointer.py` and shares the license.
Games, their art, fonts and sounds belong to their owners and are never part of this repository.
