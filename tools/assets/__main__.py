"""`python -m assets --src <packs root> --out <output dir> [--preview <png>]`; ASSETS_SRC and ASSETS_OUT stand in
for the flags. Exits 1 and names the sprite or sound when a source is missing or an icon cut is nearly empty, or when ffmpeg (FFMPEG, or the one on
PATH) fails on a sound."""
import argparse
import os
import subprocess
import sys
from pathlib import Path

from .audio import MeasureFailed
from .cut import NearlyEmpty, run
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
    except NearlyEmpty as e:
        print(f"tool=assets event=failed reason=nearly_empty sprite={e.sprite_id} opaque={e.opaque}", file=sys.stderr)
        return 1
    except MeasureFailed as e:
        print(f"tool=assets event=failed reason=measure_failed detail={str(e)!r}", file=sys.stderr)
        return 1
    except (OSError, subprocess.CalledProcessError) as e:
        print(f"tool=assets event=failed reason=ffmpeg detail={str(e)!r}", file=sys.stderr)
        return 1
    if args.preview:
        sheet(out).save(args.preview)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
