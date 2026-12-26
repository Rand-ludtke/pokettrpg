"""The Raspberry Pi password for the deploy scripts. It must never be in the repository.

It is read from the environment variable POKETTRPG_PI_PASSWORD, or from the file
scripts/pi-password.local.txt, which .gitignore keeps on this computer.
"""
from __future__ import annotations

import os
import shlex
import subprocess
import sys
from pathlib import Path

def _local_file() -> Path:
    """Next to this file or, in a git worktree, in the main checkout, so the password is stored only once."""
    here = Path(__file__).with_name("pi-password.local.txt")
    if here.exists():
        return here
    git = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=here.parent, capture_output=True, text=True)
    main = Path(git.stdout.strip()).parent / "scripts" / here.name
    return main if git.returncode == 0 and main.exists() else here


LOCAL_FILE = _local_file()


def _load() -> str:
    value = os.environ.get("POKETTRPG_PI_PASSWORD", "")
    if not value and LOCAL_FILE.exists():
        value = LOCAL_FILE.read_text(encoding="utf-8-sig").strip()
    if not value:
        sys.exit(f"No Pi password found. Put it in {LOCAL_FILE} (one line) or set POKETTRPG_PI_PASSWORD.")
    return value


PASSWORD = _load()
# The same, safe to use inside a shell command whatever characters it has.
SUDO_PASSWORD = shlex.quote(PASSWORD)
