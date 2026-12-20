# apex/commands/atlas_release.py

import os
import json
import shutil
from datetime import datetime
import subprocess

def run():
    print("[Apex] Building release bundle…")

    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], encoding="utf-8"
    ).strip()

    version = datetime.now().strftime("v%Y.%m.%d-%H%M")
    outdir = f"release_{version}"
    os.makedirs(outdir, exist_ok=True)

    artifacts = [
        "apex_atlas.html",
        "atlas/apex_atlas.pdf",
        "atlas/apex_codex.html",
        "apex_codex.png",
        "atlas/atlas_index.json",
    ]

    for a in artifacts:
        shutil.copy(a, outdir)

    manifest = {
        "version": version,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "commit": commit,
        "artifacts": artifacts,
    }

    with open(os.path.join(outdir, "release.json"), "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"[Apex] Release bundle created: {outdir}")
