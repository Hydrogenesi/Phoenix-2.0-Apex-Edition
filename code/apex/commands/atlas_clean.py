# apex/commands/atlas_clean.py

import os
import shutil

def run():
    print("[Apex] Cleaning run artifacts…")
    for d in os.listdir("."):
        if d.startswith("runs_"):
            shutil.rmtree(d)
    print("[Apex] Cleanup complete.")
