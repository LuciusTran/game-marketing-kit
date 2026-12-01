#!/usr/bin/env bash
# One-line installer for macOS and Linux:
#
#   curl -fsSL https://gitlab.com/dauthangx/dreamy-auto-creative/-/raw/main/install.sh | bash
#   curl -fsSL https://gitlab.com/dauthangx/dreamy-auto-creative/-/raw/main/install.sh | bash -s -- --unity-project ~/Projects/MyGame
#
# Downloads (or updates) the kit in $GMK_DIR (default ~/game-marketing-kit) and runs
#   bootstrap.py --all [your arguments]
# which installs Pillow, numpy, ffmpeg and Claude Code when missing, installs the skills, prepares the delivery
# folder and, with --unity-project, adds Unity-MCP to the project and configures the MCP server.
set -euo pipefail

REPO="https://gitlab.com/dauthangx/dreamy-auto-creative"
DIR="${GMK_DIR:-$HOME/game-marketing-kit}"

say() { printf '\033[1m==> %s\033[0m\n' "$*"; }

find_python() {
  for py in python3 python; do
    if command -v "$py" >/dev/null 2>&1 && "$py" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
      echo "$py"; return 0
    fi
  done
  return 1
}

# Everything runs inside main so a piped download is read completely before anything executes.
main() {
  if ! PY="$(find_python)"; then
    say "Python 3.10+ not found, trying to install it"
    if command -v brew >/dev/null 2>&1; then brew install python
    elif command -v apt-get >/dev/null 2>&1; then sudo apt-get update && sudo apt-get install -y python3 python3-pip
    elif command -v dnf >/dev/null 2>&1; then sudo dnf install -y python3 python3-pip
    else echo "Install Python 3.10+ from https://www.python.org/downloads/ and run this again." >&2; exit 1
    fi
    PY="$(find_python)" || { echo "Python 3.10+ is still not available." >&2; exit 1; }
  fi

  if [ -d "$DIR/.git" ]; then
    say "Updating $DIR"
    git -C "$DIR" pull --ff-only
  elif command -v git >/dev/null 2>&1 && [ ! -e "$DIR" ]; then
    say "Cloning into $DIR"
    git clone --depth 1 "$REPO.git" "$DIR"
  else
    if [ -e "$DIR" ] && [ ! -f "$DIR/bootstrap.py" ]; then
      echo "$DIR exists and is not the kit; set GMK_DIR to another folder." >&2; exit 1
    fi
    say "Downloading into $DIR"
    tmp="$(mktemp -d)"
    curl -fsSL "$REPO/-/archive/main/dreamy-auto-creative-main.tar.gz" | tar -xz -C "$tmp"
    rm -rf "$DIR"
    mv "$tmp"/dreamy-auto-creative-main "$DIR"
    rm -rf "$tmp"
  fi

  say "Running bootstrap"
  exec "$PY" "$DIR/bootstrap.py" --all "$@"
}

main "$@"
