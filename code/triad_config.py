"""
triad_config.py — Loads triad.toml (if present in the current directory)
for the Apex Atlas pipeline, merged over defaults that match the
pipeline's prior hardcoded behavior.

    [atlas]
    output_dir = "atlas"   # where JSON reports + Markdown/PDF/HTML land
    clean_runs = true      # remove runs_* sim-output dirs after building
    verbose = false        # print each pipeline step's command before running it

    [release]
    bundle_dir = "release"   # parent dir for versioned release folders
    include_pdf = true       # include atlas/apex_atlas.pdf
    include_html = true      # include apex_atlas.html
    include_codex = true     # include apex_codex.png + atlas/apex_codex.html

Every other script in this pipeline imports ATLAS_DIR from here instead
of hardcoding "atlas", so changing output_dir in triad.toml actually
takes effect everywhere consistently.
"""

import os

try:
    import tomllib
except ImportError:  # Python < 3.11
    import tomli as tomllib

DEFAULTS = {
    "atlas": {
        "output_dir": "atlas",
        "clean_runs": True,
        "verbose": False,
    },
    "release": {
        "bundle_dir": "release",
        "include_pdf": True,
        "include_html": True,
        "include_codex": True,
    },
}


def load_config(path: str = "triad.toml") -> dict:
    config = {section: dict(values) for section, values in DEFAULTS.items()}
    if os.path.exists(path):
        with open(path, "rb") as f:
            loaded = tomllib.load(f)
        for section, values in loaded.items():
            config.setdefault(section, {}).update(values)
    return config


_CONFIG = load_config()
ATLAS_DIR = _CONFIG["atlas"]["output_dir"]
CLEAN_RUNS = _CONFIG["atlas"]["clean_runs"]
VERBOSE = _CONFIG["atlas"]["verbose"]
RELEASE_BUNDLE_DIR = _CONFIG["release"]["bundle_dir"]
RELEASE_INCLUDE_PDF = _CONFIG["release"]["include_pdf"]
RELEASE_INCLUDE_HTML = _CONFIG["release"]["include_html"]
RELEASE_INCLUDE_CODEX = _CONFIG["release"]["include_codex"]
