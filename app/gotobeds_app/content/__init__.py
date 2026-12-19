"""Game content as data files, read at load (docs/systems/content.md, "Content loader and checks"). Loading does the I/O; the
engine's pure parsers (`gotobeds_app.engine.content_from_data`, format in `engine/content/__init__.py`) and the
diagnosis case format (`minigames.diagnosis.case_from_data`) build the values, and `check_content` checks them.

- `load_calendar(path=calendar.PATH) -> Calendar`: the calendar file.
- `load_content(data_dir=load.DATA, calendar=None) -> Library`: reads `<kind>.json` (`load.kind_path`: `idle` is `front/idle.json`) for each of `engine.CONTENT_KINDS`
  (a list, or an object for `days`), each of `engine.OPTIONAL_CONTENT_KINDS` whose file is present, `cases.json` (a list of diagnosis cases) and `threadings.json` (a list of ring
  threading cases) from `data_dir`, and checks them against `calendar` (the shipped calendar when None). `Library`
  holds `content`, `cases` (case id to `Case`, read-only), `calendar` and `threadings` (case id to `ring.Case`,
  read-only; empty when a `Library` is built without them), and `world()` gives the engine's `World` of all three (each case wrapped to the engine's `Diagnosis`:
  `diagnosis.py`; `serve` raises `Refused("fizzled")` for a pairing the grimoire does not list; each threading case
  wrapped to its `Keeping`: `keeping.py`; `tie` raises `Refused("slack")` for a ring that does not hold; each threading
  marked `everyday`, listed in `Library.knots`, also as a daylight knot, `RingKnot`). Malformed data raises `engine.ContentFormatError`; data of sound shape that fails a check raises
  `ContentCheckError`, whose `problems` holds every `Problem` found.
- `ring_tables_of(threadings) -> Mapping[str, RingTable]` (`ring_tables.py`): each ring threading case as the page may
  see it: places, charms, subjects, goal and its guided First's steps and closing line; never which verdicts hold or their
  `outcome` ids.
- `tables_of(cases) -> Mapping[str, CaseTable]` (`tables.py`): each case's public table: features, conditions with the
  grimoire's `has` marks, remedies with the conditions they treat, a feature's evidence `ring` when it has one
  (`unknown_id` at `cases.<case id>.features[i].ring` for a ring content does not have), and the case family a feature
  names when its evidence is that family's record (`customers/family_rows.py`). The case's truth and each remedy's `outcome` id are
  never in it.
- `cases_from_data(data) -> dict[str, Case]`: the list of cases by id. Errors are `ContentFormatError`: `bad_type` at
  `cases` when not a list; a case format error at `cases[i].<its where>` (or `cases[i]` when its where is empty) with
  the case format's own reason; `duplicate_id` at `cases[i].id`. A case's optional `serious` (`true` only, else
  `bad_value` at `cases[i].serious`) is read apart by `serious_of(data) -> frozenset[str]` (`cases.py`).
- `threadings_from_data(data) -> dict[str, ring.Case]` (`threadings.py`): the same for ring threading cases, under
  `threadings`, knots included (`knots_of(data)`: the ids marked `everyday`; `check_knots`: a knot hangs no ring and
  records its reply's key). `check_threadings(threadings) -> tuple[Problem, ...]`: `case_fails` at `threadings.<case id>` for each
  case `minigames.ring.check_case` does not pass (which plays its guided First), detail its failure codes.
  `check_rings(content, threadings)`: `unknown_id` at `rings[i].threading` for a ring whose case is not among them; for a
  `calling_back` ring `calling_back_dated` at `rings[i].due` and `calling_back_threaded` at `rings[i].threading` when it
  carries either, `works_calling_back` at a reply's `works` naming it; for any other `missing_threading` when a reply works it or no visit hangs it (a hung ring
  no reply works is only renewed from the wall, and plays no case), and
  `missing_due` for one a visit `hangs` with no `due`, `dated_unhung` for one no visit hangs that carries one (the
  shop's own threading dates it).
  `check_tied_released(content, threadings, unthreadings)` (`rings/tied_released.py`): `released_not_tied` at
  `unthreadings.<case id>` when a ring a commission threads is released from a cord that is not one of its threading's
  holding rings.
  `check_book(content, calendar)` (`book_checks.py`): `unknown_id` at `book.pages[i].villager` for a page naming no villager, `unknown_id` at `book.pages[i].remedy` for a page naming no counter remedy,
  then, when the book has any page, `missing_page` at `villagers[i]` for each villager without one; `missing_backdrop` at `book.opening.lines[i]` for a line of the opening's scene with no `backdrop`, `unknown_id` at `book.opening.news` for a line not in that scene; `after_went` at
  `book.opening.ebba[i].on` for an entry of Ebba's dated after `book.opening.went`, the day she walked out, and
  `not_went_day` at `endings.endings[i].figures[j].day` for an Everyone else ending whose figure does not move on that date.
  The Assessor, in `check_content` after placement: `unknown_id` at `assessor.visits_on` for no calendar event,
  at `assessor.stages[i].scene`, `assessor.call`, `assessor.warning` or `assessor.unmet.until` for no scene, at `assessor.signs[i].from` for no stage and at
  `assessor.signs[i].line` or `assessor.signs[i].instead_of` for no line, at `assessor.stages[i].found.after` for a line its scene lacks and at `assessor.stages[i].found.lines[j]` for no line. A stage's scene and the warning count as placed (`placed_twice` if a day also
  places them).
  Ebba's figure, after the Assessor: its `at_step` counts as placed (`unknown_id` there for no scene); `unknown_id` at
  `figure.passing`, `figure.jar` or `figure.again[i]` for no line.
  Idle, after the figure: `unknown_id` at `idle.vignettes[i].line` for no line and at `idle.vignettes[i].season` for no
  calendar season; `empty_pool` at `idle.<plain|off>.<season>` for a season with no vignette of that kind (a calendar
  with no seasons is checked as season `None`), and at `idle.plain.<season>.day<d>` for the first day of each run, over a
  year from day 1, whose `from_day`/`to_day` windows leave that season's plain pool empty. A vignette's line counts as heard, said in the shop's voice or any villager's.
  The ordinary customers, after idle: as `customers/checks.py` says (`unknown_id`, `not_plain`, `not_a_beat_condition`, `not_placed`, `no_customers`,
  `too_many_customers`, `no_echo`, `no_answer`); a pool visit counts as placed. A serious case: as `customers/serious.py` says (`not_pool`, `unknown_id`).
  `check_achievements(content)` (`grimoire_checks.py`): `unknown_id` at `achievements[i].earned_by.<kind>` for a `way`
  patron whose page has no finishing piece, a `named` patron with no line on Ebba's list (other than `"any"`), a
  `saltcote` other than `"changed"` or with no count, a `working` that is no kind of working, or a `met` no reply meets.
  `check_saltcote(content, calendar, threadings, unthreadings)` (`saltcote/checks.py`): `not_visit_day` at
  `saltcote.day` for a day that is not one of the Assessor's visit days; per child, `unknown_id` at
  `saltcote.children[i].home` for no scene, `home_after_count` there for a home scene placed on or after the count
  day; and for each condition of its `stands`, `unsettled_state` for a condition that is not on a beat, or a state a
  beat leaves again, `unknown_id` at `.beat` for no visit or scene, `unknown_state` for a state that beat can never
  stand in, and `decided_after_count` for a beat unplaced or able to stand open on or after the count day.
  `check_whens(content, threadings)` (`when_checks.py`): first `unannounced_without_when` at `visits[i].unannounced` for
  an unannounced visit with no `when` (hiding an unconditional visit only hides a visitor the calendar should show; only
  an unannounced visit may carry `waits_until`, the last day it waits to come, `unknown_field` otherwise); an
  unannounced visit's `when` is then checked as a scene's. Then per visit and per scene whose `when` names a known beat:
  `unknown_state` at `visits[i].when.is[j]` or `scenes[i].when.is[j]` for a state that beat can never stand in
  (`engine/passing/beat_state.py`: a diagnosis visit `unmet`, `open`, `none`, `owed` when a reply owes work, `let_go`
  when it also stands in the customers pool, `left` when it has no due day and `declined` when it has one; an ask visit `unmet`, `left`, `none`, `owed`, `declined`; a trade `unmet`, `traded`, `left`; a scene
  `unmet`, `seen`; and a diagnosis or ask visit each outcome it can record: a reply's own key, or for a reply owing a
  keeping each `holds` outcome of its ring's threading case). For a visit's `when` also: `unsettled_state` at
  `visits[i].when.is[j]` for a state the beat can stand in but leaves again (`unmet`, `open`, `owed`); `when_too_soon`
  at `visits[i].when` when both beats are on played days and the visit's day is not more than `engine.CERTAIN_DAYS`
  after the last day its beat can stand open (its day plus its `due_in_days`). Together these keep the calendar's
  expected visitors true on every certain day. A `when` on `trust` is checked in the same walk, before any of the
  above: `unknown_id` at `<entry>.when.trust` for no villager, `not_patron` there for a villager whose `role` is not
  `"patron"`; `unknown_state` at `<entry>.when.is[j]` for a band not in `engine.BANDS`; and for a visit,
  `unsettled_state` there for every band unless nothing can move that patron's trust by then (every placed visit
  before it that can has settled more than `engine.CERTAIN_DAYS` before its day; else the calendar could be wrong).
  A `when` on `years` (`returns/years_when.py`): `bad_value` at `<entry>.when.years` for a value but `"spent"` or `"left"`, `unknown_state` for a
  band not in `engine.YEARS_BANDS`, and for a visit `unsettled_state`; an idle vignette's `when` must be on `years` (`not_years`).
  A `when` on `record` (`returns/record_when.py`): `unknown_id` at `<entry>.when.record` for a value but `"counter"` or
  `"cause"`, `unknown_state` for a state that reading does not stand in, and for a visit `unsettled_state`.
  A `when` on `hold` likewise: `unknown_id` at `<entry>.when.hold` for a reading not in `engine.HOLD_BANDS`,
  `unknown_state` at `<entry>.when.is[j]` for a band that reading does not have, and for a visit `unsettled_state` there.
  A `when` on `asked` likewise: `unknown_id` at `<entry>.when.asked` for no villager, `unknown_state` for a state not
  in `engine.ASKED_STATES`, and for a visit `unsettled_state` for each. A `when` on `way` likewise: `unknown_id` at
  `<entry>.when.way` for a patron with no way's page, `unknown_state` for a state not in `engine.WAY_STATES`, and for a
  visit `unsettled_state` for each. A `when` on `ring` likewise: `unknown_id` at `<entry>.when.ring` for no content
  ring, `unknown_state` for a state not in `engine.RING_STATES`, and `unsettled_state` for a visit. A `when` on `lapsed`
  likewise (`lapsed/checks.py`): `unknown_id` at `<entry>.when.lapsed[k]` for no visit, `unknown_state` for a state that
  is neither `"never"` nor the outcome of a reply of those visits that owes work, and `unsettled_state` for a visit. A `when` on `rival_trade` is checked as `offers/rival_trade.py` says, and a `stops_by` scene's `when` as an announced visit's. A `when` on `ending`, and the endings content
  itself (`check_endings`), are checked as `endings/checks.py` says (`act_opens_scene` at `scenes[i].lines[0]`,
  `endings/act_checks.py`), and a close scene keyed on what a keeping
  did, against the later beats that let it go, as `endings/let_go_checks.py` says. A `when` that is a list is checked condition by
  condition, each at `<entry>.when[j]` in place of `<entry>.when`.
  `check_deadlines(content, calendar)` (`deadline_checks.py`): `visit_due_closed` at `visits[i].due_in_days` for a
  placed visit with too few open slots its work needs from its beat's slot through its due day (its played day plus
  `due_in_days`; a night for each night working a reply can owe, its `nights`, when any reply's work is a night's,
  else an afternoon when a reply hands over a remedy a recipe makes from the herb bed's goods, else one slot of any
  kind), and `ring_no_open_night` at `rings[i].due` for a
  ring with a due date and no open night in its slack window (`engine.SLACK_DAYS` from its date) in any of the next few years;
  `detail` is the due day.
  `check_known(content, calendar)` (`known/checks.py`): `owed_before_known` at `visits[i].on_outcome.<k>.hands_over` for
  a placed visit that comes before the day and slot the first recipe making that remedy is known from (its `known_from`,
  or the slot a scene that guides its make is placed in; never for a recipe whose remedy a pool visit can owe, known once
  owed); `detail` is the recipe, when it is known and when the visit comes.
  `check_echoes(content)` (`when_checks.py`): `decline_without_echo` at `visits[i]` for a placed offer (`Visit.is_offer`, not a guided First: that one is never turned down)
  with a played day after the last day it can be turned down (its played day plus `due_in_days`) and no echo placed
  after that day: a visit or scene whose `when` is that offer standing `"declined"` and nothing else.
  `check_asker_echoes(content, threadings, unthreadings, callings, forgettings)` (`offers/asker_echo.py`): `no_asker_echo` at `visits[i].on_outcome.<pick>`
  (detail: the outcome) for each outcome an ask visit records when a pick meets the request and owes night work (`outcomes_of` over that reply) with no
  `echo` scene whose `when` has that visit standing in the outcome, whatever its cast, unless the visit's `reaction`
  maps that outcome to visits or scenes; `no_lapse_echo` at `visits[i].on_outcome.<pick>` for each reply of a non-pool visit that owes work and no scene reads its lapse (its `when` holds on that lapse and not on the visit `left` or `declined`) that is an `echo` or casts its villager, unless held in `offers/lapse_held.json`, and `held_lapse_echo` at `lapse_held.<visit>.<outcome>` for a held one now read; `unknown_id` at `visits[i].reaction.<outcome>` for a name that is neither;
  `reaction_not_keyed` there for each named one whose `when` does not have the visit in that outcome.
  `check_second_chances(content)` (`offers/second_chance.py`): `unknown_id` at `visits[i].second_chance_of`; `not_a_second_chance`
  there for a visit that is not an ask visit, or a first that is not an ask or diagnosis visit of the same villager, is itself a second chance, or has another;
  `second_chance_too_soon` at `visits[i]` unless it is placed after the first's last open day; `second_chance_unannounced`
  at `visits[i].unannounced` unless it is unannounced; `second_chance_when` at `visits[i].when` unless it waits on the first
  in the states of a miss alone (`engine/passing/stood.py`, `missed`: `unmet` and `left` for an ask, `none` and the outcomes that do not meet its real problem for a diagnosis).
  `check_variants(content)` (`variants/checks.py`): `unknown_id`, `variant_twice`, `variant_not_beside_base` and `variant_without_when`
  at `scenes[i].variants[k]`, `base_steps_aside_by_hand` at a base's `when`, `base_never_comes` at `scenes[i].variants`, `variant_points_elsewhere` at `visits[i].request[j].variants[k]`;
  a variant line's problems name where it was written, `opening[j].variants[k]` or `request[j].variants[k]` (`variants/paths.py`).
  `check_term_readers(content)` (`terms/readers.py`): `term_without_reader` at `visits[i]`, `detail` the kind, for a
  placed job offering a kind of term that no scene answers: one whose `when` names that patron's last terms in that
  kind (and the job's own beat, after the patron's first terms job), placed after the job is settled and no later than
  the patron's next terms job. A job with no visit of its patron placed after it is left to the endings.
  `check_grimoire(content, threadings, unthreadings)` (`grimoire_checks.py`): `unknown_id` at `ingredients[i].tags[j]` for a tag the
  grimoire does not list; then per entry, at `grimoire.entries[i]`: `unknown_id` at `.about.<kind>` for no such
  ingredient or villager, `not_patron` at `.about.way` or `.about.list` for a way's page or a name on Ebba's list whose
  villager is not a patron (`.about.list` may also be `"you"`, the shopkeeper's own line), `missing_field` at `.learned` for
  a name on the list with no `learned`; `not_hardest` at `.learned` for the shopkeeper's line unless it is learned by a
  `when` on a scene that waits on Everyone else is all right (the only ending that writes it); `cannot_finish`
  at `.finishes` unless the entry is on a way's page with a `learned` on a beat, trust, the hold or asking, and
  `duplicate_finish` there for a second finishing entry on the same page; `counts_without_learning` or `counts_off_a_way` at
  `.counts_when_learned` for an entry with no `learned` or not on a way's page; for a `learned` on `used`, `unknown_id` at `.learned.used` for no ingredient, `never_used`
  there for one that is kept or that no recipe takes; for a `learned` on `recipe`, `unknown_id` at `.learned.recipe`
  for no recipe (it cannot hold at the start: nothing has been made yet); `unknown_id` at `.learned.met` for no villager
  and at `.learned.shown` for no visit or scene; for a `learned` on a beat, trust, the hold or an ending (`ending_when`), the `when` checks above as
  for a scene, each condition of a list at `.learned[j]` (`unknown_id` at `.learned.beat` for no beat), and, for a lone
  condition, `holds_at_start` at `.learned.is[j]` for `unmet`, `never` asked, or
  the band trust or the hold starts in (its reading's first band), since that entry would be on the page from the start; `unknown_id` at `.closes` for no
  entry, `cannot_close` there unless the entry has a `learned` and closes an earlier guess or gap on the same page.
  Then case records, per entry learned on `case`: `unknown_id` or `not_diagnosis` at
  `.learned.case` for no visit or one that is not a diagnosis, `duplicate_record` there for a second record of a visit,
  `wrong_page` at `.about` unless it is on that visit's villager's page, `bad_value` at `.hand` or `.kind` unless it is
  the shopkeeper's fact, `missing_outcome` at `.went` (detail the outcome id) and `unknown_outcome` at `.went.<k>`
  unless `went` names exactly the visit's `on_outcome` keys; `went_without_case` at `.went` on any other entry; and,
  once the grimoire has any record, `missing_field` at `grimoire.record` when the words records share are absent,
  `missing_record` at `visits[i]` for a diagnosis visit with no record, and `missing_phrase` at
  `cases.<case id>.remedies[j]` for an answer of a recorded visit's case with no `did`, and `too_many_misread` at
  `cases.<case id>.conditions[j]` for a condition that shows more than two rows the other way from the truth.
  The loader raises `ContentCheckError` with `check_content`'s problems followed by these, in that order.
- `check_content(content, calendar, cases) -> tuple[Problem, ...]`: pure; every problem, empty when sound.
  `Problem(where, reason, detail)`; `detail` is empty except where noted. Problems come in this order of checks, each
  check walking its entries in data order:

  1. References. `unknown_id` for: a line `speaker` that is neither `"shop"` nor a villager (`lines[i].speaker`); an
     ingredient supply naming an unknown calendar event (`event`) or villager (`trade`, `forage`)
     (`ingredients[i].from[j]`); a visit's `villager`, `case`, `opening[j]`, `request[j]`, `news[j].line`, `on_outcome.<k>.line`,
     `offers[j]`, `wants[j]` or `hangs[j]` (no ring) (`visits[i].<field>`), an `on_outcome.<k>.hands_over` naming no
     counter remedy, an `on_outcome.<k>.promised[j]` naming no line, a `leaves.<kind>` naming no line, a scene's `leaves` naming no line, an `on_outcome.<k>.works` naming no ring, an
     `on_outcome.<k>.asker` that is neither `"shop"` nor a villager, an `on_outcome.<k>.lets_go` naming no ring (or
     `not_a_holder` there when the ring's `holders` leave out the visit's villager), an `on_outcome.<k>.pays.<id>` naming
     no ingredient, an `on_outcome.<k>.credits` naming no villager (or `not_patron` there for one who is not a patron),
     `missing_field` at `visits[i].on_outcome.<k>.left_with_you` for a reply with `stays_until` and no `left_with_you`,
     a `picks[j].lines[m]` naming no
     line, or a `when.beat` naming no visit or scene; a
     scene's `cast[j]`, `lines[j]`, `when.beat` (no visit or scene), `guides_make` (no recipe), `wants.recipe` (no recipe), `wants.event` (no calendar event), `wants.line`, `wants.come`, `wants.now`, `wants.later`, `wants.short` or `wants.let_go` (no line) or `lets_go` (no ring, or `not_a_holder` there when no one in its cast holds it)
     (`scenes[i].<field>`); a recipe's input (`recipes[i].inputs.<ingredient id>`),
     `makes` (no counter remedy) or `unchanged` (no line) (`recipes[i].<field>`); a played day's `skip_line` naming no
     line (`days.played[i].skip_line`); a ring's `villager` (`rings[i].villager`) or `kept` (`rings[i].kept`) or `holders[j]` (`rings[i].holders[j]`); a rumour's `line` (`rumours[i].line`); a scene's or visit's `aftermath` (`scenes[i].aftermath`,
     `visits[i].aftermath`).
  2. Speech. `wrong_speaker` at `visits[i]:<line id>`, `scenes[i]:<line id>`, `recipes[i]:<line id>` or
     `days.played[i]:<line id>` when a line the visit, scene, recipe (its `unchanged`), played day (its `skip_line`) or the figure (its `passing`, spoken by the shop only)
     says is spoken by neither `"shop"` nor its villager (a visit) or one of its cast (a scene; a recipe or played day
     has none, so only the shop, as for an `aftermath`, `<scene or visit>.aftermath:<line id>`; a rumour, `rumours[i]:<line id>`, may be told by any villager or the shop); a visit
     naming an unknown villager so reports every line it says. Then, per line in
     data order: `unused_line` at `lines[i]` when none of those says it; otherwise `links_outside_request` at
     `lines[i]` when it has any `points_at` and is not in the `request` of some diagnosis visit.
  3. Visits. For a diagnosis visit whose case exists: `missing_outcome` at `visits[i].on_outcome`, detail
     `(outcome id,)`, for each `outcome` id of the case's remedies with no entry (sorted by id); `unknown_outcome` at
     `visits[i].on_outcome.<k>` for an entry no remedy of the case has; `unknown_id` at
     `visits[i].request[j]:<line id>.spans[k].points_at[m]` (or `visits[i].news[j]:...`) for a piece whose id is not a feature, condition or remedy
     (by its `kind`) of the case; `guided_without_links` at `visits[i].request` when `guided` is true and no request
     line has a `points_at`. For a trade visit: `not_offered_by` at `visits[i].offers[j]` when the ingredient exists
     but has no `trade` supply naming the visit's villager. For an ask visit: `missing_outcome` at
     `visits[i].on_outcome`, detail `(outcome id,)`, for each pick's `outcome` with no entry (in pick order);
     `unknown_outcome` at `visits[i].on_outcome.<k>` for an entry no pick names, unless it performs the same daylight
     form as a picked entry (a knot's rooted and loose ties, `content/threadings.py`, `check_knots`); `ask_without_work` at
     `visits[i].on_outcome.<k>.works` for an entry that owes no night work, makes up no everyday bottle and is not marked
     `concludes`. Then, per `on_outcome` entry in data order:
     `owes_without_due` at `visits[i].on_outcome.<k>.hands_over` or `.works` when it names that but the visit has no
     `due_in_days` (an owed visit needs a due day); `promised_without_hands_over` at `visits[i].on_outcome.<k>.promised`
     when it names `promised` but neither `hands_over` nor `works` (the line could never be said);
     `works_without_asker` or `asker_without_works` at `visits[i].on_outcome.<k>.asker` when only one of the two is
     set (a promised keeping always records who asked for it).
  4. Recipes. `missing_unchanged` at `recipes[i].unchanged` when an input is a `kept` ingredient and the recipe has no
     `unchanged` line.
  5. Cases. `case_fails` at `cases.<case id>` for each case `minigames.diagnosis.check_case` does not pass, detail
     its failure codes in its order. Every case is checked, used by a visit or not.
  6. Placement. Each visit and scene must appear exactly once across every played day's slots, `unplaced` and the
     book's opening `scene`. `unknown_id` at `days.played[i].<slot>[j]`, `days.unplaced[i].beat` or
     `book.opening.scene` for a beat id no visit or scene has;
     `placed_twice` at `visits[i]` or `scenes[i]` for a beat placed more than once; `unplaced` at `visits[i]` or
     `scenes[i]` for one placed nowhere; `waits_before_own_day` at `visits[i].waits_until` for a wait that ends before the
     day the visit is placed on; `knot_in_keeping_window` at `visits[i]` for a daylight knot on a played day from
     the day a visit asks for a threaded keeping through its `due_in_days`. Then, per played day: `missing_skip_line` at `days.played[i]` when it
     `ends_arc` with no `skip_line`; `skip_line_without_ends_arc` at `days.played[i].skip_line` for one that does not;
     `quiet_on_thursday` at `days.played[i].quiet`; `echo_on_heavy_day` at `days.played[i].echo_pair` for a day carrying
     an echo pair that places a heavy beat; `event_day_unplayed` at `calendar.events[i]`, detail the day, for a day before
     the ending day that a `played` event holds and no played day stands on.
     A scene in `days.riding`, or named by a visit's `returns`, counts as placed. After the shelves, `riding/checks.py`: `unknown_id` at
     `days.riding[i].villager` for no villager; at `days.riding[i].scene`, `ride_without_once` for a scene whose `when`
     lacks `{"beat": <itself>, "is": ["unmet"]}` and `ride_without_condition` for one with no condition of any other kind.
  7. Supply (`supply_checks.py`). `not_offered_in_time` at `visits[i].on_outcome.<k>.hands_over`, detail the short
     ingredient ids in recipe order, when the visit is on a played day and some input of the first recipe making that
     remedy is offered (`engine.offered`) on no day from that played day through its due day: work accepted at the
     counter always has its ingredients offered in time.
     `not_sourced_in_time` at the same path, detail the inputs, when each is offered but no single sourcing a day (the herb bed,
     or a lot on the cart that day) brings them all in that window; and at `scenes[i].wants` when the want's recipe
     inputs cannot be so sourced in the `WEEK_DAYS` from the scene's played day: the rotation can't leave a player short.
     `never_drawable` at `customers.pool[i].seasons[j]`, detail the season, for a pool customer whose visit can owe a made
     remedy and whom the draw keeps off (`off_on`) on every played customer day of that season.
  8. Sourcing (`source_checks.py`), per sourcing in data order: `unknown_id` at `sourcing[i].from` for an event no
     calendar event has or a forager no villager is; `not_forage` at `sourcing[i].arrives_in_days` when a herb-bed or
     event sourcing brings later, `past_certain_days` there when a forager brings later than `CERTAIN_DAYS`; at `sourcing[i].brings.<id>` for no ingredient, at `sourcing[i].wants[j]` for no counter
     remedy or ingredient; `not_supplied_by` at `sourcing[i].brings.<id>` when the ingredient's `from` does not list the sourcing's
     supply. Then, once content has any sourcing, `no_sourcing` at `ingredients[i].from[j]` for a `herb_bed`, `event`
     or `forage` supply that no sourcing of that same supply brings: what the calendar says comes can reach stock.
     `past_cap` at `recipes[i].inputs.<id>`, `callings[i]` or `forgettings.<id>`, detail the ingredient, the count and the
     cap, for a binding asking more of one thing than a capped sourcing bringing it lets the shop hold (`check_capped`).
     Then the cart's lots (`source_checks.py`): `unknown_id` at `lots.event` for no calendar event, at `lots.bought`,
     `lots.unbought_some`, `lots.needs`, `lots.missed`, `lots.missed_into`, `lots.none_left`, a `lots.squeeze*` or `lots.needed_too*` line for no line, at `lots.seasons.<season>` for no calendar season and at
     `lots.seasons.<season>[i][j]` for no sourcing of the event; `no_loads` at `lots.seasons.<season>` for a calendar
     season with no list; `never_on_cart` at `sourcing[i]` for a sourcing of the event no load names; `unsaid_payment` at
     `sourcing[i].wants[j]` for a payment of such a sourcing that `lots.said` does not word; `two_cart_first` at `recipes[i]` (detail: the recipe id) for a recipe with two inputs whose first supply is the cart's event, which the wall note's one cart line (`cart_next`) could not both say.
  9. Terms (`checks.py`, `check_terms`), per reply's `terms` in visit order: `terms_without_night_work` at
     `visits[i].on_outcome.<k>.terms` when the reply promises neither a keeping nor a releasing; `not_patron` there
     when the visit's villager is not a patron; `unknown_id` at `.terms[j].line` or `.terms[j].brings.<id>`;
     `duplicate_id` at `.terms[j].id` for a term id used elsewhere for a different term (one term may be
     offered by several replies); `secret_without_entry` at `.terms[j]` for a
     secret no single grimoire entry is `learned` `{"paid": id}` on; `unknown_state` at `.terms[j].trust[n]` for a band
     not in `engine.BANDS`, and `bad_value` at `.terms[j].trust` on a "nothing" term (it is always offered). Then `unknown_id` (no term) or `not_secret` at
     `grimoire.entries[i].learned.paid`. A `when` on `terms` (with the `when` checks): `unknown_id` at `.terms` for no
     patron, `unknown_id` at `.job` for a visit that is not a job of that patron offering terms, `unknown_state` at
     `.is[j]` for no term kind, `unsettled_state` there for a visit.
  10. Releasing cases (`unthreadings.py`, read from `unthreadings.json` when present; checked by `unthread_checks.py`):
     an unknown ring, a case the solver fails from any start its ring's earlier cases can leave, a case freeing only part of its
     ring with no `card` words or one freeing it whole with them, and a reply naming an unknown releasing case or owing one with no due day.
  11. Calling cases (`callings/`, read from `callings.json` when present; checked by `callings/checks.py`): a ring
     unknown or not `calling_back`, an unknown ingredient, a case the solver fails, two cases that share an answer (`same_answer`, `stale_repeats`), and a reply naming an unknown
     calling case or owing one with no due day.
  12. Forgetting cases (`forgettings/`, read from `workings/forgettings.json` when present): a case the solver fails, a case
     whose thread crosses a card at the phone's or desktop's width (`thread_crosses_card`), a reply
     naming an unknown forgetting case or owing one with no due day or a smoke (`everyday_forgotten`), and a reply's
     `smoke` daylight form naming a case that holds memories (`not_smoke`) or recording another result
     (`outcome_mismatch`); (`forgettings/afford.py`) `unaffordable` at
     `visits[i].on_outcome.<k>.forgets` for a case whose cheapest burn is more memories than the recipes offered by its
     visit's day, unless held in `afford_held.json`, and `held_affordable` there for a held one now in reach; and
     (`grimoire_checks.py`) `forgetting_lets_go` at `grimoire.entries[i].learned.is[j]` for a list entry keyed on a
     forgetting's outcome.
  13. Returns (`returns/checks.py`): a visit that hands over a remedy names a return scene of its own with its villager
     in the cast and no `when`, and only such a visit names one; a scene's `collects` names a remedy that exists
     (`unknown_id`) and a scene whose cast holds one who comes for it (`not_a_collector`).
  14. Arrivals (`arrivals/checks.py`): `unknown_id`, `arrival_unvoiced` and `arrival_entrances`, as it says; an arrival's
     lines count as heard, said in the shop's voice or the villager's own.
  15. Days passed (`days_passed/checks.py`, `days_passed/passage_checks.py`): `unknown_id`, `not_shop` and
     `wrong_cases`, and on the winter passages `herald_unplaced`, `herald_unkeyed`, `wrong_landing`, `feast_untold`,
     `bad_value`, `missing_passage` and `no_jump`, as they say; every fragment, a passage's lines too, counts as heard.
  16. Years marks (`years_marks/checks.py`): `unknown_state` at a key that is not a band the years can enter,
     `missing_band` for a band left without a line, `unknown_id` and `not_shop`, as it says; every line counts as heard.
  17. Weekday lines (`weekday_lines/checks.py`): `pool_line_names_play_day` at `lines[i].names_weekday` for a line that
     declares a weekday on which a pool visit saying it (or a villager's news) can play.

The shipped data in `data/` is week one as far as the story bible places it, Wat's first visit and Bryony asking to
keep Gran; each entry's
`source` says whether the bible gives it or it is a draft to review.
"""

from .calendar import load_calendar
from .cases import cases_from_data
from .checks import Problem, check_content
from .load import ContentCheckError, Library, load_content
from .ring_tables import RingTable, UnthreadTable, ring_table_of, ring_tables_of, unthread_table_hanging, unthread_table_of
from .unthreadings import Unthreading
from .forgettings import ForgetTable, forget_tables_of
from .tables import CaseTable, table_of, tables_of
from .book_checks import check_book
from .grimoire_checks import check_achievements, check_grimoire
from .saltcote.checks import check_saltcote
from .when_checks import check_whens
from .threadings import check_rings, check_threadings, threadings_from_data

__all__ = ["CaseTable", "ContentCheckError", "check_achievements", "check_book", "check_grimoire", "check_saltcote", "check_whens", "Library", "Problem", "cases_from_data", "check_content", "check_rings", "check_threadings",
           "load_calendar", "load_content", "RingTable", "ring_table_of", "ring_tables_of", "table_of", "tables_of",
           "threadings_from_data", "UnthreadTable", "Unthreading", "unthread_table_hanging", "unthread_table_of",
           "ForgetTable", "forget_tables_of"]
