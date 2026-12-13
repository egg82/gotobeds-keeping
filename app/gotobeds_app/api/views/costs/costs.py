"""What the workings have cost the shopkeeper, and each patron's trust, as the play routes show them."""

from pydantic import BaseModel

from .... import engine
from ...counter_views import PersonView, person
from ...line_views import LineView, line_view


class TrustView(BaseModel):
    patron: PersonView
    trust: int
    """Rises as promises to them are kept, more for the real problem said aloud; falls when promised work lapses."""


class KeptLabelView(BaseModel):
    """The label the shopkeeper kept back when the blank labels were written in (State.kept_label)."""

    name: str | None
    """The words on it, in the shopkeeper's own hand: the keeper's name (Ebba's) or a scene's `label`; None for a label
    they can't place."""


class CostsView(BaseModel):
    """What the workings have cost the shopkeeper."""

    years_spent: int
    next_keeping_years: int
    """What the next keeping or calling back costs."""
    years_limit: int
    """At this many years spent the shopkeeper walks into the marsh."""
    takes_last_years: bool
    """The next keeping, renewal or calling back brings the years spent to the limit: its price says that the shopkeeper
    walks into the marsh at dawn, the ending that follows."""
    years_after_next: int
    """The years spent once the next keeping, renewal or calling back is paid: exactly what paying it leaves."""
    room_after_next: int | None
    """How many more of them, at the prices that follow, still leave the years spent under the limit once the next is
    paid; the one after those takes the last years. Set only when that is `ROOM_SHOWN` or fewer, for the price to say; None otherwise, and when the next one takes the last years (`takes_last_years`)."""
    mornings_slept: int
    """Mornings slept through, paid for releasings and staying up."""
    sleep_band: int
    """How far the sleep spent shows, 0 for none: the shop looks later at every hour by it."""
    memories_spent: int
    """Memories spent: each one a blank label on Ebba's jars until the recipe is made again."""
    next_memory: str | None
    """The remedy whose label the next forgetting blanks (the one made most often, ties to the latest); None when nothing
    has been made."""
    forgot_ebba: bool
    """The shopkeeper has forgotten Ebba (an ending's scene wrote it): from then on the page names nothing as hers."""
    kept_label: KeptLabelView | None
    """The label the shopkeeper kept back, beside the blank labels; None before an ending's scene keeps one."""
    blank_line: LineView | None
    """What a tap on a blank jar says (`figure.jar`); None only when the content has no figure."""


def trust_view(state: engine.State, world: engine.World) -> list[TrustView]:
    """Every patron in content order, 0 for one never moved."""
    return [TrustView(patron=person(world.content, v.id), trust=engine.trust(state, v.id))
            for v in world.content.villagers if v.role == "patron"]


def costs_view(state: engine.State, world: engine.World) -> CostsView:
    at_stake = engine.memory_at_stake(state)
    recipe = next((r for r in world.content.recipes if r.id == at_stake), None)
    next_memory = None if recipe is None else next(r.name for r in world.content.remedies if r.id == recipe.makes)
    return CostsView(years_spent=engine.years_spent(state, world), next_keeping_years=engine.keeping_price(state),
                     years_limit=engine.YEARS_LIMIT, takes_last_years=engine.takes_last_years(state, world),
                     years_after_next=engine.years_after_next(state, world), room_after_next=engine.room_shown(state, world),
                     mornings_slept=engine.mornings_slept(state),
                     sleep_band=engine.sleep_band(state), memories_spent=engine.memories_spent(state),
                     next_memory=next_memory, forgot_ebba=state.forgot_ebba, kept_label=_kept(state, world),
                     blank_line=None if world.content.figure is None else line_view(world.content, world.content.figure.jar, state))


def _kept(state: engine.State, world: engine.World) -> KeptLabelView | None:
    if state.kept_label is None:
        return None
    keeper = next((v.name for v in world.content.villagers if v.role == "keeper"), None)
    scene = next((s for s in world.content.scenes if s.id == state.kept_label), None)
    if scene is not None:
        return KeptLabelView(name=scene.label)
    return KeptLabelView(name=keeper if state.kept_label == "her_name" else None)
