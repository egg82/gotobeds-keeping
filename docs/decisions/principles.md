# Decisions: rules every screen and every piece of content keeps

Part of the game's decisions. The index, and how to cite a section, is `docs/decisions.md`.

## Every shown number comes true

A supply date on the wall calendar, the hours on a commission, the cost of a working shown before committing: each one
holds, and one that doesn't is a defect. The calendar shows the next two days of supply for certain; beyond that is
rumour, and rumour is never presented as a promise. Ingredients are guaranteed for work accepted at the counter,
within its window, in a slot the player can reach, provided the player takes the trade or sourcing when it is offered:
turning one down is the player's own price (owner, #777). A diagnosis the player starts later from the wall has the
shorter window they chose. The simulator holds this at every acceptance: it forks the state, drops the player's other
promises, and fails the run when that work alone can't be finished by its due day with every tool the game offers
(`docs/engineering/simulator.md`, "Simulator"). Night work is held the same way: the shop never takes it on its last
open night with fewer than a working's hours left that a stay-up can't make up (`night_too_short`), as it never takes
work the Assessor's seal leaves no night for (`docs/decisions/marsh.md`, "The Assessor reads the chalk"), and the counter
says why where the picks would be: "This working needs 6 hours. Only 2 are left before it falls due." (design rulings on
#777 and #794). The guarantee covers what is known at acceptance: a book absence decided
after it, by the readings the player chalks later, is the player's own price, and the promise lapses like any other
(design ruling on #828). One working
changes the days already shown: the one that pays the last years, whose price says the walk comes at dawn. From then
the calendar writes "You walk into the marsh." on the walk's day and shows nothing on it or after it, since nothing
else comes; the days it takes are not held to what they showed before (design ruling on #394). The server keeps that
to the end: the whole week is then served as certain days, the walk's day and every day after carrying no event or feast
(no rumoured square, so never the dashed "Nothing heard", which would promise something might still be heard), the page
leaves a deadline off them, and a wait for anything on or after the walk's day is refused, `past_the_walk` (design ruling
on #402). The
simulator checks this as an invariant
(`docs/engineering/simulator.md`, "Simulator").

A shown date that falls in a later game year says so: "tight till Tuesday 23 February next year" on Monday 23 February,
where the bare date read as already past (owner, 2026-12-05, #575). A game year is a calendar year. The server sends
how many years ahead a date lies (`DayView.years_ahead`, counted from the save's today), and the one formatter on each
side words it: the page's `dayText` and `shortDayText`, and the server's `day_text` for the lines it writes itself, such
as a visitor's exit. A gate fails any other source that words a date inline.

## Every option works as worded, and none is offered twice

Duplicate and impossible options were a recurring bug in Ostmere. An option the rules can't honour is never shown; a
refused action pulses visually and never explains itself in text. A refused name is an exception: the rules'
answer carries what a name may hold (`allows`, built from the one table in `engine/standing/you.py`), and the page puts one
line under the field naming it, which the next edit takes away, because nothing else on the page tells the player what
a name may be.

## A night action the server would refuse at no cost is greyed

A night action the server would refuse at no cost is greyed, with the reason under it, never left live to fail.

## A refused seal at the counter is the asker's to answer

The exception to "A night action the server would refuse at no cost is greyed", for a folk bottle (a daylight form). The
parent rule has such an action greyed and its reason given; for a folk bottle, greying Seal until the bottle is right would itself be the coach, and a
live verdict line ("That is not how folk make it yet.") the same. So Seal stays live and a miss is refused free and
unrecorded (`uncalled`: no hour spent, nothing written), and the refusal carries the asker's own line, the reply's
`daylight.miss`, which the counter shows them saying: the player hears that it is wrong and not how. The surface still
reads what the bottle catches, which is the bottle's own terms. A guided First (a guide that walks to the seal) keeps
its verdict, since its steps already say what is right, and needs no miss line; a teach that guides only the first
layers is not guided. The content check holds every case without a guided First to a miss line spoken by the visit's
villager (`app/gotobeds_app/content/daylight/checks.py`). The knot and the smoke take the same refusal and field.
Design session ruling on #653.

## Choices are open sets

The answer to a story puzzle lives in the ordinary verbs: what is brewed, which job is taken or dropped, who is told
what, which payment is asked for. Being right never unlocks a special dialogue line or extra option, because a
conspicuous choice gives the answer away. Content carries this as data: an offer's answers are the same kinds of verbs
whether or not one of them is the clever one.

## Behaviour keys on fields, never on words

A villager's symptom, an ingredient's tags, a line's mood: anything the code acts on is an explicit field where the
content is authored. Nothing matches words in natural-language text to decide behaviour.

## Every visit and case is reached

Every visit in `visits.json` comes, and every case it carries (its diagnosis case, and
the ring, releasing, calling back or forgetting each reply owes) is taken on, in at least one steered run of the
simulator's `--seeds 0` sweep, or the build fails (owner, 2026-12-01, #318: content added where no player can reach it is
wasted). The list comes from the content, never a hand list, so a visit added with nothing that reaches it, or waiting
on a fate entry nobody can write before its day, fails the nightly's sweep naming it, and a red nightly holds the next
release (a pull request's `sim-sweep` plays a slice of the steered runs and cannot judge this, #1030); there is no
separate too-soon gate. The
steered runs are the branch, term-band and name runs, so a gated visit is reached through the branch run its `when`
already gets.
An ordinary customer's day is chance by design and never decides progress, so a pool visit is also reached when the
real draw brings it on any of seeds 1 to 50 (`DRAW_SEEDS`, a fixed set of draws read, not runs played; design session on #520).
A news candidate tagged `feast` is reached when some steered or paced run of the sweep says it; one no run says fails the sweep naming it.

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
the choices row, the edge shelf (the bar), the work surface (the counter top; the back room's night slips, which lie in
its ledger), the wall, a sheet, and a working.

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
that do: End and the end sheet's End; "Go on" never does). A control greyed until it is introduced
keeps its vocabulary name with ", not yet introduced" added, and Menu is never greyed. A screen may be marked as an expected failure with its one expected
reason, strictly: once it passes, the mark has to go.

- **Rejected:** checking labels by matching words on screen. The gate reads the id the code put there; the words are
  checked only against the vocabulary's own label for that id.

## Every choice leaves a mark the player can see or hear

Every choice leaves a mark the player can see or hear: in the room, in a later line, or in the ending. In the owner's
words: "it's just nice to see things change depending on your choices. Either visually or through storytelling." A
choice that changes nothing the player meets afterwards reads as no choice at all; cold playtest 4's finale, which none
of the player's choices touched, was called "tender but hollow".

What counts as a mark, and how it is checked:

- **Coverage.** Every weighted choice has at least one mark in play before the ending day. Weighted means a working done
  or refused, a keeping, a forgetting, a person-reading, or the pay asked. The check (`app/gotobeds_app/content/marks/`)
  covers each way a visit can end, its choice tokens: each result a reply records, a turn-down, a lapse past the due
  day, a let-go and a trade. A token is read by a scene, visit or news line in play before the ending day whose `when`
  names it and not every other way that visit can end; a `ring` condition on `lapsed` names the token of the reply whose
  `lapses` field names that ring; a book entry is a record of the choice, not a mark. An offer
  whose due day runs into the ending, with no played day after its last open day, is exempt: Abner's two day-276 visits
  can be turned down from the ledger until day 283. A visit with a single way is exempt too, since it asks no choice
  (the exemption keys on the count of ways, never the id). A trade visit that carries `settles` is exempt as well: a standing
  arrangement settles with no tap, so the page offers no choice for a mark to answer (`docs/decisions/trade.md`, "A standing
  arrangement settles on Go on"). Tokens still unread are held under an issue in the check's
  `held.json`, a list that may only shrink. The pay asked is read by `terms` conditions and is not in the check yet.
- **Density.** At least one mark is rendered in every week of played days. This is counted in steered simulator runs
  across play styles, the cautious one included (`app/gotobeds_app/sim/story/marks.py`): every policy and variant at
  seed 1, to the morning after the ending day. A week counts when it holds a played day of the content (a story week);
  a week played only because the ledger is open has nothing placed in it, so no mark could go there. An echo-pair day's
  week (`echo_pair` in `days.json`) shows a mark whatever the floor (design ruling on #782): each places a pair of echo
  scenes in the shop's voice with no cast, so nobody is drawn away from the counter, one for each half of how a recent visit every run finishes ended, so exactly one plays, and every checked
  simulator run, the reach sweep's included, fails an echo-pair day played in a week with no mark (`echo_week_unmarked`,
  `app/gotobeds_app/sim/story/echo_weeks.py`). The echo plays ahead of a call-back return scene in the same slot
  (`docs/decisions/counter.md`, "A promised remedy is set aside, and collected", the call-back bullet; `app/gotobeds_app/engine/counter/order.py`, `_echo_first`). Each policy's
  story weeks with no mark may not rise above its floor in `marks_floor.json`, and one under its floor fails until the
  floor is lowered: the floor started at what was measured after the first batch of echoes (#760) and only tightens,
  toward none.
- **News on a reading counts toward density** (design ruling on #799). A news line, scene or visit whose `when` reads a
  patron's `trust`, a patron's `way`, or the `years` spent or left, naming some of that reading's states and not all, is a
  mark in the density count (`is_mark`, `app/gotobeds_app/content/marks/`, one rule for all three, #888): how the player
  kept the shop decides which holds. A rumour is not counted: it is told
  on its day to every player whatever they chose, so it marks no choice. The floor was not touched.
- **The room.** A choice that the story says changes a physical thing in the shop shows in the room, wherever the kit
  has the art for it.

A mark is content keyed on the choice's field through a `when`, the way endings read earlier beats; it is never
a match on words (`docs/decisions/principles.md`, "Behaviour keys on fields, never on words").

- **Rejected:** marks only in the ending. They come too late to steer play, and a week with no echo of what the player
  chose reads as a game running on rails.

## Endings call back the player's choices

**Endings call back the player's choices.** An ending, epilogue or card line states only what this save did, keyed on the field that records it, and wherever a choice can reasonably be named, it is (owner, 2026-12-13: 'callbacks everywhere'). A line that would be true of any save says nothing about the player. #1020 is the audit that enforces it.
