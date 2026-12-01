# Systems

The inventory an agent checks before building something new (`CLAUDE.md`, the fit pass): what kind of thing is this,
and which row below already answers that question? Extend or combine that system; add a row only when none fits, and
say why in the issue's "Fits into:" line. Update this file in the same change that adds, merges or retires a system.

Every row is planned from the design doc and Ostmere's inventory; "Where" stays empty until a row has code. Each cell is about a sentence; how a system works and why goes in `decisions.md`.

## What counts as a system

A **system** sits behind the service locator, so its implementation can be swapped: a Null Object for tests and
tools, a fast stand-in for the simulator. That costs an interface and a registration, so a thing earns it only by
passing all four:

1. **Many callers, across packages.** One caller is a function call.
2. **One question, behind a narrow interface.** If the interface keeps widening, it is two systems.
3. **A second implementation is plausible.** A null, an A/B rule, a faster variant.
4. **It owns a policy or state**, not a data shape.

Rows that fail the test are still listed, marked Module or Data, so the next agent finds them.

## The engine

Pure Python, stdlib only, no clock or I/O: it takes a save's seed and command log and returns the state.

| System | Owns | Where | Pattern | Who asks, how |
|---|---|---|---|---|
| Day and slots | The dated calendar (feasts, village day names, events, moon) from content data; which slot it is, whether it is open, how many hours are left, what a commitment costs; the played day's visits and scenes coming to the counter in order; the player's wait and ending a slot, whose previews are what happens, and the waits open now; the chapter skip, any night whose dawn finds the ledger empty; empty slots passing on their own; scenes that come only while a beat stands in a state; the night's back-room work, a threading taking the whole night | `app/gotobeds_app/engine/back_room/night.py`, `app/gotobeds_app/engine/day.py`, `app/gotobeds_app/engine/end_slot.py`, `app/gotobeds_app/engine/skip.py`, `app/gotobeds_app/engine/slots.py`, `app/gotobeds_app/engine/calendar.py`, `app/gotobeds_app/engine/counter/visits.py`, `app/gotobeds_app/engine/passing/` (`empty.py`: empty slots pass; `beat_state.py`: a scene's `when`), `app/gotobeds_app/engine/wait.py`, `app/gotobeds_app/engine/world.py` | Module. Discrete steps advanced only by commands; the calendar, content and cases are one `World` value passed in, never a global; a case reaches the engine as a `Diagnosis` that `app/gotobeds_app/content/diagnosis.py` adapts, so the engine imports no minigame | Every command |
| Commands | What the player did, in order; replay; making a known remedy at the counter for its stated hours; the player's name and gender, set by the first command, and the name earned by the first off-book remedy; a pick in an asking visit (`choose`) | `app/gotobeds_app/engine/commands.py`, `app/gotobeds_app/engine/play.py`, `app/gotobeds_app/engine/make.py`, `app/gotobeds_app/engine/standing/you.py`, `app/gotobeds_app/engine/counter/ask.py`, `app/gotobeds_app/engine/standing/met.py` (who the save has met at the counter, derived from its results and ledger) | Command; the save is seed plus log (Ostmere's journal, simplified: no catch-up) | The API, one command per action |
| Chance | Which villager comes in and what they say | `app/gotobeds_app/engine/chance.py` | Seeded shuffle bags from one source per save | Day and slots, Commissions |
| Supply calendar | What arrives when; the two certain days and the rumours; what the shop holds (stock: ingredients and counter remedies by id, opened from `on_hand`, moved by trades, hand-overs and making) | `app/gotobeds_app/engine/stock.py` (stock), `app/gotobeds_app/engine/supply/schedule.py` (the schedule), `app/gotobeds_app/content/supply_checks.py` (accepted work's ingredients offered in time), `app/gotobeds_app/sim/supply.py` (shown dates hold) | Module. Schedule computed from content and accepted work: arrivals from each ingredient's `from` and each placed trade visit's offers, rumours from the `rumours` content kind, served as certain and rumoured days of their own kinds; stock is a sorted `(id, count)` tuple on `State`, changed only through `take` and `put` | Commands, Commissions, the page's calendar and counter |
| Commissions | Accepted promises, deadlines, what a miss does; the ledger of open diagnosis visits and each beat's recorded result; the rings on the back-room wall and when each falls due | `app/gotobeds_app/engine/counter/visits.py` (ledger, deadlines), `app/gotobeds_app/engine/state.py`, `app/gotobeds_app/engine/back_room/wall.py` (the wall) | Module. Promise objects pinned to the wall: `Open(visit, due)` on `State.ledger`, servable through its due day, then resolved as `"none"`; a diagnosis that owes work stays pinned as `Open(visit, due, owes, outcome, works)` until a hand-over (`owes`, a made remedy) or a night's threading (`works`, a ring) concludes it; content rings hang on the wall as `Hung(ring, due)` | Day and slots, Patrons |
| Patrons | Each patron's trust, who asked for each keeping, and which ending it reaches (the ending is not built) | `app/gotobeds_app/engine/standing/patrons.py` | Module. Per-patron trust on `State.trust`, moved when a patron's visit concludes (by what the work met) or promised work lapses; who asked on `State.asked` as (ring, asker) pairs recorded when the work is promised and never removed, read by `never_asked`; read by the ending | Commissions, Endings |
| Grimoire | What the player knows, and the gaps it shows | | Module. Facts with sources, written once (Ostmere's journal rule) | Diagnosis, the page |
| Costs | What the shopkeeper has spent (years, sleep, memories, by kind of working); so far years, the k-th keeping costing k + 2, and the limit at 45 | `app/gotobeds_app/engine/standing/costs.py` | Module. `State.keepings` counts what was paid; years spent and the next price are derived from it, never stored | Workings, Endings |

## Minigames

One pure rules module each, its solver beside it; each case is data (pieces, goal, the readings it must show).

| Minigame | Verb | Where | Pattern |
|---|---|---|---|
| Diagnosis chart | reading a customer's symptoms off a feature table | `app/gotobeds_app/minigames/diagnosis/`; the public table the page gets, `app/gotobeds_app/content/tables.py`; the surface, `app/client/src/diagnosis/`, whose live reading mirrors the rules and is checked against readings the Python rules generate (`app/tests/minigames/diagnosis/test_client_readings.py`) | Rules + solver; conditions by features, each mark rules conditions out, one true condition per case; each remedy carries an authored `outcome` id content keys on, and winners must differ in it. No costs of its own |
| Witch bottle | a calling back: layers acting on the layer beneath | | Rules + solver |
| Ring threading | a keeping: charms acting on their neighbours | `app/gotobeds_app/minigames/ring/`; cases in `app/gotobeds_app/content/data/threadings.json`, loaded as `Library.threadings` | Rules + solver; places filled from offered charms, the reading is who sits beside whom (rings counted once per turning and flipping), and each holding verdict carries an authored `outcome` id a commission reads. No cost of its own: a ring that holds is paid for by Costs. It reaches the engine as a `Keeping` (`app/gotobeds_app/content/keeping.py`), and the page gets its pieces without its answers (`app/gotobeds_app/content/ring_tables.py`). Its guided First is data on the case, checked by the solver |
| Unthreading | a releasing: a cascade of removals from a ring | | Rules + solver; extends `minigames/ring/`, sharing its reading |
| Forgetting | fire spreading through a bound bundle | | Rules + solver |
| Guided first puzzle | one allowed action per step, and why | `app/client/src/diagnosis/guide/`; making's on the counter (`app/client/src/counter/make/guide.ts`); ring threading's on its case (`app/gotobeds_app/minigames/ring/guide.py`) | Data. A lesson script per minigame over its real controls (`decisions.md`, "Minigames teach by trying, not by text") |

## Content

| System | Owns | Where | Pattern |
|---|---|---|---|
| Content loader and checks | Villagers, ingredients, counter remedies, recipes, lines, visits, scenes, played days, rings, cases and the calendar, as data; the shopkeeper's account book (a page per villager, and the opening's ledger) | `app/gotobeds_app/content/`, `app/gotobeds_app/engine/content/` (the book: `engine/content/book.py`, `content/book_checks.py`, a page for every villager once the book has any) | Type Object; the engine's pure parsers (sharing `app/gotobeds_app/engine/fields.py`) read each kind, `check_content` checks across kinds (ids, speakers, outcomes, every case through the solver, placement, an arc-ending day's skip line), the loader only reads files; the calendar is reached as `Services.calendar`; a line span's `you` attribute says "Ebba's one" until the name is earned, then the name or a pronoun |
| Simulator | Whether every shown number comes true and every case solves | `app/gotobeds_app/sim/` | Module. Seeded `random`, `diligent` and `obliging` players over the engine; checks previews, shown dates, the waitable listing, no empty slot offered (`app/gotobeds_app/sim/landing.py`), the chapter skip, the night's work as listed, cases, softlock and replay, and prints pacing (`docs/engineering.md`, "Simulator") |

## The app

| System | Owns | Where | Pattern | Who asks, how |
|---|---|---|---|---|
| Saves | Several per account, each a seed plus command log, written forward only; a per-account number never reused, and an in-game summary built by replay for the list | `app/gotobeds_app/saves/service.py`, `app/gotobeds_app/db/saves.py` | Event log plus snapshots (Ostmere's saves) | The API, behind the locator (null: no database) |
| Accounts and sign-in | Who is asking; how often a client may make accounts, make codes and guess them; one live code per account; a join preview; pruning unused accounts | `app/gotobeds_app/accounts/service.py`, `app/gotobeds_app/accounts/limits.py`, `app/gotobeds_app/db/tries.py`, `app/gotobeds_app/api/session.py` | Session from a device cookie, transfer code across devices (Ostmere's accounts); a tries table its writer trims, and the prune done by the writer that makes accounts | Every request |
| Achievements | What an account has earned, across playthroughs | | Module. Account-level, not save-level | The API after a command; the page's jar shelf |
| Service locator | Which implementation answers each system | `app/gotobeds_app/services.py`, wired in `app/gotobeds_app/api/app.py` | Module. Service Locator with Null Object defaults | The systems above register here |
| Logs and retention | What happened, and what piles up | `app/gotobeds_app/logs.py` | Module. One logfmt setup; writers delete past their limit | Every entry point |
| Page shell | The page's state and views; which build it runs | `app/client/src/shell/stack.ts`, `app/client/src/shell/prefs.ts` (text size, font and motion, kept per browser and applied to every screen), `app/client/src/front/` (the shop seen from the causeway: the door, the notice board of saves, the lantern post's tag for another device, and the settings sheet), `app/client/src/counter/` (the counter screen and its calendar sheet), `app/client/src/counter/opening/` (a new save's opening: the sign, the account book signed with the `name` command, the shop's lines and Ebba's label), `app/client/src/counter/talk/` (a villager's book page on first meeting, then the visitor: lines read one at a time, choices by beat kind, an asking visit's picks offered before the patron finishes, commissions pinned on the wall with what each owes and a hand-over once it is held, a trade's card saying what the shop holds of each item now and after and which known remedies use each offer, each command redrawn from the state it returns), `app/client/src/counter/room/` (the pixel frames, the window's layered view, the hour carried by candle and fog), `app/client/src/counter/make/` (the mortar's sheet of what can be made now, each with its hours, and the stock as trays on the counter top), `app/client/src/counter/time/` (ending a slot after saying what it lets go, waiting for a day from the API's preview, the pages turning for days passed), `app/client/src/backroom/` (the back room at night: the wall of keepings as rings on pegs, the open night work and the years spent), `app/client/src/threading/` (the threading surface: the ring, its guided First and a live reading that mirrors the server's rules, checked against readings the server generates) | Pushdown state stack (counter, back room, a minigame's surface, a sheet) | The browser |
