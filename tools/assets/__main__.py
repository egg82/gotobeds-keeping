"""`python -m assets --src <packs root> --out <output dir> [--preview <png>]`; ASSETS_SRC and ASSETS_OUT stand in
for the flags. Exits 1 and names the sprite when a source sheet is missing."""
import argparse
import os
import sys
from pathlib import Path

from .cut import run
from .preview import sheet
from .source import MissingSource


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="assets", description=__doc__)
    ap.add_argument("--src", default=os.environ.get("ASSETS_SRC"), help="the packs root (env ASSETS_SRC)")
    ap.add_argument("--out", default=os.environ.get("ASSETS_OUT"), help="the output directory (env ASSETS_OUT)")
    ap.add_argument("--preview", help="also write a contact sheet to this PNG (keep it outside --out)")
    args = ap.parse_args(argv)
    if not args.src or not args.out:
        ap.error("--src and --out (or ASSETS_SRC and ASSETS_OUT) are required")
    src, out = Path(args.src), Path(args.out)
    if not src.is_dir():
        print("tool=assets event=failed reason=src_not_a_directory", file=sys.stderr)
        return 1
    try:
        run(src, out)
    except MissingSource as e:
        print(f"tool=assets event=failed reason=missing_source sprite={e.sprite_id} sheet={e.sheet!r}", file=sys.stderr)
        return 1
    if args.preview:
        sheet(out).save(args.preview)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
