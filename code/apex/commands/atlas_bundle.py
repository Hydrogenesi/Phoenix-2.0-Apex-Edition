# apex/commands/atlas_bundle.py

import subprocess

def run():
    print("[Apex] Building release bundle (wheel + sdist + atlas + codex)…")
    subprocess.run(["python3", "atlas_release_bundle.py"], check=True)
    print("[Apex] Bundle complete.")
