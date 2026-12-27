# Decisions: time, days and slots

Part of the game's decisions. The index, and how to cite a section, is `docs/decisions.md`.

## Time is spent, never raced

A day is a few big slots (morning at the counter, afternoon sourcing, night in the back room), and every commitment
states its hours before the player commits: brewing, accepting a job, a trade. Looking costs nothing: talking, reading
the grimoire, inspecting ingredients. Nobody waits with a patience meter, and nothing in the game is timed or rewards
fast clicking, minigames included. Game time follows the story, never the wall clock, so there is no catch-up and no
offline progress to compute.

The days fall on a dated calendar, with weekdays and feast days that carry the story's visits and deadlines (the
story bible's nine nights before Lady Day fall on their dates). No date ends the game: the
endings come from the story, so the calendar runs on, and the page never shows a year. The calendar is content data:
feasts, the village's day names beside the weekday, the weekly and dated events, and the moon, which past the data is
shown as absent, never guessed. A feast that moves with Easter (Shrove Tuesday, Easter Sunday) is listed by date for each
year the calendar covers, as Plough Monday is, and every feast is a day view, a wait target and a case of the line for days
passed, with no handling of its own. A slot can be closed
to the player, and a closed slot has no hours and is passed by ending it. The nine nights are ordinary nights in the
first year: the calendar closes their nights only in Bryony's "Nine nights" ending, which plays the next year after
Martinmas, when she walks Ebba home and every deadline in those nights goes by. The closure is data keyed to that
ending (`closes_in_ending`), switched on by the ending fixed on the save (`State.ending`) and never by the date alone,
and only after the feast it plays at has first come round (`closes_after`), so a check of a deadline never meets it in
the year before. Every open-slot check and every day the page is shown reads the calendar keyed to the save's ending
(`slots.py`, `is_shut` and `day_facts`), so a closed night shown is one the engine refuses.

- **Rejected:** real-time pressure and per-craft timing. Choices should mean something; timed crafting drew
  "busywork" complaints in the games that tried it.
- **Rejected:** hours carried across slots. Nothing needs it: every working takes the whole night, counter jobs fit a
  slot, and staying up already buys more night. A job longer than a slot is split into whole slots or nights instead.

## Every played day is worth playing

The goal is fun, not playtime and not playing every day. A day is played only when something important or fun fills
it, enough to make the whole day worth playing. Any other day passes as one line on the calendar. A small thing on its
own (a regular, a rumour, an errand) never earns a played day; it rides along on a day that is already worth playing.
Which days the year plays, and what fills each, is planned in `year.md`.

Days pass without play in two ways, both cheap, first-class engine paths, and neither may leave the player feeling
cheated of time:

- **A chapter skip**, made by the game: it runs only when the ledger is empty, with no open commission, promise or
  deadline. While anything is open the game never skips a day. A lapsed commission's object left callable (a stay) is not
  open: it holds no days, and stays callable on any played night until its last (`docs/decisions/workings.md`).
  The skip is part of ending a night: any night whose dawn finds the ledger empty lands on the next played day's
  morning, and the end-slot preview shows it first. With no later played day in content there is no skip. After an arc's
  last day the pages end on that day's `skip_line`, in the shop's voice. Any other pass, a wait's too, ends on one line
  of a few sentences the server composes from what passed, so the player can tell empty days from missed story:
  how long it is until play lands, counted as the date difference the way players count it (Monday to Saturday is "Five
  days have passed.", and the next day "A day has passed."; design ruling on #826), as a sentence of its own, said in the past because the facts after it, shared with the End sheet where they are a forecast, are in the present (#1182), then the feasts among the days in one sentence, and each of the carter's days, Saturday's chalk and whether it moved (a mark that moved only because a name was written that week says so, in a line of its own), and a Thursday Mr Cobb
  read the door and did not come in as a sentence of its own, in the calendar order of the day each first fell on (a Thursday said after a Saturday would read as the Thursday that follows). When Cobb is said the carter is left out. Over 14
  days later only the feasts are said, and the chalk if it stood still at least once; over 30 days later the count is in months
  (30.4 days a month, rounded half up, "nearly" when the days fall short of the whole, "over" when they run a week or
  more past it). Days none of which carried a calendar event are called quiet, except the one next day, and the quiet opener counts the days that went unplayed, not the date difference (#864): one reads "A quiet Wednesday has passed." (its weekday), two or more "Two quiet days have passed." (the number in words); the plain form counts the date difference ("Two days have passed."). Each fact is an authored fragment picked by event id and count
  (`app/gotobeds_app/content/data/counter/days_passed.json`), and a person is named only once the player has met them. Cobb's and the chalk's facts are each a bag of three or four wordings, picked by the week the fact fell in (a seeded shuffle bag, so a save hears each before any repeats, and the same pass always says the same one); the wording is flavour, never a different fact, and one that names a weekday leads with it, as the carter's and the chalk's do too ("On Thursday, Mr Cobb reads the water mark..."; the chalk's "still, then moved" and "mixed" wordings keep their time phrase beside its partner).
  Once an ending is fixed the wall holds (`docs/decisions/endings.md, "Once an ending is fixed, play is its own
  scenes"`), so a ring
  whose due day falls among the days passed is said to hold, in place of the chalk, which bears on nothing then: "Four
  months have passed. Every feast from Christmas to Shrove Tuesday goes by, and the rings on your back-room rail hold
  without being tied again."
  The engine never skips with anything open, and the simulator checks that as an invariant.
  **No pass runs past a week before Martinmas** (owner's point on #768, after a playtest's month vanished: "A few days
  or a week is somewhat believable, given the cadence displayed"). A skip or a wait that lands on or before the ending
  day passes at most 7 days; the simulator fails any that passes more (`pass_over_week`,
  `app/gotobeds_app/sim/story/week_cap.py`). Every day the carter comes is played (design ruling on #828): each Tuesday and
  Friday from day 2 to the ending day is an anchor day in `days.json`, so a skip or a wait always lands where the cart
  can be used, and the content check refuses a missing one (`event_day_unplayed`, on the calendar's `played` events).
  An anchor day the story does not fill has one customer to read (day 61, Good Friday, has two: it is the one plain anchor day in Ivy's Easter window, and her feast news needs the second draw), so the day holds the core play and is no padding,
  and the cart's afternoon (`docs/decisions/trade.md`, "The cart holds its afternoon"). The days the story fills keep
  their own customers. Where a week needs a mark, its anchor day carries an echo pair (`echo_pair` in `days.json`),
  placed on the nearest anchor day, never one with a heavy beat: one echo before the customer in the shop's voice,
  what you see from the counter or overhear at the door of how a recent visit ended, so the week shows a mark
  (`docs/decisions/principles.md`, "Every choice leaves a mark the player can see or hear"). An echo is a scene marked `echo: true` in `scenes.json`, and a day that places only echoes is an anchor day. A visit that carries `settles` is not a beat either (a standing
  arrangement settles with no tap, `docs/decisions/trade.md`, "A standing arrangement settles on Go on"): a day that places only echoes and settling visits is an anchor day too, and brings one customer. Nothing reads an id's
  words to tell. The echo has no cast, so it
  brings nobody and the day's customer is drawn as on any other day (design ruling on #782). Every outcome an ask visit records for night work (a threading, releasing, calling back or forgetting) has an echo keyed on it, whatever its cast, or a `reaction` on the visit naming the scenes that carry it on later days (each is checked): a news line or an epilogue does not count, and a daylight errand is no night's work (design ruling on #973; `check_asker_echoes`). The pool grew for them (`docs/decisions/counter.md`, "The front room's
  ordinary customers"). The winter after Martinmas stays one pass, since the ending is fixed, and carries two
  vignettes at fixed days in the fragments' data (`vignettes`): the cattle off the washes and the pigs salted on day
  293, inside the shortest winter skip, and the first skaters on day 316. Each is said beside the feasts only when its
  day is among the days passed, and when one is said the chalk's fragment is not. The facts
  are listed in one sentence after the count: "Seventeen days have passed. Every feast from Christmas to Plough Monday goes
  by, and the cattle come up off the washes as the pigs go into the salting tubs." Once an ending that jumps is fixed,
  the pass from the ending day goes on with that ending's winter passage (`passages` in the same data, #994): its lines
  follow the composed line, one full sentence each, the last naming the date its herald gave. The feasts the passage
  tells are left out of the composed line by the passage's `feasts` field, and each of them must have a line marked with
  it (`feast`), so a line cut never drops a feast unsaid (Everyone else is all right tells only Plough Monday, so its composed line keeps Christmas); the End sheet keeps the composed line alone. With a passage
  following, the composed line opens "The winter passes." (the passage's `winter` line, in the count's place) and reads as
  the overview, and the passage lines walk from November to the landing date after it. The composed line and the passage
  lines carry `winter` on the line, and the page counts a pager's dots over those lines alone: the ending's first scene
  after the passage starts a pager of its own.
- **The week strip does not place anything inside a jump, nor once any ending is fixed.** The days a jump passes are days the shop never sees, and
  once an ending is fixed only its scenes come, so the strip names no event, village name or story event on any day and no feast but today's, the
  line under it names no cart, and no visit, due commission or ring is placed (`engine.frozen`, read by `veiled` in `api/day_views.py`, `week_view`,
  `cart_line` and `assessor_view`; #1014, #1186). A feast day that is also a day in the story (Lady Day, Bryony's wedding) is named on the strip once the beat that makes it
  public has been shown (`story_events` in the days-passed data), and the skip line then says "Lady Day goes by, and Bryony's wedding day with
  it" in place of the feast sentence, the same whatever the wedding came to (#986).
- **An empty slot is never offered.** Ending a slot carries on through every slot with nothing in it (no beat to come,
  nothing owed to make, nothing to set aside, serve or thread), up to the last played day; a morning with work open is
  still offered. Making ahead never holds a slot, and a make that makes nothing (a kept input) never does either, unless
  a want on the wall names its recipe: Wilf's eel under salt holds the slot while it can be made, until the slot is
  first ended with it open ("A slot with nothing more in it closes on a vignette", the wants paragraph).
  A sourcing holds an afternoon while work is open on a played day, or when it comes with a calendar event, which holds
  it with nothing open as well, on a played day that does not set `event_hold` false (the carter's, on every day
  but day 2: `docs/decisions/trade.md`, "The cart holds its afternoon"). On a day
  the story does not fill, the herb bed holds the afternoon only while what it brings would let something owed be made
  (Maud's angelica draught, #750): a small thing never earns a day, but a promise never loses the afternoon its remedy
  needs. It is the refusal the skip makes at a stage's day (`docs/decisions/marsh.md`, "A stage's day is played"), a
  slot down: a slot the player must be present for is never passed on its own. It keys on fields: what the ledger owes
  and by when, the recipe's inputs, and the sourcing's `supply.kind` and what it brings
  (`app/gotobeds_app/engine/supply/source.py`, `stops`).
- **A wait**, chosen by the player when work is open but nothing can be done yet, such as waiting on the cart. Before
  the player commits, the prompt shows exactly what will pass and what is due ("Wait for the cart: Tuesday. Sedge's
  keeping is due Friday."), and what it shows comes true ("Every shown number comes true"). A wait never passes a
  played day: the engine refuses it, so the story's days are always played, and a wait that would land on a morning that
  passes on its own is refused too, and so is a wait for the carter when no carter sourcing would be accepted on its
  arrival afternoon (`no_sourcing_on_arrival`: the shop holds nothing he takes). So is a wait that would carry a promise past its day (`owed_between`): work promised
  and not set aside whose due day is today or a day the wait passes, keyed on the due day alone. A ring's slack does
  not count (letting a ring give way is a choice the game offers), nor does a commission not yet diagnosed. On a morning the cart comes that afternoon and one of his
  sourcings would be accepted then, the wait for the carter lands on this afternoon: only the morning is given up and
  no day passes ("Wait for the carter: this afternoon", the slot named by its own label; `app/gotobeds_app/engine/wait.py`,
  `_later_today`). End still
  moves a day at a time, so the player is never trapped. Ending a slot shows the same way what it
  lets go and what lapses, and the calendar offers only the waits the rules allow now; both come from engine previews
  that the committed command takes its result from.

On a played day the story's visits come to the counter one at a time. Letting a visitor go costs nothing and hides
nothing: a commission stays on the ledger until its due day, shown with that date, and only then lapses; a trade
visitor just leaves. Setting a remedy aside is free, and so is the villager's call-back for it; a trade states its
hours.

Passing days is unusual for the genre, so the game shows it plainly from the first week and never explains it in
text: night falls over the counter and a grey morning comes up (one night, whatever the gap; a slot change within a day
shifts the light more briefly), the window changes season and weather, the shop's small details change, and the shop
says one line in its voice, read at the dawn like any other, never a system message. The owner mostly ends slots and
does not use the calendar for it, so no pages of days turn (#560). A tap or key takes the night straight to its end,
nothing waits on it, and the motion setting shows the end state at once.

The season and the weather are calendar content, read off the date: seasons that cover the year, and weather spells
listed by date, never rolled. The server serves their ids on every day; the window picks the fen props, the sill's
piece and the fog and light from them.

The expected result, not a target, is roughly 10 to 14 hours to a first ending, over about nine months of game time
from Candlemas to Martinmas. The simulator reports played days, minigames and minutes per run as a readout, never as a
failure, and each player policy's estimated hours a run beside this band, so it is plain whether content needs adding
or trimming. The band is read on `hours_model`, the simulator's priced hours, as a relative pacing check between
policies and across changes, not as real playtime: logged play puts a first ending at about 3 to 5 hours, and the owner
has accepted the shorter game (2026-12-03). Nothing is padded or tuned toward length. The band is read on a policy's mean over its runs: a single run a little under 10 hours asks for nothing,
a policy mean under 10 hours does (design session ruling on #457). A policy that pursues one way can fall a little
under the band on `hours_model`, because it skips other story by choice; that is not a pacing fault (#528: in green,
aims_one for nine_nights and sent_home ran 0.32-0.39 h under the others, all of it story serves, releasings, terms
and call-backs, with customers identical). The simulator prices every command by its kind, and each price is set from real play, from the time each command
was committed, never guessed once play has measured it (owner, on #308).

- **Rejected:** padding a quiet day so it can be played, and a playtime or played-day count as a goal or a gate. An anchor
  day is not padding: its customer is a commission, the game's core play.
- **Rejected:** winter vignettes placed at fractions of the skip. A shown day must come true, so each has a fixed day.

## A quiet day is one whose own scene wants the morning to itself

A played day marked `quiet` carries its own beats and its ordinary customers and nothing that rides along: no riding scene
of any kind. The Assessor never rides onto it either: each of his stages is told on its own Thursday afternoon
(`docs/decisions/marsh.md`, "A stage's day is played"), and no quiet day is a Thursday (`check_quiet_thursday` in
`app/gotobeds_app/content/placement/checks.py` fails one).

## The game is deterministic; chance decides flavour only

A brew's outcome is fixed by what goes in, and every minigame case is a pure function of its pieces. Chance picks which
villager comes in and what they say, through seeded shuffle bags drawn from one source per save; it never decides
whether an ingredient arrives, a puzzle can be solved or a deadline can be met. A save is its seed plus the log of the
player's commands. A save's log is exact under the rules it was played under; across a rules change, the checkpoint is
the truth and the log is history.

Each command writes the save's checkpoint in the statement that grows the log: the state the grown log gives, at the
log's new length, with the state's stored `FORMAT`, the writing build's package digest
(`app/gotobeds_app/saves/rules.py`) and its release. Every later build reads it whatever its digest, so new rules take
over from where the player left off and history already played is never worked out again. Only a command writes it,
and only forward: never over one at a later position or a newer format. A checkpoint stored
at an older format is carried to this build's by `UPGRADES` (`app/gotobeds_app/engine/stored/upgrades.py`), small pure
steps on its JSON before it is decoded. A change to the stored form, or one that removes a content id a state can hold,
raises `FORMAT` and adds a step, and CI fails until it does (docs/engineering/saves.md, "Checkpoints"). A save left mid-slot
may show a different customer after a rules change, since the slot's beats are worked out again when it is read; that
is accepted, and the page's stale-place fallback covers what is drawn.

A read starts from the save's snapshot when this build made it and it is at least as far as the checkpoint, else from
the checkpoint, and replays the commands after it, normally none. The snapshot is a cache, made and read only under one
build's digest: a read that replayed past where it started leaves one at the log length it loaded, so the next read does
not replay again. That write never costs the read: it never holds the save's row, gives up rather than wait on a lock a
command holds, writes nothing over a later snapshot or for a save a later build wrote, never touches the checkpoint, and
a database error leaves it unwritten.

A checkpoint this build cannot read, or one whose later commands the rules refuse, is passed over for the whole log
replayed from the seed. That is the last resort: the read logs it, and a log the rules refuse from the seed answers 503
`save_refused`. The save check holds back a build that would need it for any live save (docs/engineering/saves.md, "The save
check"). Whole-log loads take turns in each process, at most half its pooled connections at once, so they never take
the connections other players' requests need; one that waits past the pool's checkout budget answers 503 and the page
retries (docs/engineering/saves.md, "Replay cost").

A load reads only the commands after where it starts, so a log's length costs a request nothing. The whole-log replay
still grows with the log, so each log has a cap, `MAX_COMMANDS` (`app/gotobeds_app/saves/interface.py`), set above the
most commands a year's open hours allow and far below where a whole-log replay runs the pod out of memory (the
arithmetic: docs/engineering/saves.md, "Replay cost"). A command that would pass it is refused, 422 `log_full`, the shape every
refused command has, and nothing is written.

- **Rejected:** compacting or truncating a long log to make room. The log is the save's history and what the last
  resort replays.
- **Rejected:** pinning each save to the rules it was played under. It needs an engine and views per version behind one
  API contract, and a pinned save never gets a fix.
- **Rejected:** rewriting stored logs to fit new rules. Once the customer draw moves, a logged serve's visit is gone and
  every later command goes with it; a rename worth keeping is an `UPGRADES` step on the checkpoint instead.
- **Rejected:** keying snapshots by the CI release number. Every deploy would drop them, even one that changed only the
  page; the digest drops them exactly when the code or content replay reads changes.
- **Rejected:** pickling the state. The stored form is JSON the engine writes and reads back field by field, so a
  checkpoint from the database can never run code.

Live saves are kept across every change (the owner, 2026-12-03, after the one wipe): a rules change reaches them through
their checkpoints. A build that cannot carry every live save forward does not take traffic (the save check), and the
golden checkpoints in CI hold each stored format loadable under every later build.

The same goes for every working: the same ingredients and moves always give the same result. Chance appears only
where the game says so, and then only as an upside (a chance of a bonus), never a chance of failing; the default is
no chance at all unless it fits the story (owner, 2026-11-30: in a skill game a missed roll feels like being cheated).

- **Rejected:** dice on supply or brewing. A miss must trace to the player's scheduling or a gamble they chose.
- **Rejected:** a chance of a working failing, however small.

## A slot with nothing more in it closes on a vignette, and the odd one is off

A slot with nothing more in it is done (`slot_done` on the state view): nobody at the counter or still to come, and
nothing to do that anything open is owed. Nothing is timed, so it never passes by itself: the slip shows the slot's
closing line, one short vignette in the shop's voice (a neighbour passing, or something in the shop itself), and the
player ends the slot with the bar's "End morning" (#562). It is shown, not asked. The vignette changes nothing, so it is never worth
chasing. A slot with a guided step pending is never done, since a guided First's steps are held by its beat at the
counter and the remedy it owes (owner rulings on #349 and #353). Nor is one with an introduction step pending, so the
step comes before the pass; the one exception is the step about the slot passing, which points at End on the done slot
(`docs/decisions/teaching.md, "Every mechanic is pointed at once, the first time it is needed"`).

A make holds a slot only when something open is owed that remedy: owed commissions with nothing set aside that the
shop holds too few for, or a trade the calendar shows coming for certain that takes it while the shop holds nothing it takes; or a want on the wall names its recipe, until it is first walked past (below). A trade that carries `settles` is owed no make: it takes what the shop holds on Go on, so
it holds no slot (`docs/decisions/trade.md`, "A standing arrangement settles on Go on").
Making
ahead is a choice, so it never holds the day: the mortar stays usable until End passes the slot, and a slot entered
with only making ahead in it passes on its own, like any empty slot. With broad stock almost every slot has something
makeable, and holding each one brought back a day of button clicks (owner ruling on #349).

A remedy set aside holds no slot either: its villager calls back for it at the next front-room slot ("A promised remedy
is set aside, and collected"). So the guided morning closes once the sleep tea is made for Bryony, and she takes it in
the afternoon. An owed remedy on the shelf with nothing set aside holds the slot, since setting one aside is something
to do. No guided step is passed this way: each is held by its beat at the counter (design rulings on #369 and #347).

The end-of-slot sheet comes up only when ending the slot lets something go: a visitor or scene still ahead, a want
holding the slot, a lapse, a ring giving way, or a promise due today that could still be kept in this slot (the end-slot preview's `lets_go`).
That last one (`due_today`, #1269) asks while there are hours to act on it: a player once passed the morning with the camphor in hand and
first heard of the lapse with no hours left. It counts only what one command would do now, setting one aside from the shelf or
making it for that promise, asked of the commands themselves (`app/gotobeds_app/engine/counter/lapsing/due_today.py`). When the
promises due can't all be kept (`due_today_all`), the sheet names each and says so. It only asks: End is never refused. With nothing to lose "End morning" ends the slot as asked.
When ending passes more than the next slot (the slots between are empty, or days are skipped), the bar's End names where
it lands: "End morning · to night", "End night · to Thu 5 Feb", the day in the page's short date and the slot after it
unless it is the morning. The server says it (the state's `end_lands`, from the same run `end_slot` commits, with
`past_next`); the page does no date arithmetic. The end-of-slot sheet's End button carries the same label (one action, one
vocabulary entry). When it lands on the next slot the label is "End morning" as ever.
The counter shows the week ahead as a strip of seven days at the head of the ledger column, today first (the state's `week`, from the same run as
`end_lands`): a day play lands on is a raised board and a day that passes is flat and dim, so the greyed cell says it and the label does not.
A day carries the village's name for it ("Carter", "Cobb", "Chalk") and "<first name> due" where a commission is last servable,
and "<strip> due" on a ring's last renewable day, the ring's own short label ("Ferry due"; a ring chosen to give way shows on
no day; design ruling, #963). Today's cell
carries the weekday and the village's name, so the plaque under it keeps the hours and the law, and the back room's plaque keeps its own date.
The last day for work, Martinmas, carries its feast's name in amber (`last_day`), and from four weeks before it the
plaque's last line sees it coming (`docs/decisions/endings.md`, "Once an ending is fixed, play is its own scenes"). The
End sheet says what the skipped days pass in the same composed line the page shows after them (`skip_line`), not a second composer, without the count ("Three days have passed."): its button already says where play lands. A pass that has only the count to say leaves `skip_line` empty, and the sheet keeps "The day ends and the next begins."; when `skip_line` is said, it stands where that line would. The page does no
date arithmetic, and the strip changes no state.
"End morning" is the only control that passes time, whether the slot is done or ended early. "Go on" is talk only: on
a done slot's closing line it closes the slip, passes no time and moves the focus to End, and while the step about the
slot passing is up, End is the control it lights (design ruling on #562, superseding the stood-down End of #413: the
owner, "Why have the button if 'go on' does the same thing? Especially when 'go on' is used for chats"). A line the page builds from a
villager's name never fills in a pronoun: "Wilf Saberton leaves unserved", "Thu 5 Mar: Cobb seals the back room".

The wait for an arrival is offered on the settled counter, never in a visit: in the choices row once the visitor has
gone, quieter than any primary, whenever something on the ledger is blocked on an arrival, later today or on a later day
("Every played day is worth playing", "A wait"). Something on the ledger is an owed remedy, an owed hand-over, a trade
coming, or a want. It is one of the calendar's own waits, from the same engine preview, labelled with the day it lands
on ("Wait for the carter: Tuesday 3 February"), or "this afternoon" when the arrival that unblocks it is today's cart. An event's goods unblock it when the recipe it needs cannot be made
now, is known by then, and lacks only what the event brings (`app/gotobeds_app/engine/supply/blocked.py`). With nothing on the ledger
blocked there is no wait button, however much stock the shop holds.

A want is something the shop wants that an event will bring, put on the ledger by a scene's `wants` (the recipe, the
event and its lines) as the scene is seen. Its wall note reads from state. While the event's goods are still to come it
says the want's line and the arrival ("You need salt for the eels." over "The carter comes on Tuesday.", or "today" on
the day). Once the shop holds what the event brings it never names the arrival again: "The salt has come.", over "You
can salt the eels now." while the recipe can be made, or "You can salt them in the morning." at night, when the
recipe is known and the slot refuses making. While the mortar offers the make, the note also shows what it takes,
"Takes 2 h" from the want's `make_hours`, as a customer's card shows "Takes 1 h", so the choice between them is on the
counter before either is spent. When the slot has fewer hours left than that (`make_refused` is `not_enough_hours`, the
code the `make` command gives), the line under says so instead, still naming the eels ("There isn't time left to salt
the eels now.", the want's `short` line, chosen by the server), and the figure adds what is left: "Takes 2 h · 1 h left"
(#431). The mortar sheet keeps such a recipe's card too (the recipe's `refused`), with the same figures and its Make
stood down as End stands down (#413): greyed, its name giving the reason, a tap moving the focus to the sheet's close. A
make the stock refuses keeps its card the same way, saying what it lacks and where that comes from
(`docs/decisions/counter.md, "Making at the counter turns stock into a remedy; a kept thing doesn't change"`), but the
want's note prices only a make that lacks nothing. A want never lapses and moves no trust. While its recipe can be made now
it holds the slot it is in, until it is made, turned down, or first walked past: the slot ended with it open. The
end-of-slot sheet lists it then, in the shop's voice ("The eels go unsalted today."), and empty later slots pass on
their own. Once walked past it stays on the wall as a note, but never holds a slot or comes on an
end-of-slot sheet again, on any later day. A want waiting on its goods holds nothing (`app/gotobeds_app/engine/passing/empty.py`, `holding`;
the walked-past mark is `State.wants_passed`, set by the end of the slot). It clears when a make of its recipe is committed, whatever the make
comes to, or when the player turns it down from its note, the same action as on a commission's note ("Turn it down"), but labelled by the want's own `decline` ("Leave them unsalted"), because the button must say what the player gives up, not read as turning down the carter or the eels.
Wilf's salt jar puts one up, so the empty jar is never the last thing said: Wilf takes his salve first, in his own line, so the
trade reads as done; the jar says the eels will wait for the carter; Wilf goes with the eels tipped into the tub; the want is on the wall, and the wait for the cart is the next thing on the counter. Josiah's salt comes on day 2's morning, and the eels can be salted
that morning (design rulings on #397, `app/gotobeds_app/engine/counter/wants.py`).

- **Rejected:** offering a sit when nothing is coming (a choice with one answer). Nothing arrives within a slot by
  an hour passing, so the front room's hourly sit is gone, and its vignette plays as the slot closes.
- **Rejected:** a wait offered inside a visit, beside letting the visitor go (both end the visit; the wait is a time
  skip, not a choice about the visitor).
- **Rejected:** offering the wait whenever the shop holds some of a recipe's inputs (with broad stock it fires almost
  every slot).

Most vignettes are ordinary village life. One in every `off_one_in` closings (content data, `app/gotobeds_app/content/data/front/idle.json`) is an
off customer: someone ordinary who is slightly wrong, the front room's early warning (design doc, "Horror"). The rate is
a shuffle bag drawn through Chance as a done front-room slot ends, so every run of that many closings holds one off
draw, and the seed decides which. A second draw picks the vignette from the day's pool: the season's lines and the
any-season ones, so a winter day never says a harvest line. That draw is the year's bag (#966): every vignette it says is
written to `State.said`, and it picks among the pool's lines not yet said, so a line said this year is not said again
until every line the day's pool holds has been. The pick takes the season's own unsaid lines before any unsaid any-season line, so the any-season lines last into the harvest. A vignette that belongs to a date keeps to it: `from_day` and `to_day`
(content data) open and close its window, so Shrove Tuesday's pancakes are not said in April. A green vignette about a crop or a job of work is dated the same way, from the almanac's month for it (design ruling on #1215), so April and May close on what grows then and not on the hay or the wheat. A feast that falls on a
day the story does not play opens its line over the played days of the feast's week, so Rogation's bounds walk can be
said at all. A window that holds no played day of its season is a content problem (`no_played_day`, #966): Lammas's loaf is
crumbled in the barns on days 187 to 190, because day 181, the feast itself, is not played. An off vignette plays once a
save (#822) on the same record: an off draw whose pool holds only ones already said closes on an ordinary vignette
instead, so an uncanny one-off is never told twice and, once every off vignette is said, every closing is ordinary. A
night closes on nothing, and once an ending is fixed nothing is drawn.

The vignettes are read again and again across a year, so each season's bag is sized for the closings a run passes.
The simulator prints, for every run, per season, the slots closed on a vignette, the repeats (a line the run had
already said, that season or an earlier one) and the pool (`sim.vignettes`), a readout and never a failure. When
content grows the year, that readout says which bag to grow. A line read that often leans on no tic: no twist ending
on every line, no appended beat after the sentence is done.

- **Rejected:** a rate as an independent roll per closing. It allows long droughts and streaks; a bag keeps the off
  customer rare and evenly spaced.
- **Rejected:** a bag per season. An any-season line sat in every season's bag, so it came back each season (a playtest
  tester saw the sieve line four times in one run, #966).
- **Rejected:** a vignette keyed on the save's state (a `when`). A pool that changes with the state breaks the bag's
  guarantee, so a hint that keys on the player's work rides on a played day as a regular's sign instead.

The picker cannot see what the slot held, so a heavy beat could be followed by a loose shutter banging (the cold
playtest, right after Ebba among the taken). A scene or visit may name an `aftermath` line instead: one short line in
the shop's narration, specific to its beat, showing a trace of it and naming no feeling. A done slot that played such
a beat closes on that line (the latest such beat's, if it played two, except that any beat's outranks a riding
scene's, keyed on the scene being in `days.riding`: Bryony's reports of Ebba's post ride along after the morning's own
beats, such as the coat or Maud's sage, so a report keeps its line only on a morning with no other), and nothing is
drawn for it; the next slot draws as normal, since time has passed. The content check fails an aftermath naming no line or a line not in the shop's voice
(`app/gotobeds_app/content/checks.py`). It is set only on beats that close their slot on a vignette in the simulator's
runs: the walk to the third post, each of Bryony's reports of Ebba's post and Ebba arriving at the back step, the coat
at the counter (either way it comes) and burnt late, Gran's death and the cottage let go, Nan Teale's death seen at
Agnes, Lettice, Wilf and Hob asking to forget, Bryony asking to keep Gran and to stay seventeen, Nan Teale asking to be
let go, the wedding called off, the cottage packed up after a no, the broken promise at seventeen, and Maud's sage
failing. The line belongs to the beat, not to its outcome, so a visit's line holds whether the work was promised, let
go or declined. A beat that never comes before a closing
gets none (the ninth morning and the figure past the third post: no closing in 900 runs). The walk's aftermath is not
the cold going out of your hand: that line ends the days skipped after the walk, said by the same End, and the ruling
on #595 keeps a line from being said twice in one slot.

A scene or visit may be marked `heavy: true` (an explicit field, never read off its words; the loader checks it is a
bool): the walk, Agnes's arrival, Hob asking after Moss and Bryony asking to keep Gran. Each heavy beat is owed one line
from the warm set (`warm` in the same file, a bag of its own) at the first closing that is not an `aftermath` line: its
own slot's, else the next closing that day. A beat that ends its day (the walk, an asking answered at night) hands the line
to the first closing of the next played day, which is why day 10's morning closes warm after the walk; an `aftermath` there
moves it to the next closing that day, and it is dropped if there is none. Two warm lines never close in a row, so a second
heavy beat waits one closing. A warm line fills an `aftermath`, never replaces it. The debt is read from the save's
results against `State.warm` (what was settled, the days it may be paid on, whether the last closing was warm), written
only by `engine/counter/warm.py` and added at stored format 3. A vignette may also be said once (`once` in the same file: the first closing from its `from_day`, in its `slot`
if it names one, written to `State.said`; `calm` keeps it from following a heavy beat straight on), and
a bag vignette is out of the pool before its `from_day` and after its `to_day`. Priority at a closing: aftermath, warm, a years closing (`docs/decisions/workings.md`, "The street sees the years spent"), once, bag.

A skipped draw lowers the vignette streams' counts in `State.draws` from that slot on. Under the rules a log was played
under, nothing changes; across this change a save carries its counts in its checkpoint, so only a whole-log replay of
a log that had already played one of these beats would say different vignettes after it, and a vignette changes
nothing else.

- **Rejected:** a heavy beat's warm line replacing its `aftermath`, which names the beat's own trace: the warm line
  waits for the closing after it.
- **Rejected:** drawing as usual and showing the aftermath in the vignette's place. It keeps the counts, but a skipped
  off vignette breaks the bag's one-in-`off_one_in` spacing over what is actually said.

## A deadline falls where the player can act

A deadline must leave at least one open slot, on or before it, in which the action it requires can be done. Threading
needs a night, so a commission that can owe a ring needs an open night between the slot it was taken in and its due day,
and a ring needs an open night in its slack window; serving or handing over needs any open slot. A remedy must also be
sourceable in time: one a recipe makes from what the herb bed brings needs an open afternoon from the slot the
commission was taken in through its due day (a remedy set aside never lapses, so its hand-over can follow), and the herb
bed holds such an afternoon on any day ("Every played day is worth playing", the bullet "An empty slot is never
offered"). Not every closed slot on
a due day counts, only the slots the action needs. A player who lets open nights pass by choice is not a placement
fault. A closure keyed to an ending does not count: that ending is where every deadline in its nights goes by. The content loader refuses a placement with no such slot; the simulator checks each commission taken and each
ring hung or renewed in the runs it plays, and each offer as it comes to the counter: taken alone, it must be finishable
by its due day.

Work that takes "about two nights" (the design doc, "Commissions") owes two night workings, each a whole night and each
listed in the night's work, and its deadline needs two open nights (ruling on #87). No shipped job does yet, so the
engine has no field for it. When content needs one, a two-night threading costs one keeping's price over the two
nights and counts as one working for the water mark and Ebba's gauge: the bible prices a keeping, not a night, and the
second night is itself the cost (ruling on #209).

- **Rejected:** moving the nine nights. They fall on their dates whatever else is promised (the calendar).
