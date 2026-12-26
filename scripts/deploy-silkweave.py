"""
Deploy the Silkweave family (17 spider Pokemon, Petalurk's seasonal forms and the Mega Evolutions) to the Pi.

    python scripts/deploy-silkweave.py
    python scripts/deploy-silkweave.py --no-restart  (upload only; pi-deploy-backend.py restarts afterwards)
    python scripts/deploy-silkweave.py --check    (connect and compare only, upload nothing)

Steps:
  1. Connect (password from pi_secret.py).
  2. Back up every remote file this replaces as <file>.bak-silkweave (once; a second run keeps the first backup).
  3. Upload the data packs, the backend custom dex, the battle engine (Silkweave wiring and the fix that lets custom
     high-crit moves keep their crit ratio) + Silkweave handlers, the Showdown data
     files and all 160 sprites (gen5 / back / shiny / back shiny, static and animated) plus the sprite index.
  4. Restart pokettrpg-backend and verify: service active, health endpoint, /api/customdex lists every Silkweave
     species, the journal shows the engine loading, every sprite file present.
Rollback: copy each <file>.bak-silkweave back over its file and restart the service.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

import paramiko

from pi_secret import PASSWORD  # kept out of the repository

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "192.168.10.117"
USER = "randl"
LOCAL = Path(__file__).resolve().parents[1]     # deploys the checkout this script is in
REMOTE = "/home/randl/pokettrpg"
SPECIES = ["silkbit", "tensilk", "arbaloom", "triarac", "slingloom", "loomlet", "bolaselle", "ogranet", "hatchit", "bastilid",
           "pursnare", "skimlet", "bellubble", "pipounce", "portiarch", "myrmidot", "petalurk"]
LOOKS = SPECIES + ["petalurk-buttercup", "petalurk-cherry", "petalurk-autumn"]
MEGA_LOOKS = ["arbaloom-mega", "slingloom-mega", "ogranet-mega", "bastilid-mega"]     # painted HOME set only
SPRITE_FOLDERS = ["gen5", "gen5-back", "gen5-shiny", "gen5-back-shiny", "ani", "ani-back", "ani-shiny", "ani-back-shiny"]

FILES = [
    "tauri-app/public/data/custom-overrides/generated/extra-pokemon.json",
    "tauri-app/public/data/custom-overrides/generated/pokedex.extra-pokemon.json",
    "tauri-app/public/data/custom-overrides/generated/learnsets.extra-pokemon.json",
    "tauri-app/public/data/custom-overrides/generated/moves.extra-pokemon.json",
    "tauri-app/public/data/custom-overrides/generated/items.extra-pokemon.json",
    "pokemonttrpg-backend/data/customdex.json",
    "pokemonttrpg-backend/dist/sync-ps-engine.js",
    "pokemonttrpg-backend/dist/data/silkweave-handlers.js",
    "tauri-app/public/vendor/showdown/data/pokedex.json",
    "tauri-app/public/vendor/showdown/data/learnsets.json",
    "tauri-app/public/vendor/showdown/data/moves.json",
    "tauri-app/public/vendor/showdown/data/abilities.json",
    "tauri-app/public/vendor/showdown/data/pokedex.js",
    "tauri-app/public/vendor/showdown/data/moves.js",
    "tauri-app/public/vendor/showdown/data/abilities.js",
    "tauri-app/public/vendor/showdown/data/items.json",
    "tauri-app/public/vendor/showdown/data/items.js",
    "tauri-app/public/vendor/showdown/sprites/index.json",
]
DATA_COUNT = len(FILES)
FILES += [
    "tauri-app/public/vendor/showdown/sprites/%s/%s.%s" % (folder, look, "gif" if folder.startswith("ani") else "png")
    for folder in SPRITE_FOLDERS for look in LOOKS
]
# The WAI-illustrious designs (scripts/silkweave/wai_export.py), the HOME set: whichever have been exported so far.
HOME_FOLDERS = ["home", "home-shiny", "home-back", "home-back-shiny"]
FILES += [f for f in ("tauri-app/public/vendor/showdown/sprites/%s/%s.png" % (folder, look) for folder in HOME_FOLDERS for look in LOOKS + MEGA_LOOKS)
          if (LOCAL / f).is_file()]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(ssh, cmd, timeout=60):
    _, out, err = ssh.exec_command(cmd, timeout=timeout)
    o, e = out.read().decode("utf-8", "replace").strip(), err.read().decode("utf-8", "replace").strip()
    return o + ("\n[stderr] " + e if e else "")


def q(path: str) -> str:
    return "'" + path.replace("'", "'\\''") + "'"


def main():
    check_only = "--check" in sys.argv
    missing = [f for f in FILES if not (LOCAL / f).is_file()]
    if missing:
        sys.exit("Missing local files (run scripts/silkweave/build_silkweave.py all first): %s" % missing[:5])
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(HOST, username=USER, password=PASSWORD, timeout=15)
    print("Connected to the Pi.")
    sftp = ssh.open_sftp()

    remote_sums = {}
    listing = run(ssh, "cd %s && sha256sum %s 2>/dev/null" % (q(REMOTE), " ".join(q(f) for f in FILES[:DATA_COUNT])))
    for line in listing.splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2:
            remote_sums[parts[1].strip()] = parts[0]
    changed = [f for f in FILES[:DATA_COUNT] if remote_sums.get(f) != sha(LOCAL / f)]
    print("Data/engine files differing from the Pi: %d of %d" % (len(changed), DATA_COUNT))
    for f in changed:
        print("   ", f)
    if check_only:
        have = run(ssh, "cd %s && ls tauri-app/public/vendor/showdown/sprites/gen5/ | grep -c -E '^(%s)\\.png$'" % (q(REMOTE), "|".join(LOOKS)))
        print("Silkweave gen5 sprites already on the Pi:", have, "of", len(LOOKS))
        ssh.close()
        return

    # 2. back up what this replaces (once)
    for f in FILES:
        r = "%s/%s" % (REMOTE, f)
        run(ssh, "test -f %s && test ! -f %s && cp -p %s %s || true" % (q(r), q(r + ".bak-silkweave"), q(r), q(r + ".bak-silkweave")))
    print("Backed up the files this replaces (*.bak-silkweave).")

    # 3. upload
    dirs = sorted({os.path.dirname("%s/%s" % (REMOTE, f)) for f in FILES})
    run(ssh, "mkdir -p " + " ".join(q(d) for d in dirs))
    for i, f in enumerate(FILES, 1):
        sftp.put(str(LOCAL / f), "%s/%s" % (REMOTE, f))
        if i <= DATA_COUNT or i % 40 == 0 or i == len(FILES):
            print("Uploaded %d/%d %s" % (i, len(FILES), f))
    sftp.close()

    if "--no-restart" in sys.argv:
        ssh.close()
        print("Uploaded. Not restarted.")
        return

    # 4. restart and verify
    print("Restarting pokettrpg-backend ...")
    _, stdout, _ = ssh.exec_command("sudo -S -p '' systemctl restart pokettrpg-backend", get_pty=False)
    stdout.channel.send(PASSWORD + "\n")
    stdout.channel.recv_exit_status()
    time.sleep(4)
    print("Service:", run(ssh, "systemctl is-active pokettrpg-backend"))
    print("Health:", run(ssh, "curl -s http://127.0.0.1:3000/api/health")[:200])
    dex = run(ssh, "curl -s http://127.0.0.1:3000/api/customdex")
    try:
        species = json.loads(dex).get("species", {})
        found = [s for s in SPECIES if s in species]
        print("Custom dex: %d of %d Silkweave species (%s ...)" % (len(found), len(SPECIES), ", ".join(found[:4])))
    except ValueError:
        print("Custom dex: unreadable answer:", dex[:200])
    print("Engine log:", run(ssh, "journalctl -u pokettrpg-backend -n 60 --no-pager 2>/dev/null | grep -i -E 'custom-overrides|SyncPSEngine.*Loaded|error' | tail -5"))
    count = run(ssh, "cd %s/tauri-app/public/vendor/showdown/sprites && ls %s 2>/dev/null | wc -l" % (
        q(REMOTE), " ".join("%s/%s.%s" % (fo, lo, "gif" if fo.startswith("ani") else "png") for fo in SPRITE_FOLDERS for lo in LOOKS)))
    print("Sprites on the Pi: %s of %d" % (count, len(SPRITE_FOLDERS) * len(LOOKS)))
    ssh.close()
    print("SILKWEAVE DEPLOYED.")


if __name__ == "__main__":
    main()
