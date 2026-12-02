"""Captures what each sound decodes to from a real cut set's manifest: python capture.py <cut set dir>. Writes
sizes.json beside this file ({id: {seconds, channels}}) for the memory budget test. Run again after a re-cut."""
import json, sys
from pathlib import Path

manifest = json.loads((Path(sys.argv[1]) / "manifest.json").read_text())
sizes = {f["path"].removesuffix(".mp3"): {"seconds": f["seconds"], "channels": f["channels"]} for f in manifest["files"] if f["path"].endswith(".mp3")}
(Path(__file__).parent / "sizes.json").write_text(json.dumps(sizes, indent=1, sort_keys=True) + "\n")
print(f"wrote {len(sizes)} sounds")
