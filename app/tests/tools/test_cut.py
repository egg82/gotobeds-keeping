"""The cut: names, sizes, errors, trimming and the manifest, over generated sheets."""
import hashlib
import json
from pathlib import Path

import pytest
from PIL import Image

from assets import cut, manifest
from assets.cut import NearlyEmpty
from assets.__main__ import main
from assets.edits import knotted_cord, pinned_bottle, teal_to_tan
from assets.model import Cut, from_sheet
from assets.sheets import CHILDREN
from assets.source import MissingSource, Source, icon_cell
from assets.specs import all_cuts, tiles
from assets.specs.scenery import GROUND, child
from tests.tools.packs import fake_packs, paint

SIZES = {"faces": (48, 48), "icons": (16, 16)}
ONE = {("anim", "candle_0"): (48, 32), ("anim", "fire"): (64, 32), ("tiles", "wall"): (32, 16), ("props", "cord_knots"): (16, 26)}
KINDS = sorted({c.kind for c in all_cuts()})
PART = 20
"""Cuts per test: a kind with more is cut in parts, so no one test grows with the art."""
PARTS = [(k, i) for k in KINDS for i in range(0, sum(c.kind == k for c in all_cuts()), PART)]


def test_the_spec_is_not_nearly_empty() -> None:
    assert len(all_cuts()) > 50, "the spec is nearly empty"


@pytest.mark.parametrize(("kind", "start"), PARTS)
def test_every_cut_lands_at_kind_slash_id_with_its_size(kind: str, start: int, tmp_path: Path) -> None:
    packs, out = tmp_path / "packs", tmp_path / "out"
    packs.mkdir()
    cuts = [c for c in all_cuts() if c.kind == kind][start:start + PART]
    assert cuts
    fake_packs(packs, cuts)
    result = cut.run(packs, out, cuts)
    for c in cuts:
        assert (out / kind / f"{c.id}.png").is_file(), (kind, c.id)
        size = Image.open(out / kind / f"{c.id}.png").size
        assert size == ONE.get((kind, c.id), SIZES.get(kind, size)), (kind, c.id)
    assert len(json.loads((out / manifest.NAME).read_text())["files"]) == len(cuts) == len(result["files"])  # type: ignore[arg-type] -- files is a list


def test_a_missing_sheet_names_the_sprite_and_writes_nothing(tmp_path: Path) -> None:
    packs, out = tmp_path / "packs", tmp_path / "out"
    packs.mkdir()
    paint(packs, "present.png", (1, 2, 3, 255))
    cuts = [from_sheet("good", "k", "present.png", (0, 0, 4, 4)), from_sheet("lost", "k", "absent.png", (0, 0, 4, 4))]
    with pytest.raises(MissingSource, match="'lost'"):
        cut.run(packs, out, cuts)
    assert not out.exists()


def test_the_cli_exits_1_naming_the_sprite(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    packs = tmp_path / "packs"
    packs.mkdir()
    assert main(["--src", str(packs), "--out", str(tmp_path / "out")]) == 1
    err = capsys.readouterr().err
    assert "reason=missing_source" in err and f"sprite={all_cuts()[0].id}" in err


def test_trim_crops_to_the_opaque_box_and_tiles_keep_theirs(tmp_path: Path) -> None:
    packs, out = tmp_path / "packs", tmp_path / "out"
    sheet = Image.new("RGBA", (32, 32))
    sheet.paste((255, 0, 0, 255), (10, 12, 14, 15))
    (packs).mkdir()
    sheet.save(packs / "s.png")
    cuts = [from_sheet("trimmed", "k", "s.png", (0, 0, 32, 32)), from_sheet("kept", "k", "s.png", (0, 0, 32, 32), trim=False)]
    cut.run(packs, out, cuts)
    assert Image.open(out / "k/trimmed.png").size == (4, 3)
    assert Image.open(out / "k/kept.png").size == (32, 32)


def test_a_rerun_drops_a_retired_sprite(tmp_path: Path) -> None:
    packs, out = tmp_path / "packs", tmp_path / "out"
    packs.mkdir()
    paint(packs, "s.png", (9, 9, 9, 255), 8)
    both = [from_sheet("a", "k", "s.png", (0, 0, 4, 4)), from_sheet("b", "k", "s.png", (0, 0, 4, 4))]
    cut.run(packs, out, both)
    cut.run(packs, out, both[:1])
    assert sorted(p.name for p in (out / "k").iterdir()) == ["a.png"]


def test_the_manifest_matches_the_files_and_the_sources(tmp_path: Path) -> None:
    packs, out = tmp_path / "packs", tmp_path / "out"
    packs.mkdir()
    paint(packs, "s.png", (9, 9, 9, 255), 8)
    cuts = [from_sheet("a", "k1", "s.png", (0, 0, 4, 4)), from_sheet("b", "k2", "s.png", (0, 0, 2, 2))]
    cut.run(packs, out, cuts)
    written = json.loads((out / manifest.NAME).read_text())
    assert [f["path"] for f in written["files"]] == ["k1/a.png", "k2/b.png"]
    for f in written["files"]:
        data = (out / f["path"]).read_bytes()
        assert f["bytes"] == len(data) and f["sha256"] == hashlib.sha256(data).hexdigest()
    assert written["kinds"] == {
        "k1": {"files": 1, "bytes": written["files"][0]["bytes"]},
        "k2": {"files": 1, "bytes": written["files"][1]["bytes"]},
    }
    cut.run(packs, out, cuts)
    assert json.loads((out / manifest.NAME).read_text()) == written, "an identical run must write an identical manifest"
    paint(packs, "s.png", (200, 9, 9, 255), 8)
    cut.run(packs, out, cuts)
    assert json.loads((out / manifest.NAME).read_text())["source_digest"] != written["source_digest"]


def test_teal_becomes_tan_and_other_colours_stay() -> None:
    im = Image.new("RGBA", (2, 1))
    im.putpixel((0, 0), (40, 160, 170, 255))
    im.putpixel((1, 0), (200, 30, 30, 255))
    out = teal_to_tan(im)
    r, g, b, _ = out.getpixel((0, 0))  # type: ignore[misc] -- an RGBA pixel is a 4-tuple
    assert r > g > b, "teal should come out tan (red above green above blue)"
    assert out.getpixel((1, 0)) == (200, 30, 30, 255)


def test_the_two_icon_edits_keep_their_cell_and_add_pixels() -> None:
    cord = knotted_cord(Image.new("RGBA", (16, 16)))
    assert cord.size == (16, 26) and cord.getpixel((12, 20)) == (255, 255, 121, 255)
    bottle = pinned_bottle(Image.new("RGBA", (16, 16), (179, 218, 219, 255)))
    assert bottle.size == (16, 16) and bottle.getpixel((6, 11)) == (141, 168, 159, 255)
    assert bottle.getpixel((5, 10)) == (59, 64, 77, 255), "the old label should be cleared to dark glass"


def test_a_nearly_empty_icon_cell_is_refused_not_cut(tmp_path: Path) -> None:
    packs, out = tmp_path / "packs", tmp_path / "out"
    packs.mkdir()
    sheet = Image.new("RGBA", (32, 16))
    sheet.putpixel((3, 3), (200, 180, 40, 255))
    sheet.paste(Image.new("RGBA", (16, 16), (90, 90, 90, 255)), (16, 0))
    sheet.save(packs / "icons.png")
    sparse = Cut("dot", "icons", lambda src: icon_cell(src, "dot", "icons.png", 0, 0), trim=False)
    full = Cut("sack", "icons", lambda src: icon_cell(src, "sack", "icons.png", 1, 0), trim=False)
    with pytest.raises(NearlyEmpty, match="'dot' has 1 opaque"):
        cut.run(packs, out, [full, sparse])
    assert not out.exists()
    cut.run(packs, out, [full])
    assert (out / "icons" / "sack.png").is_file()


def test_a_duplicate_id_in_the_spec_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    dup = Cut("wall", "tiles", lambda src: Image.new("RGBA", (1, 1)))
    monkeypatch.setattr(tiles, "cuts", lambda: [dup, dup])
    with pytest.raises(AssertionError, match="share a kind and id"):
        all_cuts()


def test_the_child_stands_on_the_grown_figures_ground_line(tmp_path: Path) -> None:
    sheet = Image.new("RGBA", (192, 256))
    sheet.paste(Image.new("RGBA", (10, 20), (200, 30, 30, 255)), (165, 140))
    path = tmp_path / CHILDREN
    path.parent.mkdir(parents=True)
    sheet.save(path)
    out = child(Source(tmp_path))
    assert out.size == (10, 20 + GROUND)
    assert out.getchannel("A").getbbox() == (0, 0, 10, 20), "her feet end GROUND rows above the file's bottom"
