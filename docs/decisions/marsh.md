# Decisions: the marsh, Ebba's list and the law

Part of the game's decisions. The index, and how to cite a section, is `docs/decisions.md`.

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

## The keeper is shown writing the name

A name written on Ebba's list is shown when it happens (playtest 5: "the new name on Ebba's list" pointed at something no
screen had shown, and a forecast of a still mark went untrue with nothing on screen saying so). One shop line, "You take
out Ebba's sheet, the one headed "If nobody minded", and write «name» on the «first» line", comes with each name:

- **The command that writes the name says it**, after its reply (`list_lines_written` in
  `app/gotobeds_app/api/views/ebba/list_line.py`, read on by `app/gotobeds_app/api/views/said.py`), in the front room or
  at night, so it never waits for a later slot. The line k is authored as the k-th `names` entry of
  `app/gotobeds_app/content/data/front/idle.json`; no idle closing says those entries. The name is the k-th entry of
  `list_names` (the `name` fill, the villager's full name), and the ordinal is authored in line k: both come from fields.
- **The forecast.** The line's second sentence, "The church door's water mark will move on Saturday after all.", is read
  on while `hold` `forecast` is `ahead`: the coming Saturday's reading moves because a name was written this week, where a
  keeping's preview (one more working tonight) would have said it stays still (`app/gotobeds_app/engine/marsh/hold.py`,
  `forecast_moved`). Said by the writing command, it is forecast from the day the name was written, so a wait that carries play past the
  Saturday still says it (#1196). A releasing
  (`Unthread`) never reads it on, since its preview already said the mark moves.
- **No catch-up.** A save that had a name written, but not yet its closing, when the line moved to the writing command
  never hears that name's line (design ruling, #977).

- **Rejected:** the list line as the slot's closing. A closing comes at the first done slot after the beat, and a beat's
  `aftermath` or a warm line outranks it, so most closings fell on or after the Saturday the name moved, and the forecast
  they carried was already past (#977).
- **Rejected:** the forecast sentence at a releasing. Its preview says "will move" in every one measured, so there is
  nothing to correct.
- **Rejected:** a riding scene: it comes on a later morning and has no name to fill.
- **Rejected:** `aftermath`: one fixed line per beat, no fills, and the coat and the wedding already own theirs.

## Workings stick the water mark, week by week

Every Saturday the sexton chalks the landing post's level on the church door across from the shop window, and the door
keeps the last four readings one under another (story bible, "Mardle and its people", "The water mark"). A reading is
stuck when the nights since the reading before held more workings than releasings and no name was written on Ebba's
list in those days ("A name on Ebba's list is written once, and the water mark moves"): every working but a releasing
counts (a keeping, a renewal, a forgetting, a calling back), and each releasing, whole or partial,
cancels one. A stay-up costs a morning's sleep but is not a working, so it neither sticks nor loosens the mark. A stuck reading repeats the number before it; any other moves by that month's step, which the calendar
data gives and which is never 0, so a mark that moves always shows a new number. The numbers are for the rules: the page
never shows feet and inches. Nothing carries from one week to the
next. Rings a visit hangs were worked before the save began and stick nothing. Every working's preview says whether it
will stick the next chalk, counting this week's workings and releasings so far, so the Assessor's ladder is seen coming
(design ruling on #89, 2026-12-01).

**A played Saturday says what the chalk did** (#977). A night or a wait that lands on a Saturday with a reading says that
reading in one shop line, after any line for days passed (`chalk_landed` in `app/gotobeds_app/api/views/days/passed.py`).
It draws from the same bag of wordings as a pass, with the same verbs, and only its `when` span differs: a pass fills it
with the weekday ("On Saturday, the water mark on the church door moves."), the day being played with the slot play lands
in ("This morning the water mark on the church door moves."; "This afternoon", or "Today" for a night), from
`days_passed.when` in `app/gotobeds_app/content/data/counter/days_passed.json`. The Saturday being played is never told as
"On Saturday".

A reading the workings alone would have stuck but a written name moved is `named` on the reading (`Reading.named`), and
the passed-days line gives it its own case (#716): the player's first clue to the list rule. Cold playtest 4 (#752) read
"for all your work at night" as timing, so since then it says the mark moves "for the new name on Ebba's list". It ties
the move to the list and goes no further: the list rule's full statement still waits for day 215 (Abner's offer, Amos's pear).

**The door reads moved or still, and the street stops waiting when it sticks** (#634). Each week on the door is a chalk stroke
drawn in code, long for a reading that moved and short for one that stuck, keyed on the reading's `stuck` field, so a run
of still Saturdays is a column of stubs (no art, no words on the door). The door itself is code-drawn too: an arched stone-grey
outline with the strokes in white (#751; the planks tile read as a slatted noticeboard), and the
day strip and the door's label say how the past weeks went, in the past tense and never as a forecast: "Water mark: moved
last time", "Water mark: stuck last time", or "Water mark: stuck 2 Saturdays running" counting the run up (never "0 Saturdays"). A working's preview says what the door will read on Saturday in four
strings keyed on whether the work is a keeping or a releasing and whether it sticks ("The church door's water mark will
stay still on Saturday 21 March", "... move on Saturday 21 March all the same", "... stay still on Saturday 21 March all the same",
"... move on Saturday 21 March"). A fifth says a working turns the week's "will stay still" into a move: "... move on
Saturday 21 March after all", keyed on the working's `flips_mark` (`flips_next` in `app/gotobeds_app/engine/marsh/hold.py`),
so the player hears that an earlier preview no longer holds (#977). Only a releasing can do that, since every other working
adds to the count that sticks the mark. The date is the Saturday the engine reads next (`mark_on`, from `next_reading`), named
because a working done on a Saturday night counts toward the following Saturday's reading, not the day it is done. The window
shows who is at the door, from the server's `crowd` (`Chalk.crowd`): three villagers wait for the chalk while the mark moves,
one walks past on the first still Saturday, and from the second nobody is there (`docs/story/village/living-with-the-marsh.md`,
"Customs"). The figures are standing frames of the kit's villager sheets, cut by `tools/assets/specs/scenery.py`.
Amos's chalk line (a news candidate on `hold: stuck` moving) also waits on `hold: chalked` two or more, the Saturdays
chalked since day one, because the readings before day one are not a week the player has lived through.
His four still-week lines are news candidates on `hold: stuck` one, two, three and four, each said once a save.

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
list. The shop takes no promise the book bars: a serve owing a remedy not known by heart is refused `book_away` when
the book is away on every day with counter hours before it falls due, one check with `no_counter_time`, and the wall
note names the day the book is back (design ruling on #828). A promise already taken is not refused when a later reading puts the
book away: it lapses like any other, and its wall note says so once no day with the book home fits (docs/decisions/principles.md,
"Every shown number comes true"). The grimoire stays, being what the shopkeeper knows. The numbers are placeholders under #64.

Everything is seen coming. A visit's stage is certain once the Saturday before is chalked, and the state carries his
stage, what his last visit did, what the next will do (or what it will do if Saturday's mark sticks or moves), when the
book comes back and which nights are sealed. Wat warns the day before a visit that serves a notice or seals, once he
trusts you: the stage he warns from is `warning_from` in `assessor.json`, since a weighing has no effect. The
village's signs (the inspector refusing the cup before it is poured, a child dared to touch your step) key on the same stage, since
suspicion follows the chalk the village can see. They show beside the church door's chalk, out of the plaque's queue,
and on a narrow screen with the reading in the day strip (design ruling on #92). What his next visit brings is never the line a crowded screen drops,
since it is the one the player can act on; the seal and the book away also show in their own places (the counter's
sealed line, the mortar sheet). Once a visit's stage is known it folds into the day strip's chalk line as the weekday
and the stage's `label`, one or two plain words in `assessor.json` that every stage must carry ("Water mark: stuck 2 Saturdays running ·
Thu: notice"), and the plaque's own line for it gives way on a narrow screen; while it hangs on Saturday's mark the
plaque's line stays. A wide screen is unchanged. A visit that reaches no stage earns no played day and passes with the days around it
("Every played day is worth playing"); one that reaches a stage is played ("A stage's day is played").

**The water mark's row waits for a reading of the shop's own** (#864). The readings before day one are the village's, so
"Water mark: moved last time" on the first morning names a last time there was not. The state's `chalk.seen` is true from the
first Saturday chalked after day one, and until then the page draws no water-mark row, on a phone or a wide screen alike
(the door's strokes stay).

**The day block names the water mark on a narrow screen only** (#422). On a wide screen
the window beside the day block already shows the readings chalked on the church door, so the block does not say them
again; a phone's window is too small to read the door, so the day strip says the mark in words. Both are drawn from the
state's `chalk`, never from text, and `app/client/render/phone-counter.mjs` checks each width tells it.

**Cobb is introduced on day 4** (design ruling on #643). His note first shows on the plaque on day 4 on every route, his own first Thursday, long before any stage scene can ride (the first is day 18), so `cobb_introduced` is a scene placed on day 4's afternoon, once by being a placed beat. It carries only the moving reading, since no chalk has been read by day 4; there is no not-moving variant and no field for it to take a stage scene's place.

- **Rejected:** introducing him on the first day a stage note or scene shows. That is a Monday, Friday or Saturday on most routes, never his Thursday.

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
Every stage scene and the warning must come in one of those runs. Each stage is told on its own Thursday afternoon: the
weighing on Thursday 18, the notice on Thursday 32. The warning comes in the run paced toward Thursday 67. The player who says yes to everything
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
- **Rejected:** a recurring Thursday played day for him. Only a visit that reaches a stage earns one ("A stage's day is played").
When the back room comes to serve three parishes, which only an ending's fiction says (`three_parishes`, above), Mr
Cobb stops reading the church door and one evening knocks at the back door himself, asking a keeping at Wat's price
and writing it in the notebook he kept for the door (`cobb_back_door`, ruling on #179). It is a scene in that ending's
routine, not a stage. His stages end with the freeze after a fixed ending (#217), which keeps only that ending's own
scenes; a test pins that none of his comes after the ending day.

Until the shopkeeper has met him (his introduction, `cobb_introduced`, has recorded `seen`), no day the page shows names
him: his calendar event reads "The inspector" (village name "Inspector") on the strip, the wall calendar, the saves list,
the waitable list and every preview (design ruling on #981). The words and the scene are the content's, `unmet` in
`assessor.json`; `api/day_views.py` swaps them in at the one place every shown day passes (`day_at`, `day_shown`), keyed
on that result and never on text. The calendar's own names stay Cobb's.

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

## A stage's day is played

Design ruling on #715, superseding #380 and #478. A day on which his visit reaches a stage is never folded into a run
of passed days: the skip and a wait stop at it, as at the dawn Ebba reaches the back step, and its preview names it. The
stage's scene plays on that day's afternoon, after the day's placed beats, so the player is there for the weighing, the
notice and the seal. The scene's lines name no number or stage the data owns (how long the book is away and which nights
are sealed show on the mortar sheet and the counter's sealed line, and what his next visit brings shows on the chalk line),
so a retuned ladder leaves no line stale. On a day nobody played, `assessor.json`'s `call` scene comes first, his offered
and declined cup, as on his placed Thursdays; a day already played opens on its own beats, which carry that. The weighing
reads as the shop sees it: the cup refused, the brass scales out of his coat and every jar on the top shelf weighed and
written down, and the county form left under the ledger, which stays the trace, ending on the line the form carries about
what the law will ask if the mark stands still again. Nothing is stored for it: whether a day holds a stage follows from his
ladder, and the ladder from the workings, which a skip or wait does not add to, so the stop is as certain as the visit. A visit
that reaches no stage is still folded, and the passed-days line says Cobb read the door and did not come in. `cobb_inspector`
is learned on meeting him, not on the weighing. Wat's warning still rides a played morning the day before.

- **Rejected:** the earlier ruling that his scene rides the next played morning with the highest stage read since the played
  day before (`Stage.has_effect`). It left the weighing, the one stage with no effect, unseen, and the player found the
  county's form without having met the man who left it.
- **Rejected:** a played day made for every Thursday he comes. A visit that reaches no stage earns no played day.

## The no-tea sign and Cobb's cup

Design ruling on #725. On a day the `no_tea` sign shows, the plaque says Cobb refuses the cup unasked, so his scenes do not
offer it: wherever a scene would say `cobb_call_cup` (the call a stage's own day opens on, and the placed Thursday
calls) it says the sign's own line, `sign_no_tea`, and the cup line stays on days the sign does not show. The swap is
data: a sign names the line it stands in for (`instead_of` in `assessor.json`), and it applies while the sign shows,
read from the stage the door stands at, the state the plaque reads, never from the lines' text (`scene_lines`). The
sign's line is said by the scene alone, once, and the simulator's repeated-line check watches that.

The cup line says "as he always does" (#1026): it plays only once he has called before. Every scene that says it is keyed on his
introduction being seen (`cobb_introduced`), a field, and `test_assessor_tea.py` reads the placed days to hold that.

## The weighing writes down a rare item

Design ruling on #755 (cold playtest 4). Nothing is ever booked: no record of how stock came in is kept, so every rare
item the shelves hold is one the ledger cannot account for, whatever its source (village bible, "Mr Pellam Cobb", "Ties").
At the weighing Cobb writes the first rare ingredient the shelves hold, in the weighing's order, that no earlier weighing
wrote; when every one held was written before, the one he wrote most recently (#970, read from his recorded rows). The
stage-2 notice cites that item. Rare is a field on the ingredient (`rare`, its place in the weighing's order: sundew,
horse chestnuts, spirits, camphor; with `said`, its lower-case name for mid-sentence; never the eel, which is kept, nor
salt), and the stages carry the rest as data in `assessor.json`: `writes` on the
weighing, `cites` on the notice, and for each a `found` object naming the line the new lines follow. The new lines
play only when there is an item: no rare item held, and the weighing plays its three lines as before, with the notice
citing nothing. The item is recorded in the weighing's own result, as a row `(cobb_weighs, <ingredient id>)` ahead of its
`"seen"`, so the notice cites the same item though it was sold since, and no stored form moved. A line says the item with
an `item` span, filled from `said` (`written.py`). Wat's "check what's on your shelves" stays, since the weighing now reads
them. The found lines are item-neutral, in design's exact words (#970: "One jar has no page..." did not fit spirits in a
bottle), so no container field is needed.

A stage played before plays an again-scene (#970): its `again` list, walked in order by how many times its scene was
seen before (counted from his recorded rows, never a roll), the last one again past the end. An again-scene's lines
stand in for the scene's, with its own `after` and `instead` for the found lines. The found lines key on what the
stage's previous showing recorded, a field comparison: the same item says `found.same`, another says `found.new`, whose
`item_before` span names the earlier one ("Last time, the sundew. Today, ..."); a first showing, or one after a showing
that recorded nothing, says `found.lines`. The scene id, its result rows and the beat order do not change.

Shipped: nine weighing again-scenes, two notice and one seal, sized from a 30-seed survey of how many showings the longest
runs reach (p95 plus one). The weighing's last scene closes with lines true at every repeat, since the longest runs say it
again; the sim prints how often a run passes the end of a list (`sim.cobb_again`), a readout and never a gate. Each
found pair is one showing's lines, not alternatives.

- **Rejected:** a record of how each rare item came in (gift, trade, bought). Nothing is booked, so there is nothing to
  tell the weighing apart from.

## The notice takes what the weighing wrote

Owner's ruling on #967 (2026-12-12), with design's rulings after the first build. The notice stage takes, along with the
recipe book, every unit held of the rare item the last weighing wrote, into the county's keeping for good. Nothing written,
or none held, and it takes nothing. It is a field on the stage (`takes`, beside `cites`): the notice records what it took
as a row of its own, `(cobb_notice, <ingredient id>)` ahead of its `"seen"`, and its `found.took` line says it ("He boxes
the sundew and writes it on the form."). The taking is seen coming: once a weighing writes an item, its closing line says
the law will have him take it (`found.instead` puts `cobb_weigh_signed_item` in place of `cobb_weigh_signed`), and the
notice's stage name in the sidebar and plaque names it too (`takes_name`, "serves a notice and takes Ebba's recipe book
and the sundew to the county"). While a weighing is at the counter, that name already says the item it is writing, on
every weighing, the first included: it names only the latest item written, the one the notice would take. The short
label stays.

A taking may close one route as its cost, never a patron's last (owner's amendment: the bar is "a route", not "every
working"). The floor checks it (`sim/branches/takings/check.py`): for each rare item, every route on file and the
check's own routes, which hold each rare item at a weighing, are played with the item never on the shelves; every
patron's way and every ending a route reaches must still be reached by one (design's ruling on the closure table: the
same bar for endings as for patrons). It reports, per item, each route it closes (the targets and the aims lost), and
fails when a way or an ending has none left, when no route's weighing ever wrote the item, and when a control route (the
calling backs of Hob's dog and Josiah's shawl, which need sundew) is not reported closed with sundew struck. A closed
route is a consequence the weighing announces, never exempted: sundew closes Lettice's `spread_thin` route and the two
calling backs, spirits the same `spread_thin` route. If an item ever closes an ending's only route, the check goes red,
and the ruling is that the notice must then not take that item while that route is open, keyed on the route's state;
no item does today, so nothing of that is built. Camphor stays rare for the variety
in what he writes for players who buy from the cart, though only a steered route writes it.

- **Rejected:** salt as a rare item: Wilf's eel trade and Josiah need it, and it would be held at most weighings.

## Cobb counts the Saltcote children

Forty years ago the hamlet of Saltcote had its children kept from the sickness, and forty-one have stood in its shallows
since. Every April Cobb counts them (story bible, Story tab, "The law" and "Saltcote, in every game"). Nan Teale is
the last person holding on to her child, Agnes. Unless Nan was kept, she dies in April, and the day after the funeral
Agnes, nine, walks up the causeway. So the count reads forty-one when Gran was kept (Bryony 3's result is `gran_kept`)
and forty otherwise. A Gran freed later at her own asking is alive at the fair and still holds Agnes, so she still
counts (design ruling on #98, 2026-12-01). When the count has moved, the plaque says it as a change: "forty, where it
has always been forty-one".

The count is derived, never stored: a base, plus each listed child whose `stands` (a `when`) holds. One function
(`app/gotobeds_app/engine/marsh/saltcote.py`) is what the API serves, the page draws on the plaque, the simulator checks and the endings
read. It is shown from the count day on and must not change after it, so each child's `stands` may name only beats in
settled states, decided before the count day, and a child's walk home (its `home` scene) is placed before that day.
The simulator fails a count that moves after its day, a child counted gone whose walk home never came, and a child
counted standing whose walk home did. Cobb counts on Thursday 23 April, the day of Wat's third visit, so the count is on
that day's plaque; were the day unplayed, it would land on the next played day's plaque.

Cobb's call on day 284 reads that same count, not a copy of the rule that makes it: a `when` on `hold` keyed `saltcote`
stands in `none` (before he has counted), `forty` or `forty_one`, and `cobb_call_forty` and `cobb_call_short_weight` wait on
`forty` and `forty_one`. A count that is neither 40 nor 41 is an error, never a band. A new child that changes the count
therefore changes his call with it, with no scene to edit. The branch checker steers the band through the children's `stands`
beats (`app/gotobeds_app/sim/branches/steering/saltcote.py`).

The rest of what Nan's life decides belongs to the endings. The Released ending has the count drop to forty, and Kit
sent to Saltcote adds one to next April's count: that is Wat's fourth visit's result, `kit_to_saltcote`,
which leaves this year's count alone, and an ending's scene reads it through a `when` ("The patron who trusts you most
picks the ending"). If she lives to the second winter, which falls after
Martinmas, she knits the shopkeeper a scarf and the endings show it (Nine nights is the ending that plays after
that winter). If she died, Bryony brings the scarf half-finished in the autumn, riding along on a played day. Both key
on the count's `agnes` child, who stands exactly while Nan lives.

Nan is a regular, so her visits are scenes riding along on patrons' days. She comes in for linctus and opinions in
February. Kept, she comes only to the back step, since nothing kept can come in, and her knees have stopped hurting.
Not kept, she comes in and sits down before she asks. Either way, a linctus the shop holds is taken from the shelf as
she comes for it (docs/decisions/counter.md, "A promised remedy is set aside, and collected").

- **Rejected:** storing the count on the save. It follows from a result already recorded.
- **Rejected:** Cobb's day-284 call keyed on `bryony_keep_gran`'s states directly. It copied the count's rule by hand, which could drift
  from the count.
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
two routes below) or be held under an issue (`app/gotobeds_app/sim/story/pace_held.json`, empty). Two front-door signs come only to a
particular way of playing, so each has a named route, played with one seed, that must bring its own scene (`scene` in
`policies.json`): `keeps_the_years` ("works the back room but never pays the last years") reaches the step on day 164
and Amos's sign on day 215, and `lets_bryony_down` ("promises Bryony and lets her down, works the back room, lets the
almswoman's ring give way so the ferryman's is renewed, forgets to stay ahead of the years") reaches the step on day 185 and Bryony's sign on day 261. The step is the eighth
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
dawn is a beat: it is played, and stops a chapter skip or a wait that would pass it. After that the line rides along,
after the morning's own beats as the reports do, only on days that are played anyway, and never stops a skip or a wait; their previews list "Ebba is at the back step", a short line of its own
(`figure.json`, `passing`), among what passes, so the player is never told she has gone (design ruling on #102, 2026-12-01). The
reports are scenes, one per post, each a riding scene (`days.riding`) whose `when` names its post on `hold` `report`:
the post whose report is due today (`app/gotobeds_app/engine/marsh/figure.py`, `report_due`; its bands are `none` and the posts 0 to 6), which is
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

## Ebba's back-step line is held back for the day she arrives

Ebba's line at the back step ("Ebba is standing at the back step, a yard from the door. She doesn't knock, and she doesn't
come in.") played word for word on every played morning after she reached the step, up to 40 times in a run (a playtest's
finish run; design ruling on #976, 2026-12-12). The scene's own line now plays in full on the day her post changes
(`app/gotobeds_app/engine/marsh/figure.py`, `moved`: her post on the day is not the one the day before, a reading of her position and never of text),
which in today's content is the day she arrives, since she stays at the step. On every other day she rides along, the
figure's `again` list says one line in its place, the nth for the scene recorded n times before in `State.results`, never a
roll and never stored. A second full line, if her place ever changes again, counts as a play, so the bag goes on from there
and never repeats. The last line may repeat only past the end.

The bag is sized from the sim: the worst run plays the line on 40 played days (the policy that tries every answer, `--reach`
with 30 seeds), the pooled p95 over the route and play policies (the coverage policies left out) is 36, and the bag is 37
lines (`app/tests/marsh_contract/figure/test_figure_bag.py`). The lines are the shop's, addressing the keeper as "you", each a small
detail of her standing there and never a new fact about where she is, and none claims weather, season or light, since the
line plays in any.

- **Rejected:** a roll or a day-of-year pick: the count of recorded plays is the same on a replay and on a save loaded later.
- **Rejected:** a per-play record of her post to find a place change: the day her post changes already follows from the
  workings, and nothing new is stored, so `FORMAT` stays.

## A regular's sign rides along when its condition first holds

Most signs have a day in `year.md`. Two cannot, because the player decides when their condition first holds: the first
name written on Ebba's list, and Ebba reaching the back step. Those are riding scenes (`days.riding` in `days.json`),
which come on a played day's morning after its beats and the Assessor's scenes, whichever
day that is, with Ebba's reports and the gauge last among them, and so earn no played day. A riding scene's own `when` decides when it comes, and a content check refuses
one without a condition of its own and without `{"beat": <itself>, "is": ["unmet"]}`, so no sign can ride every
morning (`ride_without_condition`, `ride_without_once`; design rulings on #191 and #193, 2026-12-01). A riding scene
may name a `villager`, and then rides only on a played day where a visit or scene of theirs comes, which is that
regular's visit, an ordinary customer of the pool included (#748; `app/gotobeds_app/engine/counter/customers.py`,
`coming`); "their first visit after" is the first such day on which the `when` holds. A beat of theirs placed that
day whose own `when` does not hold, such as an echo of an offer that was not turned down, is no visit, so the regular
does not walk in to say a sign with nothing else to come for.

- **Hob's milk sours** (`hob_milk_sours`) comes once, when any name is written on the list and his sweet churn
  (`hob_sweet_churn`) was seen. It keys on the `names` reading being past `none` rather than on `one` alone, so a
  save that writes two names before the next played morning still gets it once. A save that never heard the churn
  stay sweet never hears it sour.
- **The back door** is `hold` `post`, a reading of where Ebba stands by the workings (`far`, `near`, `step`;
  `app/gotobeds_app/engine/marsh/hold.py`, `POST_BANDS`). Bryony, Hob and Amos each come in by the front on their first visit after she is at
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
  today" or "tomorrow's visit acts"; they ride from `app/gotobeds_app/engine/marsh/assessor.py`'s ladder, ahead of this list. Ebba's line at
  the back step is a beat that stops a skip, which a riding scene never does, so it stays too.
- **Rejected:** one scene with a line per regular. Each regular's line comes on their own visit, and a scene that
  rides is one beat.
