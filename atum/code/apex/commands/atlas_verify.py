# apex/commands/atlas_verify.py

import json
import os
import sys

def run():
    print("[Apex] Verifying Atlas outputs…")

    required = [
        "apex_atlas.html",
        "atlas/apex_atlas.pdf",
        "atlas/apex_codex.html",
        "apex_codex.png",
        "atlas/atlas_index.json",
    ]

    missing = [r for r in required if not os.path.exists(r)]
    if missing:
        print("[Apex] Missing artifacts:")
        for m in missing:
            print(" -", m)
        sys.exit(1)

    # JSON validity check
    with open("atlas/atlas_index.json") as f:
        json.load(f)

    print("[Apex] All artifacts present and valid.")
