"""The stock kinds as frozen values: what a supply brings, an ingredient, a counter remedy, a recipe and a sourcing, and
the keeping a ring holds on the back-room wall, and the terms a patron may pay for night work (Type Object, as in
`model.py`)."""

from dataclasses import dataclass

from ..day import Slot


@dataclass(frozen=True)
class Supply:
    """One way an ingredient reaches the shop. `kind` is `"herb_bed"`, `"event"` (`ref` is a calendar event id),
    `"trade"` or `"forage"` (`ref` is a villager id)."""
    kind: str
    ref: str | None


@dataclass(frozen=True)
class Ingredient:
    """`kept`: under a keeping, so it cannot come inside and front-counter work does nothing to it. `on_hand`: how many
    the shop holds on day one. `icon`: a cut icon's sprite id or None."""
    id: str
    name: str
    supplies: tuple[Supply, ...]
    kept: bool
    """Under a keeping: it cannot come inside, and front-counter work does nothing to it."""
    on_hand: int
    """How many the shop holds on day one."""
    icon: str | None
    """A sprite id among the cut icons, or None when no owned icon fits yet."""
    source: str
    tags: tuple[str, ...] = ()
    """Its properties, as grimoire tag ids (`grimoire.py`): known from the start for a herb-bed plant, otherwise once
    making something has used it up (`standing/known.py`)."""
    rare: int | None = None
    """Its place in the Assessor's weighing order, 1 first (ties in data order): the weighing writes it down when the
    shelves hold it (`marsh/written.py`); the ledger never accounts for it. None: not rare."""
    said: str | None = None
    """What a line says mid-sentence for it, lower case ("horse chestnut"); set exactly when `rare`."""


@dataclass(frozen=True)
class CounterRemedy:
    """Something the front counter makes and hands over, as a trade's price or a diagnosis remedy's hand-over."""
    id: str
    name: str
    on_hand: int
    """How many the shop holds on day one."""
    icon: str | None
    """A sprite id among the cut icons, or None when no owned icon fits yet."""
    source: str
    label: str | None = None
    """Ebba's label for it: what it treats and for whom, shown wherever the remedy is offered; None when she left none."""
    noun: str | None = None
    """What it is, in one lower-case word or two without the ingredient's name ("ointment"), for a line that names whose it
    is; None when the lower-cased name will do."""


@dataclass(frozen=True)
class Recipe:
    """A known remedy the front counter makes: `inputs` (ingredient id, count) pairs in data order, taken from stock,
    for `hours` of the slot, giving one `makes` counter remedy. `hours[n]` is the cost once it has been made `n` times,
    the last entry holding after that; never rising (mastery shortens a known brew). `unchanged` is the shop's line when an input is kept
    (and nothing is made), or None. Makeable from `known_day`'s `known_slot` onward. `author` is whose hand wrote the
    recipe: `"ebba"` (in her book) or `"you"` (the shopkeeper worked it out; the first such remedy handed over earns the
    player's name, `standing/you.py`)."""
    id: str
    inputs: tuple[tuple[str, int], ...]
    hours: tuple[int, ...]
    makes: str
    unchanged: str | None
    known_day: int
    known_slot: Slot
    source: str
    author: str = "ebba"


@dataclass(frozen=True)
class Sourcing:
    """A way of bringing stock in without leaving the shop: while its `supply` comes (the herb bed any afternoon, a
    calendar event in the afternoon of the days it holds, a forager while a visit of theirs is at the counter) it takes
    `hours`, one of the first of `wants` (a counter remedy or an ingredient) the shop holds (nothing when `wants` is
    empty), and puts each
    `brings` (ingredient id, count) in stock `arrives_in_days` later (at once when 0). `name` is display text."""
    id: str
    name: str
    supply: Supply
    hours: int
    brings: tuple[tuple[str, int], ...]
    wants: tuple[str, ...]
    source: str
    arrives_in_days: int = 0
    """Days after the asking that what it brings reaches stock, at that day's dawn (`passing/dawn.py`); 0: at once."""
    verb: str = "Do it"
    """The word on its button: what the player does to take it up ("Buy" for a lot on the cart)."""
    cap: int | None = None
    """The most of each thing it brings that the shop may hold after it (`supply/cap.py`); None: no cap."""


@dataclass(frozen=True)
class Ring:
    """A keeping in place, drawn as a ring of charms on a back-room peg. `threading` is the ring threading case that
    ties or renews it; it falls due each year on `due`, a (month, day). `name` is display text. A `calling_back` ring
    is held by the water (story bible, Magic rules, "The worker pays"): it has no `due` and no `threading`, and never
    slackens, lapses or offers a renewal. Every other ring has both (`content.check_rings`)."""
    id: str
    name: str
    subject: str
    """The whole phrase a line names the ring by mid-sentence ("the ferryman's keeping", "the mare's browband", "Moss"):
    a line uses it as it stands and never adds to it."""
    strip: str
    """The ring's short label with no article ("Ferry"), as the week strip names it."""
    villager: str
    """The patron whose keeping it is. Who asked for it outright, once that happens in play, is `State.asked`."""
    kept: str | None
    """The villager the ring keeps, whose face it shows; None for a ring that keeps someone with no portrait, or a thing."""
    threading: str | None
    due: tuple[int, int] | None
    holders: tuple[str, ...]
    """Villager ids of everyone who can't let go of the kept thing when the ring is hung; never empty."""
    source: str
    calling_back: bool = False
    slack: int | None = None
    """Days it hangs slack from its due day before it gives way; None for the shared `back_room/wall.py` `SLACK_DAYS`."""
    gives_way: str | None = None
    """What comes back if it gives way, as the player is told (display text): present exactly when `due` is, since a ring with
    no `due` is a calling back or is first tied by the shop, after the wall freezes, and cannot give way in play."""
    in_sentence: str | None = None
    """What a promise on the ring says in place of `name` mid-sentence ("the church bell"): set exactly when `name` begins
    with "The"."""


@dataclass(frozen=True)
class Term:
    """One thing the shopkeeper may ask a patron for night work: `kind` is `"rarity"` (`brings` goes into stock),
    `"secret"` (the grimoire entry whose `learned` is `{"paid": id}` is written) or `"nothing"`, paid when the work
    concludes. `name` is what the choice says (display text); `line` is the patron's answer."""
    id: str
    kind: str
    name: str
    line: str
    brings: tuple[tuple[str, int], ...] = ()
    """A rarity's (ingredient id, count) pairs; empty for any other kind."""
    trust: tuple[str, ...] = ()
    """The bands of the paying patron's trust it is offered in (`standing/patrons.py`); empty for every band."""
