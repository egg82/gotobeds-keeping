# Decisions

**North star: a cozy front room, a tense back room, and a door the player chooses to walk through.** A single-player
web game (PWA first) about keeping a missing partner's fen-village charm shop open by day and brewing forbidden things
for desperate patrons by night. Played in sittings, not left running: game days pass only when the player spends them.

The game design lives in the design doc and the story in the story bible and the village bible, all under
`docs/story/`, indexed by `docs/story.md` (the bible's `docs/story/magic-rules.md` is for designers and writers). Where
the bible and the design doc differ, the bible wins. The files under
`docs/decisions/` hold the rules the code has to keep: each section states one, says why, and names what was rejected.
When a design-doc rule is carried into code, its section lands there in the same change, and from then on it wins where
the two differ.

Each decision lives in the file for the area it governs; below is every decision, a line each, under its area. Read this
index, then the area file your change touches. A new decision goes in its area's file and gets a line here. A change of
mind edits the section in place and leaves a dated "Superseded" note. Code and docs cite a decision by its file and
heading: `docs/decisions/days.md, "Time is spent, never raced"`. `app/tests/gates/test_doc_headings.py` fails a citation
whose heading is not in that file.

## Time, days and slots: [decisions/days.md](decisions/days.md)

- [Time is spent, never raced](decisions/days.md): a day is a few slots, every commitment states its hours before the
  player commits, and nothing is timed.
- [Every played day is worth playing](decisions/days.md): a day is played only when something important or fun fills it;
  any other day passes as one line, except that every day the carter comes is played.
- [A quiet day is one whose own scene wants the morning to itself](decisions/days.md): a played day marked `quiet` has no
  riding scene; the Assessor's stages are told on their own Thursday, so none rides onto it.
- [The game is deterministic; chance decides flavour only](decisions/days.md): a save is its seed plus its commands, and
  chance picks who comes and what they say, never whether something can be done.
- [A slot with nothing more in it closes on a vignette, and the odd one is off](decisions/days.md): when a slot is done
  the slip shows a closing vignette and the player ends it with End; "Go on" never passes time.
- [A deadline falls where the player can act](decisions/days.md): every deadline leaves at least one open slot in which
  its action can be done.

## Rules every screen and every piece of content keeps: [decisions/principles.md](decisions/principles.md)

- [Every shown number comes true](decisions/principles.md): a date, hours or a cost the page shows holds, and one that
  doesn't is a defect.
- [Every option works as worded, and none is offered twice](decisions/principles.md): an option the rules can't honour
  is never shown.
- [A night action the server would refuse at no cost is greyed](decisions/principles.md): with the reason under it,
  never left live to fail.
- [A refused seal at the counter is the asker's to answer](decisions/principles.md): a folk bottle's miss is refused free
  and the asker says it is wrong, so Seal stays live and the unguided surface gives no verdict.
- [Choices are open sets](decisions/principles.md): being right never unlocks a special line or option; the answer lives
  in the ordinary verbs.
- [Behaviour keys on fields, never on words](decisions/principles.md): anything the code acts on is an explicit field
  where the content is authored.
- [Every visit and case is reached](decisions/principles.md): every visit and every case it carries is reached in the
  simulator's sweep, or the build fails.
- [One action, one word, one place](decisions/principles.md): every control has one outcome, one label and one place on
  the screen, held in code.
- [Every choice leaves a mark the player can see or hear](decisions/principles.md): in the room, in a later line or in the
  ending; every weighted choice has a mark before the ending day, and every played week shows one.
- [Endings call back the player's choices](decisions/principles.md): an ending, epilogue or card line states only what this save
  did, keyed on the field that records it, and names the choice wherever it reasonably can.

## The counter and its visits: [decisions/counter.md](decisions/counter.md)

- [The front room's ordinary customers](decisions/counter.md): each played morning brings ordinary customers after its
  story beats, each with a small reading and a line of village news.
- [A shelf is put in order in page state; its clue is the server's](decisions/counter.md): arranging a shelf is page
  state and sends no command; the order is authored on the shelf.
- [Making at the counter turns stock into a remedy; a kept thing doesn't change](decisions/counter.md): making a known
  recipe is one commitment that turns stock into one counter remedy; one the stock refuses says what it lacks and where
  that comes from.
- [A recipe is known from a day or from a beat](decisions/counter.md): a recipe is known from a day or from the beat
  that teaches it, a pool-owed one from its first promise, and a promise it will not be known in time for is refused.
- [A promised remedy is set aside, and collected](decisions/counter.md): there is no Hand over button; the choice left
  is who a scarce jar is for.
- [A line plays once per showing](decisions/counter.md): a scene's lines play once each time it comes to the counter,
  and no line repeats in a day unless its scene is `repeatable`.
- [A beat at the counter stays until it goes](decisions/counter.md): a beat a command brings comes right after the beat
  at the counter, never in its place.
- [Declining is a verb on every offer](decisions/counter.md): turning an offer down is allowed until work is
  promised (not a guided First's visit at the counter), and costs nothing.
- [Open work can be let go now](decisions/counter.md): a commission with work promised, or a lapsed stay, can be let go
  at once, settling as its lapse would, behind a confirm that shows the cost.
- [An ordinary customer let down is echoed](decisions/counter.md): a customer turned away, or whose promise is let go
  or lapses, is noticed by a line on a later played morning from day 3, at most one a day and one of a kind per villager
  a season.
- [A lapsed promise keeps its note, marked](decisions/counter.md): an ordinary customer's promise that lapsed stays on the
  wall, marked broken and offering nothing, through the first played day after its due day.
- [A serious case let down is echoed by its ailment](decisions/counter.md): a case that worsens untreated, turned away
  or missed, is echoed by a line keyed on its ailment; that echo and a harming reply's are protected: own count, never
  dropped, ahead of an ordinary echo.
- [Every visit ends with the visitor going](decisions/counter.md): a visit ends on the visitor's last word and an exit
  line keyed on how it ended.
- [A case shows the evidence it asks about](decisions/counter.md): a feature whose evidence is a ring names it, and the
  case view shows that ring read-only beside the feature.
- [A row can be answered from the book](decisions/counter.md): a feature naming a case family shows that family's last
  grimoire record that was seen to under the grid as evidence only, never marked; Amos's green aches teach it.
- [A choice shows what each way costs](decisions/counter.md): a remedy that lets a ring give way or releases it says which,
  and on what day, from the server; the first time, a line says what the two cost.
- [A dilemma leaves two standing, and the page says so](decisions/counter.md): a case marked `dilemma` has two true
  conditions, both cure, and the page says no mark chooses between them.
- [A promise that lapsed is read from what was promised](decisions/counter.md): a visit that stands `none` after work was
  promised is read back to the reply that owed it, so a scene can answer that promise, and a diagnosis opened and never
  served promised nothing.
- [A person-reading offers two humane responses](decisions/counter.md): a person-reading's one condition takes two
  responses that differ in values, both meeting it at the same trust, each with its own mark.

## Teaching the mechanics: [decisions/teaching.md](decisions/teaching.md)

- [Minigames teach by trying, not by text](decisions/teaching.md): each working is walked through once, on the first
  case of it a run meets, wherever that falls in the story (unthreading's, on the first releasing whose board shows); every other case plays unguided. It also sets each case's
  size and how any working is pencilled, then committed.
- [The server refuses what the page never offers on a guided First](decisions/teaching.md): a guided First's visit at the
  counter holds the day; the engine refuses letting it go, keeping it for later, ending the slot and waiting, so the guided case is the first diagnosis served.
- [Every mechanic is pointed at once, the first time it is needed](decisions/teaching.md): every mechanic's first use is
  pointed at once, in the world, and never again.

## Trust, ways and routes: [decisions/trust.md](decisions/trust.md)

- [Per-patron trust, no global meter](decisions/trust.md): each patron keeps their own trust, and neglect never takes
  earned trust away.
- [A way's page shows when it can no longer be finished](decisions/trust.md): each patron's way back to Ebba is a page
  of her notes, written in as the patron is served.
- [Every way and ending has two routes](decisions/trust.md): every ending and every way survives any one visit let go,
  held by the simulator's floor.

## Endings: [decisions/endings.md](decisions/endings.md)

- [The patron who trusts you most picks the ending](decisions/endings.md): the ending is decided on day 284, the day
  after Martinmas, by a rule over trust and finished ways; the section also says how each ending is coloured.
- [The ending acknowledges what the player did, then ends](decisions/endings.md): a close of one beat per major choice
  and at most four epilogue lines, then the ending's closing image, its end card, and play stops.
- [Once an ending is fixed, play is its own scenes](decisions/endings.md): after the ending is fixed, the engine accepts
  only passing time and plays only that ending's scenes.
- [The counter's record](decisions/endings.md): one whole-year reading of the counter, right serves and broken
  promises, banded kept, mixed or poor with the cause of a poor one, for every line that judges the counter.
- [Endings read where Ebba stands](decisions/endings.md): Nine nights' walk, the broker's arrival line and Something new's
  cord plays only while she is out on the causeway; Bryony's walk-past reports need her to have asked.

## The marsh, Ebba's list and the law: [decisions/marsh.md](decisions/marsh.md)

- [A name on Ebba's list is written once, and the water mark moves](decisions/marsh.md): a patron who lets go without
  forgetting gets their name on Ebba's list, once.
- [The keeper is shown writing the name](decisions/marsh.md): each name written on Ebba's list comes with a shop line saying it,
  said by the command that writes it, and the forecast sentence only while it is true.
- [Workings stick the water mark, week by week](decisions/marsh.md): a week with more workings than releasings and no
  name written sticks Saturday's chalk reading.
- [The Assessor reads the chalk](decisions/marsh.md): Cobb's stage rises with each stuck reading and falls with each
  moving one.
- [The weighing writes down a rare item](decisions/marsh.md): Cobb's weighing writes down the first rare ingredient the
  shelves hold, and the notice cites it.
- [The notice takes what the weighing wrote](decisions/marsh.md): the notice takes every unit held of the rare item the
  last weighing wrote, said ahead by the weighing and the sidebar; the floor checks no taking closes a patron's last route.
- [The no-tea sign and Cobb's cup](decisions/marsh.md): on a day the no-tea sign shows, his scenes open on the sign's line,
  not the cup offered and declined.
- [A stage's day is played](decisions/marsh.md): a day on which Cobb's visit reaches a stage is never folded into passed days; a skip or
  wait stops there and his scene plays that afternoon, with the cup first on a day nobody played.
- [A regular's sign points at one patron's work, and only once the shop has done it](decisions/marsh.md): a regular's
  sign of the magic keys on the working it points at, so a save without that working never sees it.
- [Cobb counts the Saltcote children](decisions/marsh.md): April's count of the Saltcote children reads forty-one if
  Gran was kept, forty otherwise.
- [Ebba comes up the causeway with the forbidden work](decisions/marsh.md): Ebba's post on the causeway comes nearer
  with each working that is not a releasing, and the simulator holds the pace.
- [Ebba's back-step line is held back for the day she arrives](decisions/marsh.md): the full line plays when her post
  changes, and a bag of short lines, walked by the plays recorded, says it on the days between.
- [A regular's sign rides along when its condition first holds](decisions/marsh.md): a sign whose day the player decides
  rides on the next played morning its condition holds.

## The workings, their minigames and what they cost: [decisions/workings.md](decisions/workings.md)

- [What the workings cost, and why each cost bites](decisions/workings.md): what each working costs in years, sleep and
  memories, and the limit at 45 years.
- [The street sees the years spent](decisions/workings.md): two bands of the years spent, first grey and plainly grey, key
  a few lines of the street, each once a save and at most one a played day.
- [Paying years shows on the body](decisions/workings.md): the tie-off of a keeping, renewal or calling back that takes
  the years spent into a band says that band's line, once a save, the higher one when it crosses two.
- [A keeping slackens, then gives way](decisions/workings.md): a keeping is paid a year at a time, hangs slack for a few
  days when due, and is renewed from its own screen.
- [A releasing is paid in the morning it sleeps through](decisions/workings.md): a releasing takes the night and the
  next morning's counter, foreseen in its preview.
- [A calling back is a sealed bottle](decisions/workings.md): the calling-back minigame: layers in a witch bottle, each
  acting on the one beneath.
- [Every working has an everyday form at the counter](decisions/workings.md): an everyday bottle is a case marked
  `everyday`, made up at the counter for the serve hour in a brown crock, with no ring, years, night or fen; every
  daylight form shares the one `Daylight` command, works on a harm, and displaces a customer; the knot and the smoke
  (a forgetting case of effects, not memories) are its other kinds.
- [A forgetting is a bundle burnt, paid a memory per herb](decisions/workings.md): the forgetting minigame: fire through
  a bound bundle, each burnt herb a memory gone; the burn spends bed herbs only when the shop supplies them (`herbs_from`).
- [A working may win with a side effect](decisions/workings.md): a keeping's ring may also hold another thing the asker
  loves, named before the tie-off and costing a year more, never forced; the cottage's keeping and Gran's latch.

## Trade and sourcing: [decisions/trade.md](decisions/trade.md)

- [Sourcing is an afternoon's commitment, paid in hours and in kind](decisions/trade.md): the afternoon brings stock in
  from the herb bed or the carter, each stating its hours and price. A payment named by no one never takes what an open promise needs.
- [The herb shelf holds a few of each plant](decisions/trade.md): tending brings each of the bed's plants only up to
  its cap of 3 on the shelf, and the card says how many of a plant are not picked.
- [A made remedy is promised, then called back for](decisions/trade.md): an ordinary customer owed a remedy that must be
  made is promised it within the pool's `promise_days` (8), with the due date said; the call-back scene comes when it is set aside.
- [Letting someone go is expected](decisions/trade.md): letting an ordinary customer go with their complaint is a choice, not a
  failure; they are disappointed, and nothing else is taken from you.
- [Pool remedies come from Ebba's shelf, not the routes](decisions/trade.md): dried herbs keep and the shelf is that
  stock, so a remedy has one nature across the pool; Wednesday picking routes were tried and rejected (#828).
- [The cart holds its afternoon](decisions/trade.md): every carter day is played, and while the cart's order can be
  accepted its afternoon waits for the player, with the ledger empty too; day 2 is exempt.
- [Trade is in kind; there is no coin](decisions/trade.md): nothing counts money; regulars trade goods and patrons pay
  in rarities or secrets.
- [A standing arrangement settles on Go on](decisions/trade.md): a trade that offers no real choice, such as Josiah's
  day-2 cart, goes through when the player presses "Go on".
- [Patrons pay on terms](decisions/trade.md): promised night work asks the patron what they will pay: a rarity, a secret
  or nothing.
- [A remedy that cannot be made again says so](decisions/trade.md): the shelf and the trade card say a remedy nothing makes or
  brings in again is all there will be, and draw Ebba's note about it.

## What the shopkeeper knows: [decisions/grimoire.md](decisions/grimoire.md)

- [What the shopkeeper knows is written once](decisions/grimoire.md): the grimoire records a fact the first time it is
  true, and nothing removes it.
- [A case is recorded on its villager's page](decisions/grimoire.md): each diagnosis with a result gets one entry on its
  villager's grimoire page.
- [A wrong answer names the misread row](decisions/grimoire.md): its record says which rows the named condition shows the
  other way from the truth, straight after `Found:`.
- [The name is earned by a recipe in the shopkeeper's own hand](decisions/grimoire.md): the regulars use the player's
  name from the first hand-over of a remedy the shopkeeper worked out.

## The account, saves and tracing: [decisions/account.md](decisions/account.md)

- [Leaving to the menu comes back to the same place](decisions/account.md): loading a save puts the player exactly where
  they left, with nothing unread skipped.
- [The account is the browser](decisions/account.md): an anonymous account per browser, joined to another by a short
  transfer code.
- [A playthrough is traced by ids](decisions/account.md): the page reports what the player does between commands, read
  beside the save's commands.
- [Achievements belong to the account, not the save](decisions/account.md): achievements persist across playthroughs,
  and a locked one never shows its condition.

## Art, sound and text: [decisions/presentation.md](decisions/presentation.md)

- [Real art only](decisions/presentation.md): every sprite comes from the owned packs, and the in-game font is Pixelify
  Keeping.
- [One start press, and motion that comes to rest](decisions/presentation.md): a new game starts with one press, and
  every motion on the front page comes to rest.
- [Sound is presentation](decisions/presentation.md): music, the room and effects follow where the player stands and
  nothing else.
- [Lines are written before they ship, never at runtime](decisions/presentation.md): every line is written at authoring
  time with a `writing-craft` pass; nothing generates text in play.
- [The story shows before it tells](decisions/presentation.md): a line never narrates what the screen shows, but clue
  lines are still said outright.
- [A diagnosis clue shows its fact, and one per case names it](decisions/presentation.md): past the plain start, each
  case names one supporting clue and shows the rest, its crux always shown, as evidence one step from the fact.
- [The room is darker at night](decisions/presentation.md): the counter and the back room get a darker grade and the
  candle's amber light on the planks during the night slot, keyed on the slot id.
- [The screens opened from the room sit on the room's art](decisions/presentation.md): a ring, a form, the diagnosis,
  the shelf boards, a phone's ledger band and the window frame take the room's art and grades; only the outdoors stays
  fog green.
- [The room changes with the story](decisions/presentation.md): each place in the room shows the first of its options
  whose `when` holds, worked out by the server; every ending changes the room at least once.
- [A greyed Settle on it says what is missing](decisions/presentation.md): a line under it names the pick, condition
  or remedy, the plan still lacks.
- [A fizzled Settle on it says why](decisions/presentation.md): "{remedy} isn't for {condition}." under the foot, the
  control still live.
- [Every note on the wall has a title](decisions/presentation.md): what is owed, the promise's own words among them, or "Not
  answered yet" before the diagnosis.
- [A night action the server would refuse at no cost is greyed](decisions/presentation.md): Tie off and Unthread it are
  greyed on an unguided case, Tie off with a line saying how the ring reads, Renew with a line for its refusal; the guided
  First is untouched.
- [Lines carry the scene in full sentences, and every name is introduced](decisions/presentation.md): lines are full
  sentences that read in one pass, and every name is introduced.
- [A regional turn of phrase belongs to one speaker](decisions/presentation.md): a marker shared by two speakers is
  the writer's habit; the speaker it suits keeps it and the rest say it plainly.
- [A quantity, or a change in one, is a figure, never a sentence](decisions/presentation.md): stock, hours, years and
  memories are shown as numbers with at most a short label.
- [Paper has one elevation](decisions/presentation.md): every raised paper surface casts the same shadow, and nothing
  else casts one.
- [Captions draw above the cord](decisions/presentation.md): on a ring's own screen each caption plate is opaque, above the
  cord and its stretches.
