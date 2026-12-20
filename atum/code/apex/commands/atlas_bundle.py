# apex/commands/atlas_bundle.py

from ._scripts import run_script

def run():
    print("[Apex] Building release bundle (wheel + sdist + atlas + codex)…")
    run_script("atlas_release_bundle.py")
    print("[Apex] Bundle complete.")
