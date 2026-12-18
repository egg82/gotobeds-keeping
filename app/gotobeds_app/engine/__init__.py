"""The engine (docs/systems/engine.md, "The engine"): pure Python, stdlib only, no clock and no I/O. A save's seed, its command
log and the calendar give its state, so any save replays exactly (docs/decisions/days.md, "The game is deterministic;
chance decides flavour only" and "Time is spent, never raced"). Callers import from `gotobeds_app.engine`, never its
modules.

# The calendar

`Calendar`, built by `calendar_from_data(data)`, is passed to `new_game`, `apply` and `replay` explicitly (`calendar.py`).

# Commands and rules

- `new_game(seed, calendar) -> State`: day 1, the morning slot, with its hours (`SLOT_HOURS`), or 0 if the calendar
  closes that slot; with content, the first slot from there with something in it (`passing/empty.py`).
- `apply(state, command, calendar) -> State`: the state after one command, its `turn` one higher, or `Refused` with a
  reason code; a refused command leaves nothing changed (states are immutable values).
- Slots: morning, afternoon, night, then the next day's morning. Entering a slot gives it its full hours, except a slot
  the calendar closes on that day, which has 0.
- `Wait(hours)` spends `hours` of the slot and nothing else; refused, in order: `bad_hours` (< 1), `slot_closed`, `not_enough_hours`.
- `EndSlot()` moves to the next slot and is never refused, closed slot or not: a closed slot offers nothing and is
  passed by it. Ending a night with nothing open may also skip to the next played day's morning (`skip.py`), and with
  content every empty slot after the one entered passes on its own, up to the last played day (`passing/empty.py`); from a
  done slot it counts the draws of its closing vignette (`counter/idle.py`).
- `WaitFor(target)` gives up the rest of the current day, whatever the slot (a closed one too, and with hours left
  or not), and passes days until `target` (the id of a feast or event) next begins: the first day after today on
  which it holds and did not hold the day before. The new day is that day, its morning slot entered as above; from a morning whose afternoon accepts one of `target`'s sourcings, today's afternoon instead (`wait.py`).
  Refusal codes, in order: `unknown_target` (no feast or event has the id), `no_such_day` (it does not begin within the
  next 400 days), then `past_the_walk` (the last years are paid and it begins on the walk's day or after), then `played_day_between` (`counter/visits.py`), then `lands_empty` (the arrival morning would pass
  on its own: `wait.py`), then `no_sourcing_on_arrival` (the carter's: none of his sourcings would be accepted that afternoon).
  Nothing but the day, slot, hours and turn changes, except what `counter/visits.py` adds: today's beats let go and commissions past due resolved (`beat`, `ledger`, `results`).
- `preview_wait(state, calendar, target) -> WaitPreview` says what `WaitFor(target)` would do, with the same refusal codes
  (`played_day_between` included) and without changing anything. `days` holds the `DayFacts` of every day that passes: today through the day before the
  arrival (in order, each day once; empty only for a wait to this afternoon). `arrives` is the `DayFacts` of the arrival day, `slot` the slot it lands on, `target` the id asked
  for, and `due` what falls due on `days` (a tuple of `Due(day, kind, ref)`, the commissions falling due, those today's let-go beats open included: `counter/visits.py`, and the rings giving way: `back_room/wall.py`).
  Invariant: when `apply(state, WaitFor(t), calendar)` succeeds, `preview_wait(state, calendar, t)` succeeds, the
  resulting state's day is `arrives.day`, `days` are exactly the days from `state.day` up to it, and the result is
  `state` with that day's `slot` entered and `turn` + 1 (plus the `beat`, `ledger` and `results` changes `counter/visits.py`
  gives; with no content they never change). When `apply` refuses, `preview_wait` refuses with the same code.
- `preview_end_slot(state, world) -> EndSlotPreview` says what `EndSlot()` would do and changes nothing (`end_slot.py`):
  `ahead` is every beat still ahead in the slot as an `Ahead(beat, kind, effect, due)` (a diagnosis visit with a
  deadline opens a commission due on `due`; any other visit leaves; a scene goes unseen), `hours_unspent` the hours
  left, `next_slot` and `arrives` (the `DayFacts` of the day entered), and `lapses` (after the night only) the `Due`s
  of the commissions that resolve to `"none"` as each day turns on the way; when days pass without play, `skipped` (their
  `DayFacts`) and, after an arc's end, `skip_line` (the shop's line id); `passing` the line ids for what goes unseen as they pass (Ebba at the back
  step, `marsh/figure.py`; `WaitPreview.passing` too). `apply` of `EndSlot` commits the state it previews (`end_slot.run_end_slot`).
- `waitable(state, world) -> tuple[Waitable, ...]` lists every feast, then every event, as `Waitable(id, name, kind,
  preview, refused)`: its `preview_wait` when `WaitFor(id)` would be accepted, else the refusal code.
- `Introduce(intro)` marks an introduction step done and `IntroduceShop(on)` turns the save's switch; neither spends
  time or gates another command. `introduction_step(state, world)` is the step now and `greyed(state, world)` the bar's
  controls still to introduce (`counter/introduce.py`); `tidy_step` is the shelves' step for the first tidy tap, from day one.
- `Refused` is an exception with a `reason` attribute holding the code; `apply`, `replay`, `preview_wait` and `from_wire` raise it.
- `replay(seed, commands, calendar, start=None) -> State`: `new_game` (or `start`, the state the log's earlier commands gave) then `apply` of each, in order; `Refused` if any is refused. `state_to_wire(state)` is a state as JSON-shaped data, a save's snapshot, and `state_from_wire` reads it back exactly (`state.py`). `state_from_stored(format, data)` reads a checkpoint
  stored at an older `FORMAT`, through the upgrade chain (`stored/upgrades.py`), or raises `Unreadable` naming the cause.
- `to_wire(command) -> (kind, payload)` and `from_wire(kind, payload) -> Command`: the stored form (a kind string and a
  JSON-shaped dict): `("wait", {"hours": int})`, `("end_slot", {})`, `("wait_for", {"target": str})`. `from_wire`
  raises `Refused("unknown_command")` or `Refused("bad_payload")` (missing, extra or mistyped fields; a bool is not an
  int); `from_wire(*to_wire(c)) == c` for every command, including ones `apply` would refuse (a `Wait(0)`, a
  `WaitFor("nobody")`).
- `draw(state, stream, items) -> (item, State)`: the next item from a seeded shuffle bag (`chance.py`); `nth(seed, stream, n, items)`, the item after `n` draws for a stream whose count content fixes. `blocked_wait(state, world)`: the counter's `Waitable` (`supply/blocked.py`).

# Content

Villagers, ingredients, counter remedies, recipes, lines, visits, scenes and the played days are immutable values built by `content_from_data`
(format, `ContentFormatError(where, reason)` and every key: `content/__init__.py`).

# The world, and visits

`new_game`, `apply`, `replay` and `preview_wait` take a `World(calendar, content, cases)` (`world.py`; a case is a
`Diagnosis`, which `gotobeds_app.content` builds) where the sections above say `calendar`; `World(calendar)` has no content (`NO_CONTENT`), so no slot holds a beat and every rule
above holds unchanged. With content, the played days' visits and scenes come to the counter one at a time, and the
commands `Next`, `Decline` (`counter/decline.py`), `Serve` and `Trade` act on them; their rules, refusal codes, the ledger of open commissions and the
deadlines are in `counter/visits.py`. A guided First's visit at the counter refuses `Decline` of it, `Next`, `EndSlot`, `Wait` and `WaitFor` with `GUIDED_OPEN` (`counter/guided/__init__.py`). `counter(state, world)` is the beat at the counter (`counter/order.py`). A visit or scene whose `when`
does not hold does not come; `standing(state, beat)` is where a beat stands and `when_of(world, beat)` its `when`,
`read_of(world, beat)` the `when` it reads, a base scene's with the states its variants leave (`passing/beat_state.py`). `State` also carries `beat`, `ledger`
(of `Open(visit, due)`) and `results` (`state.py`); `new_game` starts them at 0 and empty. Wire forms:
`("next", {})`, `("decline", {"visit": str})`, `("serve", {"visit": str, "condition": str, "remedy": str})`, `("trade", {"visit": str})`, with
`from_wire` refusing them as it refuses the others.

# Stock, and making

`State.stock` is what the shop holds, ingredients and counter remedies counted by id (`stock.py`); `new_game` starts
it at every one's `on_hand`, and `state.held(id)` reads it. A trade pays from it and adds what is offered; a serve
whose outcome names `hands_over` leaves the visit owed on the ledger (`Open.owes`, `Open.outcome`); `SetAside(visit)`, or `Make(recipe, aside)`, sets one aside for it (`MoveAside(visit, source)` re-points one from another promise for the same remedy), and
its villager calls back for it at the next front-room slot (`counter/aside.py`; `calls_back(state, world, visit)`, `owed(state, visit)`). `HandOver(visit)` is kept for logs that hold it.
`Make(recipe)` turns inputs into a remedy, except that a kept input stops it (`make.py`; `stopped(world, recipe)`,
`makeable(state, world)`; `refused_for_hours(state, world, recipe)` when only the hours stand in the way, `stood_down` when only the hours or
the stock do, and `short_of(state, inputs)` what the stock lacks, of (id, count) inputs `counted(ids)` makes from a list of ids). A recipe's `hours` fall with the times it was made (`State.made`; `hours_now(state, recipe)`), so what the
page shows is what `Make` costs now. Wire forms: `("make", {"recipe": str[, "aside": str]})`, `("set_aside", {"visit": str})`, `("hand_over", {"visit": str})`.

# The back room, costs and trust

Content `rings` are keepings in place; a visit's `hangs` puts them on the wall (`State.wall`, of `Hung(ring, due,
holders)`), and a renewal moves a due ring on a year (`back_room/wall.py`; `is_due(state, hung)`; `hanging(state, world, ring)` is a ring as it hangs, or as a visit would hang it today). A ring left slack
past `holds_through(hung)` gives way as a day begins, and one whose last holder lets go (a concluding reply's `lets_go`)
is released; `State.released` records both. `Renew(ring)` renews a slack ring at night in one tap (`back_room/renewal.py`;
`renewals(state, world)` lists them with price and refusal). A serve whose reply names `works` leaves the visit owed a
threading of that ring (`Open.works`); `Thread(visit, charms)` does it at night, playing the ring's case as the world's
`Keeping` (`back_room/night.py`; `night_work(state, world)` lists what is owed, with its price and refusal). Each
keeping or calling back paid costs `keeping_price(state)` years, and a threading tied with its side effect one more;
`years_spent(state, world)` and `walk_day(state, world)`, the dawn after the working that reaches `YEARS_LIMIT` (the walk
into the marsh, an ending), read `State.workings` and the side outcomes on `State.results` (`standing/costs.py`). Each patron's trust (`State.trust`, `trust(state, villager)`) moves when their visit concludes or
a promise to them lapses, never falling below `BOND` once it has reached it; `band(state, villager)` is the band of
`BANDS` it stands in, which a `when` can key on (`standing/patrons.py`). Wire forms: `("thread", {"visit": str,
"charms": [str, ...]})`, `("renew", {"ring": str})`.

# Releasing

A serve whose reply names `releases` leaves the visit owed a releasing of that unthreading case (`Open.releases`);
`Unthread(visit, charms)` does it at night, playing the case as the world's `Release` (`back_room/release.py`;
`release_work(state, world)` lists what is owed, with the morning it sleeps through and the beats that come later). A
releasing costs the next morning: `State.slept` records it, `State.asleep(day, slot)` reads it, and
`is_shut(state, world, day, slot)` is whether any slot is open to the player, calendar and sleep together
(`slots.py`). A slept-through morning passes on its own and its beats come in the afternoon (`counter/order.py`);
`mornings_slept(state)` counts the sleep paid (`standing/costs.py`). A releasing that leaves nothing held takes the ring
off the wall, recorded `"released"`. `board_shown(state, world)` is whether a done one opened on its board (`back_room/release.py`). Wire form: `("unthread", {"visit": str, "charms": [str, ...]})`.

A serve whose reply names `calls` leaves the visit owed a calling back (`Open.calls`); `CallBack(visit, layers)` seals
its bottle at night through the world's `Calling`, at `keeping_price` years, hanging the case's ring with no due date
(`Hung.called`; `back_room/call.py`, `call_work(state, world)`). Wire form: `("call_back", {"visit": str, "layers": [...]})`.
An ask pick whose reply names a `daylight` form (`DaylightForm(kind, case)`) performs it at the counter instead:
`Daylight(visit, plan)` does it there for the serve hour, with no ring, years or night (`counter/daylight.py`,
`daylight_pick`; `binds_of(world, reply)` the herb-bed plants taking a reply on spends; `FORMS` holds each kind's rules: a bottle's `Calling.seal`, a knot's `World.knots`, a smoke's `World.smokes`: a bundle bound for the household to light, plan = herb to light, herb to wet and tie to cut, each "" for none). Its slot draws a
customer fewer (`wanted`). Wire form: `("daylight", {"visit": str, "plan": [...]})`; a log from before holds `("bottle", {"visit": str, "layers": [...]})`, which
`from_wire` reads as the same command.

# Staying up and forgetting

`StayUp()` at night buys another night's hours and costs tomorrow's morning, slept through as a releasing's is
(`back_room/stay_up.py`; `stay_up_offer(state, world)` is what the page shows before the player chooses). Wire form:
`("stay_up", {})`. A stay-up and a releasing exclude each other: the second is refused `already_asleep`. A reply's
`forgets` leaves the visit owed a forgetting (`Open.forgets`), burnt at night by `Burn(visit, light, wet, cut)` through
the world's `Forgetting` (`back_room/forgetting.py`, `forget_work`), each herb burnt a recipe on `State.forgotten`
(`standing/costs.py`: `forget`, `memories_at_stake`). Wire form: `("burn", {"visit", "light", "wet", "cut"})`.

# The player's name

`Name(name, gender)`, the save's first command, sets `State.name` and `State.gender` (`standing/you.py`: its refusals
`not_at_start`, `bad_name` (carrying `allows`, what a name may hold besides letters, for the page to name), `bad_gender`). A reply that concludes by handing over a remedy whose recipe has author `"you"` sets `State.earned_name`; `said(state,
span)` is what a line's span says for this player. Wire form: `("name", {"name": str, "gender": str})`.

# Asking for a keeping

An ask visit stops before its patron finishes asking for a keeping; `Choose(visit, pick)` takes one of its picks and
leaves it owed that ring's threading as a serve would (`counter/ask.py`). Whoever a promised keeping's reply names as `asker`
is recorded on `State.asked`, and `never_asked(state, villager)` reads it (`standing/patrons.py`). Wire form:
`("choose", {"visit": str, "pick": str})`.

# Terms

Night work whose promising reply has `terms` asks them as it is promised: `Terms(visit, term)` takes one, a rarity, a
secret or nothing, and ending the asking untaken takes nothing (`counter/terms.py`). `terms_offered(state, world,
entry)` is what may be taken now, `asking_terms(state, visit)` the commission asking them, `term_taken(state, world,
visit)` what a job closed on (`State.terms`), and `last_kind` what a `when` on `terms` reads (one with a `job` reads
that visit's paid terms instead). The term is paid when the work concludes. Wire form: `("terms", {"visit": str, "term": str})`.

# The supply schedule

`schedule(state, world) -> Schedule` is the week from today: today and the `CERTAIN_DAYS` after it as `SupplyDay`s
(each `Arrival` from a calendar event or a placed trade visit, and who is expected), then the later days as `RumourDay`s
(the content's `rumours` placed on them, and who is expected), never with arrivals. `arrivals_on`, `arrivals_for`, `offered`,
`expected_on` and `short_between` (a remedy's recipe inputs with no offering between two days) are the rules it is built
from (`supply/schedule.py`); `unsourced_between` asks the same with one sourcing a day (`supply/guarantee.py`).

# Sourcing

`Source(sourcing)` brings stock in by one of the content's `sourcing` entries: in the afternoon on a day its supply
comes, or while its forager's visit is at the counter, for its stated hours, paid in kind with one of its `wants`
(`supply/source.py`: its refusals, `offers(state, world)` with each one's price and refusal, `sourceable(state,
world)`, `stops`, which keeps a slot from passing, and `feeds_owed`, which lets the herb bed keep one for work owed; the
herb bed is tended once a week, `supply/bed.py`). What a forager brings is `State.coming` until it arrives at dawn, `arrives_in_days` later; the schedule shows it on that day (`coming_on`). Wire form: `("source", {"sourcing": str})`.

# The grimoire

The content's `grimoire` holds the tags ingredients carry and the entries written about ingredients and villagers
(`content/parse_grimoire.py`). After the new game and every command, each entry whose `learned` holds is written onto
`State.learned` with the day, once and for good; `Make` records each ingredient it uses up on `State.used` and each
recipe it is committed for on `State.tried`; `FindClue(shelf)` a shelf's clue on `State.clues` (`counter/clue.py`); and
`tags_known(state, ingredient)` says whether its tags are known (`standing/known.py`). A way's page is the entries about a
patron's way (`way_patrons`, `pieces`); `progress` counts its pieces written, `way_state` reads `WAY_STATES`, and `reach(state, world,
patron) -> Reach | None` says whether it is finished, can still be, and its last chance (`standing/ways.py`), naming only a visit `on_calendar`.
Ebba's list (`standing/blank_list.py`): `list_names(state, world) -> tuple[ListName, ...]` the names written on it, one per patron
in the order written, each by the grimoire entry `about` that patron's line written first; `list_lines(world)` its lines, the
shopkeeper's last; `yours_written(state, world)` the day that last line was written, or None. `earned(state, world)` is the ids of the shelf's jars the save has earned (`standing/achievements.py`).

# The marsh's hold

Derived from the save, never stored (`marsh/hold.py`). `chalk(state, world) -> Chalk | None` is the water mark: the
last `SHOWN` readings (`readings(state, world)` is every one up to the day) chalked on the church door (`Reading(day, inches, stuck, named)`, `named` when the workings alone would have stuck it but a name written that week moved it) and `weeks_stuck`; a reading is stuck
when the week before it held more workings than releasings and no name was written on Ebba's list, and the calendar's `water` (`Water`, `water.py`) says on
which event's days the post is read and how far a moving mark moves. `sticks_next(state, world, working)` previews
whether one more working (1) or releasing (-1) tonight leaves the next reading stuck. `flips_next` whether it turns a reading that would stand still to one that moves. `spread(state)` is the rings on
the wall. A `when` on `hold` keys on `hold_band(state, world, reading)`, a band of `HOLD_BANDS`; the kind also reads named marsh facts such as the Saltcote count.
`saltcote_count(state, world)` is how many Saltcote children stand in the shallows, `children_standing` which listed
ones, and `saltcote_counted` the count once Cobb has taken it (`marsh/saltcote.py`). `post_on(state, day)` is the post
the workings bring Ebba's figure to, `stands_at(state, world, day)` where a fixed ending's figure of hers moves her (None off the causeway), `shopkeeper_at(state, world, day)` where its figure of the shopkeeper stands, and `seen_posts(state, world)` the posts the window shows a figure at now (`marsh/figure.py`).

# Endings
`ending(state, world) -> Reached | None` is the ending reached and its colouring (`endings/pick.py`), from the content's
ending day on; a `when` on `ending` keys on `ending_state`, one on `door` on `door_state` (`NO_DOOR` when nobody stands there), one on `fiction` on `fiction_state`, one on `fate` on `endings/fixed.py`'s `fate_holds`; `colours_of` and `payments`: `endings/colour.py`; `has_scenes(content, ending)` whether an ending has any scene to play (`endings/after.py`), which an ending without them answers with its `card` on the ending day, and `about_ending(world, beat, ending)` whether a beat is one of them. `day_facts` and `is_shut` read the calendar with its closures keyed to the save's fixed ending; `years_ahead` counts how many game years after the save's today a day falls.
"""

from .calendar import Calendar, DayFacts, Event, Feast, Mark
from .calendar_parse import CalendarFormatError, calendar_from_data
from .chance import draw, nth
from .commands import (
    Burn, CallBack, Choose, Command, Daylight, Decline, EndSlot, FindClue, HandOver, Introduce, IntroduceShop, LetItGo, Make, Name, Next, MoveAside, Renew, Serve, SetAside, Source, StayUp, Terms, Thread, Trade,
    Unthread, Wait, WaitFor)
from .beat import KINDS as BEAT_KINDS, beat_kind
from .commands.wire import from_wire, to_wire
from .content import KINDS as CONTENT_KINDS, OPTIONAL_KINDS as OPTIONAL_CONTENT_KINDS, EARNED_BY, Achievement, Assessor, Book, Child, Customer, Customers, Figure, Idle, INTRODUCED_WHEN, Introduction, LedgerEntry, Vignette, Opening, Page, Saltcote, Sign, Stage, Unmet, book_from_data, ENDING_KINDS, EndingType, Endings, endings_from_data, YOURS, Concluded, Entry, Found, Grimoire, Learned, Made, Met, Paid, Shown, Tag, Term, Used, grimoire_from_data
from .content import (
    SOURCES, Content, ContentFormatError, read_when, called_name, CounterRemedy, DaylightForm, Days, Ingredient, Line, Pick, Piece, PlayedDay, Recipe, Reply, Riding, Ring, Rumour,
    Scene, Sourcing, Span, Supply, Unplaced, Villager, Visit, News, When, content_from_data, days_from_data,
    ingredient_from_data, line_from_data, recipe_from_data, remedy_from_data, ring_from_data, rumour_from_data, scene_from_data, villager_from_data, visit_from_data,
)
from .supply.schedule import (
    CERTAIN_DAYS, WEEK_DAYS, Arrival, RumourDay, Schedule, SupplyDay, arrivals_for, arrivals_on, coming_on, expected_on, offered, recipe_for,
    schedule, short_between,
)
from .supply.guarantee import unsourced, unsourced_between
from .supply.lots import cart_days, lots_on, on_cart
from .supply.source import SOURCING_SLOT, Offer, feeds_owed, offers, sourceable
from .back_room.night import NIGHT_WORK_HOURS, NightWork, NIGHT_TAKERS, NightTaker, morning_spent_by, night_taken_by, night_work
from .back_room.call import CallWork, call_work, stay_left_with_you, stay_ring, stayed, stays_until
from .back_room.release import ReleaseWork, board_shown, release_work
from .back_room.forgetting import ForgetWork, forget_work
from .back_room.renewal import Renewal, in_week, night_renewals, renewals
from .back_room.stay_up import StayUpOffer, stay_up_offer
from .back_room.wall import RING_STATES, SLACK_DAYS, hanging, holds_through, is_due, ring_state
from .standing.costs import first_working, SIDE_YEARS, WORKING_KINDS, YEARS_LIMIT, SLEEP_BANDS, forget, keeping_price, keepings_paid, memories_at_stake, memories_spent, memory_at_stake, mornings_slept, sleep_band, years_band, years_crossed, YEARS_BANDS, takes_last_years, walk_day, years_spent, years_more, years_after_next, room_after_next, room_shown, ROOM_SHOWN, YEARS_LEFT, at_edge
from .standing.patrons import ASKED_STATES, BANDS, BOND, BROKEN_PROMISE, TRUST_FOR, asking, band, never_asked, trust, worth
from .standing.you import GENDERS, NAME_MAX, said
from .standing.met import arriving, met, shown
from .standing.known import tags_known
from .standing.pages import WAY_STATES, finishing_piece, pieces, progress, way_patrons, way_state
from .standing.ways import Reach, on_calendar, reach
from .standing.blank_list import ListName, full_name_of, list_lines, list_names, yours_written
from .standing.achievements import earned
from .marsh.hold import HOLD_BANDS, SHOWN, Chalk, Reading, chalk, flips_next, hold_band, next_reading, readings, spread, sticks_next
from .marsh.assessor import (Call, Upcoming, book_back, by_heart, calls, eve_of, last_call, level_now, next_call, scene_lines, sealed_nights,
                              sealed_until, stage_now, warns_of)
from .marsh.saltcote import children_standing, saltcote_count, saltcote_counted
from .endings.pick import NO_DOOR, UNREACHED, Reached, door_state, ending, ending_state, fiction_state, fix
from .endings.after import GAME_OVER, about_ending, frozen, has_scenes, scene_step
from .endings.close import card_line, chosen as close_chosen, close_scenes, last_slot, over
from .endings.colour import COST_COLOURS, COSTS, LIGHT_MOST, SHOP_COLOURS, colours_of, heavier, payments
from .marsh.figure import BACK_STEP, FAR_POST, WORKINGS_TO_POST, post_on, seen_posts, shopkeeper_at, stands_at
from .water import Water
from .passing.beat_state import CALENDAR_STATES, CLUE_STATES, MADE_STATES, RETURNED_STATES, SAID_STATES, SLEPT_STATES, holds, read_of, standing, when_of
from .make import COUNTER_SLOTS, hours_now, known_recipes, make, makeable, refused_for_hours, short_of, stood_down, stopped
from .stock import counted
from .day import SLOT_HOURS, Slot
from .moon import Moon
from .play import Refused, apply, new_game, replay
from .state import Coming, Hung, Open, State, state_from_wire, state_to_wire
from .stored.upgrades import FORMAT, Unreadable, state_from_stored
from .counter.order import counter, slot_beats
from .counter.news import news_line, request_lines
from .counter.customers import SERVE_HOURS, after_day, asks_wrong, away_on, coming, holding, is_customer, off_on, placed_day, places_form, serve_hours, wanted
from .counter.visits import TRADE_HOURS, due_of, night_fits, night_open, owe, owed, settle_trade
from .counter.aside import calls_back, move_source
from .counter.terms import TERM_KINDS, last_kind, asking as asking_terms, offered as terms_offered, taken as term_taken
from .counter.clue import seen as clue_seen
from .counter.idle import closing, closing_line, slot_done
from .counter.introduce import greyed, step as introduction_step, tidy as tidy_step
from .supply.blocked import blocked_wait
from .counter.decline import DECLINED, is_offer
from .counter.guided import GUIDED_OPEN, guided_open
from .counter.daylight import FORMS, binds_of, daylight_pick, first_daylight
from .slots import day_facts, enter, is_shut, spend, years_ahead
from .world import MISS, NO_CONTENT, Called, Calling, Daylit, Diagnosis, Forgetting, Forgotten, Keeping, LetOut, Misread, Release, Released, World
from .end_slot import Ahead, EndSlotPreview, Stay, Waitable, WeekDay, preview_end_slot, waitable, week
from .skip import ChapterSkip
from .wait import Due, WaitPreview, preview_wait

__all__ = [
    "Ahead", "EndSlotPreview", "Waitable", "WeekDay", "week", "preview_end_slot", "waitable", "CONTENT_KINDS", "Diagnosis", "Misread", "NO_CONTENT", "SLOT_HOURS", "TRADE_HOURS", "settle_trade", "Next", "beat_kind", "BEAT_KINDS", "Open", "Serve", "Trade", "World", "counter", "Calendar", "CalendarFormatError", "Command", "SOURCES", "Content", "ContentFormatError", "CounterRemedy", "DayFacts",
    "Days", "Due", "Stay", "EndSlot", "FindClue", "clue_seen", "Event", "Feast", "Ingredient", "Line", "Mark", "Moon", "Piece", "PlayedDay", "Refused", "Reply", "Riding",
    "Scene", "Slot", "Span", "State", "state_from_wire", "state_to_wire", "FORMAT", "Unreadable", "state_from_stored", "Supply", "Unplaced", "Villager", "called_name", "Visit", "News", "request_lines", "news_line", "SAID_STATES", "CALENDAR_STATES", "Wait", "WaitFor", "WaitPreview", "apply",
    "calendar_from_data", "content_from_data", "days_from_data", "draw", "nth", "from_wire", "ingredient_from_data",
    "line_from_data", "new_game", "preview_wait", "remedy_from_data", "replay", "scene_from_data", "to_wire", "villager_from_data",
    "visit_from_data", "COUNTER_SLOTS", "HandOver", "SetAside", "MoveAside", "move_source", "calls_back", "Make", "Recipe", "makeable", "refused_for_hours", "stood_down", "short_of", "counted", "hours_now", "known_recipes", "owed", "recipe_from_data", "stopped", "ChapterSkip",
    "BROKEN_PROMISE", "Hung", "Keeping", "NIGHT_WORK_HOURS", "NightWork", "OPTIONAL_CONTENT_KINDS", "Ring", "TRUST_FOR", "worth",
    "Thread", "YEARS_LIMIT", "is_due", "keeping_price", "night_work", "ring_from_data", "trust", "walk_day", "takes_last_years", "years_after_next", "room_after_next", "room_shown", "ROOM_SHOWN", "YEARS_LEFT", "at_edge", "about_ending", "frozen", "GAME_OVER", "card_line", "close_chosen", "close_scenes", "last_slot", "over", "has_scenes", "scene_step",
    "years_spent", "years_more", "SIDE_YEARS", "When", "GENDERS", "NAME_MAX", "Name", "said", "Choose", "Pick", "never_asked",
    "Rumour", "rumour_from_data", "CERTAIN_DAYS", "WEEK_DAYS", "Arrival", "RumourDay", "Schedule", "SupplyDay", "arrivals_for", "arrivals_on", "expected_on", "offered", "recipe_for", "schedule", "short_between", "unsourced", "unsourced_between", "cart_days", "lots_on", "on_cart",
    "Book", "LedgerEntry", "Opening", "Page", "book_from_data", "arriving", "met", "shown", "ListName", "full_name_of", "list_lines", "list_names", "yours_written", "standing", "when_of", "read_of", "read_when", "BANDS", "BOND", "band", "ASKED_STATES", "asking",
    "Renew", "Renewal", "in_week", "night_renewals", "renewals", "SLACK_DAYS", "holds_through", "hanging", "RING_STATES", "RETURNED_STATES", "SLEPT_STATES", "MADE_STATES", "CLUE_STATES", "ring_state",
    "SOURCING_SLOT", "Offer", "Source", "Sourcing", "feeds_owed", "offers", "sourceable", "Coming", "coming_on",
    "Release", "Released", "LetOut", "ReleaseWork", "Unthread", "is_shut", "mornings_slept", "morning_spent_by", "night_taken_by", "NightTaker", "NIGHT_TAKERS", "board_shown", "release_work", "StayUp", "StayUpOffer",
    "stay_up_offer", "forget", "memories_spent", "memory_at_stake", "sleep_band", "SLEEP_BANDS", "years_band", "years_crossed", "YEARS_BANDS",
    "YOURS", "Concluded", "Entry", "Found", "Grimoire", "Learned", "Made", "Met", "Shown", "Tag", "Used", "grimoire_from_data", "tags_known",
    "Reach", "on_calendar", "finishing_piece", "pieces", "progress", "reach", "way_patrons", "WAY_STATES", "way_state",
    "Paid", "Term", "Terms", "TERM_KINDS", "last_kind", "asking_terms", "terms_offered", "term_taken",
    "keepings_paid", "HOLD_BANDS", "SHOWN", "Chalk", "Reading", "Water", "chalk", "hold_band", "next_reading", "readings", "spread", "sticks_next", "flips_next",
    "EARNED_BY", "Achievement", "Assessor", "Sign", "Stage", "Unmet", "Call", "book_back", "by_heart", "calls", "eve_of", "level_now", "sealed_nights", "sealed_until", "Upcoming", "last_call", "next_call", "scene_lines", "stage_now", "warns_of",
    "earned", "WORKING_KINDS", "first_daylight", "first_working", "Child", "Saltcote", "children_standing", "saltcote_count", "saltcote_counted", "ENDING_KINDS", "EndingType", "Endings", "endings_from_data", "UNREACHED", "NO_DOOR", "Reached", "door_state", "ending", "ending_state", "fiction_state", "fix", "COST_COLOURS", "COSTS", "LIGHT_MOST", "SHOP_COLOURS", "colours_of", "heavier", "payments",
    "Figure", "BACK_STEP", "FAR_POST", "WORKINGS_TO_POST", "post_on", "seen_posts", "shopkeeper_at", "stands_at",
    "night_open", "night_fits", "owe", "enter", "day_facts", "years_ahead", "make", "holds", "due_of", "Daylight", "FORMS", "binds_of", "daylight_pick", "CallBack", "CallWork", "Called", "Calling", "call_work", "stay_left_with_you", "stay_ring", "stayed", "stays_until",
    "DaylightForm", "Daylit", "MISS", "Burn", "ForgetWork", "Forgetting", "Forgotten", "forget_work", "memories_at_stake", "Idle", "Vignette", "Customer", "Customers", "coming", "places_form", "holding", "after_day", "off_on", "placed_day", "asks_wrong", "away_on", "is_customer", "serve_hours", "wanted", "SERVE_HOURS", "spend", "slot_beats", "closing", "closing_line", "slot_done", "greyed", "introduction_step", "tidy_step", "Introduce", "IntroduceShop", "INTRODUCED_WHEN", "Introduction", "blocked_wait", "Decline", "LetItGo", "GUIDED_OPEN", "guided_open", "DECLINED", "is_offer",
]
