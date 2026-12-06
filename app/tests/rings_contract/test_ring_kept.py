"""Who each shipped ring keeps: its face is the kept person's, never the patron's or a holder's."""
import pytest

from gotobeds_app.services import shipped

KEPT = {"gran": "nan", "bryony": "bryony", "kit": None, "cottage": None, "maud": None, "moss": None}


@pytest.mark.parametrize(("ring", "kept"), KEPT.items())
def test_a_ring_keeps_who_it_names(ring: str, kept: str | None) -> None:
    assert next(r for r in shipped().content.rings if r.id == ring).kept == kept
