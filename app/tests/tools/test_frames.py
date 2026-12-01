"""The frames and backdrops drawn in code: their sizes, their dashes, and that they land in the cut set reading no sheet."""
from pathlib import Path

from PIL import Image

from assets import cut
from assets.pixel import AMB, OUTL, backdrop, frame, pin_head
from assets.specs import frames


def test_a_frame_is_two_pixels_per_layer_plus_the_tiling_edge() -> None:
    for name, (layers, _fill) in frames.FRAMES.items():
        size = 2 * len(layers) + 2
        assert frame(*frames.FRAMES[name]).size == (size, size), name


def test_a_dashed_line_skips_every_other_edge_pixel_but_keeps_its_corners() -> None:
    fill = (1, 2, 3, 255)
    im = frame([(OUTL, OUTL, False), (AMB, AMB, True)], fill, edge=4)
    top = [im.getpixel((x, 1)) for x in range(1, 7)]
    assert top == [AMB, AMB, fill, AMB, fill, AMB], top
    solid = frame([(OUTL, OUTL, False), (AMB, AMB, False)], fill, edge=4)
    assert [solid.getpixel((x, 1)) for x in range(1, 7)] == [AMB] * 6


def test_the_outer_line_shades_the_far_corners() -> None:
    light, shade = (200, 200, 200, 255), (20, 20, 20, 255)
    im = frame([(light, shade, False)], (0, 0, 0, 0))
    assert im.getpixel((0, 0)) == light and im.getpixel((3, 3)) == shade
    assert im.getpixel((3, 0)) == shade and im.getpixel((0, 3)) == shade


def test_the_backdrop_has_sky_above_the_horizon_and_the_road_down_its_middle() -> None:
    im = backdrop("#9aa79f", "#c9d2ca")
    assert im.size == (128, 128)
    assert im.getpixel((5, 0)) == (0x9A, 0xA7, 0x9F, 255)
    bottom_centre, bottom_edge = im.getpixel((64, 127)), im.getpixel((2, 127))
    assert bottom_centre != bottom_edge, "the causeway should differ from the fen beside it"


def test_frames_land_in_the_cut_set_without_reading_a_sheet(tmp_path: Path) -> None:
    out = tmp_path / "out"
    result = cut.run(tmp_path, out, frames.cuts())
    assert result["source_digest"] == cut.Source(tmp_path).digest(), "no sheet should have been read"
    for name in frames.FRAMES:
        assert (out / "frames" / f"{name}.png").is_file(), name
    assert Image.open(out / "frames" / "pin_head.png").size == pin_head().size == (4, 4)
    assert Image.open(out / "scenery" / "view_dusk.png").size == (128, 128)
