"""Cuts the owned art into the assets set a site's volume serves (docs/engineering/shipping.md, "Assets").

Run `python -m assets --src <packs root> --out <output dir>` (or set ASSETS_SRC and ASSETS_OUT). The output never
belongs in git; `seed.sh` copies it to a site's volume.
"""
