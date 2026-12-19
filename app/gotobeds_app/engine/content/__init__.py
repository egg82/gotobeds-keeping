"""The content format (docs/systems/content.md, "Content loader and checks"): villagers, ingredients, counter remedies, recipes,
lines, visits, scenes and the played days as data, parsed by pure functions into frozen values. Callers import from `gotobeds_app.engine`.

`content_from_data(data) -> Content` takes `{"villagers": [...], "ingredients": [...], "remedies": [...], "recipes": [...],
"lines": [...], "visits": [...], "scenes": [...], "days": {...}}` (exactly those keys, `CONTENT_KINDS`, plus optionally
`"rings": [...]`, `"rumours": [...]`, `"sourcing": [...]`, `"book": {...}` and `"grimoire": {...}`, each empty when
absent; the book's format is in `book.py`, the grimoire's in `parse_grimoire.py`), and `"assessor": {...}` and
`"saltcote": {...}`, `"figure": {...}`, `"idle": {...}`, `"customers": {...}` and `"endings": {...}`, each None when absent
(formats in `assessor.py`, `model_saltcote.py`, `figure.py`, `idle.py`, `customers.py` and `model_endings.py`), `"years_marks": {...}` and `"dressing": {...}`, None when absent (`years_marks.py`, `dressing.py`), `"shelves": {...}` and `"introductions": {...}`, empty when absent (formats in `shelves.py` and `introductions.py`), `"achievements": [...]`, empty when absent (`achievements.py`), and `"exits": {kind: [line id, ...]}`, the shared exits by
how a visit ended, None when absent (`parse_visits.py`). Each entry kind also has its own
parser, `<kind>_from_data(data, where="")`, which prefixes `where` to every error path. Every parser raises
`ContentFormatError(where, reason)` for the first fault, where `where` is the path to it (`visits[1].on_outcome.x.line`)
and `reason` one of:

- `missing_field`, `unknown_field`: a required key is absent, or a key not listed below is present, at any level.
- `bad_type`: wrong JSON type. Every string must be non-empty (an empty string is `bad_type`,
  except in an enum field, where it is `bad_value`); a bool is not an int.
- `bad_value`: right type, value not allowed: an enum outside its list, an int below its minimum, a list shorter than
  its minimum, an empty `on_outcome` or recipe `inputs`, played days not in strictly ascending `day` order (after
  `after` is resolved), a played day's `after.beat` that no earlier played day places, a recipe's `known_from.beat` that
  no played day places, two of an
  ask visit's `picks` naming one `outcome` (reported at `picks`).
- `duplicate_id`: an id repeated within villagers, ingredients, remedies, recipes, lines, visits, rings, rumours or sourcing, a scene id equal to a
  visit id or an earlier scene id (visits and scenes share one namespace, the beats), or a remedy id equal to an
  ingredient id (the shop's stock counts both by id), reported at the repeat's `id`.
- `conflicting_fields`: a line has both `text` and `spans`, reported at the line; a reply has both `hands_over` and
  `works`, reported at the reply; a played day has both `day` and `after`, reported at the played day. A line with
  neither is `missing_field` at `lines[i].text`, a played day with neither at `days.played[i].day`.

Every entry carries `source`: `"bible"` (taken from the story bible), `"design"` (decided by the design session, not in
the bible) or `"draft"` (written or proposed for the game, still to review).
Keys, with optional ones marked `?`:

```
villager:   {"id", "name", "role": "patron" | "regular" | "keeper", "portrait"?: sprite id, "arrival"?: [line id, ...] (at
             least 1; read before the first beat that brings them to the counter, unless that beat's first line
             `enters`), "source"}
ingredient: {"id", "name", "from": [supply, ...] (at least 1), "kept"?: bool (default false),
             "on_hand"?: int >= 0 (how many the shop holds on day one; default 0), "icon"?: sprite id,
             "tags"?: [grimoire tag id, ...] (at least 1; its properties, `standing/known.py`),
             "rare"?: int >= 1 (its place in the Assessor's weighing order, 1 first, ties in data order: the weighing writes it
             down when the shelves hold it; absent: not rare), "said"?: str (lower case, as a line says it mid-sentence:
             exactly when `rare`, else `missing_field` or `unknown_field` there), "source"}
  supply:   {"kind": "herb_bed"} | {"kind": "event", "event": calendar event id}
          | {"kind": "trade", "villager": id} | {"kind": "forage", "villager": id}
remedy:     {"id", "name", "on_hand"?: int >= 0 (how many the shop holds on day one; default 0), "icon"?: sprite id,
             "label"?: str (Ebba's label: what it treats and for whom),
             "noun"?: str (lower case, without the ingredient's name: "ointment"; a line naming whose remedy it is), "source"}
            a counter remedy: a trade's price, or what a diagnosis remedy's serve hands over
recipe:     {"id", "inputs": {ingredient id: int >= 1, ...} (at least 1), "hours": int >= 1 | [int >= 1, ...] (never rising), "makes": remedy id,
             "known_from": {"day": int >= 1, "slot": "morning" | "afternoon" | "night"} | {"beat": beat id}, "unchanged"?: line id,
             "author"?: "ebba" (default) | "you", "source"}   unchanged: the shop's line when an input is kept, so nothing is made;
            known_from by beat: the day and slot the played day placing that beat puts it in, so the recipe moves with the
            visit that owes it; resolved at parse, `Recipe.known_day` and `known_slot` are the result;
            hours: a list is the cost by times made, the last entry holding after that
sourcing:   {"id", "name", "from": supply ("herb_bed", "event" or "forage"), "hours": int >= 1,
             "brings": {ingredient id: int >= 1, ...} (at least 1), "wants"?: [remedy id, ...] (at least 1),
             "arrives_in_days"?: int >= 0 (default 0), "cap"?: int >= 1 (only where arrives_in_days is 0), "source"}
            a way of bringing stock in (`engine/supply/source.py`); wants: it takes one of the first the shop holds;
            arrives_in_days: what it brings reaches stock at that many days' dawn; cap: the most of each thing it brings
            the shop holds after it (`engine/supply/cap.py`)
line:       {"id", "speaker": villager id | "shop", "mood": "neutral" | "glad" | "worried" | "sheepish" | "cross",
             "source", "backdrop"?: "counter" | "window" | "front" | "step" (the picture a scene's page draws behind
             the line), "figures"?: [post, ...] (at least 1; a still figure at each, 1 to 7 on the window, 0, the back
             step, to 7 on the step, none on the counter or the front), "light"?: "dawn" | "four_am" | "dusk" | "lamp"
             (figures and light only with a backdrop), "names_weekday"?: [weekday, ...] (at least 1; the weekdays the
             text names as one particular day, never a habit; the pool check keeps the line off the days it can play on),
             "enters"?: bool (default false; the line brings its villager in: an arrival's narration, or a beat's first
             line, which a first meeting then plays in place of the arrival, `standing/met.py`),
             "act"?: str (the words of the button on the card before this line, in place of "Go on": the line is an
             ending's big act; never a scene's first line, `act_opens_scene`),
             and exactly one of "text": str | "spans": [span, ...] (at least 1)}
  span:     {"text", "points_at"?: [piece, ...] (at least 1), "cue"?: "yawn" | "door" | "back_door",
             "you"?: "address" | "subject" | "object" | "possessive"}   cue: a portrait beat ("yawn"), the shop door's
             bell ("door") or the back door's gust ("back_door") at this span; you: the
             span refers to the player, and says `text` until the player has earned their name ("address") or has a
             gender to say a pronoun for (`standing/you.py`)
  piece:    {"kind": "feature" | "condition" | "remedy", "id"}     an id in the visit's diagnosis case
visit:      {"id", "villager", "kind", "source", "leaves"?: {"served" | "owed" | "left" | "declined" | "traded" | "missed": line id}
            (at least 1; the line showing the visitor go, by how the visit ended), "aftermath"?: and "heavy"?: as a scene's, "outside"?: bool (default false; true: the
            villager stays outside the shop until the exit line, at its step or a door), ...}
  kind "diagnosis": + "case": case id, "request": [line id, ...] (at least 1),
                      "news"?: [{"line": line id, "when"?: when}, ...] (at least 1; said after the request: the first whose
                      "when" holds and that the save has not said, each once a save; `counter/news.py`),
                      "again"?: [line id, ...] (at least 1; an ordinary customer's return lines: one is said in place of
                      the first two request lines when the villager's case family has come before, the first not yet
                      said in the save; `counter/news.py`),
                      "again_signs"?: [line id, ...] (at least 1; said after "again" on a return, picked the same way,
                      each pointing at the same features as the second request line; `counter/news.py`),
                      "on_outcome": {remedy outcome id: {"meets": "real_problem" | "request" | "neither",
                                                         "line": line id, "hands_over"?: counter remedy id,
                                                         "promised"?: [line id, ...] (at least 1), "works"?: ring id,
                                                         "releases"?: releasing case id,
                                                         "lapses"?: ring id the visit hangs (beside no other owed work),
                                                         "forgets"?: forgetting case id,
                                                         "asker"?: villager id | "shop",
                                                         "lets_go"?: ring id, "credits"?: patron id,
                                                         "trust"?: int >= 3 (beside "real_problem" only),
                                                         "pays"?: {ingredient id: int >= 1, ...} (at least 1),
                                                         "terms"?: [term, ...] (at least 2)}}
                                    (at least 1 entry; hands_over: the serve leaves it owed, handed over later
                                    from stock, when `line` is said; works: the serve leaves it owed a threading of
                                    that ring at night, when `line` is said; releases: the serve leaves it owed
                                    that releasing at night, when `line` is said; forgets: the serve leaves it owed that
                                    forgetting at night, when `line` is said; promised: said in order at that serve; asker:
                                    who asked outright for that keeping, "shop" being the shopkeeper themself;
                                    lets_go: the visit's villager lets go of that keeping when the visit concludes
                                    (at the hand-over, beside hands_over, or as a forgetting burns, beside forgets; never beside other night
                                    work);
                                    credits: the patron whose trust the work moves when it concludes, in place of
                                    the visit's villager; trust: what the reply earns that patron, in place of the 2
                                    a real problem is worth (`standing/patrons.py`, `worth`);
                                    harms: true only, never beside "real_problem" (`unknown_field`): the outcome does
                                    the visitor harm (`counter/lapsing/pool_echo.py`, "harmed");
                                    pays: put in stock when the visit concludes with that outcome; terms: what may be
                                    asked in return for the night work it promises, ids distinct and exactly one of
                                    kind "nothing", else `bad_value` at `terms`),
  term:             {"id", "kind": "rarity" | "secret" | "nothing", "name": str (what the choice says), "line": line id
                     (the patron's answer), "brings"?: {ingredient id: int >= 1, ...} (exactly when "rarity"),
                     "trust"?: [band, ...] (at least 1; offered only while the paying patron's trust stands in one)}
                      "opening"?: [line id | {"line": line id, "when"?: as a scene's}, ...] (an entry with a `when` is said only
                                while it holds: `counter/news.py`; the same on `trade` and `ask`), "guided"?: bool (default false), "due_in_days"?: int >= 1,
                      "hangs"?: [ring id, ...] (at least 1; each goes on the back-room wall as the visit leaves
                                the counter), "when"?: as a scene's (the visit comes only while it holds)
  kind "trade":     + "opening": [line id, ...] (at least 1), "offers": [ingredient id, ...] (at least 1),
                      "wants": [remedy id, ...] (at least 1), "when"?: as a diagnosis's, "settles"?: bool (default
                      false; the trade is made as the visit goes, with no decision and no hours: the first of
                      `wants` the shop holds is taken, `offers` come in either way)
  kind "ask":       + "opening": [line id, ...] (at least 1; said before the picks, the asking not yet finished),
                      "picks": [{"outcome": id, "name": str, "lines": [line id, ...] (at least 1)}, ...] (at least
                               1; lines: said when it is chosen), "on_outcome": as a diagnosis's, keyed by pick
                               `outcome` (each promising a keeping or a releasing), "due_in_days": int >= 1, "hangs"?: as a diagnosis's, "when"?: as a
                               diagnosis's, "reaction"?: {outcome id: [scene or visit id, ...], ...} (the beats that carry
                               the reaction to an outcome no echo scene answers: `check_asker_echoes`)
scene:      {"id", "cast": [villager id, ...] (empty for a scene in the shop's voice alone), "lines": [line id, ...], "source",
             "when"?: {"beat": visit or scene id, "is": [beat state, ...] (at least 1)} (the scene comes only while
                      that beat stands in one of these: `When`), or {"trust": patron id, "is": [trust band, ...]
                      (at least 1)} (only while that patron's trust stands in one of these bands), or {"hold":
                      a key of `HOLD_BANDS`, "is": [band, ...] (at least 1)} (only while that reading of the marsh's hold
                      stands in one of these bands: `marsh/hold.py`), or {"asked": villager id, "is": ["never" |
                      "asked", ...]} (only while that villager has, or has not, asked for a keeping the shop
                      promised), or {"terms": patron id, "job"?: visit id, "is": ["rarity" | "secret" | "nothing",
                      ...]} (only while the last terms that patron was paid on, or with `job` the terms that visit of
                      theirs was paid on, are of one of these kinds; `job` on any other kind is `conflicting_fields`
                      at `.job`), or {"ending": ending id,
                      "is": [colouring, ...]} (only once that ending is reached, so coloured), or {"door": ending id,
                      "is": [patron id | "none", ...]} (only once that ending is reached with one of them at its
                      door), or {"fiction": one of `FICTIONS`, "is": [colouring, ...]} (only once the ending
                      reached carries that fiction, so coloured); exactly one of `beat`, `trust`, `hold`, `asked`,
                      `terms`, `ending`, `door` and `fiction`, else `conflicting_fields` at
                      `when`; or a list of these (at least 1), holding only while every one does, each reported at
                      `when[j]`,
             "guides_make"?: recipe id (the page guides making it while the scene is at the counter),
             "lets_go"?: ring id (every holder of it in `cast` lets go as the scene is seen),
             "leaves"?: line id (showing the cast go, said as the scene leaves the counter),
             "repeatable"?: bool (default false; true lets the scene come to the counter more than once in a day),
             "echo"?: bool (default false; true marks the scene as an echo of how an earlier visit ended; a day that places
                      only echoes is an anchor day),
             "wants"?: {"recipe": id, "event"?: calendar event id, "line", "come", "now", "later", "short", "let_go": line ids,
                      "decline": the label of the note's turn-down button} (a want put on the ledger as the scene is
                      seen: its note while the event's goods are to come, once they have, under that while the recipe
                      can be made now, while a slot refuses making, or while only the hours refuse it, and the end-of-slot sheet's line),
             "aftermath"?: line id in the shop's voice (a done slot that played the scene closes on it, no vignette drawn),
             "heavy"?: bool (default false; a heavy beat's slot closes on its `aftermath`, else a warm line, and the next
                      slot of the day on a warm line),
             "collects"?: counter remedy id (the cast comes for one: seen with one held, it is handed over and the result is
                      `"handed"`, else the scene is `"seen"`),
             "stops_by"?: bool (default false; true: the cast call at the shop with nothing to trade or ask, so the calendar
                      lists them and a forager among them can be asked, as at a visit; never with an empty cast),
             "outside"?: bool (default false; true: the cast stay outside the shop, at its step or a door, for the whole scene)}
ring:       {"id", "name", "subject" (the whole phrase a line names it by mid-sentence: "the ferryman's keeping"; nothing is added to it), "strip" (its short label with no article for the week strip: "Ferry"), "villager": id (the patron whose keeping it is), "kept": villager id | null (who the ring keeps, whose face it shows; null for someone with no portrait or a thing), "threading": ring threading case id, "due": "MM-DD" (the day
             it falls due each year; no 02-29), "holders": [villager id, ...] (at least 1; who can't let go of
             the kept thing as it is hung), "source"}
rumour:     {"id", "day": int >= 1 (the game day it is about), "line": line id (any villager may speak it),
             "icon"?: sprite id, "source"}   shown only while its day lies beyond the certain days, never as a promise
days:       {"played": [played day, ...], "unplaced": [unplaced, ...], "riding"?: [riding, ...]}
  played day: {"day": int >= 1 | "after": {"beat": beat id, "days": int >= 1} (exactly one of the two),
               "morning": [beat id, ...], "afternoon": [...], "night": [...], "ends_arc"?: bool
               (default false; true marks a day that closes an arc, whose skip ends on its line),
               "skip_line"?: line id (the shop's line the days skipped after this day end on),
               "customers"?: {"morning"?: int >= 1, "afternoon"?: int >= 1} (how many ordinary customers come in
               that slot, drawn from the `customers` pool), "customers_ask"?: "wrong" (the
               day's customers come only from pool visits with a reply that meets only the request), "quiet"?: bool
               (default false; true: no riding scene of any kind comes on the day, and the Assessor's news waits for
               the next played day that is not quiet), "echo_pair"?: bool (default false; true: the day carries an echo pair
               placed for the week cap, whose week the simulator holds to showing a mark), "event_hold"?: bool (default
               true; false: a calendar event's sourcing does not hold the afternoon while nothing is open), "source"}
               after: the day falls `days` after the day of the earlier played day (in data order) that places
               `beat`, so a patron's next visit moves with the last; resolved at parse, `PlayedDay.day` is the result
  unplaced:   {"beat": visit or scene id, "week": int >= 1, "source"}
  riding:     {"scene": scene id (rides along on a played day's morning, its own `when` saying when it comes),
               "villager"?: villager id (only on a played day that places a visit or scene of theirs)}
  `when` also reads the save as the day goes: {"returned": "today", "is": ["shown" | "none"]} (a return scene was shown),
               {"slept": "today" | "ever", "is": ["slept" | "awake"]} (this day's morning, or any morning so far, is slept through),
               {"made": "any" | recipe id, "is": ["made" | "unmade"]} (some recipe, or that one, has been made) and {"clue": shelf id,
               "is": ["seen" | "unseen"]} (that shelf's clue has been seen); a scene's only, never a visit's;
               {"lapsed": [visit id, ...] (at least 1), "is": [outcome id | "never", ...]} (one of those visits broke the
               promise of a reply named by its outcome, or, for "never", none broke one: `standing/lapsed.py`), never a visit's;
               {"record": "counter", "is": ["poor" | "mixed" | "kept", ...]} (the counter's record over the year) and
               {"record": "cause", "is": ["none" | "wrong" | "broken" | "both", ...]} (what made it poor:
               `standing/record.py`), never a visit's;
               {"rival_trade": trade visit id, "is": ["traded" | "untraded"]} (another trade that wants what it wants has been
               made, or none has: `standing/rival_trade.py`), a visit's too
```

A field only other visit kinds use is refused as `unknown_field`. A plain `text` line parses to one span pointing at
nothing, so `Line.spans` is always the line in order and `Line.text` joins it. `Visit.lines` lists opening, request,
each pick's lines, then each reply's line, promised lines and terms' lines, then the leaves' lines. A played day is a
day the story fills (docs/decisions/days.md, "Every played day is worth playing"); a day not listed is not placed yet,
never "passes". `unplaced` holds beats the story puts in a week (days `7 * (week - 1) + 1` to `7 * week`) but on no
known day. Ids are opaque: nothing reads meaning from them or from any text. The parsers check shape only; references
between kinds, and against the calendar and the cases, are checked by `gotobeds_app.content.check_content`.
"""

from .book import Book, LedgerEntry, Opening, Page, book_from_data
from .error import SOURCES, ContentFormatError
from .model_grimoire import YOURS, Concluded, Entry, Found, Grimoire, Learned, Made, Met, Paid, Shown, Tag, Used
from .parse_grimoire import grimoire_from_data
from .model_content import Content, read_when
from .kinds.called import called_name
from .model import DaylightForm, Line, News, Pick, Piece, Reply, Span, Term, Villager, Visit, When
from .model_days import Days, PlayedDay, Riding, Rumour, Scene, Unplaced, Want
from .model_stock import CounterRemedy, Ingredient, Recipe, Ring, Sourcing, Supply
from .assessor import Assessor, Sign, Stage, Unmet, assessor_from_data
from .model_saltcote import Child, Saltcote
from .model_endings import ENDING_KINDS, EndingType, Endings, Stand
from .parse_endings import endings_from_data
from .kinds.figure import Figure, figure_from_data
from .kinds.idle import Idle, Vignette, idle_from_data
from .kinds.customers import Customer, Customers, PoolEchoes, customers_from_data
from .kinds.introductions import AT_NEED, WHEN as INTRODUCED_WHEN, Introduction
from .kinds.achievements import EARNED_BY, Achievement, achievements_from_data
from .parse_saltcote import saltcote_from_data
from .parse import KINDS, OPTIONAL_KINDS, content_from_data
from .parse_rings import ring_from_data
from .parse_entries import (
    ingredient_from_data, line_from_data, recipe_from_data, remedy_from_data, rumour_from_data, sourcing_from_data,
    villager_from_data,
)
from .kinds.days_data import days_from_data
from .kinds.scene_data import scene_from_data
from .parse_visits import visit_from_data

__all__ = [
    "EARNED_BY", "Achievement", "achievements_from_data", "Assessor", "Sign", "Stage", "Unmet", "assessor_from_data", "Child", "Saltcote", "saltcote_from_data", "ENDING_KINDS", "EndingType", "Endings", "Stand", "endings_from_data", "Customer", "Customers", "PoolEchoes", "customers_from_data", "Figure", "figure_from_data", "Idle", "Vignette", "idle_from_data", "AT_NEED", "INTRODUCED_WHEN", "Introduction", "YOURS", "Concluded", "Entry", "Found", "Grimoire", "Learned", "Made", "Met", "Paid", "Shown", "Tag", "Used", "grimoire_from_data", "Book", "LedgerEntry", "Opening", "Page", "book_from_data", "KINDS", "OPTIONAL_KINDS", "SOURCES", "Content", "ContentFormatError", "CounterRemedy", "Days", "Ingredient", "Line", "Pick", "Piece",
    "PlayedDay", "Recipe", "Reply", "DaylightForm", "Riding", "Term", "Ring", "ring_from_data", "Rumour", "rumour_from_data", "Scene", "Sourcing", "sourcing_from_data", "Span", "Supply", "Unplaced", "Want", "Villager", "Visit", "News", "content_from_data", "days_from_data",
    "ingredient_from_data", "line_from_data", "recipe_from_data", "remedy_from_data", "scene_from_data",
    "villager_from_data", "visit_from_data", "When", "called_name", "read_when",
]
