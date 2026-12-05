# Decisions

**North star: a cozy front room, a tense back room, and a door the player chooses to walk through.** A single-player
web game (PWA first) about keeping a missing partner's fen-village charm shop open by day and brewing forbidden things
for desperate patrons by night. Played in sittings, not left running: game days pass only when the player spends them.

The game design lives in the design doc (https://claude.ai/artifact/BBHDj4pSQ38nyPdA6FXHgc) and the story in the story
bible (https://claude.ai/artifact/QxE5susjhirjYvgNyMwGw7; its Story tab is canonical, its Magic rules tab is for
designers and writers). Where the bible and the design doc differ, the bible wins. This file holds the rules the code
has to keep: each section states one, says why, and names what was rejected. When a design-doc rule is carried into
code, its section lands here in the same change, and from then on this file wins where the two differ.

A change of mind edits the section in place and leaves a dated "Superseded" note. Code and docs cite a decision by its
heading, quoted after a mention of `decisions.md`.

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
shown as absent, never guessed. A slot can be closed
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
  deadline. While anything is open the game never skips a day.
  The skip is part of ending a night: any night whose dawn finds the ledger empty lands on the next played day's
  morning, and the end-slot preview shows it first. With no later played day in content there is no skip. After an arc's
  last day the pages end on that day's `skip_line`, in the shop's voice; any other pass ends on the page's own pass
  line. The engine never skips with anything open, and the simulator checks that as an invariant.
- **An empty slot is never offered.** Ending a slot carries on through every slot with nothing in it (no beat to come,
  nothing owed to make, nothing to set aside, serve or thread), up to the last played day; a morning with work open is
  still offered. Making ahead never holds a slot, and a make that makes nothing (a kept input) never does either, unless
  a want on the wall names its recipe: Wilf's eel under salt holds the slot while it can be made, until the slot is
  first ended with it open ("A slot with nothing more in it closes on a vignette", the wants paragraph).
- **A wait**, chosen by the player when work is open but nothing can be done yet, such as waiting on the cart. Before
  the player commits, the prompt shows exactly what will pass and what is due ("Wait for the cart: Tuesday. Sedge's
  keeping is due Friday."), and what it shows comes true ("Every shown number comes true"). A wait never passes a
  played day: the engine refuses it, so the story's days are always played, and a wait that would land on a morning that
  passes on its own is refused too. Ending a slot shows the same way what it
  lets go and what lapses, and the calendar offers only the waits the rules allow now; both come from engine previews
  that the committed command takes its result from.

On a played day the story's visits come to the counter one at a time. Letting a visitor go costs nothing and hides
nothing: a commission stays on the ledger until its due day, shown with that date, and only then lapses; a trade
visitor just leaves. Setting a remedy aside is free, and so is the villager's call-back for it; a trade states its
hours.

Passing days is unusual for the genre, so the game shows it plainly from the first week and never explains it in
text: night falls over the counter and a grey morning comes up (one night, whatever the gap; a slot change within a day
shifts the light more briefly), the window changes season and weather, the shop's small details change, and the shop
says one line in its voice, read at the dawn like any other, never a system message. The owner mostly presses "Go on" and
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

- **Rejected:** padding a quiet day so it can be played, and a playtime or played-day count as a goal or a gate.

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
raises `FORMAT` and adds a step, and CI fails until it does (docs/engineering.md, "Checkpoints"). A save left mid-slot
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
`save_refused`. The save check holds back a build that would need it for any live save (docs/engineering.md, "The save
check"). Whole-log loads take turns in each process, at most half its pooled connections at once, so they never take
the connections other players' requests need; one that waits past the pool's checkout budget answers 503 and the page
retries (docs/engineering.md, "Replay cost").

A load reads only the commands after where it starts, so a log's length costs a request nothing. The whole-log replay
still grows with the log, so each log has a cap, `MAX_COMMANDS` (`app/gotobeds_app/saves/interface.py`), set above the
most commands a year's open hours allow and far below where a whole-log replay runs the pod out of memory (the
arithmetic: docs/engineering.md, "Replay cost"). A command that would pass it is refused, 422 `log_full`, the shape every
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
player's next "Go on" ends the slot. It is shown, not asked. The vignette changes nothing, so it is never worth
chasing. A slot with a guided step pending is never done, since a guided First's steps are held by its beat at the
counter and the remedy it owes (owner rulings on #349 and #353). Nor is one with an introduction step pending, so the
step comes before the pass; the one exception is the step about the slot passing, which points at that "Go on" itself
("Every mechanic is pointed at once, the first time it is needed").

A make holds a slot only when something open is owed that remedy: owed commissions with nothing set aside that the
shop holds too few for, or a trade the calendar shows coming for certain that takes it while the shop holds nothing it takes; or a want on the wall names its recipe, until it is first walked past (below).
Making
ahead is a choice, so it never holds the day: the mortar stays usable until "Go on" passes the slot, and a slot entered
with only making ahead in it passes on its own, like any empty slot. With broad stock almost every slot has something
makeable, and holding each one brought back a day of button clicks (owner ruling on #349).

A remedy set aside holds no slot either: its villager calls back for it at the next front-room slot ("A promised remedy
is set aside, and collected"). So the guided morning closes once the sleep tea is made for Bryony, and she takes it in
the afternoon. An owed remedy on the shelf with nothing set aside holds the slot, since setting one aside is something
to do. No guided step is passed this way: each is held by its beat at the counter (design rulings on #369 and #347).

The end-of-slot sheet comes up only when ending the slot lets something go: a visitor or scene still ahead, a want
holding the slot, a lapse, or a ring giving way (the end-slot preview's `lets_go`). With nothing to lose "End morning" ends the slot as asked, and so
does "Go on" from a done slot. "End morning" stays in the bar for moving on early, but stands down while a done slot's
"Go on" shows: the two would end the slot the same way, so they would be one button. Stood down it keeps the greyed
look, its accessible name says what to do ("End afternoon: use Go on"), and a tap only moves the focus to "Go on"
(design rulings on #413). A line the page builds from a
villager's name never fills in a pronoun: "Wilf Saberton leaves without trading", "Thu 5 Mar: Cobb seals the back room".

The wait for an arrival is offered on the settled counter, never in a visit: in the choices row once the visitor has
gone, quieter than any primary, whenever something on the ledger is blocked on an arrival, later today or on a later day
("Every played day is worth playing", "A wait"). Something on the ledger is an owed remedy, an owed hand-over, a trade
coming, or a want. It is one of the calendar's own waits, from the same engine preview, labelled with the day it lands
on ("Wait for the carter: Tuesday 3 February"). An event's goods unblock it when the recipe it needs cannot be made
now, is known by then, and lacks only what the event brings (`engine/supply/blocked.py`). With nothing on the ledger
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
make the stock also refuses is not offered at all. A want never lapses and moves no trust. While its recipe can be made now
it holds the slot it is in, until it is made, turned down, or first walked past: the slot ended with it open. The
end-of-slot sheet lists it then, in the shop's voice ("The eels go unsalted today."), and empty later slots pass on
their own. Once walked past it stays on the wall as a note, but never holds a slot or comes on an
end-of-slot sheet again, on any later day. A want waiting on its goods holds nothing (`passing/empty.py`, `holding`;
the walked-past mark is `State.wants_passed`, set by the end of the slot). It clears when a make of its recipe is committed, whatever the make
comes to, or when the player turns it down from its note, the same action as on a commission's note ("Turn it down"), but labelled by the want's own `decline` ("Leave them unsalted"), because the button must say what the player gives up, not read as turning down the carter or the eels.
Wilf's salt jar puts one up, so the empty jar is never the last thing said: Wilf takes his salve first, in his own line, so the
trade reads as done; the jar says the eels will wait for the carter; Wilf goes with the eels tipped into the tub; the want is on the wall, and the wait for the cart is the next thing on the counter. Josiah's salt comes on day 2's morning, and the eels can be salted
that morning (design rulings on #397, `engine/counter/wants.py`).

- **Rejected:** offering a sit when nothing is coming (a choice with one answer). Nothing arrives within a slot by
  an hour passing, so the front room's hourly sit is gone, and its vignette plays as the slot closes.
- **Rejected:** a wait offered inside a visit, beside letting the visitor go (both end the visit; the wait is a time
  skip, not a choice about the visitor).
- **Rejected:** offering the wait whenever the shop holds some of a recipe's inputs (with broad stock it fires almost
  every slot).

Most vignettes are ordinary village life. One in every `off_one_in` closings (content data, `front/idle.json`) is an
off customer: someone ordinary who is slightly wrong, the front room's early warning (design doc, "Horror"). The rate is
a shuffle bag drawn through Chance as a done front-room slot ends, so every run of that many closings holds exactly one
off vignette, and the seed decides which one it is. A second bag per season picks the vignette, so a winter day never
says a harvest line, and no vignette repeats before its season's pool has come round. A night closes on nothing, and
once an ending is fixed nothing is drawn.

The vignettes are read again and again across a year, so each season's bag is sized for the closings a run passes.
The simulator prints, for every run, per season, the slots closed on a vignette, the repeats and the pool
(`sim.vignettes`), a readout and never a failure. When content grows the year, that readout says which bag to grow. A
line read that often leans on no tic: no twist ending on every line, no appended beat after the sentence is done.

- **Rejected:** a rate as an independent roll per closing. It allows long droughts and streaks; a bag keeps the off
  customer rare and evenly spaced.
- **Rejected:** a vignette keyed on the save's state (a `when`). A pool that changes with the state breaks the bag's
  guarantee, so a hint that keys on the player's work rides on a played day as a regular's sign instead.

## The front room's ordinary customers

The design doc's morning is "a handful of villagers with small problems, diagnosed quickly, plus gossip", and the
customer who is slightly off only stands out against a run of ordinary ones (design session ruling on #344). So each
played morning brings ordinary customers after its story beats, each with a small reading and a line of village news.

- **What decides what.** How many come is written data: each played day's `customers` (`days.json`), per front-room
  slot, never a loose "around N". Who comes, and with what, is Chance's: the pool is `counter/customers.json`, each entry
  a plain diagnosis visit (one villager with one problem), and the draw is two shuffle bags a season, the first picking
  the villager, the second that villager's problem (`engine/counter/customers.py`). Since chance picks who, every
  customer is the same to progress: none pays, none moves trust (none is a patron), nothing goes on the ledger, nothing
  echoes, and none ever trades.
- **What serving one spends: an hour, never stock.** The remedy is a shelf preparation made up there and then, so every
  serve of a customer takes `SERVE_HOURS` (1 h, flat) of the slot through the same hours path as a wait or a trade, and
  takes nothing from stock (design ruling on #428). The case shows it before the commit as a figure, "Takes 1 h", from
  the counter view's `serve_hours`. With fewer hours left the server refuses the serve (`not_enough_hours`, or
  `slot_closed`) and says so in `serve_refused`; the page stands "Look into it" down as End stands down (#413), greyed,
  its name giving the reason, the card beside it showing the hours left, while "Let <name> go" stays live. The card
  says whose serve it costs, "Serving Ivy · Takes 1 h", the name from the visit's `who`, and the same name is the card's
  accessible name (#433). A cost is one kind of figure with one look wherever it is drawn: the customer's card, a
  mortar recipe and a want's note share one style rule. Letting a
  customer go is free. **No discount for mastery** (design ruling closing #430): hours are whole, so the only cheaper
  serve is a free one, which is the click-through this price stops (every recipe's falling hours likewise end at 1, never
  0). Mastery is paid back in real time instead: a player who knows a family reads its features and settles in
  fewer looks, and the serve still costs its hour. A second customer fitting into the slot was also ruled out, since it
  makes the seeded draw depend on play. The load check refuses a pool visit with a due day, a `when`, a guided First, a ring, an
  offer, or a reply that owes work, pays, asks terms or credits a patron (`content/customers/checks.py`).
- **The counts.** Day one has one, after Bryony and making's First, as the first diagnosis the player makes alone,
  and that customer always asks for the wrong remedy (`"customers_ask": "wrong"` on day one in `days.json`; design
  session ruling on #429): Bryony's guided First teaches that the ask isn't the need, so the first customer read alone
  backs it, and one handed what they asked for leaves on the missed exit that same morning; day
  two has one, after Josiah's cart, since two left a player who served both an hour short of the salt eels with nothing
  saying why (the want's note only dropped its line). With the note now showing the hours (#431) it stays at one: a
  player who served both would empty the counter with 1 h left, so the salt eels' step at the mortar, which waits for an
  empty counter, would come after the hours had ruled out its make (design ruling on #433). From day 4 to the ending
  day every played morning has three, for every player; afternoons have none (design ruling on #432). With two, a
  player who never does the keeping, or first does it on night 42 as most do, ran 9 to 10 hours, under the band.
  - **Retired: three only once the keeping is taught** (design ruling on #428). Mornings had two until the first
    keeping on `State.workings`, then three. The ruling on #432 retired it: once three came for everyone early on, a
    count that fell back to two for a player who never keeps read as the shop going quiet, so the count no longer
    depends on the workings at all.
  A day whose own beats bring most of the pool's villagers has fewer, since nobody comes twice in a day: the check
  refuses a count the pool cannot meet (`too_many_customers`). The counts are tuned by the simulator's
  hours, not by feel: `sim.hours` prints each policy's hours on ordinary customers (`customers=`) beside the 10 to 14
  hour band, read on `hours_model` as a relative check, not real playtime.
- **Who.** The named regulars the catalogue has a face for (Hob, Ivy, Amos and Wilf, and Nan in winter only, since by
  April she has died or been kept, and nothing kept comes in), each in their own voice. As named villagers they go in
  their own manner, so each has one served, one let-go and one missed exit shared by all their ordinary visits. A serve
  whose reply does not meet the real problem (the request, or neither) leaves with the missed exit, picked by the
  reply's `meets` field in `api/views/exits.py`, so the wrong pick most players make no longer gets the right one's
  thanks; it costs no trust, stock or hours, since a miss that costs would make letting go the safe play. The load check
  holds `meets` to the solver's verdict: a pool visit's `real_problem` outcomes are exactly its case's winners.
- **The readings** come from four families that share a feature table (the design doc's "pick a domain with shared
  features"): a chest (does it rattle, is there a fever), the hands (has the skin split, is it hot and red), the
  stomach (does it come after eating, is there a fever) and an ache (is it swollen, is it worse in damp weather). Each
  family's three conditions are met in readings whose truth differs, so the same table asks a different answer of a
  different visitor, and the remedies are shelf preparations made up on the spot (a goose-fat rub, horehound syrup,
  coltsfoot tea, elderberry syrup, a yarrow poultice, comfrey ointment, barley water, warmed ginger, peppermint water,
  willow-bark tea, a mustard plaster, a witch-hazel compress): no line has a jar taken down. **About a third of them
  ask for the right remedy** (design session ruling on #437), spread so every family and every regular has one: if the
  ask were always wrong, "never give what's asked" would be a rule the player could learn instead of reading the
  features, and the design doc's "a serve that looks wrong can be right" would never happen. Such a visit has one
  `real_problem` reply (the remedy asked for) and two `neither`; the rest have `real_problem`, `request` and `neither`.
  Which is which is the replies' `meets`, never the wording (`tests/content/customers/test_shipped.py` holds the share
  between a quarter and two fifths in each season's bag). Each reading has a size plan row and the solver's check, and is reached by the draw over
  the named seeds ("Every visit and case is reached").
- **The readings grow by season bag** (#520, the diagnosis ramp below): 2 features in winter and thaw, 3 in green, 4 in
  harvest. Days 1 to 13 fall in winter, so days 1 and 2 draw from it, and winter and thaw keep the readings and bags
  they had, in the same order, so their draws are unchanged. Every visit drawn before green comes in winter and
  thaw only (`seasons` in `customers.json`); green and harvest each draw a grown copy of every one of them
  (`<visit>_green`, `<visit>_harvest`), in the same order, so each grown bag holds as many visits per regular as the
  old all-season bag did and draws as many customers. A grown visit says its first visit's lines plus one new line
  per added feature, stated outright, before the village news, on a grown case (`<case>_green`, `<case>_harvest`) that
  keeps the family's features and adds its own: the chest asks whether it leaves them short of breath and whether it
  keeps them awake at night, the hands whether there's pus in it and whether it itches, the stomach whether they've
  been sick and whether it comes in cramps, the ache whether they've had it before and whether it eases once they're
  moving. A harvest case has a fourth condition (a tight chest, a weeping rash, colic, lumbago) that one of the
  family's remedies treats beside its own condition, so a harvest reading needs three marks read, where the earlier
  bags need two. The second winter's played days write no customers, so no reading is grown for it.
- **No pair comes again in a season.** A villager whose bag for the season is spent is out of the draw until the season
  turns, so no villager-and-problem pair repeats within a season, for every villager and not only those with one
  problem (Nan and Josiah have one each; design session ruling on #457). The seeded bags and the determinism are as
  they were; a slot with nobody left to draw brings fewer customers than it writes down. A "back again" opening is ruled
  out. Short mornings are the accepted price of no repeats within a season: `sim.customers_season` keeps each season's
  slots short in the readout, so a season that thins further shows. Nobody comes twice in a slot or on a day whose placed beats bring them. The simulator prints per run and season
  how many came, the repeats and the pool (`sim.customers`), as it does for the vignettes; the repeats are now 0, and
  `--reach` prints per policy and season the customers drawn against the written count, the slots short of it and the
  repeats over the runs (`sim.customers_season`), readouts and never failures. The pool grows from those readouts.
  The fourth family (the ache) was added for this rather than more faces: the only regulars with a face and no pool
  visits yet are Josiah, whom the bible brings on Tuesdays and Fridays, and Cobb, who comes on Thursdays and is the law,
  so at most a handful of thaw's mornings could take them; Agnes comes only once Nan is gone, which the seed cannot
  know. Wilf, at twelve, has no rheumatism. When every morning took three (#432), thaw's 39 customers ran past the
  regulars' bags and about one in five came again, so Ivy, Amos and Wilf each took one more visit, a reading they had
  none of yet: Ivy a bad stomach, Amos a festered thumb, Wilf a chill on the stomach. Hob already had the largest bag.
- **A round of villagers within each season.** Within a season, no villager comes twice while another with visits left
  who could have come that slot hasn't come once (design session ruling on #475, which the independent villager draw
  broke: one winter gave Ivy three visits before Nan her only one). A season deals its villagers in seeded, shuffled
  rounds from the stream the draw already uses, and a slot takes, of those who can come, the one with the fewest turns,
  earliest in that round's shuffle. A villager a filter passes over (day one's asked-wrong filter, a villager the day's own
  beats bring, or one already in the slot) keeps their turns, comes first once they can, and never holds the slot; a spent
  bag drops them. The simulator prints beside `sim.customers_season` the spread (largest count less smallest among the
  villagers with visits left, `spread`, and `spread_clear` without those the days away explain) and refuses any run that
  draws a villager twice while another available one with visits left has not come (`customer_round`,
  `sim/story/rounds.py`). It changes who is drawn on days 1 and 2 of a new game; save 6's replay and resume view were
  unchanged.
- **Letting one go leaves no record.** A customer let go records nothing on the save, so a let-go customer changes no
  result a later beat or the replay contract reads; one served records its outcome like any diagnosis, and its
  villager's page records the case once. Meeting is a separate fact from a result: `State.met` is the one record
  of who has been met, written wherever a beat of theirs reaches the counter (`meet` in `counter/visits.py`: a beat let
  go or acted on, a serve, a trade, a decline; a beat let go unreached writes nothing). A customer let go is met, so
  their arrival plays once in the game, even when a repeating scene of theirs is passed over again, and a story beat
  of theirs later opens with no second arrival (#482). The simulator fails an arrival that plays twice in a game, not
  only in a day. Its case counts toward the diagnosis ramp and the recipe floor, but never
  toward the promises kept that colour the shop's last morning: a walk-in served on the spot was never promised anything
  (design ruling on #428; "The patron who trusts you most picks the ending", Colouring).
- **No draw is kept on the state.** The streams' counts at any slot follow from the calendar and the content, so the
  draw is a pure function of the seed (`chance.py`, `nth`): the same seed brings the same customers to the same slot, and no command records a draw.

- **Rejected:** a new villager role for the customers, so that they use the shared exits. The ruling names the named
  regulars first, and a role belongs to the villager, so Hob cannot be a regular in his own visits and a customer in
  these; a named villager goes in their own manner anyway. Unnamed village types would need portraits the catalogue
  has not been picked for, and names the design session has not ruled on.
- **Rejected:** drawing the customers as a slot is entered and keeping them on the state. The count is already fixed by
  the calendar, so storing it would add state that says nothing new.
- **Rejected:** a pool bag of villager-and-problem pairs. Two pairs of one villager could come in one morning; drawing
  the villager first keeps them apart.

## Leaving to the menu comes back to the same place

The player may go to the menu at any point, load the save, and be exactly where they were: the same reply on the slip,
the same line of a scene, an introduction's line still
showing. Nothing they had not read is skipped.

Where the reader is is not game state, so it never goes in the log. Each save keeps one place beside it (`save_places`):
the log length and the showing (day, slot and the beat at the counter) it was written for, what the last command said
with the faces to draw it with, the slip's line, whether the pages are open, and an introduction's line. Every command
writes the place it leaves: a new reading of what it said at its first line, or, for a command that says nothing,
passes no day and leaves the same showing (a make at the mortar, a clue found on the shelves), the reading it found.
The page tells the server each time the reading moves (one write in flight, the newest waiting; the last write wins)
and draws the counter from the place on every load. The rules never read it, replay never sees it, and neither the
log's cap nor the daily command limit counts it. A place written at another log length, or for another showing (a
content change moved the beat), is passed over for the start of the current beat, which is where every save opened
before places were kept. Menu stays live through a guided First for the same reason.

A reload or a closed tab comes back the same way from a screen laid over the counter, where Menu cannot be reached.
The place also holds the screens open over the counter, bottom first: one sheet, the diagnosis, the opening's lines
or the back room, and over the back room one sheet or working. Each holds what the page drew on it that the rules
never saw: the wait whose costs are open on the calendar, the shelves' order, the grimoire's page, who each mortar card
is for, a working's or the diagnosis's pencilled plan, the opening's line, and whether the back room's table reads what
the place's command said or its note. The page tells the server whenever these change; the server holds them to their
shapes and to the order screens can stand in, and refuses any other write. A command's place opens no screen, and the
page writes what it still shows once the command lands. On load the page opens each screen again only while it still
can (the visit still at the counter, the working still offered and workable) and keeps only the plan that still fits
the case, so a stale screen falls back to the screen's start or to the counter. A charm picked up or a jar lifted is
kept too. A walk-through after a played commit is kept as which surface and visit it follows, and no text: reading
it, the server checks the log's last command is that commit and serves the save as it stood before it, from which the
page draws the header and the locked plan as the walk-through did. One the log does not bear out falls back to where
its Back leads, the counter's reply or the back room's table reading what the commit said. The opening's lines are
served through the command that signs, so a reload after signing reads them again from the same line. A name typed in
the ledger and not yet signed is the one thing kept in the browser rather than the place: it is the player's own words
before they are a command, so it never goes to the server or a log, and signing clears it; a browser whose storage is
missing or refuses shows the field empty.

- **Rejected:** a command per line read. It would grow the log by every tap, count against the cap and the daily
  limit, and make replay carry reading that changes nothing the rules know.
- **Rejected:** keeping the place in the browser. The page would decide what survives, and another device, or a
  cleared browser, would open somewhere else.

## A shelf is put in order in page state; its clue is the server's

The front room's arranging shelves are free time with an order to discover and no way to fail. Each jar's label
carries a piece of Ebba's pencil line, drawn across the shelf so the jars go back in her order; the pieces meet only
between jars whose places follow on, so the line itself is the live reading, and nothing is said in text. Moving a jar
spends no time and changes nothing, so it is page state and sends no command. The order is authored on the shelf
(`front/shelves.json`), never drawn by chance.

What a shelf shows once it is in order, and whether it shows anything, is the server's: the state view serves each
shelf's clue lines (`clue`, empty on a shelf that holds none), and the page only draws them. The first time the page
shows a clue it sends `find_clue(shelf)`, which takes no time and records the shelf on `State.clues`; a grimoire entry
keyed `{"clue": shelf}` is written after it, as any entry is, because the grimoire is the shopkeeper's memory and a clue
the player has to remember is a hidden note. The page only says what it showed; arranging stays its own.

Ebba's clue shows from day one, a seed for the mystery rather than a reward. It is a column of Saturdays with the same
number beside each, the water mark stuck for weeks and ending the week before she went (a stuck mark means the work
was done too hard, which is how the story bible has anyone who works too long end in the marsh). Climbing numbers
would mean the mark moved normally. Weekdays and numbers only, no dates. Its entry is
on her own villager page, which is open from the first morning (role `keeper`): the shopkeeper arrives knowing whose
shop this was. Every other villager's page still shows on meeting.

**Ebba walked out on 9 March** (fixed by Everyone else is all right's empty causeway, ruling on #110), before
the game opens; content that dates her going cites this. Her clue's last Saturday is the one before it, and the last
entries in her ledger fall before it too. The date lives once, as `went` on the book's opening (`book.json`); the load
check refuses a ledger entry dated after it and an Everyone else figure that doesn't move on its anniversary.

- **Rejected:** a command per move, or one that records the finished order. Either puts free, unrecorded play into the
  save's log for no reader.
- **Rejected:** a seeded shuffle for the order. An authored order can say something (her order, her clue); a drawn one
  says nothing.

## Making at the counter turns stock into a remedy; a kept thing doesn't change

A known recipe is made at the front counter (morning or afternoon) as one commitment: its hours are stated before the
player commits, its inputs come out of the shop's stock and one counter remedy goes in. A trade is paid from stock and
brings in what it offers. A recipe is known from the day and slot the content places it.

Mastery is felt as free time: a recipe's hours fall with the times it has been made (a list in its data, the last entry
holding after that, never rising), and the sheet states the hours the next make costs. A make that a kept input stops
does not count.

Diagnosing and handing over are separate. A diagnosis is committed at the counter or from the wall as before; when the
chosen remedy is one the shop must make, the commission stays on the wall, owing that remedy (a wrong diagnosis owes
its remedy too), and the villager answers what was promised. The remedy reaches them at once when the shop has one
free as they are served at the counter, or else when they call back for it ("A promised remedy is set aside, and
collected"), and only then does the villager say what the remedy meant. Owed
work with nothing set aside lapses on its due day like any other commission. This kept every save recorded before the split replayable (at the time; see the ruling on older saves above): a morning diagnosis that once handed over at
once now leaves the remedy owed. Front-counter work does nothing to a kept ingredient:
when an input is kept, it stays as it was, nothing is made, and the shop's one authored line for that recipe is all
that is said. This keys on the ingredient's `kept` field, never on words.

- **Rejected:** explaining why a kept thing didn't change. The first sign is meant to be noticed, not told.
- **Rejected:** refusing a diagnosis until the remedy is in stock. It broke the guided first puzzle in the morning and
  every saved log that had already served it.

## A promised remedy is set aside, and collected

There is no Hand over button: a button with no real choice behind it isn't a decision, since the diagnosis fixes what is
owed and holding it back means nothing in the rules. The choice that stays is the squeeze, when too many promises want
too little stock: the player decides who a scarce jar is for (owner direction on #347).

- **Setting one aside.** An owed commission's `set_aside` field holds the unit set aside for it, taken out of stock, so
  no one else can be given it: no trade, and none of the ordinary customers to come. There are two ways a remedy
  reaches a promise. At making, when one or more owed commissions with nothing set aside want the remedy, the make
  sheet asks who it is for: each of them, or the shelf (`make` with `aside`). With exactly one, that one is chosen and
  can be changed; with two or more nothing is chosen until the player picks. And a commission owing a remedy the shelf
  holds shows "Set one aside" on its wall note, free (`set_aside`). When two want one jar the player picks, and the
  other shows short and lapses on its due day as usual. The trade sheet's warnings count only what is on the shelf, so a
  unit set aside is already spoken for.
- **In hand, they take it then.** A villager served at the counter while the shop holds one of their remedy that is
  not set aside takes it in that beat: the hand-over runs with the serve, they say what it meant, and they go, on the
  `served` exit (`engine/counter/visits.py`, `serve`). The call-back is only for a remedy the shop has no free unit of
  when they are served. When the only one is set aside for someone else, they are served and owed, and that unit stays
  where it is: which promise a scarce jar goes to is the player's choice, never taken silently by a serve. A diagnosis
  committed from the wall, with the villager gone, leaves them owed as before (design ruling on #385).
- **A set-aside unit stays with its promise.** Once set aside, a unit goes only to the villager it was set aside for;
  "Set one aside" takes from the shelf, never from another promise. This holds only while no content owes one remedy
  twice at once, so the route floor (`--floor`) fails any run in which two promises with nothing set aside owe the
  same remedy (`sim/branches/floor.py`): content that makes that squeeze has to bring a rule for moving a unit with it.
- **The call-back.** Once a remedy is set aside, the villager calls back at the start of the next front-room slot the
  shopkeeper is awake for (morning or afternoon; never at night): their visit's return scene (`Visit.returns`, a line in
  the shop's voice naming them) comes first in that slot, and "Go on" sees them take it, say what it meant in their own
  words, and go, on the visit's `served` exit. Any beat of theirs that goes while a unit is set aside for them hands it
  over in that beat (Bryony still waiting on day four). The engine places the return (`engine/counter/aside.py`,
  `engine/slots.py`), keyed on the field, never on words. It is a beat, so the commission holds the ledger and no
  chapter skip passes it, even when the commission's due day is behind it (it never lapses, so it is open at dawn), and a wait that would pass the slot it calls back in is refused. It costs no hours.
- **What the wall says.** Until the return the wall note says whom the remedy was made for and when they call back
  ("Sleep tea, made for Bryony" over "Bryony calls back for it this afternoon."), the slot taken from the same function
  that places the return (`calls_back`), so the shown fact comes true. The note offers nothing: the return takes it.
- **Lapse.** A commission with a unit set aside by its due day is kept, even when the return falls after it; one with
  nothing set aside lapses as before. The simulator fails a set-aside remedy that lapses or whose return never comes
  (`sim/collected.py`), and the floor prints how many of its runs met two promises owing one remedy at once (any is a
  failure, above).
- **The guided First.** Day one's hand-over is Bryony's call-back: the make sheet asks who the sleep tea is for with
  Bryony chosen, the guide keeps it so, and she calls back in the afternoon.
- `HandOver` stays an engine command for the logs that hold it; the page never sends it. A log from before the
  call-back hands over with nothing set aside and the counter empty: the villager's return scene takes the counter and is
  played by that hand-over, so such a save replays to the same results.

- **Rejected:** a Hand over button (no choice behind it).
- **Rejected for now:** moving a set-aside unit between promises, since no content owes one remedy twice at once.
- **Rejected:** a call-back for a jar already on the shelf (an errand with no reason reads as the game stalling).
- **Rejected:** the button summoning the villager at once (an instant summoning; the timing has to be believable).
- **Rejected:** the earliest-due promise taking a contested jar automatically (it decides the squeeze for the player).

## Every shown number comes true

A supply date on the wall calendar, the hours on a commission, the cost of a working shown before committing: each one
holds, and one that doesn't is a defect. The calendar shows the next two days of supply for certain; beyond that is
rumour, and rumour is never presented as a promise. Ingredients are guaranteed for work accepted at the counter,
within its window; a diagnosis the player starts later from the wall has the shorter window they chose. One working
changes the days already shown: the one that pays the last years, whose price says the walk comes at dawn. From then
the calendar writes "You walk into the marsh." on the walk's day and shows nothing on it or after it, since nothing
else comes; the days it takes are not held to what they showed before (design ruling on #394). The server keeps that
to the end: the whole week is then served as certain days, the walk's day and every day after carrying no event or feast
(no rumoured square, so never the dashed "Nothing heard", which would promise something might still be heard), the page
leaves a deadline off them, and a wait for anything on or after the walk's day is refused, `past_the_walk` (design ruling
on #402). The
simulator checks this as an invariant
(`docs/engineering.md`, "Simulator").

## Every option works as worded, and none is offered twice

Duplicate and impossible options were a recurring bug in Ostmere. An option the rules can't honour is never shown; a
refused action pulses visually and never explains itself in text.

## A line plays once per showing

A scene or visit shows its lines once each time it comes to the counter, and the page keeps its place in them while the
same beat stays there: a make at the mortar, a page closed or any command that says nothing new redraws the counter
without reading the lines again (owner, on #346, after the sleep tea label played twice on day one). No line id is shown
twice in one day unless its scene carries `repeatable`, a field in the content. The simulator fails any steered run
that does, checking the lines each beat brings as it comes to the counter. Lines that ride in on later days are across
days, and unaffected.

## A beat at the counter stays until it goes

A beat whose `when` does not hold is passed over and can still come later in the slot, until a beat after it goes. So
something the player does while one beat is at the counter can make an earlier one come: a command that moves a
patron's trust, say, can bring a visit of theirs that waits on it.
The beat at the counter stays there, and the beats the command brought come right after it, ahead of the rest of the
slot (`State.next_up`, `engine/counter/order.py`). Before this the earlier beat took the counter's place and the report
came round again once it went (#352). When the same command also lets the beat at the counter go, the beats it brought
come next. So a beat that a command brings
is never lost: it comes next, after the beat at the counter if that stays. A beat passed over that is still not ready
when a later beat goes stays behind for the rest of the slot.
Every command ends in one function (`followed`, `engine/counter/let_go.py`): grimoire written, ending fixed, then the beats
the command brought held for next. Ending a slot lets each beat go by the same step as `Next()`, so it lets go exactly the
beats a run of `Next()` would, and the sheet previews that step (#462); a beat that waits on the entry the beat before
it writes comes in the same `Next()` (#471).

- **Rejected:** recording the beat at the counter as seen once something displaces it. That fixes scenes only. A
  displaced visit would have to go unasked, so a trade or ask visit would be lost to the order the player did things in.
- **Rejected:** putting every beat passed over behind the player once another reaches the counter. That would lose a
  visit brought on by what the player did at the counter, which the reach rulings (#307, #313) keep open until it comes.

## Choices are open sets

The answer to a story puzzle lives in the ordinary verbs: what is brewed, which job is taken or dropped, who is told
what, which payment is asked for. Being right never unlocks a special dialogue line or extra option, because a
conspicuous choice gives the answer away. Content carries this as data: an offer's answers are the same kinds of verbs
whether or not one of them is the clever one.

## Behaviour keys on fields, never on words

A villager's symptom, an ingredient's tags, a line's mood: anything the code acts on is an explicit field where the
content is authored. Nothing matches words in natural-language text to decide behaviour.

## Minigames teach by trying, not by text

Each minigame's first appearance is a tutorial puzzle worked into the story, a real visit rather than a separate
practice mode: tiny and fully guided, each step allowing exactly one action (only the glowing control acts, the rest
dimmed and inert), and each step saying why in a few words, naming the rule that makes it necessary. The phrases of
the request that matter are linked to the pieces they name, as data on the request's lines, never found by matching
words. A clue is always in the text (her break in speech, then a beat in the shop's voice for the yawn); the portrait carries
it too only when the owned art has the expression. At the end it walks through why the puzzle was solved that
way. Each later puzzle adds one idea while the guide steps back. In play a minigame takes the work surface alone, shows only its pieces, the goal and
a live reading after every step, and shows rules on demand. Difficulty is piece count, set per case and up to the working's ceiling (below); previews stay
everywhere, so difficulty never comes from hidden information. A working is plan, then commit: steps are pencilled in
for free, and its cost is paid only on commit. No minigame says "wrong answer"; a combination that contradicts the
grimoire fails visibly in the fiction and costs a retry. The page gets only the grimoire's public table of a case;
its truth and each remedy's `outcome` id stay on the server, since ids name the answer.

A solver checks every case: it has few winning answers, no shortcut, and the answers that win differ in something the
player cares about.

The workings arrive one at a time, in the story bible's beat order, each with its guided First, and each is learned
before the next one comes. Diagnosis is day one; making's First (open the mortar, make the tea) comes straight after
Bryony's visit that morning, so the mortar is the next thing lit while Ebba's label is at the counter. It is placed by a scene's `guides_make` (`app/client/src/counter/make/guide.ts`); the keeping is second, when Wat asks to renew Kit's. Its First is four charms on four places (milk tooth, bridle bit,
fen grass, wren's feather; design session, #304): the smallest tie that can later be released, since a releasing only
takes charms off and frees Kit only through a feather already on the cord, held back by the grass. Of the three rings
the four charms make, one holds. A ring released is the ring that was tied: the content load checks that a threaded
ring's releasing cord is one of its threading's holding rings (`app/gotobeds_app/content/rings/tied_released.py`).

- **Rejected:** a two-place First of three charms. Nothing on it could free Kit, so his releasing could not be the ring
  that was tied.
- **Rejected:** a releasing that threads a charm on first, and a later visit adding the feather. Each is a new rule to
  save a smaller tutorial.

The witch bottle, unthreading and forgetting each first appear at the patron beat that first needs them (owner, 2026-11-30).

Every guided First ends on one short line in the shop's voice saying this one is done, and one control that goes
straight back where the working leads, with nothing between them (owner, 2026-12-01). The line is a beat, not a lesson:
it never explains why the answer worked, and each working writes its own (`done` in the guide's data; diagnosis's is in
`app/client/src/diagnosis/guide/bryony_gran_tired.ts`). The per-step "why" lines and the line that ties a result to its
action stay. Rejected: a closing walk-back through why the puzzle was solved that way (it repeats the steps). Making's
First has no closing restatement, so it is unchanged.

No mechanic is introduced and then dropped: once taught, a working keeps coming back for the rest of the game, its
piece count rising slowly, some cases adding no piece, up to its ceiling. The witch bottle is the calling-back working, and nothing else. It tested as the most fun, so it
comes back most often: the patrons' callings-back (the drowned on flood night) and small ones regulars bring (Hob's
dog, Ivy's ring, Amos's church bell, Josiah's late wife's shawl; "A calling back is a sealed bottle"). Lettice's brother Jory is not one: in the story bible he walks back up out of
the fen once she has forgotten him, since nobody is left holding him, and sobering him is counter work. Each commission authors its own items and goal. The simulator
reports, per working, how often it is used and the longest gap between uses, as a readout, not a gate (owner,
2026-11-30).

Each working's piece count has a ceiling past which more pieces stop being fun ("No need to end with 100 pieces to
work through", owner, 2026-12-01). Past it, later cases vary structure at the same size: which herbs or charms, how
they are tied, what must stay. The ceilings are data in `app/gotobeds_app/content/data/workings/ceilings.json`, counted in the
pieces a case opens with:

| Working | Ceiling | Counted as |
|---|---|---|
| Diagnosis | 5 | features, and at most 4 conditions (`diagnosis_conditions`) |
| Witch bottle | 6 | items |
| Threading | 6 | charms |
| Unthreading | 5 | live charms with every earlier case on the ring released, and at each other start the case can meet |
| Forgetting | 6 | herbs (two rows of three fit the 28 em bundle) |

The playtest ranking behind them. Difficulty, easiest first: diagnosis, bottle, threading and forgetting (tied),
unthreading. Fun, most first: bottle, forgetting, diagnosis, threading, unthreading. How each ramps: diagnosis slowest per case, with the most room; the
bottle adds a piece every two or three cases; threading adds one rarely, at a patron's turning point; unthreading stays
flat, its difficulty coming from structure rather than size, since the story needs it often (Abner four times, Gran,
Kit, Mother Sedge); forgetting ramps slowly, like threading, and comes back more often than threading
because it is fun.

How often each working comes back follows the same ranking (owner, 2026-12-01, on #302): the more fun and the easier
ones come more often, the less fun or harder ones less often, and the easier ones ramp further. Diagnosis and the bottle
grow most; threading and the forgetting grow slowly; unthreading stays flat and varies its structure. This sits inside
what the story allows, and under the ceilings above.

**A release with one winning charm set plays as one tap; the guided First always plays** (design session, 2026-12-03,
#305). A releasing whose winning plans all take off the same charms, in whatever order, has nothing to decide, and it
already fails the solver's rule that the answers that win differ. So it is done from the back room's choices row in one
tap, with the price and note its slip would have shown, and no surface opens; the engine takes that set off. The count
is the solver's (`Check.sets`, read from the ring as it hangs, so a missed visit can change it), never a list of cases:
Abner's served-in-turn releases are one tap until his cord gives them two answers, which needs no code change. A case
with a guided First plays its surface whatever the count, since that is where the working is taught. The content checks
are unchanged: every case still passes the solver from every start, so a case that later gains a second answer is
already a sound puzzle.

Maud's releases served in turn have one winning set by construction (#518 search), so they play as one tap; unthreading
stays the rarest working, as the design doc ranks it (design session, 2026-12-03, #518).

Only the owner raises a
ceiling, after playtest, never to fit one case.

**Each working's case sizes follow a written plan** (owner, 2026-12-01, #317). A loose "around four or five" creeps to
the top and past it, one well-argued extra at a time, so the same file holds a size plan: each working's cases in the
order the player meets them, each with the pieces it is planned to open with, written before the cases are. The
content check at load fails a built case whose size is not its row's, or that has no row; a row whose case is not
built yet is not checked, and the readout shows it unbuilt. A size changes only by editing the plan in its own
reviewed change, signed off by the design session, never one case at a time. Leeway lives in the plan itself: holds,
and cases planned below the ceiling. The ceilings bound the plan: a row over its working's ceiling carries a `reason`,
written plainly, and so does any start of a releasing over it, as its own row naming the start by its settled
subjects. A releasing's start is counted only if the case can meet it: a releasing whose visits all wait on an earlier
one on the ring being done counts only starts after it (Maud's last visit comes only once her years are released). One
row is over today: Maud's years after both earlier visits were missed (the reason is beside it in the plan). The
simulator's `--reach` prints the plan against what is built, per working (`sim.sizes`: how many built cases at each
size, at the ceiling and over, and rows unbuilt; `sim.size`: each row, planned and built), a readout that never fails;
a working whose cases bunch at the ceiling is raised in review.

**Diagnosis ramps by the day a case comes** (owner, 2026-12-01, #303): 2 features in week one, 3 from about day 15,
4 from about day 120, and 5 for a few autumn cases, with 3 conditions rising to 4 alongside the 4s and 5s. The ramp
goes on the regulars' and patrons' own visits. Chance decides which pool reading comes on which day, so the pool ramps
by season bag instead (#520): 2 features in winter and thaw, 3 in green and 4 with a fourth condition in harvest ("The
front room's ordinary customers"). A grown case passes the same solver check as every case, so the bigger table asks for more marks read, never
a lucky guess. A fourth condition reuses one of the case's wrong
remedies (a remedy may treat two conditions), so it adds a reading to rule out without adding a story outcome. The
load check refuses a diagnosis case with more conditions than the plan's `diagnosis_conditions` (`too_many_conditions`).

- **Rejected:** a list of exceptions over loose ceilings (#297's proposal). It records each extra as it arrives, which
  is how a size creeps; the plan records the ramp before the cases.

- **Rejected:** rule text up front. Two cold tests found it unreadable ("too much"), and an unguided lesson that
  allowed any action taught nothing about cause and effect.

## Every mechanic is pointed at once, the first time it is needed

"Players need to be directed to things the first time or they'll miss entire mechanics" (the owner, 2026-12-02, after
reading the tester's first session). Every mechanic's first use is pointed at once, in the world, at the moment it is
first needed, and never again. Spelling a thing out is still fine where the player goes looking for it: a working's
rules on demand, the grimoire.

The workings keep their guided Firsts. Everything else is introduced the way the bar's controls are (#353 part D): a
step at a quiet moment, with the guide's highlight and one line in the shop's voice, a skip for each introduction, and
one Settings switch, "Introduce the shop", that turns them all off together. The list is data: each mechanic has an id,
the moment it is introduced, keyed on a field (the first want on the wall, the first night with work to do), and its
line. A want the shop can make now and the mortar are one introduction: it points at the mortar. A steered play of the
first days checks that each introduction comes before the first moment its mechanic is needed; a mechanic needed
before it has been introduced fails the check.

How it is built (#353 part D):

- **The list** is `front/introductions.json`, in priority order: each step has an id, `points_at` (a vocabulary action
  id, or `"wall"` for the notes on the counter's wall), `when` (one of a fixed set of moments, each a field of the
  state: a note on the wall, a wait offered, a want the shop can make now, a want that could be made by day while it is
  night, the first night with work in the back room, a night short of hours, a quiet moment, the slot passing), its
  line, and `greys` for a control on the bar. The engine decides the step now and the greyed controls
  (`engine/counter/introduce.py`) and the state view carries both; the page only draws them.
- **When a step comes.** In a quiet moment: nobody at the counter and no beat on screen, so a step never interrupts a
  visit or a guided First, and never shows under a visitor's last line (the slip's "Go on" clears a reply first; the
  page decides this, since the server cannot see the slip). Need beats spacing: a step whose thing is needed now (its
  `when` is one of `AT_NEED`: a note on the wall, a wait offered, a want the shop can make, night work, a short night,
  the slot passing) shows even in a moment another step has used. A step given ahead of need (the bar's controls, the
  shelves, the mortar's night line) comes one to a quiet moment, only where no step has been on screen in that slot; a
  greyed control tapped early uses up no moment. The first step in the list whose moment is now comes: the needed ones
  first, the wall's notes before the slot passing (whose Go on would pass the slot before the note was read), then the
  ones ahead of need. The grimoire, calendar, window and End have no fixed day: each comes at a free quiet moment or
  its first tap (design rulings on #413).
- **Used counts as introduced**, in every save, whatever the switch: as a command applies, each step whose target it
  used is recorded as done, never shown. The slot passing by an `end_slot` from a slot with nothing more in it; End by
  any other `end_slot`; the mortar (both its steps) by a `make` of a want's recipe; the back room by a working, a
  renewal or `stay_up`; staying up by `stay_up`; the offered wait by a `wait_for` of it; the calendar by any other
  `wait_for`; the wall's notes by `set_aside`, `hand_over` or a `decline` of a note on the wall; the shelves by
  `find_clue`. The grimoire and the window are only read, so nothing uses them.
- **Greyed** is dimmed in place, never hidden, with the control's name and focus kept. Only the bar's controls grey: a
  mechanic's step lights a control that has its own live and inert rules (the mortar is the make guide's on day 1).
  The cords have no step and are never greyed, since they do nothing yet; nor is the back room's jar shelf, which no
  step introduces.
- **Never blocking.** Nothing gates a command: a step pending or a control greyed makes no command refuse, and
  `introduce` costs no hours. Tapping a greyed control sends its `introduce`, says its line in the choices row, then
  opens it. Each step is passed with the shop's one "Go on" (the vocabulary's `go_on`, in the step's own foot), which
  marks that step done and nothing else; the step that points at the slot's own "Go on" is passed by that control.
  No control says "Skip": the switch below is the only way to turn the steps off.
- **The switch** "Introduce the shop" is a field of the save, set by its `name` command and turned by `introduce_shop`
  from the Settings row, which shows and turns the switch of the save the door opens; the browser keeps the last choice
  for the next new save, so a returning player can start a run with it off. Off ungreys everything and shows no
  steps; on again brings back only the steps not done, since the record of what was introduced is kept. A save from
  before introductions (a `name` with no `introduce`) starts with the switch on and its bar controls introduced, so
  nothing in a live run greys mid-story, while its mechanics' steps come at their moments. No logged command does
  anything different for a pending step: ending a slot with one pending draws the vignette as before
  (`app/tests/intro_contract/test_old_saves.py`).
- **The check** is `app/gotobeds_app/sim/branches/introduced.py`, in `--seeds 0`: two players with the switch on (one
  deciding the rest as the diligent player does, one as the obliging) play the first days, each doing every step as
  it comes. It fails when a command needs something whose step is not done yet (a want made, a back-room working, End
  from a slot that is not done, a wait chosen from the calendar), and when a state's only
  ways forward are greyed controls no step lights. The needs come from the commands, never from the step's own moment.
- **Rejected:** a separate tour engine beside the guided Firsts. The guided First's shape (one lit control, one line,
  the rest left alone) carries an introduction as it is; what it lacked was a record on the save, which is what the
  steps add. **Rejected:** one "Skip the tour" for all of them (owner, #353): each step has its own.

## Every visit and case is reached

Every visit in `visits.json` comes, and every case it carries (its diagnosis case, and
the ring, releasing, calling back or forgetting each reply owes) is taken on, in at least one steered run of the
simulator's `--seeds 0` sweep, or the build fails (owner, 2026-12-01, #318: content added where no player can reach it is
wasted). The list comes from the content, never a hand list, so a visit added with nothing that reaches it, or waiting
on a fate entry nobody can write before its day, fails `sim-sweep` naming it; there is no separate too-soon gate. The
steered runs are the branch, term-band and name runs, so a gated visit is reached through the branch run its `when`
already gets.
An ordinary customer's day is chance by design and never decides progress, so a pool visit is also reached when the
real draw brings it on any of seeds 1 to 50 (`DRAW_SEEDS`, a fixed set of draws read, not runs played; design session on #520).

## Per-patron trust, no global meter

Each of the four patrons keeps their own trust in the shopkeeper. Whoever trusts the shopkeeper most at the end decides
the ending, among the patrons whose way is finished; the rest of the rule is "The patron who trusts you most picks the
ending". Neglect changes what a patron says but never takes earned trust away.

Superseded 2026-11-30: this section said "count" and "the patron served most"; the story bible names it trust and
gives the ending more to read.

Trust shows along the way through bands, not the number: below 0 a patron is wary, from 3 (the bond) close, and even
between. Each patron's effects are content keyed on a band, by the same `when` a beat waits on another beat with
(`{"trust": "bryony", "is": ["close"]}`), so Bryony says "we" about the shop once close. The calendar shows a day's
expected visitors before trust can move, so a visit waiting on a band could make the calendar wrong, and the content
checks refuse one unless nothing can move that patron's trust by then. One function says the last day anything can
move it before the visit's day, and every source feeds it, each counted at its due day: a visit concluding with a reply
that moves that patron (their own, or one whose reply credits them), and a promise of theirs left owed, lapsing. Terms
move no trust ("Patrons pay on terms"), so they are not a source. The visit may wait on the band only when that last day
is more than the calendar's certain days before its own. Anything else waits on a band only as a scene. A reply that
concludes earns `worth`: 2 for a real problem, 1 for what was asked, or the `trust` the reply sets itself. Wat's offer on
day 150 is such a visit, since his last visit before it settles in April: while he is close he comes and teaches the
calling back, a commission owing its guided First, and otherwise Josiah, in a scene, says Wat is teaching someone in
Coldhythe.

Superseded 2026-12-01 (design ruling on #95): only scenes waited on a band, since a visit could make the calendar wrong.

The story bible's per-patron effects, as built (each a scene on a band unless it says otherwise):

- **Bryony.** Close, she says "we" (day 7). Any other band, she gets the keeper home over the step and goes, with no
  "we" (`bryony_sees_you_home`, after `bryony_never_asked`, in the slot `bryony_says_we` takes), so the walk to the third post
  ends indoors in every band and day 7's morning has no customers: the counter opens in the afternoon with nobody at it
  (owner, 2026-12-02, on #456). Wary, she leaves her basket on the step and goes without coming in (days
  15 and 40). She cannot be wary before day 13, so her day-10 gossip comes whatever her trust.
- **Wat.** Close, he warns of the Assessor the day before a visit that serves a notice or seals ("The Assessor reads
  the chalk"). Wary, his
  price goes up: a term may carry `trust`, the bands of the paying patron it is offered in, and on Mother Sedge's rings
  a wary Wat offers one horse chestnut where an even one offers two. The term taken is recorded by id, so what it
  showed is what is paid, wherever trust goes before the work is done.
- **Abner.** Close, he rethatches the roof for nothing (day 176). Wary, he stops coming in: he still comes to the
  counter for his visits, which nothing gates on his band, but knocks and waits on the step to be called in (day 125)
  or hangs about outside first (day 176).
- **Lettice.** Close, she passes on gossip (Abner sat in her snug while Maud stood outside, the morning he first comes
  in, day 31) and tells you to put your money away at the Bells. There is no tab to wipe, since nothing counts coin, so
  that is a line, not a mechanic (design ruling on #78). Wary, she hears everything late: her son's sleep tea (day 30)
  is the first promise of hers that can lapse, and the news she passes on while even or close (Cobb's April count, day
  41) comes a visit later instead (day 54), keyed on her band and on the first telling unseen, or not at all if she is
  no longer wary by then. Her offer of the two cups (day 120) waits on close.

An offer also keys on whether the patron has ever asked for a keeping (story bible, "Never asked, never owed"): a `when`
on `asked` (`{"asked": "bryony", "is": ["never"]}`), read from who asked for each keeping, and a `when` may list
conditions that must all hold. Bryony's offer at the May fair comes one of two ways: Ebba's way to the sundew, a scene,
while she is close and never asked, or, while she is close and has asked, her own asking to be kept at seventeen before
her birthday ten days off. Like a band, asking can still change, so only scenes wait on it, with one exception: an ask
visit marked `unannounced`, which the calendar never lists among the day's expected visitors, so it comes as a scene
does and its `when` is checked as a scene's (design ruling on #91: the fair scene opens the commission; the calendar
stays honest because it never claims her). An unannounced visit must have a `when`, since hiding a visit with no
condition only hides a visitor the calendar should show; an announced one still may not wait on trust or asking (ruling
on #176). Once it opens it is an ordinary offer: its due day and hours shown, declinable, with a named echo. Bryony's
asking is such a visit: one pick, since she is the asker and a
keeping works only on what the asker loves, so the shopkeeper cannot ask it for her; due in nine days, so the eve of her
birthday is the last night it can be threaded; her terms as on her other jobs. Her ring hangs a year from the night it
is threaded, like any ring the shopkeeper is first to tie. She answers it when she next brings the basket, on day 120:
still seventeen, with what she paid; eighteen and resigned to it, when she was let go unanswered; hurt, when the
shopkeeper said yes and let the night pass, a broken promise that costs her trust like any missed deadline; or the
echo, when it was turned down. Her ring falls slack a year on, past the last played day of every ending this route can
reach, so no line is written for it.

An earned bond has a floor (design doc, "Consequences"; Stardew's rule). Letting a visit go unserved moves nothing,
and a promise left to lapse is the shop's neglect, so the floor is on broken promises: once a patron's trust reaches
the bond, a lapsed promise lowers it no further than the bond. Below the bond, a broken promise still costs trust, as
the story bible says.

- **Rejected:** a global good/evil meter. It rewards one pole instead of reacting to each relationship.
- **Rejected:** a floor that rises with the highest trust ever reached. It needs a stored peak, and one bond is the
  only line the effects key on.
- **Rejected:** an offer that owes work made of a scene on its day and a visit days later, waiting on the scene. The
  patron would come twice for one offer.

## A way's page shows when it can no longer be finished

Each patron's way back to Ebba is one page of her notes, a section of the grimoire (story bible, "Committing to a way";
design doc, "Paths, scarcity and switching"). The page is grimoire entries about that way: Ebba's own lines are on it
from the start (half a calling-back on Wat's, Maud on Abner's, a line on Bryony's), and each other piece is written in,
once, as the patron is served. One piece finishes the way: the patron's offer of it, so Bryony's way is finished when
she offers Ebba's way to the sundew, Wat's when he teaches the calling back, and Lettice's when she offers the two
cups, where the shopkeeper is the one who forgets. A page shows once its patron is met or a piece is written; pieces not yet written
show as blank lines whose words the page never receives. Progress is the pieces written, derived from the save.

Whether the way can still be finished is one engine function (`reach`), which the API serves, the page draws and the
simulator checks. It reads the finishing piece's `when` against where the calendar places the beats still to come, the
ledger, the results recorded, and each patron's trust: at most every visit still possible ending in its best `meets`,
counting once the visits only one of which can move trust, and a remedy owed at the counter moving it only from the
first place it can be handed over (as the villager is served, else at the next beat of theirs or their call-back,
`engine/passing/handed.py`), and night work owed (a threading, releasing, calling back or forgetting) moving it only from that day's night, after the day's beats. It is an upper bound, so "too late" is always true. The
order of beats within a slot counts: anything the player does before a beat comes, such as handing over what an earlier
visit that morning was owed, can move what that beat waits on, so a visit later in the slot is still reachable through
one earlier in it. On Wat's fourth visit's day, Kit's sleep tea handed over as he is served, or set aside by noon so he
calls back for it first thing that afternoon, can bring his trust to close before his second offer of the calling
comes; once the afternoon begins with nothing set aside he cannot call back before it, and the way reads closed. Until
the tea is owed the last chance is the whole day (Saltcote, served from the wall after noon, still brings him to close);
once it is owed, it is that morning (design ruling on #385). The same function decides whether a
visit that could finish the way can still come, so a second chance such as Wat's keeps the way open exactly as long as
it can still arrive (design ruling on #307, 2026-12-01: fix the reading, keep the re-offer). The simulator fails a way
shown closed that opens again, and a way shown closed when a visit that could finish it comes to the counter: the
finishing piece's beat or the visit offering it again, with the rest of the piece's `when` already holding. Every
simulated run checks both, the steered branch runs included. While a way is open, its page names the last chance: the visit on
the calendar, earliest deadline first, that would close it by going unserved, with the last day on which serving it
still keeps the way open. That day is read from the same function, with the visit served no earlier than that day, so
it counts the later beat that needs the result, not only the visit's own due day: on Wat's fourth visit's day, Kit's
visit is due on day 250, but handing over the tea lifts Wat's trust in time only before his second offer of the calling
comes that afternoon, so the page says day 246 (#313). A chance can end within its day, as Wat's ends with that
morning once the tea is owed, so the reading also gives the last slot of that day that keeps the way open (none when the whole day does,
#321), and the page says "by the end of the morning on Monday 2 March" in place of "by Monday 2 March". A commission
with a remedy set aside never lapses, so it is never a last chance: nothing is left for the player to do by a date. A visit
placed later in the slot the player is in counts as on the calendar when it comes to the counter as the rest of the slot
goes, each beat before it let go, by the step the end of the slot takes (`let_go_next`, walked by `reaches_counter`), never on the strength of a `when` that could hold in some play that does not happen: on Wat's fourth visit's afternoon, with Kit's sleep tea set aside, his call-back comes first
and settling it brings his trust to close, so his second offer of the calling is the last chance that afternoon, and the
way no longer closes there while the page says "Still open" (#464, #468). Until the calendar shows such a visit, the page says "Still open", since the notes never know more than the calendar does
(design ruling on #93, 2026-12-01). The simulator fails a way still open after its last chance went unserved, or still
open once a slot past its end begins with that visit unserved, a way that closes with time alone (no visit's standing,
trust or asking changed, and no working done) in or before the last slot that keeps it open, and a way that closes through a visit that was not on the calendar the
moment before, so "Still open" never turns into "Too late to finish" with no warning between. That warning is what "while there is still time to choose" means: the player sees
the point of no return before passing it. The working that pays the last years is such a point: the walk at the next dawn is certain
from then, so the days after it read as the marsh's that night, and every way the walk ends reads "Too late to finish" on
the working itself, whose price already said so, never at the dawn with nothing done (#391). The foot reads "Last chance: Bryony, by Monday 2 March", "Still open", "Too
late to finish" or "Finished", the date written as the calendar writes it. A way whose finishing piece is not in content yet says nothing
about reach, never a guess.

- **Rejected:** storing progress per way. Every piece is already a written-once grimoire entry, as trust bands and the
  marsh's hold are already derived.
- **Rejected:** a page finished only when every piece is written. The offer keys on trust and asking, not on each visit,
  and a missed visit has a later one that makes up for it; a finished page can keep a blank line.
- **Rejected:** working out whether every way can be finished together. Which ways to give up is the player's choice;
  each page tells the truth about its own way.

## The patron who trusts you most picks the ending

The ending is decided on day 284, the day after Martinmas (`app/gotobeds_app/engine/endings/`). The bible does not say
what ends the year. Martinmas is the last day any patron's work can be done (Abner's last visit is due by it, so its
work can still be done that night), so the next morning is the first on which nothing can change the rule's inputs
(design call on #104). Before that day no ending is reached, unless the shopkeeper walks into the marsh. The rule,
first that applies, so The shop beats Everyone else is all right, which beats Spread thin (story bible, Story tab,
"Endings"; design rulings on #104 and #217):

1. **Into the marsh**: from the dawn after the night of the working that brought the years spent to 45, whatever the
   day and whatever any patron's trust ("no patron's trust stops the work taking you"). It can only come before the
   ending day, since no working is done after it.
2. **The shop**: the back room was never opened, so the save has no working.
3. **Everyone else is all right**: no keeping, calling back or forgetting, and each patron's fate met (ruling on #270:
   not every real problem, since each of thirteen visits was then a single point of failure). **A fate is the patron
   letting go, which is exactly their name written on Ebba's list** (design ruling on #270 and #287, 2026-12-01, which
   replaced "the fate the scene shows"): any of that patron's letting-go entries meets it ("A name on Ebba's list is
   written once, and the water mark moves"), so the ending, whose last scene writes the shopkeeper's line once all four
   names are written, always ends with it. The bible defines the ending as "for once nobody in Mardle is holding on too
   hard, you included". Each `fates` entry on the ending's row names a patron and, in `not_by`, any of their entries that
   writes the name for every other reader without meeting this ending; the row copies no visit, since each entry's
   `learned` is what can meet it. Wat's fate is Kit released and growing (`kit_grows`) only (amendment, 2026-12-01): the
   bible's scene is "Kit has new boots and has been asked what he wants", and an ending warm for everyone else cannot
   have Kit dead, so the easy end is his `not_by`. Being asked is not letting go: `wat_told`, `wat_kit_supper` and the
   angelica draught are steps toward a fate and meet none. The absolute rules are unchanged. One reading answers it
   (`engine/endings/fixed.py`): the ending rule, the reach bound, the simulator's steering, the route floor and the
   content checks all go through it, and a scene keys on a fate with a `when` on `fate` naming the entries it reads
   (`{"fate": "abner", "is": ["list_abner_water"]}`), which holds once one of them is written; `"unmet"` holds while
   none is. A test refuses two scenes with the same lines that differ only in which of a fate's entries they read.
   Bryony's Spread thin wedding called off and Tom's forgetting read her fate by the two entries her day-54 news writes,
   so they mean "she told Tom no herself" and never Gran's release. The day-54 news is two scenes, one per visit that
   tells her (`bryony_called_it_off`, `bryony_called_it_off_late`), since each writes its own entry. Kit's and Maud's
   clauses in the other endings read whether their keeping was released.
4. **Spread thin**: no way is finished. Bryony's page has a piece written on day 7 in every game, so the bible's
   "started ways" asks nothing more.
5. Otherwise the top patron is the most trusted of those whose way is finished (ties to the way finished first, then
   content order), and the second the most trusted of the others (ties to content order). The pair's mix plays when
   both trust the shopkeeper (above 0), the second at least three-quarters as much as the top, and the ways the mix's
   row requires stand so: The broker and Led home need both ways finished; Boots that fit needs Wat's finished and
   Bryony's not, since in it the nine nights never happened (design ruling on #104), and Kit still kept when Wat's arc
   ends, since in it Bryony takes over his keeping (ruling on #258). That last is the row's `when`, a list of conditions
   on beats' results read as any `when` reads them (`wat_kit_grow` and `wat_kit_cough` left where Kit is still nine).
   Otherwise the top patron's ending plays with the second at the door. Because The broker and Led home need both ways, a player must be able to finish
   both in one run inside the trust rule: at least two distinct schedules for each, played by the steered simulator
   player from a new game, finish both ways and reach the mix (`app/tests/ending_contract/mixes/test_mix_schedules.py`). If a
   content change leaves fewer, the content changes (a deadline, a night, the order of beats, a recovery visit), never
   the rule (owner ruling on #104 and #111). The rule covers every ending, so Boots that fit has two such schedules too.

**The ending is fixed once reached.** The dawn that reaches it (the ending day's, or the walk's) writes it on
`State.ending` (`fix`, run at every dawn after what it finds past due, and after every command beside the grimoire's),
so the rest of that day is played with it fixed, and from then on the ending is that value. Recording it on the state is
smaller than recomputing from the state as of the ending day, which the save does not keep, and it replays exactly,
since it is written by the same deterministic step every replay runs.

**Colouring.** Every ending but The shop is coloured by the cost paid most often (the marsh too, never light, since its
years alone are more payments than `LIGHT_MOST`): years (each keeping or calling back paid, renewals included), sleep
(each morning slept through) or memories (each forgetting), ties in that order. It counts payments, not units, because a
forgetting burns several memories at once. At most `LIGHT_MOST` payments in all gives the light version. Everyone else
is all right can only be sleep or light, since no keeping, calling back or forgetting is worked in it, so a scene keyed
on another of its colourings is refused by the content check (story bible: "two versions"). The shop is
coloured by promises kept at the counter, the diagnosis and ask visits concluded there with one of their outcomes: few,
some or many customers on the last morning. The front room's ordinary customers are not among them, since a walk-in
served on the spot was never promised anything; they count toward the diagnosis ramp and the recipe floor only
(design ruling on #428). Every threshold is a placeholder the simulator reads out.

**One scene mechanism.** A scene keys on the ending through a `when` on `ending` naming colourings
(`{"ending": "the_shop", "is": ["few"]}`), and on the patron at its door through a `when` on `door`
(`{"door": "nine_nights", "is": ["wat"]}`, `"none"` for an ending nobody stands at). A listed `when` adds the other
conditions, so each thing the endings must react to is already readable:

- what was asked of each patron, through a `when` on `terms` (design ruling on #96). It reads the last job that paid,
  so a scene answering one job names that job's result beside it: Abner's day-276 releasing, his last, is
  `abner_maud_changing` standing `maud_changing`;
- Kit sent to Saltcote, the later April count's plus one, through `wat_kit_cough` standing `kit_to_saltcote` (ruling on
  #98). No ending plays after the next April's count, so none shows the number;
- Nan living into the second winter, for her scarf, through `bryony_keep_gran` standing `gran_kept`, exactly while the
  count's `agnes` child stands;
- Abner's day-276 offers turned down: his last visit has no played day after it but the ending's, so the ending
  morning carries their echoes, `echo_abner_maud_changing` and `echo_abner_maud_water`, keyed on `declined` (#87), and
  they come whichever ending plays;
- which patrons' ways were started, for Spread thin's last week, through a `when` on `way`
  (`{"way": "wat", "is": ["started"]}`, states `unstarted`, `started` and `finished`, read from the pieces written on
  that patron's page, `standing/pages.py`). A piece can still be written before the ending, so only scenes wait on it;
- where each of Mother Sedge's rings stands, for Wat's line in Spread thin, through a `when` on `ring`
  (`{"ring": "sedge_alms", "is": ["lapsed"]}`, states `unhung`, `hung`, `lapsed`, `let_go` and `released`, from the wall
  and `State.released`, `back_room/wall.py`). Scenes only, as for `way`.

A visit may not wait on an ending, a beat that waits on one is placed on or after the ending day, and
`story/endings.json` names each patron's ending, each pair's mix and the four other kinds once each. The simulator
reads out each run's ending and fails one whose id, colouring or door changes once reached, or that broke the rule when
reached (the marsh before the walk's dawn or any other ending after it, The shop with a working done, Spread thin with
a way finished, a patron's ending with no finished way or its own patron at the door, a mix with a patron's trust at 0
or below or a way its row requires not standing so). No run is steered to an ending, so the scenes waiting on one are
named as not checked.

Into the marsh is built (draft lines from canon): at dawn the back door open and the fog in as far as the brewing table,
the shop not opened; the colouring (grey long before your time, the lamp still lit, the blank labels); on the next clear
morning a figure on the causeway where Ebba stood; and, when Ebba's list holds names (a `when` on the hold's `names`),
the list pinned beside her notes with them on it. That scene shows the list itself beside its line, the names in the
shopkeeper's hand as her notes show them (design ruling on #217: a count of names is not the image); the scene's
`shows_list` asks for it, and the counter view carries the list's own fields. Its scenes are the ending row's `scenes`, which come that morning and
nothing else that day, since the walk falls on whatever dawn follows the night the years run out, which no played day
can name.

The shop is built: the last morning (its linctus known in three parishes, Mr Cobb's report clean, Hob's milk going sour
on time), its customers by colouring, Wat at the window if Kit went to Saltcote, and a new label in the shopkeeper's
hand beside Ebba's. That label is the counter's label row's own kept label, written by the scene's `keep_label` step
(`State.kept_label` holds the scene's id) and drawn as Sent home's named label is, in the shopkeeper's upright hand. It
reads "Chest linctus", the name Ebba's book gives it, and the words are the scene's `label` in content (design ruling
on #417).

Nine nights is built, and plays at the next year's nine nights, since the water is lowest then. Once the ending is fixed
the ledger and the wall are frozen, so the chapter skip from the ending day lands on the first of them, Tuesday 16 March
(day 408), with nothing passing but the dates. At dusk Bryony sets out along Ebba's way to the sundew, the route the
bible gives her; the lamp goes in the window and the back room stays dark, because the calendar closes those nights in
this ending. The nights pass in one skip to Lady Day (day 417), the ninth morning: Bryony's reports at the back door,
then Ebba in, muddy to the knee, then the colouring, then the patron at the door. What it reads, each through a `when`:
Nan alive (her finished scarf at dusk, and in the light version Bryony's answer when Ebba asks after her), Bryony's
terms for Gran's keeping (a sundew, from this same route, or nothing), and the patron at the door, a scene each for Wat,
Abner and Lettice. Its two played days come in every save, but their beats wait on the ending, so another ending passes
them with nothing shown. Smallest calls (draft): two played days rather than one per morning, with the reports gathered
on the ninth; the dusk in the afternoon slot; the sundew line naming Gran's keeping, since in this ending it is the only
job Bryony can have paid terms on (asking for the cottage or for herself ties her, which closes her way). For the same
reason no clause reads her keeping at seventeen: a Bryony who asked for it can never reach this ending.

Honest prices is built, on two played days. At dusk on the ending day Wat brings a bottle and honey, the shopkeeper
seals the calling at the waterline with something of Ebba's, and she comes up the causeway exactly as she went and stops
at the back step, which nothing kept can cross. The calling is told in the scene, not played as a working, since no
working is done after the ending. The chapter skip from that dusk lands on Christmas (day 327), a year after Kit asked
Wat to stop his keeping: tea over the step and the jars she says are mislabelled, the keepings you and Wat do for three
parishes, Mr Cobb at the back door, then the colouring, then Kit, then the patron at the door, and last the shopkeeper
steps out over the sill to sit beside her, because she can never come in (story bible, Story tab, "Honest prices").
What it reads, each through a `when`: Wat's terms, which set how the two of you price the work (a rarity, a secret, or
nothing); Kit's fate, one clause in every version (ruling on #106): new boots if he was let grow (`wat_kit_grow`
standing `kit_grows`), a letter from Saltcote (`wat_kit_cough` standing `kit_to_saltcote`), Wat alone with a black band
on his sleeve after the easy end (`wat_easy_end`), or otherwise Kit at the step, still nine, in boots that fit; and the
patron at the door, a scene each for Bryony, Abner and Lettice. The light version's own scene is the news of the
winters Ebba missed, told over the step, so its warmth comes from her and the shopkeeper, not from Kit being well.
Smallest calls
(draft): the calling at the ending day's dusk rather than a later night, and Christmas for the routine, since the
bible gives no date and the years, sleep and three parishes all need time to pass.

Something new is built, on the ending day alone, at dusk (day 284, afternoon), since the bible says only "in November"
and the ending day is 12 November (design ruling on #107). It opens on the bible's "all one autumn": every morning
Abner carried the cord you unpicked for Ebba out past the third post, so the walk-in lands as the end of a season. This
afternoon he comes back with the cord because she wasn't there; then Ebba walks in at the back door, over the step,
grey at the temples and coughing, ageing again from the March morning she left, and is cross about the back room. The
carrying is told in the scene, not played, since no working is done after the ending. Then Maud's fate, the colouring,
the patron at the door, and the night: she sleeps on the sleep you gave up, except in the sleep version, where you
don't sleep at all and, having slept on the sleep you gave up, she sits up with you at the counter (story bible, Story
tab, "Something new"). What it reads, each through a `when`: Maud's fate, in every colouring, each reading differently
(ruling on #107): released whole (`abner_maud_changing` standing `maud_changing`), Abner brings a new pie from her; let
out only to the grey hair, she is cross with him about the gate and has still only the one grey hair; never released,
it is still her twelfth of October, the same pie on his table and the same question about the gate; let go to the
water (`abner_maud_water` standing `abner_let_go`), Abner comes alone. Exactly one fate shows for every result her
last three visits can leave, read from the shipped visits, so a result added later fails the ending's tests. Then
Abner's terms for her whole release, the job no visit of his answers, and the patron at the door, a scene each for
Bryony, Wat and Lettice. The bible's light-version pie from Maud is her fate clause, the pattern the #106 ruling
set for Kit's boots, so it shows whenever she was released whole and never when she went back to the water; the light
version's warmth is you and Ebba looking the same age. Ebba's last words to Abner are not in it; he gives them at his offer.

Sent home is built, on two played days. At closing on the ending day Lettice fills the second of the two cups she left
on day 120. She doesn't drink: the first cup is hers, the one she drank from in spring to forget her brother, and
drinking again would cost her someone else, so it stands empty beside the shopkeeper, who drinks to Ebba from the second
and forgets her (ruling on #108). By morning a row of labels has gone blank. The forgetting is told in the scene, not played as
a working, as Honest prices tells its calling, and it is paid here rather than mid-year (design ruling on #101). It is
written into the save as the ending's own scene steps: the drinking blanks every recipe's label (`State.forgotten`, so the
counter's row of blank labels shows them) and sets `State.forgot_ebba`, after which the page names nothing as hers (the
row of jars, her notes in the grimoire, her recipe book while the county has it). On a foggy morning at the end of
November (day 302, a fog day in the calendar's weather) a woman comes in the front door who knows every jar, calls the shopkeeper by name and asks why the sign is in their handwriting. Memories are
always heavy here (story bible, Story tab, "Sent home"), so every version has her write the blank labels back in, which
clears them from the save; the memories, years and sleep versions keep one label the shopkeeper can't place, years and sleep adding their own sign (the
face in the glass, four in the morning), and the light version's kept label is in the shopkeeper's own hand with her
name on it. The kept label is written too (`State.kept_label`) and stays beside the counter's row of labels, in the
light version with her name in the shopkeeper's hand. Then the patron at the door, a scene each for Bryony, Wat and Abner, and last she has two cups down before
the kettle boils. What it reads, each through a `when`: Lettice's own forgetting, over the cups, in every version
(`lettice_forget` standing `brother_burnt`, or not), exactly one clause for every result the shipped visit can leave.
Lettice's line over the cups, which every version shares, never names her brother, since in one version she no longer remembers him; the
shopkeeper's narration does. Smallest calls (draft): the cups at the ending day's closing; every recipe's label blanked
rather than only those made, so the row the line promises is there in every save; and the mastery the blanking reset
staying reset once the labels are written back, since nothing is made after the ending.

Spread thin is built, as a last week at the counter (story bible, Story tab, "Spread thin"). It has to read as the
honest result of spreading yourself thin, never a punishment, so every patron who comes in was partly helped and says
what that help came to, nobody scolds, and the last morning names the cause: you held on hard enough to bring Ebba to
the first post, and no way was finished to bring her the last few yards. On the ending day's morning Ebba's notes
have every page you wrote on stopping partway down, the rings still hang on the wall while any keeping stands
(`hold` `spread` above `none`), and, when the mark stuck two weeks or more running at any point in the year (`hold`
`longest_stuck`), the sexton chalked the same mark for weeks earlier in the year. It reads the longest run, in the past
tense, because by the ending day the work has wound down and the mark as it stands can't be stuck (design ruling on
#388); the line names no season, since the run the simulator finds falls in mid-March, in the calendar's thaw. The week
runs from Lady Day of year two (design ruling on #109), since the bible has Bryony bring the basket on her way to church
at Lady Day, and the year-one Lady Day is long past: Bryony on day 417, Wat on 419, Abner on 421, Lettice on 423, each only when their way was started
(a `when` on `way`; Bryony's always is). Ebba stands at the first post on day 429, the first clear morning after Lady
Day, because the calendar's fog leaves no clear morning between late October and March, and the colouring follows: the
sleep version opens on the shape seen from the counter at four in the morning, the light one closes on next year's
almanac. Each patron's fate is a clause keyed on its own result, in every version (ruling on #106), exactly one for
every result the shipped visits can leave. Bryony's wedding maps on whether the year-one wedding happened (ruling on
#109): where it didn't, she marries Tom at this Lady Day after all, in her wedding dress, because she called it off
herself (her fate read by the entries her day-54 news writes, so by either visit) or Tom's cough put it off (`tom_cough`); where it went ahead she is already a
wife and brings the basket one last time. Whether she could still walk the route reads whether she ever asked for a
keeping (a `when` on `asked`); a tied Bryony says she can't, without looking at you. Kept at seventeen
(`bryony_asks_seventeen` standing `bryony_kept`), she is a year older by the parish book with the face she had at the May
fair, her ring still on its peg; every other result of that ask leaves her as the other clauses say. Wat's line on Mother Sedge's
keepings keeps the bible's sting where it is true, read from where each of her rings stands (a `when` on `ring`): once
any lapsed, he has found someone else to renew them, "the wrong one included" when the almswoman's ring, the one kept
for the wrong reason, is among those that lapsed; with none lapsed, his trade goes to a woman in Coldhythe. Kit grown, at Saltcote, given an easy end or still kept and nine, as Honest
prices reads him; Maud's four fates, as Something new reads them; Lettice's forgetting of her brother, her boy still
walking, then Lettice herself walking in her sleep. Helping her boy (asleep on the tea, or home from the reeds since she
followed him) brings her trust to close on top of her confession, and her cups then finish her way, so those two fates
come only when her way is unstarted: she comes in that morning for her boy alone (design ruling on #389).
Ebba's figure moves to the first post on day 429 (a `figures` entry on the ending).

Everyone else is all right is built, on three played days. On the ending day's afternoon people come in who don't need
anything much, and each patron's fate is read from that patron's own result, in both versions (ruling on #106: a clause
for every fate the ending touches): Bryony told Tom no again at the harvest supper and sleeps; Lettice has told the bar
about the door; Wat asked Kit what he wants for Christmas; Maud made Abner rehang the gate, or, walked to the water,
Abner slept till it was light. Each clause reads the entry on Ebba's list that met the fate (a `when` on `fate`), so its
lines hold whichever route came: Bryony's by her day-54 news after `bryony_tom_cough` (`bryony_told`) or the second
chance eight days before the wedding, `bryony_tom_again` (`bryony_told_again`); Lettice's by the coat burning, at
`lettice_coat` or, when she said what she did at `lettice_coat_held`, at her next beat (`lettice_coat_burns_late`, on
day 31); Wat's by Kit released at `wat_kit_grow` or its make-up `wat_kit_again`; Maud's by `abner_maud_changing`
(`maud_changing`) or `abner_maud_water` (`abner_let_go`), each with its own clause. Gran's release and letting the
cottage go have no clause: each waits on a visit whose every reply is a keeping, which rules the ending out. Then Cobb's April count of forty, Agnes growing in the
lane (`bryony_keep_gran` unkept), and, with all four names written (a `when` on the hold's `names`), the chalk on the
church door moving and Hob's milk turning. On the next clear morning, Tuesday 9 March (day 401), the date Ebba walked out and the first day after
the ending the calendar lists no weather for, the causeway is empty to the last post; the shopkeeper writes their own
name on the last line of Ebba's list, shown beside the scene. In the sleep version it is four in the morning at the
counter and they can't tell whether what they feel is relief; in the light version they slept, and stand in the open
doorway. On the Friday (day 404, a cart day) Josiah passed a woman on the Coldhythe road at first light who wouldn't
give her name or take a ride, and the game says nothing more (story bible, Magic rules, Decisions, "Hardest ending":
released means free, and free includes not coming back). Smallest calls (draft): the village on the ending day rather
than a last week at the counter, and the clear ninth of March for the empty causeway, since November has no clear
morning after the ending day. The window draws that morning's causeway empty, since this ending moves Ebba off it from
day 401.

The broker is built, on two played days. At dusk on the ending day Wat brings the bottle and you seal the calling at the
waterline, as in Honest prices, and Ebba comes back to the back step still kept; Abner, with a lamp, quotes Ebba's page on
Maud: a keeping can be let out a little at a time, like letting out a hem. Kit's fate and Maud's fate are told there, one
clause each for every result their visits can leave (ruling on #106), read as Honest prices and Something new read them,
and Abner's terms for Maud's whole release are answered beside `maud_changing` (#188). All winter you let the calling out
a little each evening, and at dusk on Candlemas (day 366) she crosses the doorstep; the queue at the back door has Mr
Cobb, the inspector, in it, because you are the only one in the fen who can keep and release both (story bible, Story
tab, "The broker"). Years against sleep always decides whether she stays, as the bible says (ruling on #258): years
heavier (the calling's price, ties included, as colouring ties go), she stays; sleep heavier (the releasing's), she goes
free at four in the morning, out of the front door toward the Coldhythe road. A scene reads that through a `when` on
`heavier` (`{"heavier": ["years", "sleep"], "is": ["years"]}`), naming any two distinct costs and which of the two was
paid more often, by the payment count and tie order colouring uses (`endings/colour.py`, `heavier`), so a later ending
that compares two costs adds no token; the costs move until the ending is fixed, so the content checks refuse one in a
`when` that names no ending (`heavier_unended`), and a list that is not exactly two distinct known costs. Memories never decides: when it is the
heaviest cost it only adds its sign, the blank labels, which she writes back in if she stays and which stay blank if she
goes. Light: she stays, and you turn Mr Cobb away. She has crossed the doorstep in every version, so Ebba is off the
causeway from the ending day (ruling on #258). Abner's line for #90 is not in it.

Led home is built, on two played days. At closing on the ending day Lettice fills the two cups and you drink the second,
as in Sent home, with her clause on her own forgetting, and the forgetting is Sent home's too (owner ruling on #111: one
drink, one effect): the scene's step is `forget_ebba`, so every label blanks and `State.forgot_ebba` is set. She still
"knows her recipes without knowing why", since the grimoire keeps every fact. At dusk on the first of the next year's nine nights (day 408) Bryony asks for the lamp in the window and won't
say who it is for; she wears the scarf Nan finished if Nan was kept, or Nan's shawl if not (one clause for each result
Gran's keeping can leave), and is back before the lamp burns down with a woman who was already on the causeway, let go
because you stopped minding. Memories are always heavy here, as in Sent home: she writes the blank labels back in while
Bryony tells you who she is (`write_labels`, in every version). In the light version you believe her before Bryony
finishes; in the others you still aren't sure by the last label, and years and sleep add their signs. She stays to help.
Ebba is off the causeway from day 408.

Boots that fit is built, on day 408 alone, the dusk the nine nights would have started: nobody walks Ebba's way, because
Wat's work filled every night. The row keeps Kit still kept, so his fate is that one clause: Bryony tied his ring herself
when Wat let him go at his February renewal, which ties her and closes her way, and in the light version she let it go
again by late March and he has outgrown his boots, her way still closed (the bible's light line). Ebba stands no nearer
than at Martinmas (no `figures` entry of hers), and the colouring closes it (years: grey before forty, Bryony buying the same tonic).
No tied flag shows on Bryony's page, so her line says it.

Every mix reads both its patrons' terms where nothing earlier in the run has (ruling on #258). A job's terms are answered
at the patron's next visit, so only a patron's last job, with no visit of theirs after it, is left to the endings; today
that is Abner's day-276 releasing alone, which The broker reads. A test fails when a mix leaves such a job's terms
unread (`app/tests/ending_contract/mixes/test_mix_terms.py`).

Not built yet: what follows the last scene.

**An ending's fiction is a field, so a beat can belong to every ending that shares it.** What is true in an ending's
world and more than one ending could share is listed on the ending's content as `fiction`, from a closed list in code
(today `three_parishes`: the back room serves three parishes). A scene keys on it through a `when` on `fiction`, naming
colourings, and comes in whichever ending reached carries it, so a later ending claims the beat by listing the fiction
and placing the scene in its own routine, never by a check against an ending's id. The first is the Assessor at the
back door (ruling on #179).

- **Rejected:** an ending recomputed live after it is reached. It let a working after the ending day change a colouring
  already shown, the "Every shown number comes true" failure.
- **Rejected:** refusing every command once the years reach 45. The previews still offered the night's end, and the
  walk had no scene (#217).
- **Rejected:** a field on the ending for each thing it reacts to (terms, Kit, Nan, declines). Each is already a
  condition a `when` can name. A fiction is different: it is something the ending decides, not something it reads.

## Every way and ending has two routes

A path with only one way to it is one nobody finds (owner rule on #104 and #111, filed as #253). This makes "a missed
visit has a later one that makes up for it" a check. **The floor is the invariant:** every ending, and every patron's
way (its finishing piece written by the ending day), is reached by a route, and for each visit that counts toward it,
some route with that visit let go still reaches it. The nightly simulator runs it as its own job
(`python -m gotobeds_app.sim --floor`, `app/gotobeds_app/sim/branches/floor.py`) and fails on a single point of failure.
Where any visit counts, passing the floor means at least two routes that differ in a visit that matters.

- A route is a schedule for the steered player, on file in `app/gotobeds_app/sim/branches/routes.json`: visits aimed at
  outcomes, patrons served for the most trust or let go, and, for The shop and Everyone else is all right, no harmful
  working done. The search is those routes, each with one visit let go, so a visit stops being a single point of
  failure when a route is added that reaches the target without it. A new route is evidence, never a loosening: it has
  to reach.
- What counts toward a target follows from what reaches it: its patrons' visits, and those credited to them, for a way,
  a patron's ending or a mix; every visit that can meet a patron's fate for Everyone else is all right; nothing for The shop,
  which is reached by leaving work undone.
- **An ending nobody aims for is marked `exempt` on its row** (Spread thin and Into the marsh; design ruling on #271,
  2026-12-01). It is the price of what the player did, and a failure ending owes no second route, so the floor counts no
  visit toward it and its row carries no `reach` (the parser refuses both). A route on file must still reach it. The
  marsh's high reach under the old seeded players was a symptom of those players, not a reason to put more years on
  offer; if it stays high under realistic ones, that is a tuning finding for the years curve under #64.
- **A prerequisite counts too** (design ruling on #286, 2026-12-01): a missable visit that every route to an ending
  passes through is a single point of failure whether or not it meets a fate itself. Each visit a counted visit's `when`
  waits on, transitively, and that the route served, is let go in turn as well (`prerequisites` in `floor.py`); it is
  held and fixed like any other.
- A visit the fiction fixes to its day is exempt through `fixed_by_date` on the visit, never by its id or text. No visit
  sets it yet.
- The failures on main when the floor arrived are held in `app/gotobeds_app/sim/branches/floor_held.json`, each with its
  follow-up issue, in a list that may only shrink: a held line that passes fails too, until it is removed. The fix is
  content (a recovery visit, a second source of trust, a later deadline), never a looser floor.
- **Standing owner approval (2026-12-01): "Visits that come up if you missed the first time are okay, and help fill
  in gaps."** A make-up visit that only comes when an earlier visit was missed needs no further owner approval, even if it
  adds a visit the bible doesn't list, provided it re-offers the same real problem in the patron's voice, invents no new
  secret or canon fact, and never comes back after an explicit decline. Bryony's second chance at Tom
  (`bryony_tom_again`) is one.
- **Who approves what (the owner's standing delegation, 2026-12-01):** the owner judges the overall arc and the story
  bible, and gives general guidance. Detail-level content that leaves the bible as it is (regulars' cases, small story
  facts) is the design session's to rule; a change to the bible or the arc still goes to the owner.

**Above the floor, each ending row carries a target reach for a player aiming at it**: `reach`, the percent of the runs
of the player policy that aims at that ending which should reach it, and `light_reach` on the endings for the light
version of any ending, held against the careful player. A reach number means something only for a player a person could
be (design ruling on #281, 2026-12-01: hold simulations to a typical player who uses the tools), so the readout does not
blend the invariant runs. It plays named policies, each with seeded noise
(`app/gotobeds_app/sim/policies/policies.json`) and prints each one's reach per ending (`sim.reach`):

- **aims for one patron** and **aims for two**: one variant per patron ending and per mix. The aimed patrons' visits are
  served for the most trust, a visit that is not aimed at is let go most of the time, and an aimed visit slips now and
  then. The aimed ending is the row its target sits on.
- **the careful counter player**: meets each patron's real problem with a remedy or a releasing, never a keeping, a
  calling back or a forgetting. Its target is Everyone else is all right, and the light version's. It diagnoses as a
  person does, not perfectly: with the policy's `diagnosis_error` chance (0.2, a placeholder like the let-go rate
  `miss`, both for a cold playtest to calibrate) a diagnosis it aims at is served a plausible wrong outcome of its case,
  seeded.
- **works hard, writes nothing** (`works_hard`): takes every keeping, calling back and forgetting it is offered and
  writes no name ("The Assessor reads the chalk"). No target. Its sibling **works to the seal** (`works_to_the_seal`)
  works the same, except that it tells Bryony to refuse Tom herself and turns down keeping Gran, the route to Cobb's
  seal. No target.
- **says yes to everything** (the obliging player) and **drifts** (lets visits go by chance, with no aim): no
  targets. They show what the game does to a player who does not aim.

The targets are placeholders under #64, for tuning to move: a patron's ending about 60, a mix about 30, Everyone else is
all right and the light version about 10. The shop carries no target and no policy aims at it: a player who never opens the back
room reaches it every time, so a policy's reach would measure nothing. It is an invariant instead (design ruling on #289):
one seeded run that never opens the back room (no threading, keeping, releasing, calling back or forgetting) must reach
the shop, which fails when content ever forces a working (`app/gotobeds_app/sim/branches/shop.py`, in the nightly
simulator's seeded runs). Its reach prints under every policy as a readout. Into the marsh and Spread thin are `exempt`
and print reach with none. The readout is never a failure (owner refinement on #253), its runs
still check every invariant, and it runs in its own nightly job (`python -m gotobeds_app.sim --reach`). When measured and
target disagree, the content moves, never the floor.

- **Rejected:** measuring reach over the invariant runs (`random`, `diligent`, `obliging`). They are there to
  break invariants, and what share of them reaches an ending says nothing about a player who aims at it.
- **Rejected:** counting distinct routes directly. Two schedules that differ only in a visit nobody needed are two routes
  in name only.

**A mix's floor is its best play** (design ruling on #260, 2026-12-01). A player who serves both patrons of a mix for the
most trust reaches it, and still does with any one of their visits let go. Each mix has a route on file whose `best` names
both its patrons (`best_play`, `floor.py`); the floor plays it, and plays it again with each visit of the pair that it
served let go, and only that route can save the visit, since another route that happens to qualify is not the player who
aims for both. A visit the route serves by a keeping (Bryony asking for Gran's) picks the schedule, so letting it go is
another route, not a miss. The mix is Boots that fit too, whose top patron is Wat, the one finished way, so Bryony may
stand above him.

What it took, in each patron's best play and with the worst single visit let go:

| Patron | Best play | One visit let go |
|---|---|---|
| Wat | 7 to 8 | 5 to 8 |
| Bryony | 4 to 8 | 2 to 6 |

Abner (10, and 8 with one visit let go, since his years have their own second chance) and Lettice (8, 6) are unchanged
here; their numbers are what the pair's rule is measured against. Misses are lapses: a visit turned down brings no second
chance back, so none of these numbers rests on a decline.

- **A real problem can be worth more than two.** A reply may set `trust` (3 or more, only beside `real_problem`;
  `worth`, `standing/patrons.py`), so a patron with few visits does not stand under three-quarters of one with many.
  Bryony's sleep tea and her told no are worth 4 each, so her two visits reach Lettice's 8, and Wat's release of Kit and
  the easy end are worth 3, so his four reach 8, under Abner's 10 and within three-quarters of Abner's 8 when one of
  Abner's visits is let go.
- **A second chance is a visit that comes only when the one it makes up for was missed**, as Lettice's `lettice_coat_held` is
  for her coat: left to lapse, or answered with a remedy that missed the real problem, never turned down (ruling on #260:
  the invariant is about a missed visit, not a declined one). Each re-offers the missed visit's real problem, so **it is worth
  what the visit it makes up for is worth** (ruling on #310): Bryony's two are worth 4, as her sleep tea and her told no
  are, Wat's release of Kit again 3, the rest 2. It cannot be earned twice, since it comes only when the original was
  missed. Bryony's friend who can't sleep (`bryony_friend_awake`, day 37, after her day-1
  visit) is her own sleeplessness in a thinner disguise; Wat's almswoman (`wat_almswoman_chest`, day 59, after Mother
  Sedge's rings went unanswered) re-offers the nephew he should tell to his face; Kit's supper (`wat_kit_supper`, day 66,
  after Kit's ring went unanswered) re-offers Wat 1's problem, that Kit asked at Christmas for the keeping to stop, and
  ends with Wat saying he will ask Kit properly (`wat_told_again`), a step in the story toward Wat 3's release, as
  `wat_told` is. It does not meet Wat's fate in Everyone else is all right (amended ruling on #260: a fate is the patron
  letting go). Bryony's day-4 visit has `bryony_tom_again` (#285), and Wat's third visit `wat_kit_cough`, which now
  pays what the release does. Each is a real problem told plainly, so it adds no keeping and, since it is not on the
  path of anyone who met the visit it replaces, it is not one more single point of failure in Everyone else is all
  right.
- **Rejected:** more visits that always come. Each would be another real problem Everyone else is all right needs met.
- **Rejected:** a second chance that waits on the patron's trust band. Serving it moves the band it waited on, so the day's
  expected visitors change under the player who was shown them, and the supply check fails.
- **Rejected:** a term that moves trust. A missed visit takes its term with it, so it raises the ceiling and not the
  floor, and terms stay out of trust ("Patrons pay on terms").

- **Rejected:** rescuing a missed visit by letting a second one go to rebalance a mix. It finds routes by holding a
  patron back, the reverse of the design (ruling on #111, for #258).

## Once an ending is fixed, play is its own scenes

The year after Martinmas exists only to reach the nine nights' dates (design ruling on #105 and #217, 2026-12-01). Once
`State.ending` is set, `apply` accepts only `Next`, `EndSlot` and `WaitFor` (anything else is refused
`ending_reached`), and every listing of work, making, sourcing, staying up or sitting offers nothing, so no preview
offers what the engine refuses (`app/gotobeds_app/engine/endings/after.py`). The years cannot move, so the walk into
the marsh cannot come after another ending. On any day after the one the ending was fixed on, only the beats whose
`when` is about that ending come (it names it by `ending` or `door`, or names a `fiction` its content carries); the riders (Ebba at the back step, the Assessor, her post's report) do not.

**A return queued for the morning an ending is reached plays first** (design ruling on #487). A set-aside remedy's return
scene is queued on entering the morning, before the dawn reaches the ending. The ending is not fixed while one still
plays: its hand-over (results, trust, what the villager lets go) is made first, and the ending is picked from the save
after it, so a hand-over can move which ending is picked, and nothing is left to play after the freeze. On the marsh
walk the return comes ahead of `marsh_dawn`; the years price line ("At dawn you walk into the marsh") stays true, the
walk still being that morning's. The same holds on the ending day of any other ending.
A walk morning that showed a return opens with its own dawn (`marsh_dawn_returned`: the visitor's bell still swinging,
the front never bolted), picked by a `when` on `returned` (`State.returned`, set when a return scene goes: whether one
was shown this day), so "nobody unbolts the front" never follows a villager who came in at it. Its lines fill the
visitor's first name.

**Every scene that waits on an ending comes in a steered run, nightly** (design ruling on #318). The nightly
simulator's `--endings` job takes each scene whose `when` names an ending, its colouring, its door or a fiction it
carries, and searches steered runs for one that brings it (`app/gotobeds_app/sim/scenes/endings.py`). The search tries
the routes on file to that ending, with the scene's other conditions steered ahead, the patron at its door or a started
way's patron served for trust, and a leaning in what it pays. Where a scene needs more, it then tries each other way
its conditions can be steered (each state they name, a kept result through each reply that leaves it, a term taken on
each visit that offers it), any ring it waits on lapsed left unrenewed, and the leaning toward the one colouring it
waits on (`app/gotobeds_app/sim/scenes/leanings.py`): for sleep, staying up on every night whose morning brings nobody,
which is sleep paid and never a working; for memories, every forgetting worked, no years paid, and a night or two
stayed up after the last visit so memories still lead; for light, no ring renewed; and for The shop's customers, every
route on file with the back room never opened. A route may renew each ring only on the last night it holds and burn
each forgetting only on its due night (`works_late`), a real way to play, since the screen offers both every night until
then: Spread thin's late route with Lettice's forgetting renews Mother Sedge's rings on nights 42 and 46 and burns the
forgetting on night 51, so the readings of 21 and 28 March both stick and its stuck chalk comes. A scene no run brings fails the job. The pull request's
sweep checks only that every ending is reached (the route floor) and prints `per-scene: nightly`. **Per-ending reach in
CI stands in for per-scene reach only between nightlies, never in place of them.** A scene the search
can't bring yet is held in `app/gotobeds_app/sim/scenes/endings_held.json` under an issue asking for a design ruling.
The list may only shrink: a held scene that comes fails too.

An ending with no scenes yet must not skip silently (ruling on #217, 2026-12-01). Whether an ending has scenes is
derived from content, by the same lookup that lets a beat come after the freeze (`has_scenes`), never listed. Until it
has, its ending day's afternoon ends on one plain card naming the ending reached and saying its scenes aren't written
yet, a scene the ending lists as its `card` and that has no `when` to hold it back. A content check fails when an
ending has no scenes and no card, and when one has scenes and still ships its card, so the card goes as the scenes land;
every shipped ending now has its scenes, and none ships a card.

The wall and the ledger freeze as they stood: a dawn lapses no commission, gives no ring way and brings no sourcing, so
nothing falls due and the previews list nothing due. With nothing open, the chapter skip waits on neither, retiring for
the skip after the ending only the rule that it stops on a ring's slack window (#91); before the ending day it holds. A
skip or wait from the ending day to day 408 shows nothing passing but the dates, and an empty morning with work frozen
on the ledger passes on its own. The simulator fails any command, once an ending is fixed, that changes the save beyond
the time (day, slot, hours, beat, turn), the scenes it records seen, and what that ending's own scenes write: the
grimoire entries learned on them (the shopkeeper's line on Ebba's list), by their being shown, or by meeting someone in
their cast for the first time (Cobb at Honest prices' back door at Christmas, when the save never met him before), and
their `step`, exactly as the engine's `scene_step` writes it (Sent home's forgetting and labels). A control used after the ending is not recorded as introduced (`used` in `counter/introduce.py`): nothing teaches then, and the record would be a change the freeze refuses. An ending's own
scenes are the beats that come after it is fixed, by the same lookup (`about_ending`): a `when` naming its `ending`,
its `door`, or a `fiction` it carries. A scene's `step` is one of a closed list in code, and the
content checks refuse it on a scene whose `when` names no ending (`step_unended`). Once an ending is fixed, a played day
whose beats all wait on another ending has nothing that comes, so its slots pass on their own and the skip shown runs
on past it: one ending's days never stop another's skip. The page shows no commission and no shelf to put
in order once an ending is fixed, and the wall's rings with no due day, so no deadline is shown that never comes and no
clue is offered that could not be recorded. Whether a way can still be finished collapses to what is recorded
(`passing/reach.py`): trust, asking and a commission still on the ledger stand as they are, and only the ending's own
scenes count as still to come, so Ebba's notes never show a way open that nothing could finish.

## A name on Ebba's list is written once, and the water mark moves

Among Ebba's notes is a sheet headed "if nobody minded" with five blank lines, one for each person holding on too hard:
the four patrons and, last, the shopkeeper (story bible, "You and Ebba"). The first time a patron lets go without
forgetting, the shopkeeper writes their name on the next line, and from then on the sheet is pinned at the front of
the notes with its empty lines showing. A blank line never says whose it will be. Writing a name is a recorded fact
that endings read: each name is a grimoire entry about that patron's line, written once on the beat where they let go,
and a patron with several ways of letting go has an entry for each, the first written being their name (design
rulings on #94, 2026-12-01):

- Lettice: Jory's coat burns (`lettice_coat`, either burning result, or `lettice_coat_burns_late`, where it burns at her
  next beat after she said what she did at the held-coat visit), usually the first name.
- Abner: he walks Maud down to the water (`abner_maud_water`), or her keeping is released whole and she keeps changing
  (`abner_maud_changing`).
- Bryony: Gran's releasing done (`nan_undo_gran`), letting the cottage go after the funeral, or, on day 54, telling the
  shopkeeper she called the wedding off herself on Lady Day (`bryony_called_it_off` after Bryony 2's real-problem
  result, `bryony_called_it_off_late` after the second chance on day 46, each writing its own entry). That last covers the hardest route, which has no keeping in it.
- Wat: Kit's keeping released whole at his third visit or its make-up on the fair's morning, once Kit is asked and
  says yes (`wat_kit_grow`, `kit_grows`), or, kept through the summer, an easy end at his fourth: sleep tea to ease Kit, and Wat letting go as it is handed
  over (`wat_kit_cough`, `wat_easy_end`).
- The shopkeeper's line: only Everyone else is all right writes it, on the morning the causeway is empty, an entry about
  `{"list": "you"}` written in the save's own name once that morning's causeway scene is seen with all four names
  written. The content check refuses it learned by anything but a scene of that ending. It is not a patron's name, so
  the `names` reading, the water mark and the jars never count it.

The game says the fifth line is the shopkeeper's three times, so no single missed scene hides it (the three-clue rule,
#257). The list's lines themselves still never say whose they are.

- **The first name written:** the shopkeeper's own note on Ebba's page (`list_counted`), keyed on the `names` reading
  leaving `none`, counts five lines and four people holding on, and can't think who the fifth is for. Every route that
  writes a name writes it, the hardest included. A grimoire entry keyed on another entry's writing is written in the
  same command, so the note bears the name's day.
- **Bryony's report:** on a morning she reports Ebba a post nearer, she says the marsh's people only come toward someone
  who can't let them go, so it is the shopkeeper's holding on that brings her (the bible's gauge rule). It is the
  `ebba_gauge` scene, riding right after the reports, told once on a morning a report is due (`hold` `report` in any
  post's band), and not while she is wary. On the
  hardest route Ebba never moves, so there is no report and no line: it teaches a first run what a second can act on.
- **Ebba's last words to Abner**, in his offer and the entry it writes (`ebba_route`), in the owner's words (ruling on
  #90): "The last line on my list is for the one I kept. When they stop holding on, the marsh lets me go." Only a
  trusting Abner gives them, which is why they are not the only clue.

Each name changes something the player can see. The Saturday reading after a name is written moves, whatever that
week's workings ("the water mark moves"), so the Assessor steps back one by the same fold that reads every moving week,
and a working's preview of the next chalk counts a name already written that week. Content can also key on how many
names are written, through a `when` on `hold` with the reading `names` (`none` to `four`), which is what the regulars'
signs of it (the milk souring, a kept thing changing again) key on; the milk is built (below), the kept thing is not. Amos explains Ebba's saying once, at his pear on day 215, whether or
not a name is written, since the hint matters most to a player who hasn't written one.

- **Rejected:** a name counting as one releasing in its week. In a busy week the mark could stay stuck, and the bible
  says plainly that it moves.
- **Rejected:** a name written the day Bryony is told to say no herself (day 4). It put her ahead of Lettice for most
  players, and she says it on Lady Day, not when she is told to.
- **Rejected:** a stored list. Every name is already a written-once grimoire entry, as a way's pieces are.
- **Rejected:** Bryony's gauge line added to every report. Said at each of six posts, a clue turns into a refrain.

## What the workings cost, and why each cost bites

Nights are the scarce thing; each working's price lands where the player can't ignore it (owner, 2026-11-30):

- **Years** (a keeping or a calling back): the k-th one costs k + 2 years (3, 4, 5…), and a renewal counts as one,
  so renewing early wastes years. At 45 years spent the shopkeeper walks into the marsh, as the bible says everyone
  who does the work too long does. On the way, the cost shows on the shopkeeper's own body: greying in the portrait
  and the mirror, and buying the same tonic as Bryony. The working that reaches 45 is never refused: its price says so
  before the player commits ("This working takes your last years. At dawn you walk into the marsh."), the night goes on
  as any night, and the walk is the next dawn, an ending of its own (design ruling on #217, "The patron who trusts you
  most picks the ending"). Walking into the marsh from overspending is meant to be a choice the player makes with the
  number in front of them, never a surprise (design ruling on #302), so every other working's price says the years
  spent once it is paid ("After this, 18 years spent."). Once two or fewer (`ROOM_SHOWN`) more like it fit before the
  one that takes the last years, it says that too ("There is room for two more workings before the one that takes your
  last years.", then "one more working", then "The next working takes your last years."); said from the first working,
  a countdown would turn the cost into a meter to spend down (design ruling on #315). The server decides when the room
  is said. Both figures come from the price rule in the engine, and the simulator holds them to what paying, and the
  workings after it, then spend.
- **Sleep** (a releasing or a stay-up): a releasing or a stay-up spends sleep, stated before the player commits, and it
  colours the ending as years and memories do. When the next morning is a played day, the shopkeeper also sleeps through
  its counter. A skipped morning costs no more than the spend. A stay-up ("Stay up: costs a night's sleep", owner,
  2026-11-30) is a sleepless night buying an extra night of work; it is offered at night, once a night, buying a night
  slot's 6 hours, and excludes a releasing in both orders: a night spends at most one morning, or one slept-through
  morning would pay twice. The morning then passes as a releasing's does.
- **Memories** (a forgetting, Lettice's, day 41; the guided First pays too): each one blanks a jar label, fixed by rule
  and never chosen or random: the remedy made most often so far, ties to the most recently made, named in the
  forgetting's preview. A price you pick becomes "the jar I never use". Forgetting resets that recipe's mastery count,
  the real bite. It is relearned by making it again, at its first-make hours and with its inputs; no timer, no visit
  (the grimoire keeps every fact). It stays on the mortar sheet under its blank label.
- **Where each cost shows** (owner, 2026-12-01): memories as a row of Ebba's blank labels along the back of the counter,
  always in view; sleep as a standing sign banded by total sleep spent (`SLEEP_BANDS`, placeholders), the shop looking
  later at every hour: candle lit earlier and burnt lower, the window darker. The scene clock never shifts and visits
  keep their slots; "four in the morning" is the ending's last scene.

A single patron's way asks for about four to six keepings and callings back; saying yes to every patron asks for about
nine to eleven, and reaches the limit around the seventh or eighth. These are starting numbers: the simulator tunes
them through the game's own rules once the patron arcs exist.

- **Rejected:** costs as a tally that only colours the ending. A toll with no stake gets ignored (Amnesia's sanity,
  by its maker's account), and a limit nobody reaches is the same failure (Sunless Sea's first terror meter).
- **Rejected:** the village's signs of suspicion as the years cost's stages. Those belong to the Assessor and the
  water mark; years show on the body.

## A keeping slackens, then gives way

A keeping in place is paid a year at a time (story bible, Magic rules, "The worker pays"). Its ring hangs tight until
the day its paid year ends, the ring's own date, then slack for four days, its due day first, unless the ring's content names its own `slack`; renewed in those days,
it is due when its date next comes round, and left unrenewed it gives way as the day after its last begins. A ring hung by a visit
was paid by whoever worked it before, so a dead worker's keeping runs to the end of its paid year like any other
(Mother Sedge's), and only such a ring carries a date in content. A ring the shopkeeper is first to tie is dated by the
night it is threaded: it falls due on that date a year on, whatever it was asked for, since "until the wedding" is what
Bryony asks, not a term the magic knows (owner, 2026-12-01). So Gran, kept in February, is still kept in April. A slack ring is renewed from the wall at night as a working of its own, at the next keeping's price; a
tight one offers nothing to renew. Renewing is one tap on the ring's frame, with no threading to play: it takes the
night and the years, and the frame says both before the tap. New keepings stay threading puzzles and renewals become
one tap (owner, 2026-12-01, #304): a ring already tied needs no new answer. Mother Sedge's three rings and
Kit's at Michaelmas renew this way; Wat's February visit, which asks for Kit's ring to be tied, is the keeping's guided
First and stays a threading. Four days because the bible's "within days" is short and urgent, the mock-up's
"renew by Fri" on a Monday says the same, and any four days hold one of Josiah's cart days (Tuesday and Friday), so an
ingredient for the renewal can always arrive in time. It is still a tuning number, set by play. Mother Sedge's three
rings hang slack for one night each (`slack` in `rings.json`): they are renewed in one tap with nothing to make, so
their one night needs no cart day. A stay-up is deliberately left as the way out of their crowded night: a night bought
with sleep, stated before the player commits. Day 47 is not a played day, so a stay-up on night 46 costs the sleep and
no counter; a skipped morning costs no more than the spend.

The bible has Wat's second ask bring more keepings than the nights allow: of Mother Sedge's three rings, one falls due
in 2 days and the other two on the same night in 6 (owner, 2026-12-03). That is the ferryman's on day 42 and the
almswoman's and the miller's girl's on day 46, each slack for one night, so day 46 holds two renewals and one night.
The almswoman's is in the pair because hers is the ring kept for the wrong reason, and the bible has letting the wrong
one lapse free "the night you need for the other two": the diagnosis is what settles the crowd, and a pair without her
would leave the right answer no help (design ruling on #166). Every crowded night of a villager's rings is held to that
by a content test (`app/tests/content_contract/test_crowded_rings.py`): the pair holds the ring whose release meets the
real problem, and dropping any ring of the pair leaves the others finishable. How crowded a run of nights is stays a readout, never a threshold (design ruling,
2026-12-01): the simulator prints it (`docs/engineering.md`, "Simulator").

How often a slept-through morning falls on a day nobody plays is a readout too, never a threshold: the simulator prints it
per run (`docs/engineering.md`, "Simulator"), and the design session takes the numbers to the owner.

A keeping holds only while someone can't let go: each ring keeps its holders, and when the last one lets go the keeping
ends, whatever is paid. Letting go is authored on the reply or scene where it happens, as a field (Bryony lets go of
the cottage in a scene the day after the funeral). On a reply that owes a remedy, the letting go comes with the hand-over
that concludes it (Wat takes the sleep tea home for Kit when it is handed over, as he is served or when he calls back for it); it never sits beside night work. Both endings are recorded on
the save, so later beats can key on them.

Ending a slot and a wait list a ring giving way on the way, as they list a lapsing commission, and the game never skips
days over a ring that would hang slack on one of them: a skip stops on the first day of the slack window, since a
renewal is a decision and that day is worth playing (owner, 2026-12-01). It matters most for a ring dated a year out
that falls due inside the long skip before the Nine nights ending; the simulator's chapter-skip check holds it.

- **Rejected:** a ring sagging by degrees over the year. The art has two states, tight and slack, and so does the rule:
  a ring needs tending or it doesn't.
- **Rejected:** replaying the ring's threading case for a renewal. It asked again for an answer the player already
  gave, and it made the three Sedge renewals three puzzles in one week (#317's size plan).
- **Rejected:** offering renewal of a tight ring from the wall. Early renewal buys nothing, and the wall offers only
  what does something; a patron can still ask for it, as Wat does.

## Workings stick the water mark, week by week

Every Saturday the sexton chalks the landing post's level on the church door across from the shop window, and the door
keeps the last four readings one under another (story bible, "Mardle and its people", "The water mark"). A reading is
stuck when the nights since the reading before held more workings than releasings and no name was written on Ebba's
list in those days ("A name on Ebba's list is written once, and the water mark moves"): every working but a releasing
counts (a keeping, a renewal, a forgetting, a calling back), and each releasing, whole or partial,
cancels one. A stay-up costs a morning's sleep but is not a working, so it neither sticks nor loosens the mark. A stuck reading repeats the number before it; any other moves by that month's step, which the calendar
data gives and which is never 0, so a mark that moves always shows a new number. Nothing carries from one week to the
next. Rings a visit hangs were worked before the save began and stick nothing. Every working's preview says whether it
will stick the next chalk, counting this week's workings and releasings so far, so the Assessor's ladder is seen coming
(design ruling on #89, 2026-12-01).

The spread is the keepings in place: the rings on the wall, inherited ones included. It grows with each ring hung and
shrinks when one ends, whatever ended it. Content keys on bands, never the numbers, through a `when` on `hold`: the
spread is `none`, `near` (one or two) or `wide` (three or more), and weeks stuck `moving`, `one` to `three`, or `four`
for four or more: `stuck` for the run up to the latest reading, `longest_stuck` for the longest run of the year so far. As with trust, only scenes and grimoire entries wait on a band, since a night's work moves it after
the calendar has shown a day's visitors. Both are derived from the save, never stored. The step sizes and bands are
placeholders under #64.

- **Rejected:** two readings per keeping, stacked. The March content added up to a certain four-week seal for any player
  who took it on, and a mark that stays stuck after the player stops working gives them nothing to act on.
- **Rejected:** inherited rings sticking the mark. Cobb's ladder would run from the first week.

## The Assessor reads the chalk

Cobb, the county's inspector of remedies, comes on Thursdays at ten and reads the church door (story bible, Story tab,
"The law"). His stage is derived from the readings, never stored: each stuck reading takes him up one, to the top
stage, and each moving reading takes him down one, never below none. A quiet week moves the mark, so it counts too, and
a releasing turns a worked week into a moving one. That is how releases "move him back a stage" (design ruling on #92,
2026-12-01). The stages are content: one, he weighs your rare stock against the ledger, a warning with no effect;
two, a notice, and Ebba's recipe book goes to the county for a fortnight, which a second notice while it is away does
not extend; three, the back room is sealed for five nights from his visit's own, again each Thursday he reads three.
While the book is away only a recipe known by heart is made: one made until its hours reached the last entry of its
list. The grimoire stays, being what the shopkeeper knows. The numbers are placeholders under #64.

Everything is seen coming. A visit's stage is certain once the Saturday before is chalked, and the state carries his
stage, what his last visit did, what the next will do (or what it will do if Saturday's mark sticks or moves), when the
book comes back and which nights are sealed. Wat warns the day before a visit that serves a notice or seals, once he
trusts you: the stage he warns from is `warning_from` in `assessor.json`, since a weighing has no effect. The
village's signs (the inspector no longer accepting tea, a child dared to touch your step) key on the same stage, since
suspicion follows the chalk the village can see. They show beside the church door's chalk, out of the plaque's queue,
and on a narrow screen with the reading in the day strip (design ruling on #92). What his next visit brings is never the line a crowded screen drops,
since it is the one the player can act on; the seal and the book away also show in their own places (the counter's
sealed line, the mortar sheet). Once a visit's stage is known it folds into the day strip's chalk line as the weekday
and the stage's `label`, one or two plain words in `assessor.json` that every stage must carry ("4′11″ · stuck 2 weeks ·
Thu: notice"), and the plaque's own line for it gives way on a narrow screen; while it hangs on Saturday's mark the
plaque's line stays. A wide screen is unchanged. His visits earn no played day: on a Thursday already played his scene
rides along, as Wat's warning does on a played Wednesday, and an unplayed visit lands in the state and on the next
played day's plaque.

**The day block names the water mark on a narrow screen only** (#422). On a wide screen
the window beside the day block already shows the readings chalked on the church door, so the block does not say them
again; a phone's window is too small to read the door, so the day strip says the mark in words. Both are drawn from the
state's `chalk`, never from text, and `app/client/render/phone-counter.mjs` checks each width tells it.

**A visit nobody played is told on the next played morning** (design ruling on #380, 2026-12-02). Its stage's scene
rides after that morning's beats, where a played Thursday's rides, and its lines are news found after the fact: the
county's form under the ledger, the notice pinned inside the door and the shelf where the book stood, the wax on the
back-room latch. Read on a played Thursday, the same lines are what she finds once he has gone. The lines name no
number or stage the data owns: how long the book is away and which nights are sealed show on the mortar sheet and
the counter's sealed line, and what his next visit brings shows on the chalk line, so a retuned ladder leaves no line
stale. The morning tells the
highest stage read since the played day before, and any lower one only if it carries an effect (`Stage.has_effect`,
every `Stage` field outside `TELLING`; design ruling on #478). A weighing told beside the notice would warn of what has
already happened, so it is dropped, whichever order the visits came in; a notice told beside the seal stays, since it
is how the player hears the book is taken, and the two come in level order. `cobb_inspector` is learned on meeting him,
not on the weighing.
Nothing is stored for it, since which morning tells a visit follows from his stage and the calendar's played days. The
effects (the book going, the seal) happen on the Thursday as before; only the telling moves.

- **Rejected:** a played day earned by his visit. "A visit alone never earns a played day" stands.

**The ladder starts one step lower than the bible's weeks** (same ruling): weighs at one stuck reading, the notice at
two, the seal at three. Before day 81, content can stick at most two readings running, so on the old ladder no player
got past a weighing, and a law that never bites makes the forbidden work free. The numbers stay placeholders under
#64; what a stage does, and the steps up and down, are unchanged.

- **Rejected:** the ladder as it was (weighs at two, notice at three, seal at four), which no content could climb past
  a warning.

The seal is a state closure, through `slots.is_shut`. Work taken before it and due inside it is missed, as the bible
says, and is the player's doing: the simulator counts it and does not fail. The shop never takes on night work the seal
leaves no night for: that work is refused, and the counter says why ("the back room is sealed until Tuesday").

**Working hard and writing nothing is a way to play, and the simulator plays it** (design ruling on #318). The player
policy `works_hard` takes the forbidden work and never writes a name on Ebba's list: it serves each visit with an outcome
that owes a keeping, a calling back or a forgetting and writes no name, or else with one that owes no releasing. Its hours
print beside the other policies'. The pull request's sweep plays it steered up Cobb's ladder (`app/gotobeds_app/sim/scenes/assessor.py`):
an owed working waits for a later week while its due day allows, so the readings stick as late as they can and still
bring Cobb to a stage on one of his visits. Each stage is aimed at each of his visits in turn, played past the morning
that tells it, and Wat's warning at his visits whose day before is played, with the warning's own `when` steered too.
Every stage scene and the warning must come in one of those runs. The weighing comes (Thursday 18, told on day 22) and
the notice comes (Thursday 32, told on day 37). The warning comes in the run paced toward Thursday 67: Cobb serves the
notice on Thursday 60, Wat warns on day 59, and the notice is told on day 66. The player who says yes to everything
meets the weighing on every one of 100 seeds and the notice on none.

The seal needs three readings stuck running, and one route in the year makes them: the cottage keeping (day 71),
Wilf's forgetting (day 80) and Bryony's own keeping (day 89) stick the readings of days 76, 83 and 90, and Cobb seals
the back room on Thursday 95, told on day 120. Keeping the cottage writes Bryony's name on day 75, in the cottage's own
week, which moves that reading, unless her name is already on the list: a name is written once. So the route
starts with telling Bryony to say no to Tom herself, which writes her name on day 54, and with turning down keeping
Gran, since the cottage is asked for only when Gran was not kept. The sibling policy `works_to_the_seal` plays it: it
`chooses` those two outcomes over what the schedule serves and names the `seal` as its `stage`, so the sweep's seal
target takes them ahead of the schedule. Every other run of three weeks fails on the content's own rules: from
Michaelmas, Kit's renewal (day 240), Wat's second teaching (246), Hob's forgetting (246 to 256) and Josiah's shawl (261)
could fill four readings, and any three running need both the second teaching and Hob's forgetting; but the second
teaching comes only when the first was not sealed, and Hob's forgetting only when it was, through Hob's dog on day 162. No forbidden work is added to make more routes, since new content needs its own design.

- **Rejected:** his stage keyed straight on weeks stuck. One moving week would clear him entirely, where the bible
  moves him back a stage.
- **Rejected:** a recurring Thursday played day for him. A visit alone never earns a played day ("Every played day is
  worth playing").
When the back room comes to serve three parishes, which only an ending's fiction says (`three_parishes`, above), Mr
Cobb stops reading the church door and one evening knocks at the back door himself, asking a keeping at Wat's price
and writing it in the notebook he kept for the door (`cobb_back_door`, ruling on #179). It is a scene in that ending's
routine, not a stage. His stages end with the freeze after a fixed ending (#217), which keeps only that ending's own
scenes; a test pins that none of his comes after the ending day.

## A regular's sign points at one patron's work, and only once the shop has done it

A regular comes in for something ordinary and mentions a bit of luck that is really a sign of the magic (story bible,
"The regulars"). A sign of the player's work keys on that working's result, through a `when` on the beat that owed it,
so a save that never opened the back room never sees one; the spread alone keys only ambient flavour (design ruling on
#97, 2026-12-01). Hob's sweet churn on day 15 waits on Kit's ring renewed (`kit_kept`) and the spread near: on that day
the renewal is the only working there can have been, and Kit's ring the only ring. Ivy Pask, who can't picture her
husband's face on day 120, waits on Lettice's brother burnt (`brother_burnt`), the forgetting spreading through the inn.
A regular who is not a sign, such as Amos with his pear, has no `when`. Every sign has its day in `year.md`, so Chance
picks none of them.

- **Rejected:** keying a sign on the spread alone. Inherited rings put the spread at near from Wat's first visit, so
  every save would see Hob's churn whatever the player did.
- **Not built yet:** Amos's church clock, right though unwound after three weeks stuck. Only one route sticks the mark
  three weeks running, the readings of days 76, 83 and 90 on the way to Cobb's seal ("The Assessor reads the chalk").

## Cobb counts the Saltcote children

Forty years ago the hamlet of Saltcote had its children kept from a plague, and forty-one have stood in its shallows
since. Every April Cobb counts them (story bible, Story tab, "The law" and "Saltcote, in every game"). Nan Teale is
the last person holding on to her child, Agnes. Unless Nan was kept, she dies in April, and the day after the funeral
Agnes, nine, walks up the causeway. So the count reads forty-one when Gran was kept (Bryony 3's result is `gran_kept`)
and forty otherwise. A Gran freed later at her own asking is alive at the fair and still holds Agnes, so she still
counts (design ruling on #98, 2026-12-01). When the count has moved, the plaque says it as a change: "forty, where it
has always been forty-one".

The count is derived, never stored: a base, plus each listed child whose `stands` (a `when`) holds. One function
(`engine/marsh/saltcote.py`) is what the API serves, the page draws on the plaque, the simulator checks and the endings
read. It is shown from the count day on and must not change after it, so each child's `stands` may name only beats in
settled states, decided before the count day, and a child's walk home (its `home` scene) is placed before that day.
The simulator fails a count that moves after its day, a child counted gone whose walk home never came, and a child
counted standing whose walk home did. Cobb counts on Thursday 23 April, the day of Wat's third visit, so the count is on
that day's plaque; were the day unplayed, it would land on the next played day's, the way his other unplayed visits do.

The rest of what Nan's life decides belongs to the endings. The Released ending has the count drop to forty, and Kit
sent to Saltcote adds one to next April's count: that is Wat's fourth visit's result, `kit_to_saltcote`,
which leaves this year's count alone, and an ending's scene reads it through a `when` ("The patron who trusts you most
picks the ending"). If she lives to the second winter, which falls after
Martinmas, she knits the shopkeeper a scarf and the endings show it (Nine nights is the ending that plays after
that winter). If she died, Bryony brings the scarf half-finished in the autumn, riding along on a played day. Both key
on the count's `agnes` child, who stands exactly while Nan lives.

Nan is a regular, so her visits are scenes riding along on patrons' days. She comes in for linctus and opinions in
February. Kept, she comes only to the back step, since nothing kept can come in, and her knees have stopped hurting.
Not kept, she comes in and sits down before she asks.

- **Rejected:** storing the count on the save. It follows from a result already recorded.
- **Rejected:** Kit's +1 in the April count. Kit goes to Saltcote in October, after Cobb has counted, and a shown
  count that changed afterwards would not come true.

## Ebba comes up the causeway with the forbidden work

On a clear morning the shop window shows Ebba as a still figure at a causeway post, the posts counted from the shop
outward, post 1 just across the yard (story bible, Story tab, "What you see of it"; the mock-up's section 6). She
stands at post 7, the furthest the window draws, until the forbidden work brings her nearer: every working but a
releasing counts, whatever its kind, from the nights before the day, so she moves only overnight and is never seen
moving. Counter work and releasings never move her, either way. Post 0 is the back step, and she stays there. The pace
is a threshold per post (`WORKINGS_TO_POST`, the workings counted together at which she reaches posts 6 down to 0: 1, 2,
3, 5, 6, 7, 8, a placeholder under #64). It aims at the player who never lets go: saying yes to every patron brings her
to the back step one working before the years run out, while one patron's way leaves her partway up the causeway. Post 0
is the yes-to-every-patron policy's eighth working that is not a releasing, read off its run (it does nine, the ninth on
the night of day 185, the dawn before the walk into the marsh), and posts 6 to 1 are spaced evenly below it. Reaching the
step the same night the years run out means its scenes never play, so she arrives on day 163 (151 on some seeds), with
played days before the walk. The simulator holds the target: the policies that name where they leave her (`ebba` in
`policies.json`) are played in every sweep, and the yes policy must end at the back step with her line there
(`ebba_at_step`) played, while one patron's way (every variant, seeds 1 to 6) ends at post 6 to post 1, never the back step, else the sweep fails and the thresholds are
retuned; the scenes that wait on the step must come in some run that reaches it (the yes policy's seeds 1 to 6, and the
two routes below) or be held under an issue (`sim/story/pace_held.json`, empty). Two front-door signs come only to a
particular way of playing, so each has a named route, played with one seed, that must bring its own scene (`scene` in
`policies.json`): `keeps_the_years` ("works the back room but never pays the last years") reaches the step on day 125
and Amos's sign on day 215, and `lets_bryony_down` ("promises Bryony and lets her down, works the back room, forgets
to stay ahead of the years") reaches the step on day 150 and Bryony's sign on her day-162 visit. The step is the eighth
counted working and only seven can be paid in years before the walk (42 of the 45), so a route that outlasts the walk
needs a forgetting, which spends memories; the second route makes each recipe once (`stocks`) so there are memories to
spend. Bryony is wary only through a promise that lapses, since a visit let go moves no trust, so that route promises
her three asks and never works them (`lets_down`). It also reads out each run's post at Martinmas,
never as a failure. Her post is derived
from `State.workings`, never stored.

A clear day is one the calendar lists no weather for, so clear mornings are calendar data, with no roll; day 7 is the
first. The window shows her in any daylight slot of one.

Between clear mornings Bryony says which post Ebba has reached: once per post, riding along after the beats of any
played day, unless the window has shown her there since she reached it, and never while Bryony is wary, since this is
gossip and the gossip stops (design ruling on #102, 2026-12-01). At the back step the window can't see her, and an empty
causeway is also the Released ending's picture, so a line saying she stands at the back step opens the morning she
arrives there, in the slot the window is first seen in, and Bryony says once that she won't cross the yard. That first
dawn is a beat: it is played, and stops a chapter skip or a wait that would pass it. After that the line rides along
only on days that are played anyway and never stops a skip or a wait; their previews list "Ebba is at the back step", a short line of its own
(`figure.json`, `passing`), among what passes, so the player is never told she has gone (design ruling on #102, 2026-12-01). The
reports are scenes, one per post, each a riding scene (`days.riding`) whose `when` names its post on `hold` `report`:
the post whose report is due today (`marsh/figure.py`, `report_due`; its bands are `none` and the posts 0 to 6), which is
her post unless the window has shown her there since she reached it. The back step is never shown, so its report is always
due.

**Once an ending is fixed, her figure follows its fiction** (design ruling on #106, 2026-12-01). Every ending's content
states who stands on the causeway (`figures`, required, so a new ending cannot leave it out), each entry a person (Ebba
or the shopkeeper), a day to stand there from (none: from the day the ending is fixed) and a post (0 is the back step) or
off the causeway altogether; with no entry of hers she stays where the gauge left her. The window and the simulator's
report read it (`stands_at`); nothing keys on an ending's id. The riders keep to the workings' post, since they stop
once the ending is fixed and on its day its scenes have not yet moved her. The content check refuses a move before the
ending day or past the furthest post. What each ending states, from its scenes:

| Ending | From | Where | Why |
|---|---|---|---|
| Honest prices | 284 | the back step | the calling at that dusk brings her up the causeway to the step |
| Something new | 284 | off the causeway | she walks in at the back door that dusk |
| Sent home | 302 | off the causeway | the woman who knows every jar comes in the front door |
| Everyone else is all right | 401 | off the causeway | the causeway is empty to the last post |
| Nine nights | 417 | off the causeway | she walks in, muddy to the knee, on the ninth morning |
| Spread thin | 429 | the first post | on the first clear morning she stands at the first post, close enough to see her face (ruling on #109) |
| The shop | none | where the gauge left her | "on clear mornings Ebba is still out at the far post" |
| Into the marsh | the walk | the third post, beside the shopkeeper's | the figure "past the third post" is the shopkeeper, drawn as the same still shape; Ebba, still kept, has come to her nearest holder (design ruling on #242) |
| The three mixes | none | where the gauge left her | not built yet: each sets its own when it is |

The shopkeeper has no art of their own: the window draws its one standing figure for them too, so the view carries a list of
posts (`CounterView.figures`, hers first) and one shape is drawn per entry. Any two at one post stand a sprite's width
apart, side by side, so they read as two. The figures stand on the post's own side of the road, clear of the church door
that fills the lower right pane, which hid a figure at the near posts. Drawing keys on the row's `figures`, never on the
scene's words; the row puts the shopkeeper in her place by moving Ebba off the causeway.

A move takes effect from a day, not a slot: the only clear mornings after the ending day are 401 and 429, so no window shows
the difference between dawn and dusk on day 284.

- **Rejected:** a stored count of her post. The workings already record everything she answers to.
- **Rejected:** a flat count a post (two, then fourteen for the back step), which the years' twelve workings at most
  can never reach, and the theoretical twelve as the last threshold, which no run reaches either. The yes policy's own
  ninth working, the last it does, as post 0: she would reach the step the dawn the walk begins and its scenes would never
  play. Its eighth is the number.
- **Rejected:** keying the back step on Ebba's list staying empty. The names on the list are the patrons letting go, not
  the shopkeeper, and the bible makes the back step the end of the gauge.
- **Built:** the regulars no longer using the back door once she stands there (the next section).

## A regular's sign rides along when its condition first holds

Most signs have a day in `year.md`. Two cannot, because the player decides when their condition first holds: the first
name written on Ebba's list, and Ebba reaching the back step. Those are riding scenes (`days.riding` in `days.json`),
which come on a played day's morning after its beats and the Assessor's scenes, whichever
day that is, with Ebba's reports and the gauge last among them, and so earn no played day. A riding scene's own `when` decides when it comes, and a content check refuses
one without a condition of its own and without `{"beat": <itself>, "is": ["unmet"]}`, so no sign can ride every
morning (`ride_without_condition`, `ride_without_once`; design rulings on #191 and #193, 2026-12-01). A riding scene
may name a `villager`, and then rides only on a played day where a visit or scene of theirs comes, which is that
regular's visit; "their first visit after" is the first such day on which the `when` holds. A beat of theirs placed that
day whose own `when` does not hold, such as an echo of an offer that was not turned down, is no visit, so the regular
does not walk in to say a sign with nothing else to come for.

- **Hob's milk sours** (`hob_milk_sours`) comes once, when any name is written on the list and his sweet churn
  (`hob_sweet_churn`) was seen. It keys on the `names` reading being past `none` rather than on `one` alone, so a
  save that writes two names before the next played morning still gets it once. A save that never heard the churn
  stay sweet never hears it sour.
- **The back door** is `hold` `post`, a reading of where Ebba stands by the workings (`far`, `near`, `step`;
  `marsh/hold.py`, `POST_BANDS`). Bryony, Hob and Amos each come in by the front on their first visit after she is at
  the step (`bryony_comes_by_front`, `hob_comes_by_front`, `amos_comes_by_front`); Bryony
  avoids the back door exactly once, in her report that she will not cross the yard (`ebba_post_0`) or, when she is
  wary and so gives no gossip, in her line: the line needs her wary and the report unmet, and the report needs the
  line unmet, so no save hears both and a save that reaches a day of hers at the step hears one. Nan, who is the
  fourth regular who could, is left out: three are enough to read as a village keeping off the back step.
- **Nothing moves to the front step.** The page draws no basket or pail at any step; Bryony's basket and Wilf's pail
  exist only in the shop's lines, so the signs are lines only.
- **Rejected:** a flag on the save for "told once". A scene's own `unmet` says it, as every report does.
- **Not on this list:** the Assessor's scenes and Wat's warning. A visit's scene comes at every visit that stands at its
  stage, so it cannot be once-only (the check above), and no `when` says "the Assessor's visit stands at this stage
  today" or "tomorrow's visit acts"; they ride from `marsh/assessor.py`'s ladder, ahead of this list. Ebba's line at
  the back step is a beat that stops a skip, which a riding scene never does, so it stays too.
- **Rejected:** one scene with a line per regular. Each regular's line comes on their own visit, and a scene that
  rides is one beat.

## A deadline falls where the player can act

A deadline must leave at least one open slot, on or before it, in which the action it requires can be done. Threading
needs a night, so a commission that can owe a ring needs an open night between the slot it was taken in and its due day,
and a ring needs an open night in its slack window; serving or handing over needs any open slot. Not every closed slot on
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

## Declining is a verb on every offer

More work is asked for than there are nights (the design doc, "Commissions": "New requests are offers you can turn
down, never forced jobs"). An offer is a visit that asks for work: a diagnosis visit with a due day, or an ask visit.
Turning one down (`Decline`) is always allowed, at the counter or from its note on the ledger, until work for it is
promised. It costs no hours and moves no trust, and it records `"declined"` as the visit's result. Letting a visitor go
is not declining: a commission let go stays on the ledger until its due day, and it holds the chapter skip while it
does, so declining is how the player clears the wall of work they will not do.

The counter offers the two ways of letting a diagnosis go in plain, different words, under the choice that takes it up.
The first choice on a diagnosis visit is "Look into it", which opens the case; then "Keep it for later" (`next`: the
commission stays on the wall until its due day) and "Turn it down" (`Decline`), both quiet. "Turn it down" is the one
label for declining, at the counter and on a wall note, where it is quiet. On
a guided First the counter offers only "Look into it", lit, and the API says so (`declinable` and `deferrable` false,
keyed on the visit's `guided` field): the engine still accepts a decline there, so "always allowed" above holds for
the rules, and the page draws what the API offers, as it does for a guided step in a minigame.

Advancing is one word in one place, and a decision never shares it. "Go on" sits in the slip's foot and is the only
way to read on: through the lines, and, at the last line of a scene that holds no decision, out of the scene (`next`).
"Continue" is for the title screen alone. Decisions sit in the choices row, and while a beat waits on one no plain
advance button shows. Every option says what it does: when a visitor is owed a remedy with nothing set aside, the API's
`owing` names it, and the row offers "Let Bryony go without it" quiet while the shelf holds one (its wall note sets one
aside), or, when none is made, "Say the sleep tea is not ready". With one set aside for them there is no decision: "Go
on" sees them take it. A scene never offers a wait: the wait for an
arrival comes on the settled counter once the visitor has gone ("A slot with nothing more in it closes on a vignette").

Declining costs a small named echo (the design doc, "Taken from Ostmere": "A decline gets a small named echo"). The
echo is a beat whose `when` is that offer standing `"declined"` and nothing else, placed after the last day the offer
could still be turned down, so it always comes once it has been. A line in it refers back to the refusal. The content
loader refuses an offer with a played day after its due day and no such echo. An offer with no played day after it
leaves its decline to the endings, as terms do when no visit follows. Wherever a `when` names the not-done branch of an
offer (`"none"`, or `"left"` on an ask), it names `"declined"` beside it: turning Lettice's dream down sends her back
with the coat she never confessed about.

- **Rejected:** a trust cost for declining. The design doc asks for an echo, and a decline that hurt trust would push
  the player to take every job, which is the opposite of "the real decision is which to accept".
- **Rejected:** an echo field on the visit naming its line. A `when` on the result is the existing way a later beat
  keys on what happened, and the sim already steers a run into each state a `when` names.

## One action, one word, one place

The owner's rule for every button: decide what it ends up doing first. Does it make the visitor leave, carry the talk
on, open a working, or something else, and what will the player see change? A control that keeps moving or changing
its name is a defect, so the rule is held in code rather than in review.

Every player action is defined once, in `app/client/src/actions/vocabulary.ts`: its id, its label, its outcome and its
region. Screens refer to the id and never write button text of their own. There are eight outcomes: the next line, the
visitor leaves, opens a working, opens a sheet (nothing spent), spends time, commits, declines, and goes. Goes leaves
the current view without changing anything: a sheet's "Close", a working's way back, the doors, the menu. The label
names the outcome as the player will see it ("Let Wilf go", "Look into it", "End morning"), and a goes label says where
the player ends up: a working's way out says "Back to the counter", and a door in the bar names the room alone ("Back
room", "Counter"), since there the destination is the whole outcome and a longer label wraps on a phone. A sheet's "Close" and the end sheet's "Not yet" leave
the player in the room the sheet lies over, which is already in view. An action that asks first has the outcome of what
it asks about: an offered wait opens the sheet that says what passes, and "End morning" does when ending lets
something go. The regions are the slip's foot,
the choices row, the edge shelf (the bar), the work surface (the counter top, the back room's table), the wall, a
sheet, and a working.

- **The outcome decides the place.** The next line is in the slip's foot and nowhere else. Decisions sit in the
  choices row, or inside the wall note, sheet or working they belong to. Spending time sits in the choices row or the
  bar, and a sheet confirms it: staying up is the back room's choices row, its version of the front room's wait, and
  "End night" stays in the bar. Panels open from the bar, or from their own object on the work surface: the counter
  top's Shelves, Supplies and Mortar, always in the same place and never repeated in the bar.
- **One word, one outcome.** Two actions may share a word only if they do the same thing ("Turn it down" at the counter
  and on a wall note). The days-gone sheet closes with "Close", like every sheet, because "Go on" means the next line.
- **Two controls in one decision never share an outcome**, or they are one control. A decision is the counter's talk
  (the slip and the choices row), one wall note, one sheet, or one working. The bar and the work surface are standing
  controls, not a decision. A content option (an ask's picks, a patron's terms, a wait's event, a recipe card) is one
  action drawn once per option, labelled from the option's own fields. A diagnosis's case opens from "Look into it"
  alone; the counter top shows no second way in.
- **One action, one place, on one screen.** The same action on the same thing is never visible twice on a screen, in
  any region: a remedy is set aside from its wall note alone, wherever its villager is.
- **Not actions:** a working's own controls (placing, marking, undoing), the grimoire's tabs and page turns, moving jars
  on the shelves, and the wait sheet's "Back" to its list. They carry `data-control` instead. The opening and the
  screens outside the shop (title, saves, settings) keep their own text.

The gate is `app/client/render/actions.mjs`. It draws every screen in `app/client/render/screens.mjs` from captured
fixtures at phone and desktop width, and checks each control by its `data-action` id and region, never by its words:
each sits in its own region with its vocabulary label, no two different actions in a decision share an outcome, no
action on the same thing is visible twice on the screen (a wall note's action is the counter's own, so the two count as
one), at most one control advances the talk, and at most one live control ends the slot (the vocabulary marks those
that do: End, the end sheet's End, and a done slot's "Go on", `go_on_slot`). A control greyed until it is introduced
keeps its vocabulary name with ", not yet introduced" added, and Menu is never greyed. A screen may be marked as an expected failure with its one expected
reason, strictly: once it passes, the mark has to go.

- **Rejected:** checking labels by matching words on screen. The gate reads the id the code put there; the words are
  checked only against the vocabulary's own label for that id.

## Every visit ends with the visitor going

A visit never ends with the visitor vanishing and the empty counter in their place (owner, on #343). Whichever way it
ends while the visitor is in the shop, the last thing on screen is their last word, then their exit: one line showing
them go, then the door's sound as they go, then the counter settles on "No one is at the counter", which is the resting
state after an exit and never instead of one. The exit is content keyed on how the visit ended, the visit's `leaves`:
`served` (a serve that concludes it, or a hand-over), `owed` (a counter remedy they will come back for), `promised` (night
work), `left` (let go, by "Not now" or by ending the slot over them), `declined` or `traded`. An exit for an ending that
leaves something unresolved says so plainly: Bryony let go goes out "with nothing for Gran yet", and work owed says the
day it is promised by. The server picks it from the save's result and ledger, never from
words, and says it after the path's own lines whenever a command takes the visitor off the counter
(`api/views/said.py`, `said_lines`), and after every hand-over, because a villager handed a remedy has come in for
it: their return scene, or any beat of theirs, ends on the visit's `served` exit as it goes (`api/views/exits.py`). A visit whose villager stays on into a scene (Wilf,
traded with, watching you find the salt jar empty) has no exit for that ending; the scene carries it in its own
`leaves`, said as the scene leaves the counter, by `next` or by the wait it offers.

Every named villager (a patron or a regular) has an exit of their own for every ending their visit can reach, in their
own manner. Let go or turned down, they say a last word in their own voice, quoted inside the exit line, because
nothing else is said on those endings. Work owed or promised names its day through the `due` fill, as the shared exits
do. A visit with no exit of its own for an ending says one of the shared exits for it
(`content/data/counter/exits.json`), in the shop's voice: the fallback for anyone else who comes to the counter. Its
spans name the visitor and the day the work is promised by from fields (a span's `fills`: the
villager's first name, and the commission's due day from the same calendar function the ledger shows it by), never
written into the line. Each ending has two or three shared exits and the visit's place in the content picks one, so
neighbouring visits differ and the same visit always says the same one. The content check holds the rule
(`content/exits/checks.py`): every ending but a trade has a shared exit, a visit's own exits are for endings it can
reach, a named villager's visit has its own exit for each of them, every trade has an exit of its own or a scene after
it that carries one, and every exit line has a door's cue.

The door's sound is the span `cue`, `"door"`, on an exit line and on a visitor's arrival; the page plays the shop door's
bell for it once, as the line is first shown, and only with sound on (`app/client/src/sound/cue.ts`). The bell is a
CC0 pair of brass strikes (freesound 531031), cut through `tools/assets/specs/sound.py`. The bell hangs over the shop
door only: a line at the back step (a visit that opens there) carries the cue `"back_door"` instead, which plays the
gust, and the exit check accepts either cue. A line is cued by where it happens, never by its words.
A shop-door line may say the bell rings, because the bell is what plays; one that says the door closes softly still
has the bell ring, once.

Where the shopkeeper's answer matters, it is said on screen in the shop's voice, never left to the player to imagine.
Bryony's first visit promises the sleep tea in three lines: her surprise ("It was Gran I came about"), the shopkeeper
telling her plainly that the tea is for her because she is the one not sleeping, and her answer, caught out and
coming back for it once it is made. Then she goes. A reply's `promised` is a list for this.

- **Rejected:** a separate exit for every outcome. Outcomes that end the same way (served, whatever was served) share
  one: a visit is seen once, on one path, so its exit is never read twice.
- **Rejected:** a single shared exit per ending. Said for every visit without its own, it came round a dozen times a
  year; two or three per ending, picked by the visit, keep any one to a handful.
- **Rejected:** the page drawing the visitor leave on its own. The page decides nothing; what is said is the server's.

## A releasing is paid in the morning it sleeps through

A releasing (unthreading a keeping) takes the whole night, like a threading, and spends sleep: when the next morning
is a played day, the shopkeeper sleeps through its counter slot. That is fine only because it is foreseen (owner, 2026-12-01): the unthread's
commit preview says so in those words, "You'll sleep through tomorrow morning", and names who that morning would have
brought. A slept-through morning is shut the way a slot the calendar closes is, and every check of whether a slot is
open asks both (`slots.is_shut`): it has no hours, it passes on its own, and its visitors come in the afternoon
instead, ahead of the afternoon's own, so nothing is lost unannounced. A releasing that leaves nothing held ends the
keeping and takes its ring off the wall; a partial one, "like letting out a hem" (story bible, Abner), leaves it hanging.
The kept can ask for their own keeping undone (Gran, at the back step): an ask visit may owe a releasing, with one pick,
since letting the visitor go is the other answer. A releasing ties no one (story bible, Magic rules, "Does releasing
tie?"), so no asker is recorded. Gran's releasing is Bryony's real problem met ("to keep Gran without having to grow
up"), so it raises Bryony's trust by the real-problem amount, through the reply's `credits`, and she says she knows at
the fair. Left undone, it moves nothing: Nan keeps no trust, and neglect never takes Bryony's away (owner,
2026-12-01).
For "A deadline falls where the player can act", a commission owing a releasing needs an open night, as one owing a ring
does, and the simulator counts a slept-through morning as closed; the loader cannot, since the player chooses the night.

The puzzle is the mock-up's: charms come off a ring one at a time, the cord closes up behind each so neighbours change,
and each subject's fate settles for good the first time the cord stops holding it, freed or lost. Each charm off is an
hour of the night's sleep, pencilled with the plan, up to the case's hours; the solver holds those hours to the fewest a
releasing needs, so a wasted hour shows. Whatever the plan, what is paid is the morning.

A keeping released a little at a time is one ring across every visit that lets it out (owner, 2026-12-01, on Maud's).
Its whole cord is written once in content, and each releasing opens it as the save left it: the charms taken off earlier
are gone, and the subjects freed earlier start settled and count as met. So each case's goal frees every subject the
earlier ones did, and its hours are never authored: they are the fewest charms a winning plan takes off from the cord as
it hangs, one function the preview, the command and the checks all read, so a visit missed earlier makes the next night
cost more, and the preview says so. The content check plays each case from every start the earlier cases on its ring can
leave, each missed or released by any winning plan, so no missed visit leaves a later one unsolvable. A case whose
visits all wait on an earlier releasing on the ring having been done is played only from starts after it, since it
can meet no other.

Only the visit's own charms are in play. The ring stays one object, drawn whole on every visit (owner, 2026-12-01, on
Maud's). A charm on a cord may name the subject whose visit it belongs to (`of` in `unthreadings.json`); one without
belongs to the whole ring. In a releasing,
a charm is live when it belongs to the whole ring or to a subject the releasing frees. Another visit's charm is inert:
drawn dimmed, it can't be taken off, it does nothing, and it keeps its neighbours apart as an empty place does in a
threading. A subject only inert charms name stays held, out of this night's reach. Once a subject is freed, its charms
are gone from the cord on every later visit, drawn as empty sockets. The solver plays only live charms, so no case can
depend on an inert one, and the ceiling counts live charms. A missed visit's subject is freed by the next releasing,
as before, so that releasing's live charms are every unfreed subject's it frees.

Maud's cord has ten places, each charm marked as one visit's but the feather, which every visit needs. Each
releasing takes off at least one charm of its own, and at her last visit only Maud's own charms are left; a ring of
three always has the free beside the name, so that visit needs four (name, hold, free, root): four names, three
earlier removals and three more make ten, so the releasing's `MAX_PLACES` is 10 (owner, 2026-12-01, once the ten-place
ring was rendered at 360 and 390 wide and read: every socket distinct, live charms apart from dimmed and gone ones, tap
targets at the 44 px minimum). Round the cord from the top: the feather, then each visit's hold and name in visit
order (the doorstep stone and the taper, the wedding ring and the gate nail, the silver ring and the hand mirror, the
porch lantern and the ribbon), then Maud's fen grass beside the feather. Served in turn, each visit takes off its own
hold for an hour, with three live charms and four on the last. The guided First takes off the doorstep stone; the
lead token has no place on this cord, since silencing the feather leaves her nights unheld at the start. After two
missed visits her years' releasing frees three subjects at once with seven live charms (three names, three holds, the
feather), and that count is forced: each of those visits needs a name and a charm of its own to take off. It is the
one row of the unthreading size plan over its ceiling ("Each working's case sizes follow a written plan", above).

- **Rejected:** sending a slept-through morning's casual visitors to another day (owner, 2026-12-01). Coming that
  afternoon is simpler, loses nothing, and keeps a trade visitor's goods on the day the supply calendar showed ("Every
  shown number comes true").

## A calling back is a sealed bottle

A calling back is the layered witch bottle (design doc, the minigames paragraph; the mock-up's "A layered witch
bottle"), sealed at night for a commission whose reply `calls` a calling case. Items go in as layers, each acting on the
layer beneath it, read from the bottom up: a call replaces whatever is beneath it and comes angry; the braid narrows
it, the mirror turns the living back, honey makes it gentle, salt blocks the layer under it. The reading says what the
bottle would call after every layer, so trying costs nothing; a bottle that calls the wrong thing is refused at no cost
and the player tries again. Each commission authors its own items and goal (#86), and the solver holds a case's
layers to the fewest a calling needs, as the releasing's hours are held to its fewest charms, so a wasted layer shows.

It costs what a keeping costs (story bible, Magic rules, "The worker pays"): the whole night and the next keeping's
price in years, recorded `"calling_back"` so it sticks the water mark. The years are named before the seal, by the
same `keeping_price` the command pays by. What is called back is still kept, so it hangs a ring on the wall with no due
date: the water holds it, it never slackens, it counts toward the spread and it can be released, and the ring records
the case and the night for later beats and endings (design ruling on #99, which rejected a separate record beside the
wall).

Sundew lets a call reach the taken in the fen, Jory and the drowned among them (design ruling on #99, from the
forager's). It works from beneath: "the taken in the fen answer only with sundew beneath", so a call laid over sundew
reaches past the third post and one with sundew above it does not. It is stock, used up by the seal; sealing without
it is refused before anything is paid, and the simulator fails a calling owed with no way to bring sundew in before it
falls due. The first time a fen subject shows in a bottle, its case carries a teach: a guide of one step putting the
sundew under the call, after which the guide steps back.

The guided First is Wat's, on day 150 when he trusts the shop ("Per-patron trust, no global meter"): an ask visit whose
one pick owes the calling. Two layers, the call and honey on top, on his drowned mare's browband, which he loves
because it was hers, since a calling back works only on what the asker loves. It pays its full price and hangs its
ring like any other, and the step before the seal names the price. Its lines are drafts (`"source": "draft"` on the
case, as on every content entry).

A teaching missed is offered again (design ruling on #268): nothing in the fiction ties Wat's teaching to day 150, so a Wat
whose trust is not close that day, or whose offer was passed over unanswered, makes it on his fourth visit's day, 246,
when his trust is close then. It is a second time to qualify and no way around trust: lost trust still loses the calling
back. A taught offer or a declined one is never made again. It is a second visit, `wat_teaches_again`, placed on Wat 4's
day, in its afternoon, and `unannounced` because its `when` names a trust band and a beat still unmet, which a visit the calendar lists may
not. The afternoon is so Kit's sleep tea can reach Wat before it whichever way it comes: as he is served when the shop
has it, or at his call-back when it is made after; an offer in the morning would come before any call-back (design
ruling on #385). None of his lines that day names the morning or the hour. Its field `second_chance_of` names the first offer, and `stands` (`engine/passing/stood.py`) reads that beat as the
second offer's once it has a result, so what waits on the first (Wat's way, whose finishing piece is written when either
is taken) holds for both, and the route floor's let-go of day 150 is covered by it. The guided First is due on day 249 and stays callable through day 255, inside the year and well ahead
of the next played day. Hob's Moss stays keyed on the First sealed by day 162 and Bryony's reed cuts with it, so a late
teaching skips both, and Ivy's ring and Amos's bell with them (below): regulars lose nothing. A declined late offer is echoed by Josiah on day 276.
The simulator's branch check steers the second offer from a first one left, and from one unmet by holding Wat's trust
short of close on day 150 (`trust.short_aims`); either run takes the second offer, so its calling back is taken on too.

Abner's release of her years is offered again the same way (#286): `abner_years_again`, an ask visit on day 215 whose
`second_chance_of` is Abner 3, a diagnosis. It comes while Abner 3 stands left unserved or answered with a remedy that
does not meet her real problem (`stood.missed`), never after a refusal, and releases her years as Abner 3 does. Once it
has a result `stands` reads Abner 3 as it, so Maud's later visits read the make-up; left or turned down, her years stand
`left` or `declined` and she goes back to the water. Everyone else is all right does not ask for her years: Abner's
fate there is met by her changing or by the water (#310).

Wat 3's release of Kit is offered again the same way (#310): `wat_kit_again`, an ask visit on the May fair's morning
(day 89, the first played day after Wat 3 falls due), after Kit has run past in last year's boots. It comes while Wat 3
stands lapsed or answered with the tonic or the nerves draught, never after a refusal, and re-offers asking Kit and
releasing him whole, so Wat's fate in Everyone else is all right has a second visit. It is worth 3, what Wat 3's release
is worth, as every make-up is worth its original. Left, Wat 3 stands `left` and Kit coughs by Michaelmas as before; turned down, Wat says so on day 120
(`echo_wat_kit_again`); served, he answers what he paid that day. The simulator's branch runs steer a second chance `left` so a
first missed stands missed.

- **Rejected:** placing the one visit twice. Each visit is placed once, and its day anchors `after`, the echoes and trust
  settling.

The First stays callable after its commission lapses (design ruling on #225: Wat leaves the band with you). The lapse
costs what any lapse costs and the visit's result stays `"none"`; only the working stays on the night listing, with no
due day, and runs as the guided First. Calling it late records the same result an on-time First does, which is what
the dog keys on, so there is no new field: the listing is derived from that `"none"` and the reply's `stays_until`
(`back_room/call.py`). A late call moves no trust and pays nothing, since the lapse already settled both. While it
stays, a night that ends with it open does not skip days. It stays through the night of day 159, not 161: the calendar
shows each day for certain two days ahead (`CERTAIN_DAYS`), so a call on day 160 or 161 would change the shown day 162,
and `check_whens` counts `stays_until` as the last day the First can be open. One who never calls it gets no dog, which
the wall shows. Once an ending is fixed it is listed no more, as no working is ("Once an ending is fixed, play is its
own scenes").

The first fen calling is Hob Dunnage's, on day 162 (#195): Moss, his collie, went into the fen after a strayed heifer.
Hob farms next to Wat, so he hears that Wat taught the shop; the visit comes only once the guided First was sealed, a
`when` on `wat_teaches_calling` standing `browband_called` (design ruling on #224: a player whose First lapsed has never
used the bottle, and a minigame's first use is simple and fully guided; a lapsed First can still be called late, above). Hob is a regular, and regulars offer no terms
("Patrons pay on terms"). Each calling brings one new idea: this one is sundew, so its bottle is the call and honey over
it, as in the First, with sundew beneath and the one-step sundew teach: three items, the second step of the ramp below.
Narrowing waits for the next calling. So that the sundew can always reach stock before the calling falls due, Bryony stops by the
same afternoon on a trade visit gated the same way, and Hob's last line names her. With neither sundew nor a sleep tea
in stock, the afternoon's four hours still cover the herb bed, a sleep tea and the asking (2 + 1 + 1 once sleep tea has
been made before; a shop that never made it still holds the opening valerian, so 2 + 1), and the sundew arrives two
days before the calling falls due.

After Moss, three regulars bring callings-back of their own (design ruling on #302), each an ask whose one pick owes
it, due in four days, with no terms, turned down with an echo, and no ending reads its result. A calling back works only on what
the asker loves, so each asker says so in plain words. The bottle's items rise 3, 3, 4, 4, 5 across the five, against
its ceiling of 6:

- **Ivy Pask's wedding ring**, day 185 (`ivy_ring`), thrown off the landing stage on the night of her husband's funeral.
  It comes back as it went in and never tarnishes. Its idea is narrowing: the landing-stage water calls up everything
  the landing stage took, and a braid of her hair narrows the call to her ring. It teaches that in two guided steps, the
  water and then the braid, since a teach guides layers from the bottom; then the guide steps back for the honey.
- **Amos Rook's church bell**, day 215, the afternoon of his pear (`amos_bell`): it fell from the tower into the mere in
  a flood years ago, and the church has had no voice since. Called back, it rings the same note for ever. Its idea is
  the mirror: the mere water calls up the bell and the living eels in the mud below the tower, and a mirror turns the
  living back. It is taught as Ivy's is.
- **Josiah's late wife's shawl**, day 261 (`josiah_shawl`), the cart day nearest 260, taken into the fen by the wind. Its
  bottle brings no new idea: sundew beneath, and a thread from the shawl to narrow the call, unguided. It comes back
  kept, and nothing kept leaves the fen, so he cannot take it home to Coldhythe: he leaves it at the Five Bells, and it
  never comes into the shop. That is shown here before any ending relies on it. Being kept, it is a ring on the wall
  like any calling back, held by him. So that the sundew can always reach stock, Bryony stops by that afternoon gated
  the same way (`bryony_fen_edge`), as she does for Moss, and Josiah's last line names her.

All three key on `wat_teaches_calling` standing `browband_called`, the condition Moss uses, so a First called late by
day 159 brings them, and a late teaching on day 246 skips the ring and the bell, which come before it, and brings the
shawl, since `stands` reads the first offer's beat through the second once that has a result.

The guided First stays at three items, though the ruling's ramp starts at two: a two-item, two-layer bottle has two
orders and one wins, half of every bottle, which the solver's no-shortcut check refuses (`MAX_WIN_SHARE`), and only the
owner loosens a check. The design doc's "two bottle layers" are the First's layers, which it has.

- **Rejected:** recording what was called back on its own list beside the wall. One state, one representation: a
  called-back thing is kept, and every keeping is a ring.
- **Rejected:** sundew acting on the call beneath it, as every other layer does. The ruling has it beneath the call.

## A forgetting is a bundle burnt, paid a memory per herb

A forgetting is fire spreading through a bound bundle at the hearth (design doc, the minigames paragraph; the mock-up's
"Burning Lettice's bundle"), burnt at night for a commission whose reply `forgets` a forgetting case. Each herb holds
one of the asker's memories. Dry reed burns and passes fire along every thread tied to it; bog myrtle burns one way,
catching only from the herb behind it and passing only to the herb ahead; damp moss never burns. Before lighting, the
player may wet one herb, which will not catch, and cut one thread, which fire cannot cross. Every herb that burns is
forgotten. The case says which memories must go, which must stay and, if there is one, which the asker would rather
keep. The reading says what the fire would do after every pencilled choice, so trying costs nothing; a plan that does
not forget (lit on moss or the wetted herb, burning a memory that must stay, or leaving one that must go) is never
offered and costs nothing. It gets its own soot-black ground, herbs laid loose and bound in black thread, so it never
reads as a cord.

Each herb has an authored place on the hearth (`at`: across as a percentage of the bundle's width, down in em), so a
bundle reads cleanly instead of being laid out by rule. The case format refuses a card not wholly inside the bundle and
two cards sharing ground, and a label over nine letters, which would outgrow its card. The content loader holds every case to
the layout the page draws, at the phone's width and the desktop's, and refuses one where a thread runs through a card it
does not join or a knot, the button that cuts a thread, lands on one. Every case has positions and there is no automatic layout: a case
without them would be a case nobody had checked.

It costs one of the shopkeeper's memories for each memory removed (story bible, Magic rules, "The worker pays"): one
per herb burnt, each the recipe made most often, ties to the latest, applied in turn ("What the workings cost, and why
each cost bites"). It takes the whole night and counts as one working on the water mark however many memories it burns.
The listing says the fewest memories the case can be done for, which the solver works out, and the commit preview names
every label the pencilled plan blanks, in order, from the function the command pays by. A burn needing more memories
than the recipes the shopkeeper has made is refused, and when even the fewest is too many the slip is greyed with the
reason before the bundle is opened (design rulings on #100, 2026-12-01). Since the price is one per herb burnt, every
herb that can burn must be one of the asker's memories: the case format refuses one that is not. The solver holds a
guided First to the fewest memories the case allows.

A forgetting is not letting go, so it never writes a name on Ebba's list ("A name on Ebba's list is written once, and
the water mark moves"); the content checks refuse a list entry keyed on a forgetting's outcome.

The guided First is Lettice's, her fourth ask on day 41 (`lettice_forget`, an ask visit whose one pick owes the case
`lettice_brother`, due in ten days): three herbs, light the door, cut its thread to her boy, and the wedding, in moss,
stops the fire. It costs one memory, the first the shopkeeper spends (design ruling on #82), named on the step before
it is lit.

- **Rejected:** the prototype's spoilt bundles, a count of retries a smouldering plan used up. A plan that does not
  forget is refused at no cost, as a slack ring and an unreleased plan are.
- **Rejected:** a working per memory on the water mark. One night's forgetting is one working.

### The forgetting comes back later, with more herbs (owner, 2026-12-01)

Four more regulars ask to forget, each only once Lettice's brother was burnt and each a bundle with a wish, so the first
use of the case format's `wish`: its two outcomes are what the player cares about (the memory kept or lost), and the
burn's result names which. The reply's line is the same for both, so the verdict is answered by a scene on a later
played day, as the terms are. Each is a regular's ask visit: it can be declined, an echo says so on a later played day,
and no ending reads any of them. Herbs climb slowly toward the ceiling, one more at a time:

| Visit | Day | Herbs | Must go | Must stay | Would rather keep | Gate |
|---|---|---|---|---|---|---|
| Lettice (`lettice_forget`) | 41 | 3 | her brother | her boy's name, her wedding day | none, the guided First | |
| Wilf (`wilf_forget`) | 80 | 4 | Agnes on the causeway, her wet footprints | his eel trap | the first eel he sold you | Agnes walked home on day 75 |
| Ivy (`ivy_forget`) | 125 | 4 | the months he was kept, his last night | their wedding day | his face | her day-120 sign seen |
| Tom (`tom_forget`) | 176 | 5 | the day she said no, the May fair, the wedding coat | his work in the reed beds | the summer they were fifteen | Bryony's day-54 news that she called the wedding off seen |
| Hob (`hob_forget`) | 246 | 5 | Moss on the step, the day in the fen, Moss in the yard | his herd and his churn (one herb) | Moss as a pup | Moss called back |

Wilf is twelve, and a child's asking counts (story bible, Magic rules). Tom's lands on Everyone else is all right by
design: a kind, sad ask the player has to refuse, since a forgetting spoils that ending. He comes after either route
where Bryony tells him no herself, her answer to his cough on day 4 or to the second chance on day 46, and never after
she married him. His `when` reads her fate by the two entries her day-54 news writes, one per route
(`{"fate": "bryony", "is": ["list_bryony_tom", "list_bryony_tom_late"]}`), which holds once either is written. Gran's
release and letting the cottage go meet her fate too, but write other entries, so they never bring him. Hob is the
only holder of Moss's keeping, so the reply that forgets Moss also has him `lets_go` of it (story bible, Magic rules,
"It holds only while someone can't let go"): the burn concludes the visit, the ring leaves the wall and `State.released`
records it `"let_go"`, as it does for every holder who lets go, so the wall, the hold and a `when` on the ring all read
it. Each bundle is solved to a few winning plans, a handful of which keep the wish.

Losing the wish burns one herb more, so it costs one more memory, and a memory is a recipe the shop has made. No ask is
timed to wait for a recipe (design ruling on #248): each is due in an ordinary ten days or fewer, and the year having
too few recipes is the diagnosis ramp's to fix (#303). A plan the shop cannot pay for is greyed with its reason before
the bundle is opened, as for any forgetting, which is honest and no softlock.

What must hold is that every forgetting can be paid for by someone: its cheapest burn is no more memories than the
recipes a player on no patron's route can have made by the ask's day, those known by then that make something and whose
inputs the herb bed, a calendar event or an ungated trade visit offers (`content/forgettings/afford.py`, checked at
load). The chestnut bottle never counts, since its horse chestnuts come only as a patron's terms. A case short of
recipes is a content defect, refused unless held in `afford_held.json` with the issue that fixes it, a list that may
only shrink and fails on a held case now in reach. Tom's is held under #303: his cheapest burn takes three memories and
only the sleep tea and the fog syrup are offered by day 176 (the angelica draught comes on day 185, inside his ten
days). The simulator counts the same recipes (`recipes_offered`). For an outcome they cannot pay for (a lost wish, one
herb dearer), its branch run also takes Wat's horse chestnuts on his last visit before the ask and makes the chestnut
bottle before the burn (`sim/branches/memories.py`), so every outcome is steered. The diligent player takes
a forgetting only when the memories it already holds pay its cheapest burn, so it never lets one lapse.

- **Rejected:** a sleep tea offered beside Wilf's forgetting. An ask visit owes night work and nothing else
  (`ask_without_work`), and Wilf has no counter remedy to make his visit a diagnosis.
- **Rejected:** Tom's `when` on Bryony's fate itself. A visit may not wait on a fate, which can still come to be met, so
  the calendar could show him and be wrong; the day-54 scene reads the fate once both routes are settled.
- **Rejected:** a separate ring state for a forgotten keeping. One state, one representation: a holder who forgets is a
  holder who lets go.

## Sourcing is an afternoon's commitment, paid in hours and in kind

The afternoon brings stock in without leaving the shop (the design doc's "Sourcing without leaving"; the story bible's
"Where your stock comes from"). Each way of doing it is a command that states its hours, what it brings and what it
takes before the player commits: tending Ebba's herb bed (any afternoon, common plants, nothing taken) or ordering from
Josiah's cart (only on the carter's days, paid with a bottled remedy for Coldhythe, since anything Mardle sends away
leaves on his cart). A content check keeps the two in step: what the calendar says the herb bed or the carter brings is
what sourcing can put in stock. The squeeze is the price and the hours: the shop's one bottle of stock pays either
Josiah's counter trade or the cart, and a sleep tea the cart takes may be the one Bryony is owed.

While work is open, a sourcing the player could do keeps an afternoon from passing on its own on a played day, or when
it comes with the carter, so a wait for the cart lands where the cart can be used. The herb bed alone never stops a
day the story does not fill, and with nothing open nothing stops ("Every played day is worth playing").

The forager is Bryony (owner, 2026-12-01). While one of her visits is at the counter, in whatever slot, the player can
ask her for a named plant from Ebba's routes: a sourcing of its own, stating its hours and its price in kind (a remedy
she needs, a sleep tea), paid when asked. She brings it two days later: the calendar shows her basket on that day, and
the plant is in stock from that day's dawn. A content check keeps the delay within the days the calendar shows for
certain, so the date shown always comes true. A visit of hers placed so that she can be asked may carry a `when`,
trade visits included, so it never earns a played day on its own; the calendar shows a gated trade visitor's goods only
on a save the `when` holds for, decided before the day is certain as any `when` is, and never counts them toward the
ingredient guarantee. She forages whatever her trust, as the bible says, so the asking does not
key on a band. The price and the two days are placeholders, tuned with the other costs.

A patron's favour is not a verb of its own: patrons pay for commissions in rarities, so a rarity is a commission's
reward, authored on the reply it comes with (`pays`) and put in stock as the visit concludes. A reward is never shown
before the work: replies differ by outcome, and outcomes name the answer.

- **Rejected:** a delivery queue for the cart (order now, arrive on the next cart day). More state, and no decision it
  adds. The forager's two days are the exception the owner ruled for: asking ahead is the decision.
- **Rejected:** a delivery beat for the forager's basket, so a wary Bryony could leave it on the step. A basket
  arrives at dawn, often on a day that passes unplayed, and a beat of its own would earn no played day; her basket on
  the step is a scene on her band instead ("Per-patron trust, no global meter").

## Trade is in kind; there is no coin

Nothing counts money. Regulars trade in kind (Hob's butter, Wilf's eels) and patrons pay in rarities or secrets, as
the story bible has it (owner, 2026-11-30).

Superseded 2026-12-01: this section listed favours beside rarities and secrets; the design ruling on #96 cut them.

- **Rejected:** a coin purse. It would be a second currency with no job the trades don't already do, and money is
  never the threat (the design doc cut bills).

## A standing arrangement settles on Go on

A trade nobody weighs is not a choice. Josiah's day-2 cart visit carries `settles` (a field on the trade visit, never
read from words): he arrives, his lines are read, and on "Go on" the salt comes in and the Coldhythe bottles go to his
cart, at no hours. No game reaches his day-2 morning without the starting bottles (nothing on day 1 consumes bottled
stock: no recipe takes it, no reply hands it over, no day-1 trade or sourcing wants it, and a search of every command
sequence through day 1 found none that does), so the visit has no `left` exit and the content check does not ask for one
on a settling visit. Were the stock ever gone the engine still brings the salt and records `left`. The `trade` command
is still accepted on such a visit, so a saved log that took the trade replays to the same stock and results.

- **Rejected:** moving the stock through a scene's `wants`. Scenes have no trade result to record and a saved log's
  `trade {visit: josiah_cart}` would be refused on replay, changing a tester's game under her.

## Patrons pay on terms

Setting a price is a short story choice, never haggling (design doc, "Trade: terms, not haggling"): when night work
is promised, a keeping or a releasing, the patron is asked what they will pay. The answers are a rarity, a secret, or
nothing, and what the player asks for says who they are becoming. The patron stays at the counter while the terms are
asked. "Nothing" is a choice of its own, and letting the patron go, or ending the slot, without choosing asks nothing.
The terms are paid when the work is done. A job that lapses pays nothing (design ruling on #96, 2026-12-01).

A rarity goes into stock, and a recipe the shop knows must use it: an ingredient nothing uses would be a payment that
lies. A secret is a fact about the village or the marsh, never the patron's own secret. It has to help in play, so it is
a grimoire entry keyed on being paid (`{"paid": term}`), and an entry about an ingredient teaches that ingredient's tags
without it being used up. It is offered only while its entry is unwritten ("Every option works as worded, and none is
offered twice"). Terms are authored on the reply that promises the work. Unlike `pays`, they show before the work,
because the diagnosis is already committed and they cannot give the answer away.

Terms move no trust. Each job's term is recorded on the save (`State.terms`) for the endings, and a scene may key on
the kind a patron was last paid in, through a `when` on `terms`. Only scenes wait on terms, as on trust.

Every patron night job offers terms, not only each patron's first: asked once and then gone, terms would be a mechanic
introduced and dropped (design ruling on #96, follow-up). A choice nothing reacts to doesn't ship, so every kind of term
a job offers is answered by a scene at that patron's next visit, keyed on the kind. After the patron's first terms job,
the scene also keys on that job's own result: when the job lapses, the last terms paid are an earlier job's, and the
line would answer the wrong job. A patron's last job, with no visit of theirs after it (Abner's day-276 releasing), is
answered by the endings, which read `State.terms` through the same `when`. The loader checks that every term has one
of these readers (`app/gotobeds_app/content/terms/readers.py`).

Which patron offers what is content, from the rulings: Bryony a sundew or nothing (her routes are the May fair's
offer), Wat a rarity from his horse-dealing, a secret, or nothing, Abner every kind, apologising whatever is asked, and
Lettice, for her forgetting, two bottles of spirits from her cellar, a secret (an innkeeper hears everything), or
nothing (ruling on #101). Spirits are cart stock, not rare, so her card says what they are and never calls them a
rarity (ruling on #188); suppers alone would be a favour, which the ruling on #96 cut. A patron offers the same terms on every job, so a secret already paid
is not offered again. Regulars trade in kind and offer no terms. Wat's last visit (`wat_kit_cough`) is counter work,
and Kit's ring at Michaelmas is renewed from the wall with no commission, so neither asks terms.

- **Rejected:** favours (design ruling on #96). A favour that is only recorded does nothing the player can see, and the
  #75 ruling had already folded patrons' favours into rarities.
- **Rejected:** coin (owner on #84, "Trade is in kind; there is no coin").
- **Rejected:** terms moving trust. The trust economy and how endings are reached stay as they are. Trust may move
  terms, though: a term can be offered only in some bands ("Per-patron trust, no global meter").

## What the shopkeeper knows is written once

The grimoire records a fact the first time it becomes true, with the day, and nothing removes it; a later entry may
cross out a guess or answer a gap, but the earlier entry stays on the page. An ingredient's tags are known from the
start for the herb bed's plants, which is all the shopkeeper knows on arrival (the story bible), and otherwise learned
the first time a making uses the ingredient up, or once a patron's paid secret about it is written ("Patrons pay on
terms"); a kept input is never "used". A tag not yet known shows as unknown,
never guessed. An entry keys on what it teaches: a fact about an ingredient is written when making first uses it
up, a fact about a recipe when that recipe is first made, a stopped make included (owner, 2026-12-01). Ebba's hand
misspells lightly, in a few ordinary words alike across her labels and margins, never in a name, a number or
anything a diagnosis or puzzle reads.

## A case is recorded on its villager's page

When a diagnosis visit has a result, its villager's grimoire page gets one entry in the shopkeeper's hand: the day,
what was asked, the condition named, what was done, how it went, and, when the outcome's reply `meets` the real
problem, "Not what was asked. What was wrong." A case that lapsed, was let go or turned down, or whose owed work
lapsed, keeps what was asked and says "Not seen to." and nothing more. It is a notebook, not a form: what was done is
each answer's own past-tense phrase ("Asked her about the door."), so the verb fits every kind of answer with no
per-kind logic. There is no separate Cases section, page kind or view (owner on #85, the same call as #214).

The record is an ordinary entry, `learned` `{"case": visit}`, written once and dated like every other; its `text` is
what was asked and its `went` says how each outcome went, one short line per outcome. The rest is read from fields:
the condition and remedy from `State.diagnosed`, recorded at the serve because a case's remedies may share an
`outcome` id and the result alone cannot name them; the condition's name from the case's public table and the
answer's phrase from its remedy's `did`; the real-trouble line from the reply's `meets`. Every word the record shows
is content (the shared ones in the grimoire's `record`); the server composes the lines and the page only draws them.
Once any record exists, every diagnosis visit must have exactly one, and every answer of a recorded case a phrase.

- **Rejected:** one hand-written entry per outcome keyed on the beat's result. It would repeat the condition and
  remedy names already authored in the case, and drift from them; composing keeps the names in one place.
- **Rejected:** deriving what was named and given from the outcome id. The case format lets remedies share an outcome,
  and a remedy listed under two conditions gives the same outcome for both.

## The name is earned by a recipe in the shopkeeper's own hand

Until the player has earned it, the regulars call them by what a line's span authors ("address"); from then on the
span says the player's name (story bible, "You and Ebba"). The trigger is a fact about the recipe: a recipe has an
`author`, `"ebba"` (in her book, the default) or `"you"` (worked out by the shopkeeper), and the first time a reply
concludes by handing over a remedy whose recipe has author `"you"`, the name is earned (`standing/you.py`). Nothing is
hand-marked on a reply, so there is one field and nothing to keep in step with it. The mortar's recipe card says which
hand it is in, and the page draws Ebba's recipes in her slanted hand and the player's in their upright one, as the
grimoire does.

The beat has two routes, since a beat meant to be reached needs at least two (owner, 2026-12-01). The common one is
Josiah's cough from the river fog on day 30, a cart day: Ebba's book has honey and hot water for a cough and nothing
for this one, so the fog syrup is the shopkeeper's own recipe, known from that morning, and its grimoire gap on his page
is answered when it is first made. The other is Maud's angelica draught on day 185, which Ebba never made because Maud
was called back with the dropsy stopped. Whichever is handed over first earns the name and the other just serves. Both
visits are placed on fixed days with no `when`, so a run reaches the name whatever the patrons' states, and a run that
turns Josiah down still reaches it in August (`tests/sim_contract/test_own_hand.py`).

- **Rejected:** a flag on the reply (`off_book`). It said the same thing as the recipe a second time, and a reply could
  be marked while its recipe was Ebba's.
- **Rejected:** earning it at a concluding serve with no remedy. A serve that hands nothing over has no recipe to ask.

## The account is the browser

No sign-up, password or email: the first game a browser starts makes an anonymous account held by a session cookie,
and a short transfer code, good once for ten minutes, joins another browser to it. A join merges the two accounts:
the joining browser's saves move into the code's account, refused when together they would pass the cap on saves, so
nothing is lost by joining. Sessions do not expire yet. A client may make ten new accounts and ten code guesses an
hour, each counted under a keyed hash of its address, never the address itself. An account a week old with no save,
no session or code from the last week is deleted by the next new account's writer. Holding an achievement spares an
account too, or deleting a last save would take them with it; so deleting a last save is allowed.
Before a join commits, the page shows what will move; that preview counts as a code guess, so it cannot be used to
guess codes. An account may make ten codes an hour, and a new code ends the old one. A client may send 5,000 commands
in a UTC day, under the same keyed hash: far above any play measured, and the bound on what one client can store,
since nothing prunes a save (the numbers: `engineering.md`, "Replay cost"). The command past it is refused with a
reason the page shows, and nothing is written; nothing on the page counts down to when play goes on.
The cookie is `__Host-gotobeds_session`: browsers refuse a cookie under that prefix from any other subdomain, so a
sibling site cannot set a same-named cookie that moves the browser into another account. A browser still holding the
name from before the prefix, `gotobeds_session`, is read whenever the prefixed cookie is missing or names no session,
with no end date, so a returning player is never handed a fresh account; that request sets the prefixed one, expires
the old, and logs `session.cookie_moved` by account tag. A live prefixed cookie always wins, and a different old one
beside it is logged as `session.cookie_conflict` and left alone.

- **Rejected:** pruning saves to bound what a client stores. A save is earned history, kept until its player deletes
  it; pruning old or idle saves would end that, so the bound is the rate above.
- **Rejected:** an external sign-in. The game is a public browser game, and a player should never need an account
  elsewhere to keep their saves.

## A playthrough is traced by ids

So a playtest can be followed afterwards, or live, to find what didn't work, the page reports what the player does
between commands, and a reader lays those reports beside the save's commands (owner, on #322). The page
(`app/client/src/telemetry.ts`) reports a minigame opened and closed, with how long it was open; each pencilled step
added or undone, by the key of its control; each refused tap, by the key of what shook; the rules opened; every
screen, sheet and grimoire section opened; how long each line stayed on screen before the next replaced it; where the
player was when the page was hidden or closed, one beacon per leave, armed again when the page comes back; and the
page's own errors, each by its class name (`TypeError`, or `rejected` for a rejection that is not an Error) and the file and line of the top frame, never its message, which can quote what the player typed. Each report carries the
save and the seconds since that save's previous report in the same page load.

Ids, counts and durations only: never a line's words or anything the player typed. The api (`POST /api/page-events`)
holds each report to a fixed schema per kind: a field it does not name is dropped, and an unknown kind, an id with room
for a sentence (anything with a space), a field past its limit or a body over 2 KiB is refused and not logged. Each
report it accepts is one `page.event` log line, and nothing is stored, so retention is Loki's. It is always on, so it
asks no consent. A page load sends at most 3000 reports, 20 errors and 20 leaves, so a loop cannot flood the logs, and
the page's side is a silent no-op until the page starts it and whenever a send fails.

- **Rejected:** checking that the save belongs to the session's account before logging. It costs a database read per
  report, and a forged report can only add noise to a trace that is read for tuning.
- **Rejected:** a third-party analytics service. Reports go only to the game's own api.
- **Rejected:** keeping reports in the database. They matter while a playtest is read; the commit time on each of the
  save's commands is the record that outlives log retention.

## Achievements belong to the account, not the save

They persist across playthroughs, so they double as the record of endings and ways seen. A locked one shows its title,
never its condition. No hint the design depends on lives only in an achievement.

They live on the account, in a table of their own beside the saves, never in a save's log: deleting the save that
earned one keeps it, a join gives the code's account every one the joining account held, and an account holding one
is never pruned. The server decides: after every command it records each jar the save's state has earned, read from
fields other systems already derive (a way's finishing piece written, a name on Ebba's list, the Saltcote count taken
and not what it has always been, a kind of working done, a concluded reply's `meets`, the ending fixed on the save),
never from text. The condition
is content (`earned_by`) and is never served; the page gets each jar's title, and its label only once earned.

The shelf holds one jar per step along each way that content can reach today: each way's page finished (Bryony, Wat,
Abner, Lettice), a first name on Ebba's list, the Saltcote count moved, a first releasing, and a first real problem met;
and one per ending in `story/endings.json`, keyed on its id. Titles and labels are drafts; an ending jar's title is the
ending's name and its label names only the patrons that ending is about. A locked ending jar shows no title, only dust, since an ending's name is a spoiler and the other jars' titles
aren't (design ruling on #103): the jar's content says so with `spoiler: true`, never the kind of its condition.

Shown as a sheet from the back room's edge shelf, and from the saves board on the front page, where a returning player
looks back: an earned jar is lit gold glass with Ebba's label on it, one not yet earned is grey glass under dust with
no label at all and its title beneath. A blank label means a memory spent ("What the workings cost, and why each cost
bites"), so no jar on the shelf ever carries one.

A newly lit jar gets a quiet cue in the fiction, not a popup (design ruling on #103): the back room's shelf glints, a
still frame with nothing animated, until the shelf is opened. Each jar on the account records whether it has been seen
since it was lit, so the glint survives a reload; opening the shelf marks only the jars it showed.

- **Rejected:** keeping achievements in the save log, or deriving them from the account's saves when asked. Either
  loses them when the save that earned them is deleted, which this section exists to prevent.
- **Rejected:** a popup when a jar is lit. A jar nobody knows lit might as well not exist, but the cue belongs in the
  room.

## Real art only

Every sprite, prop and portrait comes from the owned packs (Time Fantasy first); no agent draws or redraws a figure.
In-game text uses the pixel font Pixelify Keeping, frames are pixel-square, and keepings are drawn as charm rings on pegs.
Pixelify Keeping is Pixelify Sans 1.000 with one glyph redrawn: upstream's B has one counter and reads as G, and no
upstream release fixes it, so the bundled derivative draws B with two (#220; the change is noted at the top of its OFL
text). Ebba's hand is the same face slanted. Neither font ships an italic, and a slant is synthesized only where it
means something: Ebba's hand, and the calendar's rumours. Narration (the shop's own lines, which carry no name) reads apart from speech by its dim ink and a thin rule
in that ink at its left with the text indented off it, in both fonts, in the talk slip and the diagnosis request alike
(design session, on #548); the opening's page is all narration, with no speech to set it apart from, and keeps its own
inks. A glyph that reads as another letter is a defect (design ruling on #103),
and `app/tests/web/test_font.py` renders "Bryony BG" in the page's face from 11px to 40px to keep B from reading as G.
Label text is set no smaller than 11px, the smallest size at which every letter of hers stays distinct, checked by a
render at phone width.
Every villager who speaks a line or visits has a face in the faces spec, the same pack and style as the rest and
distinct from every other: Wat from the military sheet (a worn, grey-streaked face for a man of thirty-four who looks
fifty), Tom from the first character sheet (young, as Bryony's own age). Ebba, who speaks no line, has none.
A portrait always shows the whole face, scaled to its frame and never cut off, at any width. On a phone the window takes about
a third of the width so a causeway post and Ebba's figure read; `app/client/render/phone-counter.mjs` measures both in a
real browser at 360 and 390 wide.
Every screen fits a desk screen at every text size, in both fonts (owner, on #548): from a 1080p laptop to 4K at 100,
150 or 200% scaling, at browser zoom up to 150%, every line and control shows whole and the page never scrolls. Text wraps
or its box grows. On a 4K screen at 100 or 150% scaling nothing scrolls, even inside its own box. Only on a smaller
screen at a large text size may a box scroll, and only when it holds a long run (the calendar's week), with its
scrollbar shown and the rest of the screen still in view. `app/client/render/fit.mjs` checks it in a real browser.
The bought art never enters git or a public image (`docs/engineering.md`, "Assets"); screenshots of the game in the
README may show it (owner, 2026-11-30).

- **Rejected:** Mana Seed. Its licence bans use alongside AI-written code.

## One start press, and motion that comes to rest

A new game has one start press: "Open the shop" on the front page (the owner's direction, 2026-12-01, via the design
session, #333). The shop's name, "Gotobed's Keeping", starts behind the fog and comes clear once per page load, then
rests; the button is clear and can be pressed from the first frame. The opening begins at the account book, where the
player signs.
The fog covers the title moment on the front page only. The opening's counter pictures stand still; its one moving
picture is the window's own drifting fog on the walking-out line (`The story shows before it tells`, below).
Screen motion plays once and comes to rest, so a settled screen redraws nothing: the front page's fog drift, chimney smoke
and lantern glow end with the name's fade, carried on through a redraw rather than restarted (`--since`, set by
`app/client/src/front/lane.ts`). Moving art moves by `transform` or `opacity` only, never by repainting a filtered
layer. The motion setting, which follows the device's reduced-motion setting until the player picks one, stops all of it,
and the name then shows clear at once.

- **Rejected:** a sign step after the front page with its own "Go in". It was a second start press, and the owner read
  its drop shadow as a second button.
- **Rejected:** fog that drifts forever. Even moved by `transform` alone, a full-width layer is composited every frame.

## Sound is presentation

The door is a threshold you feel (design doc, "Pillars"), so sound follows where the player stands and nothing else.
The page plays music by place: a quiet, sparse loop outside the door on the title, an adaptive folk track in the shop
with every layer, and the same track thinned to its slowest layer in the back room. Outside the window it plays rain
only on a day the calendar says rains, and wind on any other (design ruling on #113). Stepping from the shop into the
back room fades the full mix to the thinned one in step, quiets the weather, brings a clock up and lets in one gust at
the back room's door; coming back out is quiet. Opening the counter from the title ends the causeway's tune within 0.4 s, so none
of it plays under the shop's own music. The place is a field each page state gives (`hearing()`), and the weather is
the calendar's id on the day, never a roll or the wall clock. Nothing is timed and no server state changes: the fades
are presentation, and the only thing kept is the player's Sound choice and volume sliders, per browser with the other prefs.
Volume is four sliders: music, the room (rain, wind, the clock) and effects (the door bell, the gust), each under an
overall one that scales all three, so a sound plays at its level times its kind times the overall and an effect is never
louder than the overall allows. Each sound's kind is a field in `mix.ts`, never its file name. A slider's 0 is gain 0,
silence, never a quietest step. The old quiet, medium and loud read as overall positions 60, 80 and 100, which are the
-14, -7 and 0 dB they were, so nobody's sound moves; the three kinds start at full (design ruling on #549).
Sound is on by default and begins with the player's first tap or key, since browsers hold audio until then; there is
no autoplay and no prompt to enable it (design ruling on #113).

A phone holds no more than 48 MB of decoded sound at once (a decoded second is 4 bytes a channel at 48 kHz), in any
place and while crossing between two: the page decodes only the current place's sounds and drops the rest once they
have faded out, the shop's music is one whole phrase of 60 s or less, chosen where the bars after it sound most like
its first bars, and every bed, the gust and the bell are mono. The causeway's loop stays whole, in mono, because its bars do not
fall on an even grid to cut on. `app/client/test/sound/budget.test.ts` sums it from sizes captured from the real cut
set.

What plays where, and how loud, is data in `app/client/src/sound/mix.ts`; which file each role is, its window and the
loudness it is levelled to are data in `tools/assets/specs/sound.py`, so a re-pick is a data change. Every pick was
made by measurement and description and waits on the owner's ears: the listening room (the `audio-curation` skill)
puts three levelled candidates per job beside the shipped one. Audio is cut set content like the art, served from the
assets volume and never in git or the image.

- **Rejected:** fading stems at runtime. Each track's stems are mixed by the cutter into two loops of one length (full
  and thinned), so the page decodes two buffers per track, not four, and they stay sample-locked to fade across.
- **Rejected:** `<audio>` elements. Two of them drift apart and loop with a gap; Web Audio buffers do neither.

## Lines are written before they ship, never at runtime

Every line in the game is written at authoring time, by an LLM with the `writing-craft` pass, and lands in content
data; that pass is the review. Nothing generates text while the game runs (owner, 2026-11-30). A line ships only if
it is true in every state it can fire in.

- **Rejected:** runtime generation. It would bring prompts, rates, fallbacks and a cost budget into a game whose
  lines can all be known in advance.

A line never states an hour, a day or a count that a data field owns (owner, on #343): the recipe label said "steeped
for an hour" while the card said two, because a recipe's hours fall with each making. Where a line truly needs such a
figure, its data carries a placeholder field filled from the same function the card uses (no line needs one yet). Lines are
read for this by a writer, never checked by a pattern over words ("two pats of butter" is not a number to fill).

## The story shows before it tells

Show, don't tell, wherever a picture can (owner, 2026-12-01, on #334). A line never narrates what the screen already
shows, and carries what a picture can't: who the player is, the ague, that they have never made a remedy. Clue lines a
decision depends on are still said outright (the three-clue rule); showing comes first, but is never a reason to drop a
line the player needs.

- **Each line names its picture.** Any scene's line may carry its picture as explicit fields, never keyed on its words
  (#336): a `backdrop` (the counter; the causeway through the window; the shop's front, as the front page draws it,
  with its door open; or the causeway from the back door, with the step across the foreground), the posts its still
  `figures` stand at (0 is the back step, which only the step's picture shows), and a `light` (dawn, four in the
  morning, dusk, or a lamp-lit night, which also stands a lamp on the window's sill). The parser refuses a figure or
  light without a backdrop, an unknown value, and a figure at a post its backdrop can't show. Every line of the opening
  has one: the counter, empty and dimmed, for the room the player is about to work in; the window's causeway in fog
  with nobody on it for the line where Ebba walks out past the third post. At the counter the picture covers the room
  behind the talk while its line is read, fading in once over the room and then holding still, and a line with none shows the room; a picture that takes over from one outside the room (the window, the step, the front) shows at once, without the fade, so between two pictures outside not one frame shows the room (#455; `render/scene-moves.mjs` walks every such scene); on a narrow screen its view covers the width rather than the height, so a figure at the nearest post stays whole. The page never draws
  what didn't happen, so a figure stands only where the line's scene puts someone, and a line whose figures can't match
  its words carries no picture (design ruling on #336): the shopkeeper sitting beside Ebba on the step, and standing
  in the open doorway, which the kit's standing figure and the front's empty door can't show. A beat whose picture
  needs art the kit lacks has none until that art is picked from the packs. No owned pack has a child that reads as one
  as a silhouette (the Elements core pack's children all have ribbon or pigtail tufts that read as ears), so Agnes
  walking up the causeway has no picture, and an adult never stands in for her.
- **The room has its stove.** The shop's lines light it, open it and burn things in it, so the counter draws it: the
  Hometown pack's iron stove, picked and never drawn, standing on the wall's foot at the right, a stove's width in
  from the edge, behind the talk, and clear of every control, the window and the portrait at phone and desktop widths
  (`render/phone-counter.mjs` measures both). Its four coal frames loop by background position like the candle and stop
  under the motion setting. A line about the stove names the counter as its backdrop, which draws no pane of its own:
  Jory's coat on the coals (`coat_burns`, `coat_dried_burns`, `coat_burns_late`).
- **The endings' closing images and a few story beats have pictures**, each from its line's fields: the walk to the
  third post on day 7, Ebba first at the back step, the empty causeway (Everyone else is all right), Ebba at the step
  at dusk with tea over the sill (Honest prices), the lamp in the window and the two on the step on the ninth morning
  (Nine nights), Ebba walking in at the back door (Something new), the shop's front in fog with its door open (Sent
  home), Ebba at the far post (The shop), at the first post (Spread thin), the figure at the third post (the marsh
  walk), and the mixes at the back step and the front door. A line that only described what its picture now shows was
  cut (the clear causeway, before "Nobody is standing at any of the posts").
- **The ledger shows the news.** Ebba's last entries are written in her hand, each with its date; then the dates carry on
  from the day she went, with nothing written beside them, and her jar label. The empty lines are the news, and the
  `news` field names the line they appear with.
- **Readable a step at a time.** The lines read so far stay above the one being read, so the player sees where they are.
- **The opening ends by easing into the counter.** The last line is the first morning, with the bell ringing; its button
  hands the named save to the counter beneath and the layer fades away once, as the first visitor is there. No
  other picture moves.

## Lines carry the scene in full sentences, and every name is introduced

The story is largely text, so its lines have to carry the scene and give the reader something to picture (owner,
2026-11-30, carried over from Ostmere). A line is made of full sentences that read in one pass, and it says each thing
once. Voice comes from word choice and rhythm, never from dropping words: a fragment that has to be decoded on a second
read is a defect, however much character it has.

No person or place the player hasn't met goes in a line without a phrase saying who or what it is. The shopkeeper has
kept the shop's books for nine years and knows everyone; only the player is new. So the phrase comes through what the
shopkeeper knows: the opening, or the shopkeeper's own recall, at most one line of it in narration where a line would
otherwise name someone unexplained. A villager never explains themselves, and no line tells the shopkeeper what they
would already know.

**A first meeting is an arrival** (design ruling on #336: the page shown at first sight "feels like homework rather than
storytelling"). Before the first beat that brings a villager to the counter, whichever beat it is, their `arrival` lines
are read like any talk line, with their portrait and no picture: one line of narration, then their greeting in their own
voice, before they ask for anything. The narration says only what the shopkeeper's eye sees then (straw on a coat,
widow's black, Mr Cobb stopping to read the church door); ages, trades and routines come out in their own greeting or a
later visit, never as a stated fact. An arrival reads right before any beat that can follow it, the back step
included. A villager is met once a beat of theirs has been at the counter (`State.met`), so letting the slot or the day end over a
visit that never reached it leaves them unmet, and they arrive when they do come, once: a beat let go unreached that later reaches the counter meets them then, so a second scene of theirs the same day opens with no second arrival. Nothing opens beside them. What the
shopkeeper knows of them is on their page in the grimoire, which the counter already opens, and their account-book page
there keeps what they trade and Ebba's labels. Each fact about them is an entry written where the player sees or hears
it (`learned` by `met` for what the arrival showed, or by `shown` for a beat's lines), so the page fills in over their
visits, never all at once; a fact no visit shows is cut. The simulator fails a first meeting that does not open on the
arrival (`sim/showings.py`) and an entry no policy's run writes (`sim/story/history.py`).

- **Rejected:** clipped lines for voice ("Two sacks, dry, which is more than I am"). The owner had to read them twice.
- **Rejected:** villagers introducing themselves or each other. It reads as contrived to a shopkeeper who has known
  them for years.
- **Rejected:** the villager's account-book page opened beside them before their first visit. It read as a profile
  handed over before anyone had said hello.
- **Rejected:** a counter control for the account book. The grimoire's villager page already holds it.
- **Rejected:** a picture behind the arrival (the shop's front with its door open). It showed an empty doorway, needed
  an exception for an arrival at the back step, and covered the room's controls while it was read.

## A quantity, or a change in one, is a figure, never a sentence

The full-sentence rule above is for story lines and narration. A quantity (stock, hours, years, memories) or a change in
one is a figure: a number, an arrow ("0 → 1") or a unit ("2 h", "−3 years"), with at most one short label ("Stock",
"Owed", "Takes") and never a sentence. It is drawn from the same view field the sentence used (`figure.ts`).

- **Named states stay names.** Trust bands, seasons and moon phases are not numbers, and showing a band as one would
  expose a hidden stat. A warning about an ending, a consequence ("You'll sleep through tomorrow morning") and a date stay
  words.
- **Every figure is said in words too.** `figureEl` gives each a role and an `aria-label` ("Stock: 0, then 1"), so a
  screen reader still hears a sentence; a test fails a figure drawn without one.

## Paper has one elevation

Every raised paper surface (the slip, notes, the case slot, sheets, leaves, recipes, pins, the front page's notes, tags and
sheets) casts the same shadow, `--lift`: two art pixels down, 30% black. Nothing that isn't paper above the room casts
one: dark frames, plates and boards sit flat, and an inset line or a halo stays a highlight, never a shadow.

- **Rejected:** a heavier shadow for sheets. A sheet is the same paper, laid over the room; its size already says it is on top.
