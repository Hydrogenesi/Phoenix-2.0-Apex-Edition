# apex/commands/atlas_build.py

from ._scripts import run_script

def run():
    print("[Apex] Running full Atlas pipeline…")
    run_script("apex_atlas.py")
    print("[Apex] Atlas pipeline complete.")
