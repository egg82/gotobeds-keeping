# Decisions: teaching the mechanics

Part of the game's decisions. The index, and how to cite a section, is `docs/decisions.md`.

## Minigames teach by trying, not by text

Each minigame's first appearance is a tutorial puzzle worked into the story, a real visit rather than a separate
practice mode: tiny and fully guided, each step allowing exactly one action (only the glowing control acts, the rest
dimmed and inert), and each step saying why in a few words, naming the rule that makes it necessary. The phrases of
the request that matter are linked to the pieces they name, as data on the request's lines, never found by matching
words. A clue is always in the text (her break in speech, then a beat in the shop's voice for the yawn); the portrait carries
it too only when the owned art has the expression. At the end it walks through why the puzzle was solved that
way. Each working is walked through once, on the first case of it a run meets, wherever that falls in the story: the
guided First is authored on the case the story brings first, and when a run reaches another case of that working first,
a walk is derived from the case's solver winner (the winning plan that lists first on the board, each step saying its
piece's reading once the working is done, after "When it's done:"). Unthreading's First moves to the first board met: it plays on the first releasing that draws a board on the ring as it is met, keyed on `board_shown` (below), so a releasing that plays in one tap never uses it up. Every other case plays unguided, and the rules panel and the live reading show a new piece. In play a minigame takes the work surface alone, shows only its pieces, the goal and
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

A night's working can always be left before its commit, guided First or not: Back and Escape drop the pencilled plan, send
nothing, and the First starts again from its first step when the card is opened next. Opening a card costs nothing; only the
commit does (owner's design session, #623). The dimmed and inert controls of a guided step are the plan's own.

Every guided First ends on one short line in the shop's voice saying this one is done, and one control that goes
straight back where the working leads, with nothing between them (owner, 2026-12-01). The line is a beat, not a lesson:
it never explains why the answer worked, and each working writes its own (`done` in the guide's data; diagnosis's is in
`app/client/src/diagnosis/guide/bryony_gran_tired.ts`). The per-step "why" lines and the line that ties a result to its
action stay. Rejected: a closing walk-back through why the puzzle was solved that way (it repeats the steps). Making's
First has no closing restatement, so it is unchanged.

No mechanic is introduced and then dropped: once taught, a working keeps coming back for the rest of the game, its
piece count rising slowly, some cases adding no piece, up to its ceiling. The witch bottle is the calling-back working, and nothing else. It tested as the most fun, so it
comes back most often: the patrons' callings-back (the drowned on flood night) and small ones regulars bring (Hob's
dog, Ivy's ring, Amos's church bell, Josiah's late wife's shawl; `docs/decisions/workings.md, "A calling back is a sealed bottle"`). Lettice's brother Jory is not one: in the story bible he walks back up out of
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
already fails the solver's rule that the answers that win differ. So it is done from the back room's choices row, which opens the
ring's screen (`docs/decisions/workings.md`, "A keeping slackens, then gives way") with the price and note its slip would
have shown and one action, and no releasing surface opens; the engine takes that set off. The count
is the solver's (`Check.sets`, read from the ring as it hangs, so a missed visit can change it), never a list of cases:
Abner's served-in-turn releases are one tap until his cord gives them two answers, which needs no code change. A case
with a guided First plays its surface whatever the count, since that is where the working is taught. The content checks
are unchanged: every case still passes the solver from every start, so a case that later gains a second answer is
already a sound puzzle.

Whether a releasing's board showed is the ring as it was met, never as it hangs fresh (design session, 2026-12-10, #825): Maud's
whole release has a board on a fresh ring and plays in one tap once her earlier releases have let the ring out. The record
is `board_shown` (`app/gotobeds_app/engine/back_room/release.py`), read from `State.results` alone: a one-tap releasing takes
off the same set whenever it is done, so each ring's done releasings replay exactly up to the first one that was not one tap,
which showed its board. Anything that is taught on a board, such as a guided First, keys on it and never on whether a case has a
surface when fresh.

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

## The server refuses what the page never offers on a guided First

A guided First's diagnosis visit (`guided` in `visits.json`, the visit's static flag) holds the day while it is at the
counter. The page offers nothing there but the case: no let-go, no keeping it for later, and no waiting (the bar's End
is drawn inert, and a tap on it says "<Name> is still waiting at the counter.", Making's guided First having no
explanation of its own to reuse).
The engine refuses what the page never offers, with `guided_open`: `Decline` of that visit, `Next`, `EndSlot`, `Wait`
and `WaitFor` (`app/gotobeds_app/engine/counter/guided/__init__.py`). So a player who can only press what is offered, and a
sim player that picks only from the offered choices (`sim/players`), reach the same place: the guided case is the first
diagnosis served. The tutorial principle is that each puzzle is taught once, wherever it lands in the story. This holds
it for the one authored case; when content puts another diagnosis ahead of hers, a gate goes red
(`tests/sim_contract/first/test_first_diagnosis.py`) and the derived walk is built then (#817's fit: a smallest subset of the
case's true marks, the standing condition, the first winner's remedy, and commit; `not state.diagnosed` as "first").
- **The Back room's door stands down by day the same way (#1176):** outside the night slot, once the door's introduction is
  over, it is drawn inert, its name ends with "The back room is for the night, when there is work waiting.", and a tap says
  it in the shop's line. Before the introduction the greyed tap keeps its own line only, and while a guided make step is
  up every control but Menu stays inert with no line. It keys on the slot id the server sends.
  The Supplies basket does too: dimmed outside the afternoon it says "Supplies are brought in the afternoon." the same way, but
  stays live whenever something comes now (a forager at the counter in the morning), and once an ending is fixed (the state's
  `ending_fixed`, which is not `end_card`: that waits for play to be over) it is inert with no line in every slot, since
  nothing can be sourced then and the line would be untrue. The Back room's line is unchanged there.
- **Found by the sim, not the page:** the sim's random player once ended the slot with her at the counter (seed 14 met
  another case first), and the page's End was live there too. Refusing Decline and defer alone would not have held it.
- **A lapsed First is echoed once:** the guided First can still lapse unserved, because her due day passes while the player
  is elsewhere. `echo_bryony_tea_never_came` (when `bryony_gran_tired` is `none`) is her one line about it, on the first
  played day after day 14 where she is not cast (day 16's morning). The echo for a refusal no longer exists, since the
  First is never refused.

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

- **The list** is `app/gotobeds_app/content/data/front/introductions.json`, in priority order: each step has an id, `points_at` (a vocabulary action
  id, or `"wall"` for the notes on the counter's wall), `when` (one of a fixed set of moments, each a field of the
  state: a note on the wall, a wait offered, a want the shop can make now, a want that could be made by day while it is
  night, the first night with work in the back room that can be done now (a refused one is not work), a night short of hours, a quiet moment, the slot passing), its
  line, `greys` for a control on the bar, and for a greyed control an optional `grey_line`, what its early tap says
  instead of `line` (the back room's: "Nothing waits in the back room yet.", true at any moment). The engine decides the step now and the greyed controls
  (`app/gotobeds_app/engine/counter/introduce.py`) and the state view carries both; the page only draws them.
- **When a step comes.** In a quiet moment: nobody at the counter and no beat on screen, so a step never interrupts a
  visit or a guided First, and never shows under a visitor's last line (the slip's "Go on" clears a reply first; the
  page decides this, since the server cannot see the slip). Need beats spacing: a step whose thing is needed now (its
  `when` is one of `AT_NEED`: a note on the wall, a wait offered, a want the shop can make, night work, a short night,
  the slot passing) shows even in a moment another step has used. A step given ahead of need (the bar's controls, the
  shelves, the mortar's night line) comes one to a quiet moment, only where no step has been on screen in that slot; a
  greyed control tapped early uses up no moment. The first step in the list whose moment is now comes: the needed ones
  first, the wall's notes before the slot passing (whose End would pass the slot before the note was read), then the
  ones ahead of need. The grimoire, calendar and window have no fixed day: each comes at a free quiet moment or
  its first tap (design rulings on #413). End comes at a free moment where the slot holds nothing more or only sourcing
  holds it (`end_needed`), so a slot held by an owed make that waits on the herb bed does not keep End back until after
  the player has first needed it, with the same line (#949).
- **Used counts as introduced**, in every save, whatever the switch: as a command applies, each step whose target it
  used is recorded as done, never shown. The slot passing by an `end_slot` from a slot with nothing more in it; End by
  any other `end_slot`; the mortar (both its steps) by a `make` of a want's recipe; the back room by a working, a
  renewal or `stay_up`; staying up by `stay_up`; the offered wait by a `wait_for` of it; the calendar by any other
  `wait_for`; the wall's notes by `set_aside`, `hand_over` or a `decline` of a note on the wall; the shelves by
  `find_clue`, or by the first tidy tap (next bullet). The grimoire and the window are only read, so nothing uses them.
- **The shelves' step comes on the first tidy tap, not only at a quiet moment.** The state serves it as `introductions.tidy`
  from day one, while the step is not done and the switch is on, whatever the slot or who is at the counter. The first tap
  on a jar in the shelves sheet shows its line in the sheet, once, and sends `introduce` for it, so it is done and its
  quiet moment never comes. The text is the step's own; only the moment moved (#753). How to do it (tap one jar, then another) is on
  the sheet whenever it is open, whatever the step or the switch says: the step can be passed at the counter before the sheet
  is opened, and a player who did that found the jars with no instruction.
- **Greyed** is dimmed in place, never hidden, with the control's name and focus kept. End is one control with two steps, so
  once the step about the slot passing has pointed at it, it is greyed no more; its own line still comes at its moment (#1261).
  Only the bar's controls grey: a
  mechanic's step lights a control that has its own live and inert rules (the mortar is the make guide's on day 1).
  The bar draws no cords button: nothing opens, so nothing is drawn; one comes back only with the field the server
  sends when it can open. The back room's jar shelf is never greyed either, since no step introduces it.
- **Never blocking.** Nothing gates a command: a step pending or a control greyed makes no command refuse, and
  `introduce` costs no hours. Tapping a greyed control sends its `introduce`, says its line in the choices row, then
  opens it. Each step is passed with the shop's one "Go on" (the vocabulary's `go_on`, in the step's own foot), which
  marks that step done and nothing else; the step about the slot passing points at End on the done slot (its own
  target, `end_done_slot`, since an end from a done slot uses that step and any other end uses End's) and is passed by End.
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
