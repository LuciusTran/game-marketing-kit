PYTHON ?= python3
SCRIPTS := skills/game-marketing/scripts

.PHONY: help test check hand install update doctor unity

help:            ## list targets
	@grep -E '^[a-z]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

test:            ## run all unit tests (media tests skip without ffmpeg)
	cd $(SCRIPTS) && $(PYTHON) -B -m unittest discover -s . -p 'test_*.py' -v
	$(PYTHON) -B -m unittest discover -s integrations/unity -p 'test_*.py' -v

check:           ## repository checks: links, skill frontmatter, English docs, no machine paths
	$(PYTHON) tools/check_repo.py

hand:            ## regenerate the hand-pointer artwork
	$(PYTHON) tools/make_hand_pointer.py

install:         ## install the skills for Claude Code and Codex
	$(PYTHON) install.py

update:          ## update installed skills (old copies are backed up)
	$(PYTHON) install.py --update

doctor:          ## check this machine
	$(PYTHON) bootstrap.py --check-only

unity:           ## prepare a Unity project: make unity PROJECT=/path/to/MyGame
	$(PYTHON) integrations/unity/setup_unity.py "$(PROJECT)"
