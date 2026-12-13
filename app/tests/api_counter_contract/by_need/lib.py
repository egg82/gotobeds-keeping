"""A promise whose input comes on one cart day, as the by-need tests set it up (#965): Ivy's camphor ointment due day 44
with the shipped rotation's one camphor lump on day 37 inside her window, and Wilf's due day 38 on the same lump."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.line_views import LineView
from gotobeds_app.services import shipped

WORLD = shipped().world()
IVY, WILF = "ivy_hands_chilblains", "wilf_hands_chilblains"


def ivy(day: int, slot: engine.Slot = engine.Slot.MORNING, wilf: bool = False, **fields: object) -> engine.State:
    ledger = (*((engine.Open(WILF, 38, "camphor_ointment", "gave_comfrey", set_aside=True),) if wilf else ()),
              engine.Open(IVY, 44, "camphor_ointment", "gave_comfrey"))
    return replace(replace(engine.new_game(1, WORLD), day=day, slot=slot, stock=(), ledger=ledger), **fields)


def said(line: LineView | None) -> str | None:
    return None if line is None else "".join(s.text for s in line.spans)
