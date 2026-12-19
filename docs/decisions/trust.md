# Decisions: trust, ways and routes

Part of the game's decisions. The index, and how to cite a section, is `docs/decisions.md`.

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
move no trust (`docs/decisions/trade.md, "Patrons pay on terms"`), so they are not a source. The visit may wait on the band only when that last day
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
she offers Ebba's way to the sundew, Wat's when he teaches the calling back, and Lettice's when the shopkeeper says
they will drink from the second of her two cups, and so be the one who forgets. Her offer is an ask whose two picks each
conclude it as chosen, owing no work (`cups_kept`, `cups_returned`): saying yes writes the piece and is paid at the
ending, the drink in Sent home and Led home (design ruling on #101 and #757); giving the cups back leaves it unwritten,
so her way reads closed at once. Otherwise the choice would change nothing: her way would bring the drink anyway. Letting
her go unanswered is a missed visit, so it has a second chance as Wat's teaching does: she asks once more on day 150,
while she is still close (`lettice_cups_again`), and a second silence is final (design ruling on #757, r2, which keeps
the floor's two routes). Her first asking itself waits on close (`waits_until`, design ruling on #757, fb r2): it
comes on the first played day from day 120 through day 276 on which she is close, so a Lettice who comes to trust the
shop late (her bundle on day 246 is the next thing of hers that moves it) is still asked, and her way stays open while
she can be; until it has come it is a beat of its slot on each played day of that window
(`app/gotobeds_app/engine/counter/waiting.py`), and what looks ahead counts it as able to come as late as day 276. Her
second asking keys on the first's silence alone, so it never follows a late first asking. Abner's offer to carry your work out is an ask too, whose one pick gives him Ebba's own linctus jar to
carry (`abner_carried`, which the endings read); letting him go finishes his way just the same, since the offer is the
piece. A page shows once its patron is met or a piece is written; pieces not yet written
show as blank lines whose words the page never receives. Progress is the pieces written, derived from the save.

Whether the way can still be finished is one engine function (`reach`), which the API serves, the page draws and the
simulator checks. It reads the finishing piece's `when` against where the calendar places the beats still to come, the
ledger, the results recorded, and each patron's trust: at most every visit still possible ending in its best `meets`,
counting once the visits only one of which can move trust, and a remedy owed at the counter moving it only from the
first place it can be handed over (as the villager is served, else at the next beat of theirs or their call-back,
`app/gotobeds_app/engine/passing/handed.py`), and night work owed (a threading, releasing, calling back or forgetting) moving it only from that day's night, after the day's beats. It is an upper bound, so "too late" is always true. The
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
goes, each beat before it let go, by the walk the end of the slot takes (`going`, read by `reaches_counter`), never on the strength of a `when` that could hold in some play that does not happen: on Wat's fourth visit's afternoon, with Kit's sleep tea set aside, his call-back comes first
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
(`app/gotobeds_app/sim/policies/policies.json`) and prints each one's reach per ending (`sim.reach`). Each visit's noise is
keyed by the seed, the policy and the visit's id, so adding or moving a visit changes no other visit's noise:

- **aims for one patron** and **aims for two**: one variant per patron ending and per mix. The aimed patrons' visits are
  served for the most trust, a visit that is not aimed at is let go most of the time, and an aimed visit slips now and
  then. The aimed ending is the row its target sits on. What the row needs beyond trust is read from it and laid over
  those aims (`app/gotobeds_app/sim/policies/rows.py`): a way it needs finished has the visit that writes the finishing
  piece served so, where trust would let that visit go (Lettice's cups kept); a beat its `when` names, and that beat's
  second chance, are held in the states it allows (Kit still kept for Boots that fit); and a way it needs left
  unfinished is closed by its patron asking for a keeping, when the finishing piece waits on their never having asked
  (Bryony asks for Gran's keeping). A row that needs something none of these can bring fails loudly.
- **the careful counter player**: meets each patron's real problem with a remedy or a releasing, never a keeping, a
  calling back or a forgetting. Its target is Everyone else is all right, and the light version's. It diagnoses as a
  person does, not perfectly: with the policy's `diagnosis_error` chance (0.2, a placeholder like the let-go rate
  `miss`, both for a cold playtest to calibrate) a diagnosis it aims at is served a plausible wrong outcome of its case,
  seeded.
- **misreads the symptom** (`misreads_the_symptom`, a coverage policy like `ties_the_knots_loose`: no target, no floor): plays
  as the careful player and, with its `misreads` chance (0.2), serves a diagnosis it does not aim at, one whose replies meet a
  real problem, an outcome that does not meet it: the remedy a surface symptom points at. The visit's replies say which
  meet it, never its id. A visit the careful player never aims at (one drawn in a season) has its wrong-remedy replies
  walked this way.
- **works hard, writes nothing** (`works_hard`): takes every keeping, calling back and forgetting it is offered and
  writes no name (`docs/decisions/marsh.md, "The Assessor reads the chalk"`). No target. Its sibling **works to the seal** (`works_to_the_seal`)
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
and print reach with none. The readout is never a failure against its target (owner refinement on #253), its runs
still check every invariant, and it runs in its own nightly job (`python -m gotobeds_app.sim --reach`). When measured and
target disagree, the content moves, never the route floor. The same job fails when one of the close's common scenes comes in
none of its runs (`docs/engineering/simulator.md`, "Simulator").

**Each aimed row's share is held to a floor** (`app/gotobeds_app/sim/policies/reach_floor.json`; design ruling on #878, the way
it is set approved by the owner on #1160, 2026-12-18). A floor is set from a 1,000-seed measurement of the row, at the share
that leaves at most a 1% chance that any row goes red by luck when nothing has changed, and is judged on 500 seeds a night, in a
job of its own (`python -m gotobeds_app.sim --aims --seeds 500`). It changes only with a new measurement, and lowering one
still needs the owner's yes.

- **Rejected:** a floor at the share one 100-seed night measured, which only tightens. Four of the eight stood above their row's
  real rate, so new runs of unchanged content would have gone red nearly every time.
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
  `worth`, `app/gotobeds_app/engine/standing/patrons.py`), so a patron with few visits does not stand under three-quarters of one with many.
  Bryony's sleep tea and her told no are worth 4 each, so her two visits reach Lettice's 8, and Wat's release of Kit and
  the easy end are worth 3, so his four reach 8, under Abner's 10 and within three-quarters of Abner's 8 when one of
  Abner's visits is let go.
- **A second chance is a visit that comes only when the one it makes up for was missed**, as Lettice's `lettice_coat_held` is
  for her coat: left to lapse, or answered with a remedy that missed the real problem, never turned down (ruling on #260:
  the invariant is about a missed visit, not a declined one). Each re-offers the missed visit's real problem, so **it is worth
  what the visit it makes up for is worth** (ruling on #310): Wat's release of Kit again is worth 3, the rest 2. It cannot be earned twice, since it comes only when the original was
  missed. Bryony's friend who can't sleep (`bryony_friend_awake`, day 37) comes after her day-1
  visit when the tonic or the cordial answered it, and is her own sleeplessness in a thinner disguise (that visit is the
  guided First, which is never turned down, so it is not a second chance); Wat's almswoman (`wat_almswoman_chest`, day 59, after Mother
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
  floor, and terms stay out of trust (`docs/decisions/trade.md, "Patrons pay on terms"`).

- **Rejected:** rescuing a missed visit by letting a second one go to rebalance a mix. It finds routes by holding a
  patron back, the reverse of the design (ruling on #111, for #258).
