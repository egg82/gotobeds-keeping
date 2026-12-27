# Decisions: the counter and its visits

Part of the game's decisions. The index, and how to cite a section, is `docs/decisions.md`.

## The front room's ordinary customers

The design doc's morning is "a handful of villagers with small problems, diagnosed quickly, plus gossip", and the
customer who is slightly off only stands out against a run of ordinary ones (design session ruling on #344). So each
played morning brings ordinary customers after its story beats, each with a small reading and a line of village news.

- **What decides what.** How many come is written data: each played day's `customers` (`days.json`), per front-room
  slot, never a loose "around N", less on a story day: from the pool's `story_days.from_day` (day 32, past the premise
  weeks, so their landing table cannot move) a played day that places a story visit in the morning or afternoon takes at
  most the pool's `story_days.customers` in a slot (2 in the morning); a day with none keeps what it writes, or weeks 9 to
  11 would go thin (design session ruling on #656). Only a visit that waits on nothing counts: one with a `when` may not
  come, and whether it does cannot be read while the draw is worked out ahead of the save's state (a draw that followed it
  broke the repeat rule on replay). A night-only beat does not count. A daylight form's displacement (`docs/decisions/workings.md`) applies on top. Who comes, and with what, is Chance's: the pool is `app/gotobeds_app/content/data/counter/customers.json`, each entry
  a plain diagnosis visit (one villager with one problem), and the draw is two shuffle bags a season, the first picking
  the villager, the second that villager's problem (`app/gotobeds_app/engine/counter/customers.py`). Since chance picks who, every
  customer is the same to progress: none pays, none moves trust (none is a patron), nothing goes on the ledger, nothing
  echoes, and none ever trades.
  **What has been seen is kept for the whole game** (design session ruling on #582). Most visits carry two seasons, and
  a bag that started afresh each season let a visit seen in winter come back word for word in thaw. A visit that came in
  any earlier slot is seen, and while the season's bag still holds a visit nobody has seen, the draw skips every seen
  one (it is not spent) and passes over a villager whose visits left are all seen. Once every visit left in the bag has
  been seen, the seen ones come back. What was seen follows from the seed and the calendar as the draw does, so it is
  worked out, never kept on the state; before the first season turns nothing is seen but what that season drew, so the
  first winter's customers, days 1 and 2 among them, are unchanged. Every thaw visit is also a winter one, so the
  winter's customers leave the thaw about 28 unseen visits for 35 customers: over seeds 1 to 300 to day 150 each run
  still has 7 repeats, all late in the thaw, the nearest 44 days after the first showing (5 before this rule). Green
  and harvest share no visit with an earlier season. The simulator refuses a run in which a visit comes again while
  its season held one unseen (`customer_repeat`, `app/gotobeds_app/sim/story/rounds.py`).
  **A villager's case does not come back inside 28 days, and when it does it opens on its own return line** (design ruling
  on #712). A case family is a villager's visits that open on the same request line: the winter, green and harvest
  sizes of one complaint. The pool's `recur_gap` (28) makes the draw pass over a family that came fewer days ago, never
  spending it and never leaving a slot short; over 20 seeds and the three players the gap cost no customer and changed
  about one customer-day in six, the first on day 75. The gap reads the draw; what a return says reads the save: a visit of
  a family one of whose visits has come to the counter on this save (written into `State.said` as it arrives, `has_come`) says its `again` line
  and then its `again_signs` line in place of its ask and signs, then the rows the larger size adds, so a family drawn only on a day the player skipped
  still gets its plain ask. The ask and signs of a case are never said twice in a save
  (`app/gotobeds_app/sim/showings.py`). `again` and `again_signs` are each a list of lines, and a return says the
  first of each not yet said in the save, written to `State.said` as it arrives (`app/gotobeds_app/engine/counter/news.py`),
  so a family's third size opens on words its second did not use; the shipped line stays first, and a family whose
  lines are all said opens on its first again. Each `again` line carries the ask's own span with the same `points_at`: the
  customer's guess is a clue, so a return keeps it and the `asked` reply stays true (`again_span`, and `again_missing`
  for a size with no return line, `app/gotobeds_app/content/customers/checks.py`). The `again` line says nothing a grid row
  turns on: no fever, sweat, phlegm, wet, rain, damp, water or fog, and no weekday name. **An `again` line may say the
  complaint is back but never that the shop handed something over before** (design ruling on #1074): a return reads
  `has_come`, which holds whether or not the earlier visit was served, and no field says how it ended, so "again" never
  goes on a remedy, and "same as before" and "this time" go. **The `again_signs` line says the
  signs again in new words** (design ruling on #745, reading #712's rule as the `again` line's alone): a clue is always in
  the text (`docs/decisions/teaching.md`, "Minigames teach by trying, not by text"), and a return that said only its
  `again` line left two or three conditions standing on every return. One list serves every size of a family, so no
  line in it names anything seasonal or a weekday, implies the trouble came before when the family's truth says it did
  not, or hints a row a larger size adds, and each points at the same features as the family's signs line, never a row the
  larger sizes add (`again_signs_missing`, `again_signs_span`). Every diagnosis visit's grid, first and on a return, must
  leave exactly one condition standing from the features its said lines point at and its ringed features, or two for a
  dilemma ("A dilemma leaves two standing, and the page says so") (`grid_open`,
  `app/gotobeds_app/content/customers/grids.py`).
  **A pool line names no weekday it can be said on** (#828). A pool visit comes on any played day with customers in its
  seasons, so a line that says "on Friday" reads as today on a Friday. A line that names a weekday as one particular day
  declares it as `names_weekday` in `lines.json`, and `pool_line_names_play_day` refuses a declaration that falls on a
  weekday of those days, in the seasons of a pool visit that says the line (a villager's news line: in any season;
  `app/gotobeds_app/content/weekday_lines/checks.py`). A habit ("Thursday nights I lie awake", "every Sunday") is no
  particular day and declares nothing. The check reads the field and never the prose, so a pool line that names a weekday
  and declares none is for a reviewer to catch.
  **A pool entry may wait** (design ruling on #633): `events` keeps it to the days a calendar event falls on (Josiah, on
  the carter's Tuesdays and Fridays), and `when`, beat conditions only, keeps it to the days after the latest day those
  beats are placed, while they stand so (Tom after Lady Day's scene, Agnes after her walk home). The entry is skipped on
  a day it cannot come and never spent, and the season's shuffles still hold every entry, so what a `when` changes is who
  may come on the days after its beats, never a draw before them. The reason for the day rule: the draw stays a pure
  function of the seed and of route facts settled before the day it opens, so replay is safe. A condition that flips
  inside a season would rework every earlier day's draw and what was seen. The draws are kept per seed and per set of
  entries whose `when` holds (`holding`, `engine/counter/customers.py`). The simulator's round check leaves out entries
  that cannot come that day. Josiah has one visit each in thaw, green and harvest: a carter day he can come on needs a free Josiah and a slot. Days 215 and 261 have his own beats (the echo and the shawl) and one customer, so a visit there would never be drawn (design ruling on #667); his harvest visit is drawn on days 184 and 201, the harvest carter days with a free slot for it (#837). Foxglove is a shelf remedy of the ankles family in harvest (Amos's `ankles_swollen_harvest`, and Ivy's
  `ankles_standing_harvest`, where it is a wrong answer; design ruling on #768), not a counter remedy with a recipe; no case
  of Maud's lists it, so her dropsy stays an angelica draught.
- **What serving one spends: an hour, never stock.** The remedy is a shelf preparation: a jar from Ebba's shelf, made
  up by her before she went, not made up there and then (design ruling on #580), so every serve of a customer takes `SERVE_HOURS` (1 h, flat) of the slot through the same hours path as a wait or a trade, and
  takes nothing from stock (design ruling on #428). The case shows it before the commit as a figure, "Takes 1 h", from
  the counter view's `serve_hours`. With fewer hours left the server refuses the serve (`not_enough_hours`, or
  `slot_closed`) and says so in `serve_refused`; the page stands "Look into it" down as End stands down (#413), greyed,
  its name giving the reason, the card beside it showing the hours left, while "Let <name> go" stays live. The card
  says whose serve it costs, "Serving Ivy · Takes 1 h", the name from the visit's `who`, and the same name is the card's
  accessible name (#433). **Where a remedy comes from shows once it is picked** (design ruling on #580): in the case,
  after a remedy is picked and before the commit, the foot says "From Ebba's shelf, not your stock · Takes 1 h" for a customer's
  remedy, or, for a remedy whose reply hands over a counter remedy, "Must be made · uses valerian, needs comfrey", from
  the recipe's inputs: "uses" for what the stock holds, "needs" for what it lacks. It keys on the counter view's
  `remedy_from` (per case remedy: `shelf` for a pool visit, `made` with its recipe's `needs` and each input's `short`),
  never on a remedy's name, and a remedy with neither says nothing. The options themselves stay unmarked: marking one
  "must be made" would name the answer in four of the six visits that have one
  (`docs/decisions/principles.md, "Choices are open sets"`). So a cold comfrey compress goes out with no comfrey in stock,
  Fog syrup waits on comfrey, and the counter says why once the player has chosen. A cost is one kind of figure with one look wherever it is drawn: the customer's card, a
  mortar recipe and a want's note share one style rule. Letting a
  customer go is free. **No discount for mastery** (design ruling closing #430): hours are whole, so the only cheaper
  serve is a free one, which is the click-through this price stops (every recipe's falling hours likewise end at 1, never
  0). Mastery is paid back in real time instead: a player who knows a family reads its features and settles in
  fewer looks, and the serve still costs its hour. A second customer fitting into the slot was also ruled out, since it
  makes the seeded draw depend on play. The load check refuses a pool visit with a due day, a `when`, a guided First, a ring, an
  offer, or a reply that owes work, pays, asks terms or credits a patron (`app/gotobeds_app/content/customers/checks.py`).
- **A story answer is free unless its reply carries `hours`** (design ruling on #1100, on the #428 rule that a story serve
  takes no hours): `hours` is the shop's own time spent, a positive whole number on a reply that concludes at once, read
  through the same hours path as an ordinary customer's serve. `Serve` spends it and is refused as a wait is
  (`not_enough_hours`, `slot_closed`); the counter view's `remedy_from` carries it per remedy (`hours`, kind `story`) and
  the case's foot says "Takes 1 h" once that remedy is picked. Only the shop's time costs, never a patron's: Jory's coat
  dried by the stove for an hour (`coat_dried_burns`) and burnt in a yard fire (`coat_wont_dry`) each take one. A pool
  visit may not carry it (`not_plain`): its every serve already takes `SERVE_HOURS`.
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
  reply's `meets` field in `app/gotobeds_app/api/views/exits.py`, so the wrong pick most players make no longer gets the right one's
  thanks; it costs no trust, stock or hours, since a miss that costs would make letting go the safe play. The load check
  holds `meets` to the solver's verdict: a pool visit's `real_problem` outcomes are exactly its case's winners.
- **The readings** come from four families that share a feature table (the design doc's "pick a domain with shared
  features"): a chest (does it rattle, is there a fever), the hands (has the skin split, is it hot and red), the
  stomach (does it come after eating, is there a fever) and an ache (is it swollen, is it worse in damp weather). Each
  family's three conditions are met in readings whose truth differs, so the same table asks a different answer of a
  different visitor, and the remedies are shelf preparations made up on the spot (a goose-fat rub, horehound syrup,
  coltsfoot tea, elderberry syrup, a yarrow poultice, camphor ointment, barley water, warmed ginger, peppermint water,
  willow-bark tea, a mustard plaster, a cold comfrey compress): no line has a jar taken down. **About a third of them
  ask for the right remedy** (design session ruling on #437), spread so every family and every regular has one: if the
  ask were always wrong, "never give what's asked" would be a rule the player could learn instead of reading the
  features, and the design doc's "a serve that looks wrong can be right" would never happen. Such a visit has one
  `real_problem` reply (the remedy asked for) and two `neither`; the rest have `real_problem`, `request` and `neither`.
  Which is which is the replies' `meets`, never the wording (`app/tests/content/customers/test_shipped.py` holds the share
  between a quarter and two fifths in each season's bag). Each reading has a size plan row and the solver's check, and is reached by the draw over
  the named seeds (`docs/decisions/principles.md, "Every visit and case is reached"`).
- **The readings grow by season bag** (#520, the diagnosis ramp below): 2 features in winter and thaw, 3 in green, 4 in
  harvest. Days 1 to 13 fall in winter, so days 1 and 2 draw from it, and winter and thaw kept the readings and bags
  they had, in the same order, so growing the later bags changed neither's draws. Every visit drawn before green comes in winter and
  thaw only (`seasons` in `customers.json`); green and harvest each draw a grown copy of every one of them
  (`<visit>_green`, `<visit>_harvest`), in the same order, so each grown bag holds as many visits per regular as the
  old all-season bag did and draws as many customers. A grown visit says its first visit's lines plus one new line
  per added feature, stated outright, before the village news, on a grown case (`<case>_green`, `<case>_harvest`) that
  keeps the family's features and adds its own: the chest asks whether it leaves them short of breath and whether it
  keeps them awake at night, the hands whether there's pus in it and whether it itches, the stomach whether they've
  been sick and whether it comes in cramps, the ache whether it comes back every year and whether it eases once they're
  moving. A harvest case has a fourth condition (a tight chest, a weeping rash, colic, lumbago) that one of the
  family's remedies treats beside its own condition, so a harvest reading needs three marks read, where the earlier
  bags need two. The ache's first question is whether it comes back every year, not whether they've had it, so a later
  copy of a visit, to a keeper who has treated it already, stays true (#1231). The second winter's played days write no customers, so no reading is grown for it.
  The sleep visits (Amos's, Hob's, Ivy's) and the three tooth visits (Hob, Amos, Josiah) come in every season their
  villager can be drawn in (#735, #806); the two ague visits (Hob, Ivy) have a harvest copy and no green one, because ague
  stays out of green. Winter takes Amos's and Ivy's sleep and Hob's and Amos's tooth as they are (`seasons: ["winter",
  "thaw"]`), so winter's bag is no longer the one it had before green was grown, and days 1 and 2 draw differently (design
  ruling on #806). Hob's sleep has a winter visit of its own on the thaw table, the nap on the settle after his dinner, since
  the thaw one is calving nights. Josiah's tooth has neither a winter nor a harvest copy: his only winter carter day with
  customers is day 2, which his own beat takes, and harvest is the ruling above. Hob's sleep has no harvest copy: after Moss,
  "lost someone lately" reads as yes, and his harvest bad nights are grief, a family of their own (#807): `hob_sleep_grief_harvest`
  shares Ivy's `sleep_grief_harvest` case, and is drawn only where Moss is not on his step, `hob_moss` declined, left, none or
  unmet (the states his bowl news line uses; the drove-gate line stays off unmet; in an unmet run its `grown` line is the first the player
  hears she is gone). It has its own missed exit, since the shared one has Hob wince.
  Hob's sprain after the day-149 knot is an ankle (design ruling on #1093): `hob_ache_sprain_ankle_green` and `_harvest` keep
  the wrist visits' case, clues and replies, with their own lines and learned-case records. Each is drawn once `hob_knot` is
  anything but unmet, and the wrist visits only while it is unmet, so exactly one of each pair can come in every state. The
  harvest ankle has its own signs line, since the sim fails a customer whose ask or signs line repeats one a sibling showed.
  The sleep copies add whether they have lost someone lately, the tooth copies whether the mouth tastes foul. Where one mark would
  single out a condition, a green table lets the other condition take that cell either way: wind takes a swollen cheek in the
  tooth tables, and grief takes dozing by day in the three sleep tables. The ague harvest case adds whether they have been sick
  and whether the eyes are yellow, and a fourth condition, a bilious fever, that the posset treats beside the chill. The sleep
  harvest cases add whether they have been working harder than usual, and a fourth condition, worn out with work, that rest
  treats beside the wrong hours; the tooth harvest cases add whether the ear aches as well, and earache, that the hot salt bag
  treats beside the face-ache. In those three harvest tables the fourth condition is `yes` on the new feature and `either` on
  every other, and the older conditions `either` on the new one: fixing it on the green feature as the other families do
  would let one reader's truth rule it out, and that reader could finish on two marks.
  A copy replaces any reused line that says what its season cannot hold (Hob's heifers, the cold, water, damp). Ivy's green
  and harvest sleep visits wait on `ivy_forget`: they come only while her forgetting is undone, and so only after day 125, where the forgetting is
  placed (`after_day`), so the grief does not outlive the months and the last night she asked to lose.
  **The anchor days' readings** (design ruling on #768). The anchor days that keep any pass to a week
  (`docs/decisions/days.md`, "Every played day is worth playing") bring a customer on every carter day the story
  leaves empty, so the green and harvest bags gained readings of their own, each with no earlier size: in green one in every family (Wilf's horsefly
  bite, his nights after eels and his cracked tooth, Ivy's custard kept too long and her cough from the Bells' rugs,
  Amos's back after the scythe), in harvest one in each of the four families drawn least (Ivy's ankles from the copper,
  Wilf's fen ague and his cough from nights at the traps, Amos's wasp sting). Each copies its family's table with a
  truth that season had not shipped; Ivy's ankles table names its features for her. Each is its family's only visit,
  so it has no return lines. Who got each was measured: a pair goes to a regular whose bag would run out first, never
  to Hob, whose own beats keep him from the last customer day of both seasons. Over the `--reach` runs one slot still
  comes short on day 176 and on day 276 in some runs, accepted by the ruling; a short slot on any other day is a
  regression to bring to the design session.
- **A visit's news is an ordered list of candidates** (#634). A diagnosis visit's `news` is a list of `{line, when?}` said
  after its `request`: the first whose `when` holds is said, so the last has none and the loader refuses a list whose
  last entry has one. It reads the same conditions as any content `when` (`hold`, `beat`, `trust` and the rest), is
  one deterministic choice with no chance in it, and every ordinary customer's shipped news line is the last entry.
  Every candidate is said at most once a save (#822, replacing #634's "the last repeats freely"): the first one that holds
  and has not been said wins, the last, with no `when`, included, so a shipped fallback plays on the first visit that
  reaches it and new lines carry the rest. A visit with no unsaid candidate brings no news: silence beats a verbatim
  repeat. The simulator prints per run and season the news lines said, the customers who said none and the repeats, which
  must be 0 (`sim.news`, `app/gotobeds_app/sim/story/said/news.py`), a readout and never a failure: silences near zero is the
  aim, and a season that shows them is where the regulars' news lines are written next. A visit keeps the line it said for the current stay only (a reload on the same day says the same line); a visit that returns in a later stay takes its next unsaid candidate, or says nothing (design ruling, on the repeat of a returning visit's line). A villager may also
  carry a `news` list of candidates, each with a `when`: they are checked before the visit's own list of any of their
  diagnosis visits that has one (except those tagged `filler`, which come after it, and a visit's own entries tagged `first`, which come after the villager's last `premise` line and before the rest), with the same said-once rule, so a line meant for every visit of a regular is declared
  once on them (a per-season line for every regular needs exactly this). A customer pool visit of such a villager (a diagnosis visit the pool draws) must carry a `news` list of its own (its fallback), or their lines
  never reach it: content checks refuse one that has none (`unreachable_news`), so a pool entry added later cannot strand a line. Story visits are placed beats, not draws, so they cannot strand an ordered line and are not checked.
  **A later copy that asks for a remedy that already failed says it knows** (#1207; design ruling: nobody is kept away). A later season's copy of a pool visit whose ask names a wrong remedy, where an earlier copy of its family ended in that same remedy, carries a line saying so as an entry of its own `news` tagged `first`, so it goes in right after the villager's last `premise` line, or ahead of their own news when they have none (the counterpart of a villager's `filler`): a `when` on the earlier copy standing in the failing outcome, and the copy's usual news after it. Two earlier copies enter the same line twice, on conditions that cannot both hold. The ask and its clue stay. A villager's own news keeps its order, so their `premise` lines (a setup that others wait on) stay ahead of it, by their tag. A line is said once a save and kept for the stay, and on a pinned day it is passed over as any news is. Amos says it on none of his six ache copies or two tooth copies: there he can't tell whether he came before, or it is another tooth. `app/tests/content/customers/failed/test_failed_before.py` derives the copies from the fields (Tom's three backs, which share no family, are named there) and fails one without its line, naming the eight skips with a reason each.
- **`State.said` records once-limited lines that were shown.** `(where, line, day)` is written when a once-limited line is
  rendered (a news candidate and a return's `again` and `again_signs` lines, at the visit's coming to the counter, and an odd vignette as it closes a slot; a customer let go unseen writes
  nothing), by `engine/counter/said.py` (`note_said`, `was_said`, `said_on` for what a day showed) so any closer with once-limited lines of its own uses the one
  record. A `when` on `said` (`{"said": "<line id>"}`, or `is: ["unsaid"]`) holds once that line was written; a content
  check refuses one naming a line that does not exist or that nothing can write. The record is stored state, so
  adding it moved the stored form to format 2 (`engine/stored/upgrades.py`).
  A news candidate may also wait on the calendar, by three `when` kinds that read the day's facts and never a date in the
  data: `{"season": "today", "is": [<season id>]}`, `{"weather": "today", "is": [<weather id> or "none"]}`, and
  `{"calendar": <feast or event id>, "within": [from, to]}` (days from the start of that feast or event, negative before it;
  `is` is `in` or `out`, default `in`). The facts move with the day, so a visit's own `when` may not wait on them; a content
  check (`content/news/calendar_when.py`) refuses an id the calendar lacks.
- **A regular's news moves with the year** (#636). Each pool speaker's news is on the villager, one candidate per line,
  each keyed on a `season`, a calendar window or a beat and never on a date, so no visit carries a copy. Every candidate
  carries a `tag`: `ordinary` (their work, kin or the village's year), `feast`, `thread` (sets up or pays off a beat),
  `marsh` or `filler` (said only when the visit has no unsaid news of its own). From the first season a villager's lines name to the last, each season keeps at least two `ordinary` lines
  and no more `marsh` lines than `ordinary` (`content/news/by_season.py`); a line that names no season counts toward
  none. Lines that wait on a thread name its beat (after Moss, Agnes's walk home, Bryony's friend awake), or the
  Michaelmas window for the vestry (`{"calendar": "michaelmas", "within": [1, 30]}`: there is no vestry event). A line
  that refers back to the vestry waits on the line that introduces it (`{"said": "hob_news_vestry_mark"}`), so whichever
  of Hob and Ivy reaches the counter first, nobody names a vestry the player has not heard of (#987).
- **A regular remembers their first case of the season** (#769). The first pool visit of a regular's served in a season
  whose outcome id alone says right or wrong is written as it is served to `State.first_cases` (villager, the first day of
  that season, visit), and a later serve that season never replaces it, so each regular echoes at most once a season,
  with no chance in it (`engine/standing/first_case.py`). The row is keyed on the season's first day, never its name, so
  the winter that starts in December is not read as January's. A let-go visit writes no result and is never it, nor is a visit whose
  winning remedy also treats a second condition (the ten harvest dry coughs, stomach chills and stiff backs): its outcome
  id cannot tell. A remedy marked `no_dose` in its case (rest, and heartsease with company: nothing is measured out) is
  never it either, so the season's reckoning falls to the next case: "took every dose as written" is not said of a
  remedy with no dose. The line is also held, read as `none`, on a morning an echo of that villager's is due or has
  shown (`echoing`, `engine/counter/lapsing/pool_echo.py`): it plays before the echo, and says the shop did well by them
  where the echo says it let them down (#1087). A line held on a villager's last visit of a season is lost, since it
  answers how the season's first remedy went and the case served already had its leave line. Their news candidates keyed `{"first_case": <villager>, "is": ["right"]}` or `["wrong"]`, with a season,
  say on their next visit how it went, wrong as well as right (`docs/decisions/principles.md`, "Every choice leaves a mark
  the player can see or hear"). A `given` span names what was given by the case remedy's `said` (#1234), not its `name`
  (the entry on how a remedy is said, below). They come after the
  villager's story-pinned news, so a premise or thread line keeps its visit. A season with one line of the pair has both
  (`content/news/first_case.py`). Wilf's winter and Hob's winter and harvest have none: Wilf comes once in winter, and
  Hob's story lines take every visit he has in those seasons, so no later visit is free to say one.
- **A span with a fill is never served unfilled** (#1210). Where a `given` line is a scene's (Nan's day-nine answer), it names
  what `State.diagnosed` records at the visit the scene's `when` is keyed on, not the season's first case, which a later
  season no longer holds. A line's view that gets no fill for a span's kind raises (`GOTOBEDS_STRICT_FILLS`, set by the
  tests; a live server says the authored text rather than fail the page), and the sim reports a showing that says what was
  given when nothing was (`unfilled`). A content check (`tests/content_contract/lines/test_fills_served.py`) holds each
  place content keeps a filled line to the fills its view gives, and refuses a scene with a `given` line that no
  diagnosis visit brings.
- **A remedy is said as people say it** (#1234). A villager says what they were given as a noun inside a sentence: lower
  case, no article, no tail after a comma ("hot salt bag" for "A hot salt bag", "cold comfrey compress" for "Cold comfrey
  compress, feet up", "foxglove" for "A small dose of foxglove, counted"), and with no quotation marks, which belong to a
  label on a button. The words are a `said` beside the remedy's `name` in each row of a case's table, where the names
  already live, and are never made from the name at run time (lower-casing would break a name such as "Nothing, and sleep
  when they can"). A `given` fill reads `said`; the card, the grimoire and the buttons keep the `name`. It is not the counter
  remedies' `noun`, which leaves the ingredient out ("ointment"). A content check
  (`tests/content_contract/lines/test_remedy_said.py`) fails a row a `given` line can reach (the rows of a pool visit that
  tells right from wrong, bar those marked `no_dose`, and every row of a scene's diagnosis visit) that has no `said`;
  it does not read the words.
- **Each regular's feast line waits on its feast's window** (#659). A candidate tagged `feast` carries a `calendar` window,
  never a season (a Shrove line in April would be false). The window is before the feast for a line that looks forward to
  it and after for one that remembers it. Ordinary customers come only on played days, so a window is sized to the played
  days near its feast. A villager's candidates are in data order marsh and thread, then feast, then ordinary, then filler, so a feast
  line beats the seasonal ordinary ones (`content/news/order.py`). A feast line may sit above a thread or marsh line when
  its played days are a strict subset of that line's: the thread has the whole span and the feast only a few days of it,
  so the thread still gets its other visits. A feast whose days only partly overlap a thread's, or equal them, stays below it.
  Two candidates whose played days share none are never offered together, so the order check does not compare them: a
  list may run by season. A line tagged `premise` (a villager's opening setup, such as Hob's rake tease and early night) keeps its hand-set place and is never compared. A feast line no run of the sweep
  says fails it (`docs/decisions/principles.md`, "Every visit and case is reached"); a feast with no reach is reported,
  never given a wider window, and a regular is not owed one. An opening can carry the feast line instead, right
  after the line that brings the villager in and before the ask (Wilf's knot visit on day 22 and Hob's on day 150, the played days that hold their windows' only customers): the
  engine writes it to `State.said` when the visit comes to the counter, so the villager says it no more as news and the
  sweep counts it said (`gotobeds_app/engine/counter/news.py`, `with_news_said`).
- **A thread or marsh line no run says is held with an issue and a reason, or the sweep fails** (#892). The check reads the
  same steered and paced runs as the feast check, so it adds no run (`sim/branches/news/lines.py`). Each held line sits in
  `sim/branches/news/held.json` with its issue and a reason as a field; the list may only shrink, and a held line that a run
  now says, or that is no thread or marsh line any more, fails as stale. A line that loses every stay to a thread payoff is
  moved or cut, never held: the hold is for a line whose beat only the player's own play can bring (Amos's stuck-mark
  lines), which no steered run makes.
  A line only the nightly says stays held with a `sweep` field (#910): `"reach"` for a line the `--reach` policies' runs say
  (`tries_every_answer`), `"seeds"` for one only the seeded random runs of `--seeds N` say (no line is held for it today). The pull request's `--seeds 0`
  leaves such a line alone, the nightly's sweep named on it fails if its runs miss the line, and a line held with no
  `sweep` fails as stale on any sweep that says it. `--reach` answers only for the lines held for it.
- **Cobb's Thursdays are placed scenes, not customers** (#643). He accepts nothing from a shop he inspects, so he never
  comes through the pool. Days 25, 46, 81 and 284 each place one scene of his, gated on his introduction having been
  seen: the cup offered and declined, then one news line. The first three come in the afternoon, and day 284's at the end
  of the morning. Day 81's has no further condition, so he calls on every
  route; a stuck-mark line cannot be placed while the branch check steers no hold band. Day 284 has two, keyed on whether Gran was
  kept. A scene costs the customer slot cap nothing, since neither the story-day cap nor the daylight cap counts scenes.
- **Rumours reach Martinmas.** A player stands only on a played day and reads the four days after the certain ones, so
  every played day from day 10 to Martinmas has a rumour in that window (`app/tests/supply_contract/test_rumour_spread.py`
  walks them). Each is about a day the calendar holds (a feast, a church day, a market, the chalk or a carter's run),
  placed on that day and said by whoever would carry it (`rumours.json`). A rumour stays on its day once the day turns
  certain, in its italic line under the certain facts, until that day is today (`rumours` on a certain day of the
  schedule, #864): withdrawing it would read as information taken back. "Nothing heard" shows only in the rumoured range, and not once an ending is fixed (`docs/decisions/endings.md`, "Once an ending is fixed, play is its own scenes").
- **A rumour on the calendar says who told it** (#1185). The speaker's own face is never on the day a rumour is about, so
  a face beside an unnamed rumour was always the wrong person's, and two players in a cold playtest read one as Lettice's
  and one as Wilf's. A day's rumour sits below its faces under a dashed rule, headed by "<full name> says" in the plain
  type a name takes elsewhere on the square (not capitals), with no face of its own. The name is the line's speaker
  as the schedule serves it, so a speaker the player has not met is named too. "Nothing heard" draws no rule and no
  label. A line the shop tells would draw the rule and the line with no name above it; no rumour is the shop's today.
- **Someone you let down keeps away until they have had it out with you** (design ruling on #1219). A villager whose
  patron promise broke, let go or lapsed (a non-pool visit's reply that owes work; an ordinary customer's own promise
  echoes instead), is not drawn as an ordinary customer from the day after the break, or the day it is found on entering,
  until the scene that answers it has gone, that day included; they come again after. Their placed scenes and pinned
  visits still come, and somebody else takes the slot, so a run's visits and its short mornings are what they were. The
  draw reads the windows on `State.stays_away` (`engine/counter/lapsing/stays_away.py`), kept because no record holds the
  day a non-pool promise broke; a day already played never changes, since a window opens on a day not yet drawn for the
  save and closes on the answer's own day. An answer shown once an ending is fixed closes nothing: no ordinary customer
  comes after that day. The answer is read from the scene's `when` (`lapsed`, or the visit standing
  `none`), and the content check `no_answer` refuses a pool villager's promise with no answer placed after its last
  possible break, so no one is kept away for good. **Rejected:** a bar of fixed length (it ends before the answer or
  after it, and leaves a person the shop let down at the counter as if nothing had happened).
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
  `app/gotobeds_app/sim/story/rounds.py`). It changes who is drawn on days 1 and 2 of a new game; save 6's replay and resume view were
  unchanged.
- **Letting one go records `"left"`.** A customer let go at the counter records `"left"` and goes on `State.let_down`,
  which its echo reads (see "An ordinary customer let down is echoed"); one the slot's end takes before it reaches the
  counter records nothing. One served records its outcome like any diagnosis, and its villager's page records the case
  once. Until format 11 a customer let go recorded nothing (#1004). Meeting is a separate fact from a result: `State.met` is the one record
  of who has been met, written wherever a beat of theirs reaches the counter (`meet` in `app/gotobeds_app/engine/counter/visits.py`: a beat let
  go or acted on, a serve, a trade, a decline; a beat let go unreached writes nothing). A customer let go is met, so
  their arrival plays once in the game, even when a repeating scene of theirs is passed over again, and a story beat
  of theirs later opens with no second arrival (#482). The simulator fails an arrival that plays twice in a game, not
  only in a day. Its case counts toward the diagnosis ramp, the recipe floor
  and the counter's record that colours the shop's last morning, as a serve right or wrong and, when promised and let
  go or lapsed, a promise broken (design ruling on #1089, replacing #428's; `docs/decisions/endings.md, "The counter's
  record"`).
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

## A shelf is put in order in page state; its clue is the server's

The front room's arranging shelves are free time with an order to discover and no way to fail. Each jar's label
carries a piece of Ebba's pencil line, drawn across the shelf so the jars go back in her order; the pieces meet only
between jars whose places follow on, so the line itself is the live reading, and nothing is said in text. The stroke is
heavy graphite, the same on every label; each pair that meets gets a small pencil tick at the join, so a right match
confirms itself, and a row whose line runs unbroken draws it darker still. The shelf's teaching line points at the line
("Ebba ran a pencil line along the labels when she put them up"). Moving a jar
spends no time and changes nothing, so it is page state and sends no command. The order is authored on the shelf
(`app/gotobeds_app/content/data/front/shelves.json`), never drawn by chance.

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

A known recipe the hours or the stock refuse stays on the mortar's sheet, its Make stood down (the recipe's `refused`:
`not_enough_hours`, `slot_closed` or `not_in_stock`, the code `make` gives, the hours' first). When the stock falls short
the card says what it lacks and where each comes from, "Needs comfrey · Ebba's herb bed, afternoons" (the recipe's
`missing`: each input held too few times, with how many more and the sources its ingredient's `from` lists, the first
of them named), and a commission owed that remedy, with none on the shelf or set aside, says the same on its wall note
(the ledger's `needs`, every input with what the stock lacks, `short`; design ruling on #576). A needs line lists only
what is missing; a note whose make lacks nothing says what it uses, "Uses valerian". The sources are the ingredients' content, never a second copy: the herb
bed and an event come in the afternoon (their sourcing is the afternoon's), an event on the weekdays the calendar gives
it, a trade or a forager with their villager.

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
- **Different:** `no_counter_time`. The rejected rule refused while the remedy could still be made in time; this one
  refuses only when no time is left. A diagnosis whose remedy the shop holds none of is refused when the open counter
  slots through its due day hold no hours enough for a finish (each input the shop lacks sourced where the engine lets that sourcing happen: the herb bed and the
  cart in an afternoon, a lot on a cart day, a price in kind the shop holds by then; then the make; each step fitting whole inside one slot's
  hours, as `spend` refuses an over-run; #939, #828; a herb-bed plant comes in only up to the shelf's per-plant cap less
  what is held of it, so a plant at its cap is never counted as coming: docs/decisions/trade.md, "The herb shelf holds a
  few of each plant"), the counter twin of `night_too_short` (docs/decisions/principles.md, "Every shown number
  comes true"), and its wall note says "No counter time is left before this falls due." (design ruling on #795). Its sibling
  is `book_away`, the same check run on the days the book is home (docs/decisions/marsh.md, "The Assessor reads the chalk"): when the
  book is away on every day with counter hours before the due day and the recipe is not known by heart, the refusal is
  `book_away` and the note says "The county has Ebba's recipe book until <day>. You don't know this one by heart."; where a
  book-home day exists but the hours do not fit, it stays `no_counter_time` (design ruling on #828).
- **Rejected:** hiding a make the stock refuses. The Mortar went dead with Fog syrup owed and nothing said why (#576).

## A recipe is known from a day or from a beat

A recipe's `known_from` is either a day and slot or a `beat`: the day and slot the played days place that beat in,
resolved when the content loads, so a recipe taught by a visit moves with the visit. The angelica draught is known from
Abner's dropsy visit (`abner_maud_dropsy`), which is day 184's morning: #860 moved that visit to day 184 and left the
recipe on day 185, so the visit owed a draught the shop could not yet make. Keying the recipe on the beat leaves one
place to move. A scene that guides a make still counts as teaching it, from the moment it is at the counter.

A recipe the customer pool can owe is also known from the first accepted promise that owes its remedy, read from what
the save already records (`State.diagnosed`; a diagnosis that ends in no promise teaches nothing). The six day-4
recipes the pool can owe early (goose fat rub, warm ginger, barley water, camphor ointment, mustard plaster, oil of
cloves) are therefore known the moment one is owed, and on day 4 otherwise. No draw moves.

Two checks hold this. At load, `owed_before_known` names a placed visit that owes a remedy before its recipe is known,
and a pool visit the draw can bring before then (a pool-owed recipe is exempt, being known once owed). At serve, a
promise whose recipe is not known in any counter slot left before its due day is refused `not_known_in_time`
("You won't know how to make this before it's due, so you can't promise it."). A recipe the pool can owe counts as known
in every slot for that check, since the promise itself teaches it. The wall note of an unmade promise says the same.

- **Rejected:** moving the angelica recipe to day 184 by number. The next move of the visit would break it again.
- **Rejected:** moving the pool draw so no day-1 visit owes a day-4 recipe. It moves draws and touches days 1 and 2.

## A promised remedy is set aside, and collected

There is no Hand over button: a button with no real choice behind it isn't a decision, since the diagnosis fixes what is
owed and holding it back means nothing in the rules. The choice that stays is the squeeze, when too many promises want
too little stock: the player decides who a scarce jar is for (owner direction on #347).

- **Setting one aside.** An owed commission's `set_aside` field holds the unit set aside for it, taken out of stock, so
  no one else can be given it: no trade, and none of the ordinary customers to come. There are two ways a remedy
  reaches a promise. At making, when one or more owed commissions with nothing set aside want the remedy, the make
  sheet asks who it is for: each of them, or the shelf (`make` with `aside`). With exactly one, that one is chosen and
  can be changed; with two or more nothing is chosen until the player picks, and the card says "Choose who it's for." while Make waits
  on that (the page's own state from `owed_to` and `preselected`: the server accepts a `make` with no `aside`, so it has no
  refusal for it). And a commission owing a remedy the shelf
  holds shows "Set one aside" on its wall note, free (`set_aside`). When two want one jar the player picks, and the
  other shows short and lapses on its due day as usual. The trade sheet's warnings count only what is on the shelf, so a
  unit set aside is already spoken for.
- **In hand, they take it then.** A villager served at the counter while the shop holds one of their remedy that is
  not set aside takes it in that beat: the hand-over runs with the serve, they say what it meant, and they go, on the
  `served` exit (`app/gotobeds_app/engine/counter/visits.py`, `serve`). The call-back is only for a remedy the shop has no free unit of
  when they are served. When the only one is set aside for someone else, they are served and owed, and that unit stays
  where it is: which promise a scarce jar goes to is the player's choice, never taken silently by a serve. A diagnosis
  committed from the wall, with the villager gone, leaves them owed as before (design ruling on #385).
- **A set-aside unit moves only by the player's word.** Once set aside, a unit goes to the villager it was set aside for
  unless the player moves it: "Set one aside" takes from the shelf, never from another promise, and nothing moves a unit
  on its own. When two promises owe one remedy and only one holds a unit, the note of the one without it offers to take
  the one set aside for the other, naming that villager: "Use Amos's mustard plaster" (`MoveAside(visit, source)`, wire
  `move_aside`, `app/gotobeds_app/engine/counter/aside.py`; the note's `move` field), drawn as "Set one aside" is and on
  its own row. The page offers it only while the shelf holds no unit of the remedy, because then "Set one aside" costs
  nobody anything and the move would cost another promise (design ruling on #828). It re-points the unit and nothing else: no hours,
  no stock, no echo, and the promise left without one is owed again and lapses on its due day like any other. Refused
  `not_owed` (either promise is not open for a counter remedy), `not_same_remedy`, `already_set_aside` (the target holds
  one) and `nothing_set_aside` (the source holds none). A call-back already due this slot passes to the villager who now
  holds it. The route floor (`--floor`) fails any run in which a promise owing a remedy another holds a unit of is offered
  no such move (`app/gotobeds_app/sim/branches/floor.py`).
- **Where the make is for decides what the sheet says it lacks.** The make sheet's needs line follows who the make is for
  (`ForView.cart_next`, `.no_cart`, the wall note's own answers for that promise): with someone chosen, their promise's cart
  line, dated, with the clause when no other cart brings it in time; with the shelf or nobody chosen, the generic source
  ("The carter, Tuesday and Friday afternoons"), since neither promises a day (design ruling on #965).
- **The call-back.** Once a remedy is set aside, the villager calls back at the start of the next front-room slot the
  shopkeeper is awake for (morning or afternoon; never at night): their visit's return scene (`Visit.returns`, a line in
  the shop's voice naming them) comes first in that slot, after the echo on an echo-pair morning (`docs/decisions/principles.md`, "Every choice leaves a mark the player can see or hear", the Density bullet), and "Go on" sees them take it, say what it meant in their own
  words, and go, on the visit's `served` exit. Any beat of theirs that "Go on" passes while a unit is set aside for them
  hands it over in that beat (Bryony still waiting on day four); one the player answers doesn't, and they still call back. The engine places the return (`app/gotobeds_app/engine/counter/aside.py`,
  `app/gotobeds_app/engine/slots.py`), keyed on the field, never on words. It is a beat, so the commission holds the ledger and no
  chapter skip passes it, even when the commission's due day is behind it (it never lapses, so it is open at dawn), and a wait that would pass the slot it calls back in is refused. It costs no hours.
- **What the wall says.** Until the return the wall note says whom the remedy was made for and when they call back
  ("Sleep tea, made for Bryony" over "Bryony calls back for it this afternoon."), the slot taken from the same function
  that places the return (`calls_back`), so the shown fact comes true. The note offers nothing: the return takes it.
  The slot shown is the latest they have it: a scene or visit of theirs that "Go on" passes sooner hands it over then.
- **Lapse.** A commission with a unit set aside by its due day is kept, even when the return falls after it; one with
  nothing set aside lapses as before. The simulator fails a set-aside remedy that lapses or whose return never comes
  (`app/gotobeds_app/sim/collected.py`), and the floor prints how many of its runs met two promises owing one remedy at once (any is a
  failure, above).
- **The squeeze is shown, never refused.** The guarantee stays per promise, so a promise is never refused because
  another leans on the same input; the squeeze is shown instead (design ruling on #965). When another open promise owing
  a remedy with nothing set aside, or owing a forgetting whose bundle binds the herb-bed plant (the burn spends it, #991),
  needs an input of the recipe, and the shop holds and the supply calendar brings fewer
  of it before the later due day than they need between them, but at least one (`app/gotobeds_app/engine/supply/squeeze.py`):
  the case's foot says so before the commit, "Wilf is waiting on camphor too, and only one comes before Tuesday 17
  March." (the first rival in ledger order, "Wilf and others" for several; the count in words, "only two come" past one,
  digits above twelve; the later due day). While it stands, each note's needs line for that input ends with the others:
  "· Wilf needs it too", "· Wilf and Ivy need it too", "· Wilf and two others need it too"
  (`LedgerView.squeeze`). A unit bought from today's cart is already held, not coming. When the unit went into another
  promise's make, the End sheet's cart line for the one that lapsed says so (docs/decisions/trade.md, "The cart's lots
  turn in a fixed order"). Amos's chilblains are pinned to day 4 and Ivy's to day 5 (a pool entry's `day`: the first
  morning seat that day, never drawn on another day in its pinned season), so every game meets this squeeze in its first week over the one lump of
  camphor the day-5 cart brings, rather than when chance first sends two such asks (design ruling on #1079). Another
  season may still draw the pinned complaint as an ordinary visit, and it comes as a return. A pinned visit says no news
  line on how the villager's first case of the season went: that line waits for their next ordinary visit.
- **The guided First.** Day one's hand-over is Bryony's call-back: the make sheet asks who the sleep tea is for with
  Bryony chosen, the guide keeps it so, and she calls back in the afternoon.
- **A scene may collect through the same hand-over.** A scene's `collects` names a counter remedy its cast comes for: seen
  with one held, it is taken from stock by `give`, the function a call-back hand-over runs, and the scene's result is
  `"handed"` after its `"seen"`; with none held it takes nothing and stays `"seen"`, so its lines must read true without
  the jar. Nan's day-33 scenes collect her linctus (#1100); an epilogue that asks whether she had it keys on `"handed"`,
  never on `made`, since a forgetting blanks that. Load checks: `collects` names a remedy that exists, in a scene whose
  cast holds someone who comes for it.
  Only a scene that reaches the counter collects: ending the slot passes the beats behind the first unreached, so a
  collecting scene behind another beat is `"seen"` and takes nothing, so the jar stays on the shelf (#1152). The End preview
  lists the jar in `takes` (`Ahead.collects`), so the sheet says "collects the linctus and leaves" for the beat at the
  counter.
- `HandOver` stays an engine command for the logs that hold it; the page never sends it. A log from before the
  call-back hands over with nothing set aside and the counter empty: the villager's return scene takes the counter and is
  played by that hand-over, so such a save replays to the same results.

- **Rejected:** a Hand over button (no choice behind it).
- **Rejected:** a move offered from the holder's note, or on the make sheet: the choice is made where the shortage is
  seen, on the note of the promise that lacks a unit.
- **Rejected:** a call-back for a jar already on the shelf (an errand with no reason reads as the game stalling).
- **Rejected:** the button summoning the villager at once (an instant summoning; the timing has to be believable).
- **Rejected:** the earliest-due promise taking a contested jar automatically (it decides the squeeze for the player).

## A line plays once per showing

A scene or visit shows its lines once each time it comes to the counter, and the page keeps its place in them while the
same beat stays there: a make at the mortar, a page closed or any command that says nothing new redraws the counter
without reading the lines again (owner, on #346, after the sleep tea label played twice on day one). No line id is shown
twice in one day unless its scene carries `repeatable`, a field in the content. The simulator fails any steered run
that does, checking the lines each beat brings as it comes to the counter. Lines that ride in on later days are across
days, and unaffected.

An opening line of a visit may carry a `when` (`{"line": <id>, "when": <as a scene's>}` in place of the bare id): it is said
only while that holds, each entry decided on its own, in data order (#797), as a scene's `when` decides the scene. The same
parser, evaluator and content checks read it (`engine/counter/news.py`, `content/openings/checks.py`). The `when` is read each
time the counter is drawn, so it should key on state the visit does not itself change.

A diagnosis visit's request line may carry a `when` the same way, from its third line on (#1096): the first two are the ask
and the signs, which a return says in other words and whose first names the case family. Request lines carry the grid's
clues, so a gated request line needs a sibling in the same request gated on the same beat, or the same ring's state
(`engine.RING_STATES`, #1088), for exactly the other states that beat or ring can stand in, with the same `points_at`; the content check `unpaired_request_when`
(`content/openings/requests.py`) refuses one without, and every path through a visit then reads the same grid. Maud's
ankles on day 275 are the first: better by the angelica if the dropsy visit gave it, by her feet up otherwise.

## A beat at the counter stays until it goes

A beat whose `when` does not hold is passed over and can still come later in the slot, until a beat after it goes. So
something the player does while one beat is at the counter can make an earlier one come: a command that moves a
patron's trust, say, can bring a visit of theirs that waits on it.
The beat at the counter stays there, and the beats the command brought come right after it, ahead of the rest of the
slot (`State.next_up`, `app/gotobeds_app/engine/counter/order.py`). Before this the earlier beat took the counter's place and the report
came round again once it went (#352). A visit whose price is still being asked stays too, though picking it made its own
`when` stop holding (a second chance reads the standing its own pick writes): the beat waiting behind it comes once the
price is answered, never in its place (#615). When the same command also lets the beat at the counter go, the beats it brought
come next. So a beat that a command brings
is never lost: it comes next, after the beat at the counter if that stays. A beat passed over that is still not ready
when a later beat goes stays behind for the rest of the slot.
Every command ends in one function (`followed`, `app/gotobeds_app/engine/counter/let_go.py`): grimoire written, ending fixed, then the beats
the command brought held for next. Ending a slot lets each beat go by the same step as `Next()`, so it lets go exactly the
beats a run of `Next()` would, and the sheet previews that step (#462), saying the beats it passes unseen once for the
slot, from each one's cast and whether any has none ("There's more to this morning with Hob and Ivy", "...in the shop",
"...with Hob, and something in the shop", "tonight" at night), never one line per beat (#961); a beat that waits on the entry the beat before
it writes comes in the same `Next()` (#471). The beats after the first go unreached and write nothing, yet which of them
comes is read as that run reads it, with the once-limited line each would have said on reaching the counter counted
(`going`, `app/gotobeds_app/engine/counter/let_go.py`): when Hob's years line would have been said, Bryony's remark on
the same morning stays away, as it does under `Next()`, and is kept for a later visit of hers.

Every sentence that names the slot the player is in says it through one phrase keyed on the slot's id (`slotPhrase`,
`app/client/src/counter/facts.ts`): "this morning", "this afternoon", "tonight". The End preview's unseen line, a stood-down
Make's name ("the shop is shut tonight"), a wait's landing and a villager's call-back time all read it, so no template
builds "this night" from the slot's label (#989). The week strip lays out three days to a row in a column under 16em, where
four cannot hold the unmet inspector's "Inspector" (#981).

- **Rejected:** recording the beat at the counter as seen once something displaces it. That fixes scenes only. A
  displaced visit would have to go unasked, so a trade or ask visit would be lost to the order the player did things in.
- **Rejected:** putting every beat passed over behind the player once another reaches the counter. That would lose a
  visit brought on by what the player did at the counter, which the reach rulings (#307, #313) keep open until it comes.

## Declining is a verb on every offer

More work is asked for than there are nights (the design doc, "Commissions": "New requests are offers you can turn
down, never forced jobs"). An offer is a visit that asks for work: a diagnosis visit with a due day, or an ask visit whose picks owe work (an ask
that only makes up an everyday bottle is a customer's errand, let go with `next`: `docs/decisions/workings.md`, "Every
working has an everyday form at the counter"). Nor is an ask whose picks each conclude it as chosen, marked `concludes`
and owing nothing (Lettice's two cups: giving them back is one of its picks, so a "Turn it down" beside it would offer the
same answer twice, `docs/decisions/principles.md`, "Every option works as worded, and none is offered twice").
Turning one down (`Decline`) is allowed, at the counter or from its note on the ledger, until work for it is
promised, except while a guided First's visit is at the counter (below). It costs no hours and moves no trust, and it records `"declined"` as the visit's result. Letting a visitor go
is not declining: a commission let go stays on the ledger until its due day, and it holds the chapter skip while it
does, so declining is how the player clears an offer not yet promised, and "Let it go" (below) work that is.

The counter offers the two ways of letting a diagnosis go in plain, different words, under the choice that takes it up.
The first choice on a diagnosis visit is "Look into it", which opens the case; then "Keep it for later" (`next`: the
commission stays on the wall until its due day) and "Turn it down" (`Decline`), both quiet. "Turn it down" is the one
label for declining, at the counter and on a wall note, where it is quiet. On
a guided First the counter offers only "Look into it", lit, and the API says so (`declinable` and `deferrable` false,
keyed on the visit's `guided` field), and the engine refuses a decline there as well as keeping it for later,
ending the slot and waiting, with `guided_open` (`docs/decisions/teaching.md`, "The server refuses what the page never
offers on a guided First"). The page draws what the API offers, as it does for a guided step in a minigame.

Advancing is one word in one place, and a decision never shares it. "Go on" sits in the slip's foot and is the only
way to read on: through the lines, and, at the last line of a scene that holds no decision, out of the scene (`next`).
"Continue" is for the title screen alone. One exception: an ending's big act is named on that same button. The act's
line carries an `act` field holding the words, and the card before it shows them in place of "Go on" (Set the lamp in the
window, Seal the bottle, Drink); the button sends what "Go on" sends, costs nothing and can't be refused, so it is still
not a decision (owner, 2026-12-18), and no scene opens on an act line, so its button always has a card to sit on. Decisions sit in the choices row, and while a beat waits on one no plain
advance button shows. Every option says what it does: when a visitor is owed a remedy with nothing set aside, the API's
`owing` names it, and the row offers "Let Bryony go without it" quiet while the shelf holds one (its wall note sets one
aside) or on the day the promise falls due (`owing.last_chance`: with nothing set aside by tonight it lapses, so the
visit is the last of theirs that could be for it, and "not ready" would be false comfort), or, when none is made and the
promise has days left, "Say the sleep tea is not ready". With one set aside for them there is no decision: "Go
on" sees them take it. A want that lets a named person go without it (Nan's linctus) words its wall note's button the
same way, from the one client function (`letGoWithout`), with the name from the want's `who`. A stop that can still be asked for something (the counter view's `ask_open`: a forage sourcing comes now and `source` would take it) is a decision too: the row offers "Let Bryony go" and no "Go on", which comes back once it is asked or nothing can pay for it. A scene never offers a wait: the wait for an
arrival comes on the settled counter once the visitor has gone (`docs/decisions/days.md, "A slot with nothing more in it closes on a vignette, and the odd one is off"`).

Declining costs a small named echo (the design doc, "Taken from Ostmere": "A decline gets a small named echo"). The
echo is a beat whose `when` is that offer standing `"declined"` and nothing else, placed after the last day the offer
could still be turned down, so it always comes once it has been. A line in it refers back to the refusal. The content
loader refuses an offer with a played day after its due day and no such echo. An offer with no played day after it
leaves its decline to the endings, as terms do when no visit follows. Wherever a `when` names the not-done branch of an
offer (`"none"`, or `"left"` on an ask), it names `"declined"` beside it: turning Lettice's dream down sends her back
with the coat she never confessed about. An echo of a lapse is the exception: it names `"left"` and `"none"` only, so
a turn-down brings its own echo and not that one as well (`docs/decisions/principles.md`, "Every choice leaves a mark
the player can see or hear").

An ask let go unanswered is echoed like one turned down (#1093): Hob's Moss (`echo_hob_moss_left`), his forgetting (`echo_hob_forget_left`) and Ivy's forgetting (`echo_ivy_forget_left`) each have a scene on the day their declined echo stands, keyed on `"left"`. Where Hob was never brought to ask about Moss (Wat's offer declined, let go, never answered, or never made because Wat was not brought close by day 149), `echo_hob_moss_unasked` has him say she is gone; it names those states of Wat's offer as well as `hob_moss` standing `"unmet"`, since the branch check steers each condition it does not aim at to its first listed state. The branch check reaches Wat's offer unmet by holding his trust short on its day.

A `when` has no negation, so a base that steps aside for its variants names them in order (#1109): a scene's `"variants": [scene ids]`, an opening or request line's `{"line", "variants": [{"line", "when"}]}`. Each member of the group comes only while its own `when` holds and no earlier member's does, the base last: the rule the close's groups already keep (`engine/endings/close.py`, `_first`), now in `engine/passing/beat_state.py` `comes` and the opening and request pickers (`engine/counter/news.py`). No save field records it. A base reads its own `when` with each beat its variants key narrowed to the states none of them names (`content/variants/reads.py`), and every check asking which states a scene reads asks that (`engine.read_when`). A condition the base and every variant carry with exactly the same states is shared, not stepped aside for: `reads` keeps it as the base wrote it (cut to the states the beat can stand in) and `base_steps_aside_by_hand` ignores it (#1137); a partial overlap is still a step-aside and still refused. The branch check gives a base one "otherwise" run (`sim/branches/steering/otherwise.py`) in place of a run per state. `content/variants/checks.py` holds the group's shape, and refuses a base whose variants leave it no state to read (`base_never_comes`): it would never play. A problem on a variant line names where it was written, `request[j].variants[k]` (`content/variants/paths.py`). Bases written before the field step aside by hand: they key on each variant standing `"unmet"` or list the other states, and `tests/content/regulars/test_stepping_aside.py` holds that exactly one of each such group plays in every state its beats can stand in, until each converts. Only the conversions that change no behaviour went first: nine scene bases and five opening lines (Lettice's price line once in each of her two cups openings), each proven by its old per-state runs giving byte-identical transcripts, and, where its hand list left a state out, a probe showing that state does not come. Thirty-nine bases still step aside by hand, each held in `content/variants/hand_listed.json` (a new one, or a row whose base no longer is one, fails `tests/content_contract/checks/variants/test_hand_lists.py`, so the list only shrinks): eleven the ruling below keeps silent (`kept_silent`), eleven in the close, riding and news lines where the field cannot reach (`inexpressible`), and seventeen slot scenes the field could express that wait for a conversion or a reachability ruling (`unreached`). Tom's Lady Day passing (`tom_lady_day`) steps aside for his two coughing scenes this way. Tom's pool entries that waited on it seen also take it unmet (design ruling on #1090: the cough routes leave it unmet), except his stiff-door news, which leans on the passing and keeps `seen`.

`unmet` means the ask never happened, so no reaction is owed (design ruling on #1109). A base that speaks to the ask (a lapse, "what you gave me", a story the player never heard) stays silent there, and a base whose line is a plain world fact plays there. Silent by ruling, and held so by `test_stepping_aside.py` (`KEPT_SILENT`): the coat burning after a coat that was never held, the almswoman, Kit's plate, Gran buried, and the lapsed-promise echoes of Wilf, Tom, Ivy and Amos, and Abner's dropsy echo, each with that ask unmet; Hob's drove-gate line while the moss is still owed (it tells a man still waiting on the calling-back that nothing is left to get out); and Bryony's late call-off with the second wedding visit unmet, where her first call-off, with the same lines, already plays on that path (a steered run: cough route `bryony_to_gran`, `bryony_called_it_off` seen, the late one would say it twice). Playing there now: Maud's unchanged fate in Something new (`new_maud_same`) with the water unmet; Kit kept, still nine, in the broker, honest and spread endings with his cough unmet; Josiah's sedge basin (`josiah_news_sedge_basin`) with his cough open or owed, no other line keying that beat holding in harvest. Spread thin's narration-only Maud line for the water never asked (`spread_maud_same_unmet`) was dropped in #1089: the water is asked whenever Maud's years stand where that line needs them, so it could never play.

Gran's death after a refused keeping is echoed (design ruling on #1025): `echo_gran_refused`, keyed on `bryony_keep_gran` standing `"declined"` or `"left"`, plays on the funeral day after the cottage echo's "Bryony comes in still dressed in black": a castless line (Bryony does not mention the morning, and neither do you), then Bryony's (Gran never knew she asked). A promise that lapsed has its own line, one per promise, read from `lapsed` (#1085; "A promise that lapsed is read from what was promised", below): `echo_gran_lapsed` when Bryony asked and `echo_gran_lapsed_offered` when the shop offered, each Bryony saying plainly that you said yes and it wasn't done, with no castless line before it (she does mention it) and no second "dressed in black". Where the cottage was kept, her word at the funeral (`bryony_after_funeral`) follows and says Gran was buried, so those two lines end on the undone promise; on every other cottage ending nothing else says it, so `echo_gran_lapsed_buried` and `echo_gran_lapsed_offered_buried` add that Gran is buried (design ruling on #1085). The castless line stays on the refusal, where she truly doesn't mention the ask. A keeping never reached stands `"unmet"`, not `"none"`, and has neither echo. The lines blame nobody, which means no accusation: a refusal line says nothing about the asking, and a lapse line states plainly that the shop said yes and it wasn't done, which is a fact, not blame.

- **Rejected:** a trust cost for declining. The design doc asks for an echo, and a decline that hurt trust would push
  the player to take every job, which is the opposite of "the real decision is which to accept".
- **Rejected:** an echo field on the visit naming its line. A `when` on the result is the existing way a later beat
  keys on what happened, and the sim already steers a run into each state a `when` names.

Bryony kept at seventeen (`bryony_asks_seventeen` standing `bryony_kept`) never crosses the step, and nothing kept heals (the story bible's magic rules, the step; #1226). Her June basket in the two kept answers (`bryony_seventeen_sundew`, `bryony_seventeen_nothing`) is held out over the sill (`bryony_june_basket_kept`; the plain line stays for the three answers where she is not kept), and each echo that has her come in with healed or scarred hands or wrists has a kept variant of one shop line in its place (`echo_bryony_reeds_left_kept`, `echo_bryony_reeds_salved_kept`, `echo_bryony_fen_left_kept`, `echo_bryony_fen_salved_kept`, each a scene variant of the plain one), the cuts and scratches unchanged whether or not the salve was traded. Her arrival at Wat's cough says she stops at the step (`echo_wat_kit_cough_kept`). Her keeping never ends in the year (its ring falls due a year after day 120 and is not released), so no state leaves a kept variant owing a plain one; each kept echo is in its plain one's `variants`, which holds that exactly one of each pair comes in every state (`app/tests/content/regulars/test_variants_rule.py`). A scene carries `outside` when its cast stay outside the shop for the whole scene, and `tests/content_contract/checks/kept/` reads that field, the cast, the `when` and the days (never a word of text): a scene or visit of a kept person placed after the beat that keeps them, whose `when` lets that beat stand kept, is `outside` or held by id in `kept_inside.json`, which only shrinks and is empty (#1252). A visit carries `outside` too: her two trades (`bryony_reed_cuts`, `bryony_fen_edge`) open with her stopping by, and only the exit puts her inside, so the exit says you shut the door, with the door cue on exactly those words. The check passes over what her keeping can never reach: a scene keyed on an ending the `KEPT` row's `closes` names (Nine nights and Led home, which need her way finished, and only a scene for a Bryony who never asked finishes it; a test reads that back from the content, never a copied list), and a scene whose `when` needs her never to have asked, which the visit that keeps her rules out and `asked` never undoes. A scene that brings her in plainly (the weekly basket, the door at Sent home, the Lady Day basket, the October stop, the Boots that fit kit scenes) says she is at the step, and Boots that fit's years scene has a kept variant (`boots_years_kept`). The check sees the cast and the visit's villager only: a castless line that brings her in is not in it. The echo check (`check_echoes`) reads a scene's own `when`, not its read one, so a base that steps aside for a kept variant still counts as the echo of the turned-down offer.

## Open work can be let go now

A commission with work promised on it can be let go from its wall note, and a lapsed calling that stays from its night
slip (`LetItGo`, `app/gotobeds_app/engine/counter/lapsing/let_it_go.py`). It settles as its lapse would, only sooner: the same
`"none"` result and the same trust cost, a promise broken for work promised and nothing for a stay, whose lapse already
paid. An ordinary customer's promise let go records `"let_go"` instead, so its echo can tell it from a lapse (see "An
ordinary customer let down is echoed"). A stay is ended with it, so the object goes back and the late call is not offered. The button reads "Let <first name> go
without it", the name from the note's owed-person field, because a bare "Let it go" read as "do it" in play and collides with letting go as
the story's own act (#993); on the ledger it takes its own row under the note's lines. On a lapsed calling's night slip the
same command reads "Send <object> back to <first name>" ("Send the mare's browband back to Wat"), the object from the staying reply's
`left_with_you` field with its article (`CallWorkView.left_with_you`): what the patron left with the shop, not what the calling
calls back, since the shop never holds Moss (`let_it_go_slip` in the client's vocabulary). A reply with `stays_until` must carry it. It asks first, and the
confirm says the cost, and, for a first offer whose second offer follows only an unmet or left first, that the patron
will not offer it again. There is no new outcome: a stay let go is recorded in `State.let_go`, which the listing reads
(`app/gotobeds_app/engine/back_room/call.py`, `end_stay`). A commission whose remedy is set aside never
lapses, so it is refused. A commission not yet promised is turned down instead, which keeps its echo. It exists so a player who will not do the
work is not held to it night by night until its date.

## An ordinary customer let down is echoed

An ordinary customer who goes without their remedy is noticed later, by a line on a later morning (design ruling on
#1004, #1022, #1024). Three endings count, each written to `State.let_down` with the day its echo counts from: turned away
at the counter (`"left"`, the visit's day), a promise let go (`"let_go"`) or lapsed (`"none"`), both from the due day. A
let-go on a commission that already lapsed writes nothing, so the lapse keeps its own echo. The echoes are castless riding
scenes, one condition shape for all of them: `{"pool": "<villager>", "is": [<results>]}`, read as "this villager's latest
ending of this result is due today" (`app/gotobeds_app/engine/counter/lapsing/pool_echo.py`).

- **When.** On the first played day after the ending's day that is not quiet, never before day 3: a day-one refusal echoes
  on the first played day from 3, so days 1 and 2 play as before.
- **How often, decided in code** (`customers.json`, `echoes`, data the tuning pass adjusts): at most one pool echo a
  played day (`per_day`); at most one of each kind per villager a season (`per_season`); each villager's lines of one
  kind are said in turn, once each, then that kind is silent for the save.
- **The newest ending with a line left.** The latest due ending is read only while one of its villager's scenes for that
  result is yet to show; otherwise the next due ending with one is read instead, so a newer ending whose lines are all said
  never hides an older one that still has its own (#1112: Amos turned away on day 184 and a promise of his lapsing on 185
  left the first unplayed). A villager with nothing left to say reads quiet.
- **Held, bounded.** An echo that finds its day full waits for the next played day with room, at most `hold` (3) played
  days past its first; then it is dropped, and the command route logs `pool_echo.dropped` with ids and counts.
- **Held off an echo pair that reads its visit** (design ruling on #1080). An echo-pair day whose echo scenes read a
  visit through a `beat` condition is not in that visit's window, as a quiet day is not, so its echoes never contradict
  the pair: day 12's pair reads Amos's and Ivy's chilblains visits, and their echoes wait past it. The window keeps its
  `hold` + 1 played days, then drops as above; the command route logs `pool_echo.held` with the visit, the result and
  the day (`held`, `held_off` in `pool_echo.py`).
- **An echo waits out a day its villager comes** (design ruling on #1206). A pool echo does not ride on a played day when
  its villager is at the counter, morning or afternoon, for a pool visit or a placed beat of theirs (`rides` in
  `riding.py`, the same reading that sends a regular's sign): the next card would otherwise tell how an earlier visit
  ended just after they left thanked, or from a sickbed. A placed beat whose `when` does not hold is no visit of theirs, so
  it holds nothing off. That day stays in the echo's window, counts against the `hold` and is not `held_off`, and a
  protected echo, which has no end to its window, still comes on the first day its villager does not. Measured over
  many seeds, the dropped echoes did not rise. Who comes can change as a day goes on, so the answer was read at every step of
  many played mornings; it never changed. The first-case line (#1087) stays as it is: while an echo waits, the villager's
  first-case line is held too.
- **Counted when shown.** Echoes ride after the morning's beats. One that never reaches the counter because the slot
  ended is as if it never came: not said, not counted, still due, and not listed in the end-of-slot preview.
- **Who has them.** A content check (`no_echo`, `app/gotobeds_app/content/customers/echoes.py`) wants a decline echo for
  every villager with a pool visit, and let-go and lapse echoes for every villager with an owed pool visit, read from the
  fields: Cobb has no pool visit and Nan no owed one, so neither has the kinds they cannot reach. Nan's decline echoes
  also need her alive, by field.
- **Lines stay true when late.** An echo can show days after the ending, so its line makes no claim about how long ago
  it was ("this week", "the morning after" and spans of days were reworded by design).
- **Rejected:** a scene per visit and result (48 scenes per token); one shape keyed on the villager covers every visit.

## A lapsed promise keeps its note, marked

A lapsed promise used to leave the wall as a kept one does, and a player who had broken one believed she had kept it (#1269).
An ordinary customer's promise that lapsed keeps a note on the wall through the first played day after its due day
(`StateView.lapsed`). It says the promise was broken, who came back for what, and that there was none; its remedy is struck out and its edge
dashed, so the difference never rests on colour alone. It offers no action, is not on the ledger and holds no day. A
promise let go was the player's own choice and leaves none, and neither does a kept one. It is read from `State.let_down` and what was promised
(`app/gotobeds_app/engine/counter/lapsing/lapsed_note.py`), so nothing new is saved.

## A serious case let down is echoed by its ailment

Some cases worsen untreated: a cut gone bad, a cold gone to the chest, an abscess, dropsy (design ruling on #1086). Their
echo says what happened next, so it is keyed on the ailment, never left to the "mending on its own" lines.

- **Fields.** `serious: true` on the case in `cases.json` (twelve cases); the ailment is the id of the condition the
  case's truth leaves standing (`festered`, `chest_fever`, `abscess`, `dropsy`), shared by its seasonal copies. A
  serious case is one a pool visit comes with (`not_pool` otherwise). `harms: true` on a reply
  (`on_outcome.<outcome>.harms`), never beside `"real_problem"`: foxglove for Ivy's standing ankles, which is right for
  Amos's dropsy. Ague and the tight chest are not serious: untreated, they recur rather than worsen.
- **Two more endings.** A serious pool visit served a reply that does not meet the real problem (giving what was asked
  for counts) is let down as `"missed"`; a pool visit served a `harms` reply as `"harmed"`, serious or not. Both count
  from the visit's day. No serious visit can be owed, so a serious case ends only `left` or `missed`.
- **Keyed on the ailment.** A `pool` condition with `ailment` matches only serious endings of that ailment; one without
  matches ordinary endings only, so a generic line never plays after a serious case.
- **Protected echoes.** An ending's echo is protected when its case is `serious` or its outcome carries `harms` (design
  ruling): one rule keyed on those two fields, never on the case's class, and no separate path for harm. A protected
  echo has its own count, one of a kind per villager, ailment and result, kept against the season of the visit, so an
  ordinary turn-away earlier in the season cannot swallow it and one due in the next season still plays. It is never
  dropped after `hold`. In the one-a-day slot it goes first while a scene of it is yet to show; an ordinary one due
  that day waits under its normal hold (`app/gotobeds_app/engine/counter/lapsing/pool_echo.py`). A protected ending with no scene
  left to show reads as quiet and blocks nothing, so content with no lines placed yet leaves the ordinary echoes as they were.
- **Who has them.** A content check (`app/gotobeds_app/content/customers/serious.py`) wants, for every villager and
  ailment among the serious pool visits, an echo naming `left` and one naming `missed`, and a `harmed` echo for every
  villager with a `harms` reply. All are placed, so the held list, `serious_held.json`, is empty and stays
  empty: a gap is red, and so is an entry that has its echo.
- **Rejected:** echo scenes per visit (Wilf's thumb aside, which gets beat-keyed siblings of its own); a permanent loss,
  a death or a new person in a line: worse stays temporary and local (swelling, a sling, the smith's pliers).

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
(`app/gotobeds_app/api/views/said.py`, `said_lines`), and after every hand-over, because a villager handed a remedy has come in for
it: their return scene, or any beat of theirs, ends on the visit's `served` exit as it goes (`app/gotobeds_app/api/views/exits.py`). A visit whose villager stays on into a scene (Wilf,
traded with, watching you find the salt jar empty) has no exit for that ending; the scene carries it in its own
`leaves`, said as the scene leaves the counter, by `next` or by the wait it offers. A scene with no exit of its own, let go
while its villager's commission falls due today with nothing set aside (`owing.last_chance`), ends on that commission's `left`
exit ("I'll manage," Tom says, to the doorframe), never in silence (`_last_chance_exit`, `exits.py`; design ruling on #965).
Every commission that can be owed a remedy has one, held by `missing_own_exit`.

Every named villager (a patron or a regular) has an exit of their own for every ending their visit can reach, in their
own manner. Let go or turned down, they say a last word in their own voice, quoted inside the exit line, because
nothing else is said on those endings. Work owed or promised names its day through the `due` fill, as the shared exits
do. A visit with no exit of its own for an ending says one of the shared exits for it
(`app/gotobeds_app/content/data/counter/exits.json`), in the shop's voice: the fallback for anyone else who comes to the counter. Its
spans name the visitor and the day the work is promised by from fields (a span's `fills`: the
name the villager is called (`called_name`: their `called` when villagers.json sets one, as it does for Cobb ("Mr Cobb", which the shop says in its own voice), else the first word of `name`; every fill that names a villager reads it; the person view sends it as `called`, and the page says that field wherever it names someone short, never cutting the full `name` itself, which a client gate holds), and the commission's due day from the same calendar function the ledger shows it by), never
written into the line. Each ending has two or three shared exits and the visit's place in the content picks one, so
neighbouring visits differ and the same visit always says the same one. The content check holds the rule
(`app/gotobeds_app/content/exits/checks.py`): every ending but a trade has a shared exit, a visit's own exits are for endings it can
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

The exit is read in the room the visitor leaves. When a command ends a slot with someone there (End, or a wait), the server
has already moved on, but the page keeps drawing the old room (its date, light and face) until the exit's last line is
read: the lines the server marks `in_ended_slot` are shown there, every control but the slip's "Go on" and Menu is
stood down (and stops glowing), and Go on brings the night into the slot play landed in. With nothing marked the night
falls at once. What is said of the days that passed is the shop's and draws no face, whoever was there before (#1198). A reload while the exit is waiting opens the new room and reads the exit there first; a reload after it was
read says nothing again (`app/client/src/counter/time/leaving.ts`).

One command at a time, until the night has landed. The page takes no second command while one is on its way, nor from the
moment it came back until the night over the counter has drawn the new slot, so a second press of End cannot end the slot
after the one the player saw. End asks its preview once at a time and drops the answer if the counter changed meanwhile
(#1209). A sheet (End, Let it go) sends its command with the log length it was drawn for, so the server refuses it if the
log has moved; the page then redraws from the server's state and nothing is ended. A tap or key during the night only
ends the night (`app/client/src/counter/time/nightfall.ts`).

- **Rejected:** a separate exit for every outcome. Outcomes that end the same way (served, whatever was served) share
  one: a visit is seen once, on one path, so its exit is never read twice.
- **Rejected:** a single shared exit per ending. Said for every visit without its own, it came round a dozen times a
  year; two or three per ending, picked by the visit, keep any one to a handful.
- **Rejected:** the page drawing the visitor leave on its own. The page decides nothing; what is said is the server's.

## A case shows the evidence it asks about

A case is worked at the counter, where the back room is shut in the morning, so a feature whose only evidence hangs on
the back-room wall would be a yes or no with nothing to read it from. Wat's "The knot's tight" asked about Kit's ring
and showed nothing of it (#581). A feature whose evidence is a ring carries a `ring` field naming it
(`content/data/cases.json`, a feature's `ring`); a name that is not a ring in content fails the load
(`unknown_id` at `cases.<case id>.features[i].ring`). The case view (`GET /api/saves/{save_id}/cases/{case_id}`) sends
that ring as the wall's own `RingView`, and the page draws it inline under the feature with the wall's drawing, with
no renewal: it is read-only. A ring not yet on the wall (a visit's `hangs` hangs it as the visit leaves) is shown as that
visit would hang it today, tight until its due day; one already hanging is shown as it hangs, slack when it is.

Only a ring is shown. A feature whose evidence is told at the counter (every other story case's, and every ordinary
customer's) stays a line the visitor says, pointed at by a span.

- **Rejected:** a second ring drawing for the case view. The wall's drawing already says tight or slack and the due day.
- **Rejected:** showing the renewal on the case. Renewing is night work in the back room; offering it at the counter
  would be a second place for one action.
- **Rejected:** the page choosing which ring a feature means from its words. The field is authored where the case is.

## A row can be answered from the book

Reading a counter case is the same shape all year, and by green the regulars' cases are almost all returns (playtest
4: "quick, pleasant logic snacks at first and like chores by April"). Green adds one new kind of row: one whose evidence
is what the shopkeeper wrote the last time this trouble came in (design ruling on #770). A feature naming a case family
carries a `family` field beside `ring` (`content/data/cases.json`), the line that family's visits open on, and the case
view (`GET /api/saves/{save_id}/cases/{case_id}`) sends that family's grimoire record written last on the save that was
seen to (a remedy given, not lapsed, let go or turned away), else the one written last, as the villager's page shows it:
what was asked, the day, and what it came to. A refusal or a let-go after a served visit leaves the served visit's
evidence on the chart, while the page lists both ("Not seen to.", "Had to let it go."; design ruling on #1004).

Such a row is evidence only, a pointer and not a column (design ruling on #787): it has no marks and no cells. No
condition's `has` and no truth names it (the case format refuses either, `unknown_id`), marking it is refused
(`not_markable`), and the solver and the grid gate read the case from the markable rows alone
(`app/gotobeds_app/minigames/diagnosis/`, `Case.marked`; `app/gotobeds_app/content/customers/grids.py`). The page
draws it as a panel under the grid, its name and then the record; while nothing of the family is written yet it says
so. The player uses the record to mark the real rows. That record can read "Not seen to", can name only what the
player named last time, or can be missing (a customer let go by ending the slot writes none), so a case must be
readable without it, which having no truth guarantees.
Cases are shared between villagers, so a case carrying the row is asked only by the family it names
(`wrong_family`, and `unknown_id` for a line no request opens on: `app/gotobeds_app/content/customers/family_rows.py`):
the record under it is always the asker's own.

Amos teaches it: he keeps his aches in a ledger, with the dates (`docs/story/village/amos.md`). His three green aches
(the knee, the shoulders, the wrist) each have a case of his own, `amos_ache_<ache>_green`, whose third row, "They've
brought it to you before", names his family in place of the shared tables' "It comes back every year", and his third line
says his ledger has the dates and that he won't guess whether he brought it before: the shopkeeper's book will say.
Only Amos's cases carry it, so the first time a
player meets the row it is always his. Harvest keeps the shared tables, where "It comes back every year" tells stiffness
from lumbago and so cannot become a record row.

- **Rejected:** a placed teaching visit. Its family would be new, so it would have no record to show; his three green
  aches each have a thaw visit before them (all 170 runs measured on #770's fit pass).
- **Rejected:** a markable row whose cells are all Either (the first build). It narrows nothing, and teaches that marks
  can be noise.
- **Rejected:** a row whose cells depend on the patron's history. The cells are the grimoire's general knowledge, the
  same on every villager's table; history is shown, never encoded in `has`.
- **Rejected:** the row on every regular's green aches. Each would need a case of its own per villager; the playtest
  that re-measures the chore feeling decides whether it spreads.

## A choice shows what each way costs

Letting a ring give way and releasing it are two ways to the same end, and only the second spends anything: a night, the
next morning's customers and a promise to keep. Mother Sedge's case is the one that offers both (`wat_sedge_rings`), and its
buttons said nothing of that (#645). A diagnosis reply that concludes at once and leaves a ring to give way by its own date
carries `lapses`, the ring (`content/data/visits.json`; it must be a ring the visit hangs that has a date, `lapses_not_hung`
at `visits[i].on_outcome.<k>.lapses`). The counter view's `give_way` then says, for each remedy, whether it lapses or releases
and on what day: a lapse is the day the ring gives way as the day begins, a release the last day the releasing may be done
(the commission's). The page words the day under the remedy and does no date arithmetic. `give_way.first` is true until a
visit with such a choice has been served in the save, and the page then says in a line under the remedies what the two cost.

The grid read as "the others are safe": a playtester chose one ring's way and never learned the other two still needed tying
again (#963). So the grid's foot shows every time, before any row is chosen, one line naming each ring the choice is about
whose last renewable night falls in the week strip's week: "Any ring you don't let go still needs tying again: the
ferryman's keeping by Sunday 15 March, the almswoman's keeping by Thursday 19 March, and the miller's girl's keeping by
Thursday 19 March." It says "ring", not "keeping", since a calling back's ring could be in the list. The view's
`give_way.rings` carries each ring's `subject` (the whole phrase, `docs/decisions/workings.md`) and its last renewable night;
the page joins them with "and" before the last ("A by X and B by Y" for two, a comma before the "and" only with three or
more) and none for one, and draws no foot for none (design ruling, #963).

The line says nothing of the endings: that a lapse is what Spread thin reads stays unspoken.

- **Rejected:** a counter of "first time" in the page. The save is the only record that survives a reload, and it is the
  server's to read.
- **Rejected:** the cost on the case view. It would have to find the visit from the case, and the days are the visit's.

## A dilemma leaves two standing, and the page says so

A case is a puzzle with one true condition (`docs/decisions/teaching.md`, "Minigames teach by trying, not by text"), with
one exception the content marks: a dilemma, where two conditions are both true and the reading can only narrow it to a
choice between two right answers. Abner's last visit is one (#762): Maud wants to go on changing, and Abner can't bear to
lose her. A case carries `dilemma: true` (`content/data/cases.json`); the case check then wants exactly two conditions
left standing by the truth, and every other case exactly one (`lone_condition` and `many_conditions`,
`app/gotobeds_app/minigames/diagnosis/solver.py`), and the grid gate holds the visit's said lines to the same count
(`grid_open`). Both standing conditions cure, each with its own remedy and outcome, and neither reply costs trust: on
Abner's case both meet his real problem, so the ending's trust rule cannot punish either honest answer. What differs is
Maud's fate.

The case view carries `dilemma`, and the page says "In this case two answers can both be true." under the reading once
the marks leave two standing on a dilemma case. The field decides, never the
count: an ordinary case read halfway also leaves two. The view never says which two, and the line names none of the
standing pair and claims nothing about the marks, so it stays true when marks set against what was said leave the wrong two
(design rulings on #779 and #794).

- **Rejected:** inferring a dilemma from the truth leaving two standing. A case authored wrong would pass as a dilemma, and
  the check could no longer catch it.
- **Rejected:** sending the two true conditions so the page can match them. That names the answer on the table.
- **Rejected:** a line saying the two standing are both true. Over a wrong pair it is false.

## A person-reading offers two humane responses

In a person-reading (a patron's diagnosis visit, whose answer is about the asker) the grid still narrows to one
condition, and that condition takes two responses that differ in values, not in correctness: telling or sparing,
going with someone or leaving them their privacy, drawing a thing out or naming it. In the owner's words: "I like the
idea of splitting it." The condition's `treats` lists both remedies and its `ends` names both. Both replies are
`real_problem` with the same `trust`, so neither costs trust and neither reads as wrong, and neither opens a second
chance (`engine/passing/stood.py`, `missed`). Each has its own outcome and its own mark in play
(`docs/decisions/principles.md`, "Every choice leaves a mark the player can see or hear").

The second response never strands what reads the first: every name on Ebba's list, every way's piece and every later
visit that the first response leads to reads the second as well, and where a line would be untrue for the second it
has a sibling keyed on it (`app/tests/content/readings/test_two_responses.py`). A second response that releases needs
its own releasing case on the ring, with the first's `frees` and an outcome of its own (`maud_years_warned`, outcome
`maud_grey_warned`), because the result a done release records is its case's outcome, not the reply's
(`engine/back_room/release.py`); the two are alternatives to the content check (`content/unthread_checks.py`,
`alternatives`). The steered simulator serves a reading's first response when it wants the most trust, so a second
response never moves a route (`sim/branches/trust.py`, `_best`).

Not every reading has one. Day 1's guided First keeps its single response, since its only lesson is that the ask isn't
the need. Kit's supper, the stranger at the Bells, Maud's nights and her one day, her dropsy and Josiah's fog cough
keep one each: in each, any other answer withholds the need, repeats the first in other words, or is worse medicine.

- **Rejected:** asking Kit yourself on the step at his growing visit. It takes the one question Wat has to ask his own
  son away from him, so a player would read it as the wrong answer.
- **Rejected:** sharing the plain releasing between the two Maud's-years replies. After the night no `when` could tell
  them apart, so the warned reply could have no mark of its own.

## A promise that lapsed is read from what was promised

A visit that stands `none` was one the player took work from and never did. A scene that answers it has to know which
promise it was, since a visitor cannot thank you for a remedy that was made, or ask after one that was not. So the
reading goes back to the reply, and nothing new is stored: every save already holds it.

- A diagnosis is served once, and only a serve that owes work leaves the visit on the ledger to lapse. The reply is the
  outcome that serve on `State.diagnosed` comes to.
- A diagnosis opened and never served stands `none` with nothing on `State.diagnosed`. It reads as no promise: the
  visitor was never told anything would come.
- An ask visit let go records `left`, so a `none` there is always a pick that owed work. Where several such picks differ
  only in who asked (Gran's asks by Bryony and by someone else, say), the one whose asking `State.asked` holds is the
  promise.
- A `when` on `lapsed` names visits and the outcomes it waits on. It holds when one of those visits broke the promise of
  a listed outcome, and `never` holds while none did.
- A promise that can lapse (a reply that owes work, outside the pool) has a scene that reads its lapse, and that scene is
  an `echo` or has the visit's villager in its `cast`; content that lacks one fails to load (`no_lapse_echo`). Each reply
  that owes work is its own promise and needs its own reader. A scene reads the lapse only when its `when` holds on that
  lapse and not on the same visit let go or turned down (#1085): a lapse is neglect, so a line shared with `left` or
  `declined` reads like a refusal, so a reader that plays only line ids a `left` or `declined` reader of the same visit also
  plays does not count (ids are compared, never text). `lapsed` naming the outcome reads it; a visit standing `none` does for an ask visit,
  never for a diagnosis, which also stands `none` when it was never served: for the check that diagnosis reads as `left`, and
  a never-served reader is written as beat `none` plus `lapsed` `never`. Promises without such a reader yet are held in
  `app/gotobeds_app/content/offers/lapse_held.json`, a list that may only shrink; it is empty since #1085.
- The lapse's own line comes beside the shared one, not in its place. Where a `left`-and-`none` echo already tells what
  happened (Ivy's bare finger, Amos's handbell, the cottage's neighbours), it still plays on the lapse, and the lapse's
  scene follows it in the same slot with the villager's line that you said yes and it wasn't done, in words the shared
  line doesn't use. Lettice's Lady Day echo is the exception: on the lapse her own line says the birthday, so the shared
  one reads `left` only. A diagnosis's `none` echo that fits only the visitor never served (Abner's "Nothing came for
  Maud's ankles", Lettice still sitting up) adds `lapsed` `never`, and the lapse has its own.
- A later beat that reads a `none` stops reading it where the lapse changes what is true: Abner's one-grey-hair
  endings add `lapsed` `never` on his whole release, since its lapse echo has Maud pulling white hairs from her comb, and
  his Lammas visit opens on the promise when her years lapsed (an opening line's `when`), not on "I'm sorry to ask so late".
- A let-go exit promises nothing the content does not bring: Nan's undoing let go ends "I'm not standing on your step a
  second time", since no second ask follows.
