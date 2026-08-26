# apex/commands/atlas_build.py

import subprocess

def run():
    print("[Apex] Running full Atlas pipeline…")
    subprocess.run(["python3", "apex_atlas.py"], check=True)
    print("[Apex] Atlas pipeline complete.")
