"""The named player policies, read from `policies.json` (format in `__init__.py`)."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gotobeds_app.engine import World

from ..players import PLAYERS
from ..players.paying import STRATEGIES

POLICIES_FILE = Path(__file__).with_name("policies.json")
SERVES = ("trust", "real_problems", "workings")
EBBA = ("back_step", "partway")
AIMED = ("trust", "real_problems")
"""What `serves` takes an ending kind to aim at; `"workings"` aims at none."""


@dataclass(frozen=True)
class Policy:
    name: str
    aims_at: str | None = None
    """The ending kind whose rows it aims at, one variant of the policy per row; None for a policy that aims at none."""
    serves: str | None = None
    """How an aimed visit is served: `"trust"` (for the most trust, its patrons' visits), `"real_problems"` (each
    patron's real problem met, by no working) or `"workings"` (every visit by forbidden work that writes no name)."""
    miss: float = 0.0
    """The chance an aimed visit slips and is let go."""
    neglect: float = 0.0
    """The chance a visit it does not aim at is let go."""
    diagnosis_error: float = 0.0
    """The chance an aimed diagnosis is served a plausible wrong outcome from its case's options, in place of the aimed one."""
    harmless: bool = False
    """It never threads, renews, calls back or burns."""
    waits: bool = False
    """It lets days go by waiting, as the diligent player does."""
    light: bool = False
    """Its runs are the ones the endings' `light_reach` is held against."""
    player: str | None = None
    """A seeded player of `players.PLAYERS` that plays it unsteered."""
    ebba: str | None = None
    """Where its runs leave Ebba's figure, held by `story/pace.py`: `"back_step"` or `"partway"` (post 6 to 1)."""
    walks: bool = True
    """False: it never takes the working that brings the years spent to the limit, so the walk into the marsh never comes."""
    stocks: bool = False
    """It makes each recipe it knows once, in day slots it would otherwise end, so a forgetting has memories to spend."""
    lets_down: str | None = None
    """A patron whose asks it promises and leaves to lapse, and whose diagnoses it serves with the outcome that earns no
    trust: only a promise that lapses lowers trust."""
    seeds: int | None = None
    """How many seeds `story/pace.py` plays it with, when fewer than its own; its choices do not vary with the seed."""
    scene: str | None = None
    """A scene that waits on the back step which `story/pace.py` holds this route to bringing."""
    about: str | None = None
    """How it plays, in words."""
    chooses: tuple[tuple[str, str], ...] = ()
    """Visits it serves with its own outcome, in place of the one `serves` gives them."""
    stage: str | None = None
    """A stage of Cobb's ladder that the Assessor check (`scenes/assessor.py`) climbs to with this policy's choices."""
    pays: str | None = None
    """What it pays a cart lot with, one of `players.paying.STRATEGIES`; None leaves it to the engine (the first of the lot's
    `wants` the shop holds)."""
    delays: bool = False
    """It sets a remedy it holds aside for a commission only on the commission's due day, as a keeper who puts it off does."""
    explores: bool = False
    """It answers each visit with the answer its seed turns to and finds each shelf's clue (`players/exploring.py`), so
    across seeds every answer is taken (`answers.py` lists any no run took)."""
    lets_go: bool = False
    """It lets an ordinary customer's promise go when a squeeze leaves it unable to finish it by its due day
    (`players/letting_go.py`)."""
    secures: bool = False
    """It buys from the cart as the seeded players do and pays for the way each promised remedy's missing inputs arrive
    before its due day (`players/securing.py`)."""
    promises: bool = False
    """It plays as `obliging` but serves for the real problem, taking every promise offered (`players.promising_player`), where
    `obliging` hands over what was asked."""
    coverage: bool = False
    """A named walker that brings a scene or route, not a player model: it is left out of the squeeze readouts
    (`sim.pays`, `sim.pays_settled`, `sim.pays_declined`)."""
    misreads: float = 0.0
    """The chance a diagnosis it does not aim at, whose replies meet a real problem, is served an outcome that does not meet
    it: the wrong remedy a surface symptom points at (`aims.py`). Only a coverage policy sets it, so the careful player's
    runs stay as they are."""
    spends_from: str | None = None
    """A season: it pays no years before that season's first day, then plays as it would (`players/holding.py`)."""
    tends: bool = False
    """It tends the herb bed on the first afternoon of each week it is not yet tended, before anything else
    (`players/tending.py`)."""


def _chance(data: dict[str, Any], key: str) -> float:
    value = float(data.get(key, 0.0))
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"policy {data['name']}: {key} {value} is not a chance")
    return value


def _policy(data: dict[str, Any]) -> Policy:
    if data.get("serves") is not None and data["serves"] not in SERVES:
        raise ValueError(f"policy {data['name']}: serves {data['serves']} is not one of {SERVES}")
    if (data.get("serves") in AIMED) != (data.get("aims_at") is not None) and data.get("serves") != "real_problems":
        raise ValueError(f"policy {data['name']}: aims_at and serves {' or '.join(AIMED)} come together")
    if data.get("player") is not None and data["player"] not in PLAYERS:
        raise ValueError(f"policy {data['name']}: no player {data['player']}")
    if data.get("ebba") is not None and data["ebba"] not in EBBA:
        raise ValueError(f"policy {data['name']}: ebba {data['ebba']} is not one of {EBBA}")
    if data.get("pays") is not None and data["pays"] not in STRATEGIES:
        raise ValueError(f"policy {data['name']}: pays {data['pays']} is not one of {STRATEGIES}")
    return Policy(str(data["name"]), data.get("aims_at"), data.get("serves"), _chance(data, "miss"),
                  _chance(data, "neglect"), _chance(data, "diagnosis_error"), bool(data.get("harmless", False)),
                  bool(data.get("waits", False)), bool(data.get("light", False)), data.get("player"), data.get("ebba"),
                  bool(data.get("walks", True)), bool(data.get("stocks", False)), data.get("lets_down"), data.get("seeds"),
                  data.get("scene"), data.get("about"), tuple((str(v), str(o)) for v, o in data.get("chooses", {}).items()),
                  data.get("stage"), data.get("pays"), bool(data.get("delays", False)), bool(data.get("explores", False)),
                  bool(data.get("lets_go", False)), bool(data.get("secures", False)), bool(data.get("promises", False)),
                  bool(data.get("coverage", False)), _chance(data, "misreads"), data.get("spends_from"),
                  bool(data.get("tends", False)))


def load_policies(path: Path = POLICIES_FILE) -> tuple[Policy, ...]:
    return tuple(_policy(p) for p in json.loads(path.read_text())["policies"])


def variants(world: World, policy: Policy) -> tuple[str | None, ...]:
    """The ending rows `policy` aims at, one run per row; `(None,)` for a policy that aims at none."""
    endings = world.content.endings
    if policy.aims_at is None or endings is None:
        return (None,)
    return tuple(e.id for e in endings.endings if e.kind == policy.aims_at)
