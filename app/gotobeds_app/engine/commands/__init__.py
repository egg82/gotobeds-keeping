"""The player's commands (the Command pattern: a save is its seed plus the log of these). Each is a frozen value; the
stored form is a kind string and a JSON-shaped payload, so a log holds no engine types.

    Wait(hours)  ("wait", {"hours": n}): spend `n` hours watching the street or sitting by the fire; 1 <= n.
    EndSlot()    ("end_slot", {}): end this slot, leaving any hours unspent, and begin the next with its full hours.
    WaitFor(target)  ("wait_for", {"target": str}): give up the rest of today and pass days until the feast or event
                 with id `target` next begins; any string is a valid payload (`apply` refuses an unknown one).
    Next()       ("next", {}): let the beat at the counter go without acting on it (`counter/visits.py`).
    Decline(visit)  ("decline", {"visit": str}): turn down the offer at the counter or an open commission
                 (`counter/decline.py`).
    LetItGo(visit)  ("let_it_go", {"visit": str}): settle an open commission now as its lapse would, or end the stay of
                 a lapsed one (`counter/lapsing/let_it_go.py`).
    Serve(visit, condition, remedy)  ("serve", {"visit": str, "condition": str, "remedy": str}): commit a diagnosis
                 for the visit at the counter or an open commission: the case condition and remedy chosen.
    Trade(visit)  ("trade", {"visit": str}): take the trade the visitor at the counter offers.
    Make(recipe, aside)  ("make", {"recipe": str} or {"recipe": str, "aside": str}): make a known remedy at the front
                 counter from stock (`make.py`), setting it aside for the owed commission `aside` names, if any.
    SetAside(visit)  ("set_aside", {"visit": str}): set one of the remedy an owed commission is owed aside for it from
                 stock (`counter/aside.py`).
    MoveAside(visit, source)  ("move_aside", {"visit": str, "source": str}): re-point the unit set aside for the owed
                 commission `source` to the owed commission `visit`, which owes the same remedy and holds none
                 (`counter/aside.py`).
    HandOver(visit)  ("hand_over", {"visit": str}): hand an owed commission its remedy (`counter/visits.py`). Never sent
                 by the page: the villager's return commits it (`counter/aside.py`); kept so logs that hold it replay.
    Name(name, gender, introduce)  ("name", {"name": str, "gender": str} or with "introduce": bool): the player's own
                 name and gender, the save's first command (`standing/you.py`), and whether the shop is introduced
                 (`counter/introduce.py`); a log from before introductions has no "introduce" (None): its switch reads on
                 with the bar's controls already introduced.
    Thread(visit, charms)  ("thread", {"visit": str, "charms": [str, ...]}): thread the ring a commission owes at night,
                 `charms[i]` at place i, and tie it off (`back_room/night.py`).
    Renew(ring)  ("renew", {"ring": str}): renew a slack ring on the back-room wall at night, one tap with no threading
                 (`back_room/renewal.py`).
    Choose(visit, pick)  ("choose", {"visit": str, "pick": str}): take one of the picks the ask visit at the counter
                 offers, by its `outcome` id (`counter/ask.py`).
    Source(sourcing, pays)  ("source", {"sourcing": str, "pays"?: str}): bring stock in by the afternoon's sourcing
                 with that id, paid with `pays` when given (`supply/source.py`).
    Unthread(visit, charms)  ("unthread", {"visit": str, "charms": [str, ...]}): release the keeping a commission owes
                 at night, taking `charms` off in that order, and unthread it (`back_room/release.py`); no charms, on a
                 releasing that plays in one tap (`ReleaseWork.one_tap`), take off its one winning set.
    CallBack(visit, layers)  ("call_back", {"visit": str, "layers": [str, ...]}): call back what a commission owes at
                 night, sealing a bottle of `layers`, bottom first (`back_room/call.py`).
    Daylight(visit, plan)  ("daylight", {"visit": str, "plan": [str, ...]}): perform the daylight form the ask visit at
                 the counter's pick names, at the counter, by `plan` (a bottle's layers, bottom first)
                 (`counter/daylight.py`). A log from before the form was a field holds it as `("bottle", {"visit", "layers"})`,
                 which `from_wire` still reads.
    Terms(visit, term)  ("terms", {"visit": str, "term": str}): take a term for the night job `visit` while its terms are
                 asked (`counter/ask.py`).
    StayUp()     ("stay_up", {}): stay up the night for another night's hours, paid by tomorrow's morning
                 (`back_room/stay_up.py`).
    Burn(visit, light, wet, cut)  ("burn", {"visit": str, "light": str, "wet": str | null, "cut": str | null}): burn the
                 bundle a commission owes at night, lit at `light`, with `wet` wetted and `cut` cut (null: none)
                 (`back_room/forgetting.py`).
    FindClue(shelf)  ("find_clue", {"shelf": str}): see the clue of the arranging shelf `shelf` once it is in order; it
                 takes no time (`counter/clue.py`).
    Introduce(intro)  ("introduce", {"intro": str}): the introduction step `intro` is done or skipped; it takes no time
                 (`counter/introduce.py`).
    IntroduceShop(on)  ("introduce_shop", {"on": bool}): turn the "Introduce the shop" switch on or off; no time.
Payload strings may be any string; `apply` refuses ids it does not know.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Wait:
    hours: int


@dataclass(frozen=True)
class EndSlot:
    pass


@dataclass(frozen=True)
class WaitFor:
    target: str


@dataclass(frozen=True)
class Next:
    pass


@dataclass(frozen=True)
class Decline:
    visit: str


@dataclass(frozen=True)
class Serve:
    visit: str
    condition: str
    remedy: str


@dataclass(frozen=True)
class Trade:
    visit: str


@dataclass(frozen=True)
class Make:
    recipe: str
    aside: str | None = None


@dataclass(frozen=True)
class SetAside:
    visit: str


@dataclass(frozen=True)
class MoveAside:
    visit: str
    source: str


@dataclass(frozen=True)
class HandOver:
    visit: str


@dataclass(frozen=True)
class Thread:
    visit: str
    charms: tuple[str, ...]


@dataclass(frozen=True)
class LetItGo:
    visit: str


@dataclass(frozen=True)
class Renew:
    ring: str


@dataclass(frozen=True)
class Name:
    name: str
    gender: str
    introduce: bool | None = None


@dataclass(frozen=True)
class Choose:
    visit: str
    pick: str


@dataclass(frozen=True)
class Source:
    sourcing: str
    pays: str | None = None
    """Which of the sourcing's `wants` it is paid with; None: the first the shop holds."""


@dataclass(frozen=True)
class Unthread:
    visit: str
    charms: tuple[str, ...]


@dataclass(frozen=True)
class CallBack:
    visit: str
    layers: tuple[str, ...]


@dataclass(frozen=True)
class Daylight:
    visit: str
    plan: tuple[str, ...]


@dataclass(frozen=True)
class StayUp:
    pass


@dataclass(frozen=True)
class Burn:
    visit: str
    light: str
    wet: str | None
    cut: str | None


@dataclass(frozen=True)
class Terms:
    visit: str
    term: str


@dataclass(frozen=True)
class FindClue:
    shelf: str


@dataclass(frozen=True)
class Introduce:
    intro: str


@dataclass(frozen=True)
class IntroduceShop:
    on: bool


type Command = (Wait | EndSlot | WaitFor | Next | Decline | LetItGo | Serve | Trade | Make | SetAside | MoveAside | HandOver | Thread | Renew | Name | Choose | Source
                | Unthread | StayUp | Terms | CallBack | Daylight | Burn | FindClue | Introduce | IntroduceShop)
type Payload = dict[str, object]
