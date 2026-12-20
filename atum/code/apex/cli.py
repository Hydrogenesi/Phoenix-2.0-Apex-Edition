# apex/cli.py

import argparse
from .commands._scripts import enter_code_dir
from .commands import atlas_build, atlas_bundle, atlas_release, atlas_clean, atlas_verify

def main():
    parser = argparse.ArgumentParser(prog="apex", description="ATUM_ATOM_Triad Apex CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("atlas-build", help="Run full Apex Atlas pipeline")
    p_build.set_defaults(func=atlas_build.run)

    p_bundle = sub.add_parser("atlas-bundle", help="Build wheel/sdist + assemble the full release bundle")
    p_bundle.set_defaults(func=atlas_bundle.run)

    p_release = sub.add_parser("atlas-release", help="Create versioned release bundle")
    p_release.set_defaults(func=atlas_release.run)

    p_clean = sub.add_parser("atlas-clean", help="Remove run artifacts")
    p_clean.set_defaults(func=atlas_clean.run)

    p_verify = sub.add_parser("atlas-verify", help="Validate Atlas outputs")
    p_verify.set_defaults(func=atlas_verify.run)

    args = parser.parse_args()
    enter_code_dir()
    args.func()
