# Engineering: the simulator and play time

Part of how the code is built and shipped. The index is `docs/engineering.md`.

## Simulator

Plays the content through the engine with seeded players. It fails only on invariants: a commission whose ingredient
never arrives in its window, work accepted that can't be finished alone by its due day, a case with no solution or with a shortcut, a calendar date that doesn't hold, a
softlock, a branch no player can reach (one run per state a `when` names, steered into it). Rhythm (how full the days are, how often the horror shows) is a printed readout, never a threshold. An
invariant the engine can't express yet is printed as not checked, never passed.

A seeded run plays to the day after the last played day. A player who says yes to every working walks into the marsh
before the ending day (the obliging player at seed 3 does, on day 241) and plays on through the walk like any ending.
Since that depends on tuning, the walk is also played under the same checks from a direct state per pull request
(`app/tests/sim_contract/test_walk.py`).

`python -m gotobeds_app.sim [--seeds N] [--days D] [--jobs J] [--shard I/N] [--slice FILE] [--floor | --reach | --endings | --imperfect]` runs it; `--seeds 0` runs only the cases, every steered branch and
every name, Cobb's stage scenes and Wat's warning on the work-hard schedule (`app/gotobeds_app/sim/scenes/assessor.py`), then checks that every visit in content comes, and every case it carries is taken on, in one of those steered
runs (`app/gotobeds_app/sim/branches/reached.py`): the check to run before pushing content with a new `when` or a new
visit. `--jobs` plays the seeded, branch, Assessor, pace, name, floor and reach runs across that many processes
(`app/gotobeds_app/sim/branches/pool.py`), with the same output. `--shard I/N` (with `--summary FILE`) plays only the runs whose seed and name hash to shard I, and so checks only those (`app/gotobeds_app/sim/sweep/shard.py`): the steered runs (the branch, term-band and name runs), each pace run (`app/gotobeds_app/sim/story/pace.py`), each policy's mark-density runs together (`app/gotobeds_app/sim/story/marks.py`, so its floor is judged where its runs are) and each Assessor target (`app/gotobeds_app/sim/scenes/assessor.py`). Only the cases, the introductions and the planning of the steers play whole in every leg. The checks that ask whether any run reached something (`check_reached`, `check_feast_lines`, the back-step and years scenes, the history entries) cannot be made over a leg's runs alone, so a leg writes what its runs did not reach into its summary (`app/gotobeds_app/sim/sweep/summary.py`), and the nightly's `simulate-check` fails what every leg's summary names, and fails any steered run not played exactly once (`tools/check_sweep_summaries.py`, the way it reads the capture legs' `--seen` lists). `--floor --shard I/N` (with `--summary`) judges only the targets (each ending and way) whose name hashes to shard I (`shard_targets`, `app/gotobeds_app/sim/branches/floor.py`; `LEG_SEED` spreads them by cost, a way being the longest since it plays every route): a target's floors read only its own routes' runs, so no combine is needed, and the squeeze check fails in the leg whose runs squeeze.

**A pull request plays a slice; the nightly plays everything, and a red nightly holds the release** (#1030). The sweep's runs
and the floor's targets grow with the content, and splitting them into more legs to fit the 3-minute timeout took
`sim-sweep` to eight legs and `sim-floor` to six, each paying its own minute of setup. So `sim-sweep` and `sim-floor` are
one job each that pass `--slice FILE` (`app/gotobeds_app/sim/sweep/slice.py`), FILE being what the change touched
(`tools/touched.py`, run by the `changes` job: every changed path, and the id of every entry that differs in each changed
JSON file under `app/gotobeds_app/`). Of each kind of steered run (the part of the run's name before its first colon:
`branch`, `trust`, `asked`, `terms`, `hold`, `fate`, `term`, `name`, `pace`, `marks`, `assessor`; for the floor an ending,
`way` and `taking`) the slice plays the first in content order, plus the runs the change touches: a run naming a changed
id, and every run of a kind whose own module changed (`KIND_MODULES`), up to `SWEEP_CAP` runs (24) or `FLOOR_CAP` floor
targets and takings (2), since a way plays every route. The touched runs past the cap are counted by kind on
`sim.slice_left` lines and left to the nightly. A slice cannot ask whether any run reached something (`check_reached`,
the feast lines, the back-step and years scenes, the history entries), so it leaves those to the nightly and counts them
as `unjudged` on its `sim.slice` line; every run it plays has every invariant checked and its log replayed. Measured
locally with `--jobs 4` on a loaded host: the whole `--seeds 0` sweep (501 runs) took 324 s and the slice of its 11
kinds 12 s (15 s with 12 touched runs); the floor's slice (an ending, a way, a taking) about 60 s, a way alone 35 to
44 s and a taking 28 to 30 s. The nightly's `simulate`, `floor` and `capture` jobs play every run, target and capture
set, and `release` in `ci.yml` holds while the last completed nightly on `main` did not succeed
(`app/tests/gates/test_slice_jobs.py` holds the three slice jobs and the hold). Engine changes, which every run reads,
get the slice only: the nightly is where a balance or reach break across runs is found, and it is fixed before the next
release goes out. `sim-sweep`, `sim-floor` and the nightly's `simulate`, `floor` and `reach`
pass the runner's cores, since played one by one they ran past their timeouts. A search that stops at its first hit
(the Assessor's visits; the floor's let-go routes, one more per unsaved visit a round) tries candidates in rounds, so it finds the same run. What runs where:

| Check | Pull request | Nightly (`.github/workflows/nightly-sim.yml`) |
|---|---|---|
| the cases, every steered branch and every name (`--seeds 0`), and the route floor (`--floor`) | a slice of each, as its own job in `ci.yml` (`sim-sweep`, `sim-floor`, `--slice`): the first run of each kind and the runs the change touches, failing on any violation in a run it plays | the same two, whole, beside the seeded players and as its own job |
| seeded players | seeds 1 to 3, to the morning after the ending day (`app/tests/sim_contract/test_shipped.py`, `per_pr_day`) | seeds 1 to 300, over every played day, the year after the ending included |
| steered branches (`check_branches`) | one per class, the one whose gated beat comes earliest (`app/tests/branch_contract/test_sim.py`, `_class`): every `"declined"` is one class; any other state is classed by the kind of condition steered, the patron it hangs on, and whether other conditions are steered beside it | every branch: `simulate` calls `check_branches(library)` with no filter |
| the steering itself: each ending of an ask, each trust band, a hold band, a branch out of reach going red | all (`app/tests/branch_contract/test_sim.py`) | by the full sweep |
| a customer's visit held past a day (`app/gotobeds_app/sim/branches/holds/late.py`): the draw is the seed's, so the run is played on the first seed whose draw brings it late, and the visit is served after the day; the first seed serving it early is the control | all (`app/tests/branch_contract/test_late.py`) | by the full sweep |
| the route floor (`app/gotobeds_app/sim/branches/floor.py`): every ending and way reached with any one visit counting toward it, or that one of those waits on, let go | the routes on file name real content and cover every ending, the held list names real failures, and the check going red, on short runs to Lettice's coat (day 33) and Wat's way (day 152) (`app/tests/branch_contract/test_floor.py`) | every target, as its own job (`python -m gotobeds_app.sim --floor`) |
| the acceptance fork (`app/gotobeds_app/sim/guarantee/`; docs/decisions/principles.md, "Every shown number comes true"): at each acceptance the state is forked with the player's other promises dropped, and that work alone must be finished by its due day with every tool the game offers, or the run fails `work_guaranteed` naming what was never held and where its source was refused; one failure is forgiven and counted per policy (`sim.reach_exempt`, the run line's `exempt_book`): a book absence decided after the acceptance overlaps the window and the same fork finishes with the book home; the search never expands a state that provably cannot finish the owed remedy (`app/gotobeds_app/sim/guarantee/prune.py`) | the check going red on a forager gone and on a price the shop can't pay, and quiet on stock held, and the sundew asks Wat's browband brings finishing from an empty shelf (`app/tests/guarantee_contract/test_fork.py`); the forgiveness refused for an absence known at acceptance, another refusal and a miss of the window (`test_book_later.py`), and the pruning shown red when it drops a held, set-aside or by-heart state (`test_prune.py`) | every policy and variant, and the imperfect players (each seeded player skipping the herb bed, taking every offer, or waiting whatever it owes: `app/gotobeds_app/sim/players/imperfect.py`), each as its own job (`--reach`, `--imperfect`); the seeded players in `simulate` |
| how often each player policy's runs reach each ending, against the `reach` of the row it aims at (`app/gotobeds_app/sim/policies/`) | the policies on file name real endings and play, and the readout prints each ending beside its target (`app/tests/sim_contract/policies/test_policies.py`), and each variant whose row needs more than trust reaching it in one run without noise (`app/tests/sim_contract/policies/test_policy_targets.py`) | seeds 1 to 100 of every policy and variant (the careful player's `diagnosis_error` and let-go `miss` are data in `policies.json`), as its own job (`python -m gotobeds_app.sim --reach`), printed, never a failure against the target; each aimed row also fails below its floor in `app/gotobeds_app/sim/policies/reach_floor.json` (seeded at the measured share, raised when it improves, never lowered; `app/tests/sim_contract/policies/test_reach_floor.py`), checked only at the floor's 100 seeds |
| what each policy pays a cart lot with, and whether each designed payment squeeze (`docs/decisions/trade.md`, "Sourcing is an afternoon's commitment, paid in hours and in kind") bound (`app/gotobeds_app/sim/players/paying.py`, `app/gotobeds_app/sim/guarantee/trades.py`): a policy names a strategy in `policies.json` (`pays`: spend fodder first, keep fodder and pay with a remedy, or protect an owed remedy) and every lot it buys carries the `Source.pays` it picks; `puts_it_off` sets no remedy aside until its due day, and two variants differ from it only in `pays` (`puts_it_off_and_pays_in_herbs`: `fodder_first`; `puts_it_off_but_keeps_the_owed`: `protects_owed`), so a squeeze is read under all three strategies for a player who delays. The squeezes are read from the content: a remedy a lot takes that a commission is owed, a trade visit that wants a lot's item. Each is `bound` (a lot was paid with the claimed unit), `around` (met, never paid with it) or `never` met | the strategies picking as named, a delaying policy keeping a made remedy to its due day, a protecting one tending the bed to keep it, and the readout saying bound, around and never on built states (`app/tests/sim_contract/policies/test_paying.py`) | seeds 1 to 100 of every policy, printed with the reach readout as `sim.pays` rows (`python -m gotobeds_app.sim --reach`), and per run as `sim.pays_run`; never a failure |
| every answer a visit offers is taken, and every shelf's clue seen, by some policy's run (`app/gotobeds_app/sim/policies/answers.py`, `app/gotobeds_app/sim/players/exploring.py`) | the readout listing an answer or clue no run took, and dropping it once one does, and the exploring player serving each remedy across consecutive seeds, seeing the clue on its seed's day, and on alternate seeds letting go the offers that gate other visits (Gran's keeping, Wat's renewal, Abner's second chance) so Agnes's aches, Wat's supper and Abner's water come to the counter, and an exploring policy's `chooses` taking a visit's outcome whatever its seed turns to (`ties_the_knots_loose` ties Wilf's and Hob's knots loose, paced in every sweep, so their loose-tie news is said on `--seeds 0`) (`app/tests/sim_contract/policies/test_answers.py`, `test_exploring.py`) | seeds 1 to 100 of `tries_every_answer` with the other policies, printed as `sim.unpicked` and `sim.unfound_clue` beside `sim.answers`, never a failure (`--reach`) |
| Ebba's pace (`app/gotobeds_app/sim/story/pace.py`): the yes-to-everything policy ends at the back step with her line there played, one patron's way at post 6 to post 1, and each scene that waits on the step comes in a run that reaches it (the yes policy or a named route) or is held (`app/gotobeds_app/sim/story/pace_held.json`), and each scene that waits on the years spent comes in a yes run (`years_failures`, nothing held) | the check going red on a threshold the yes policy cannot reach and on a policy ending elsewhere than it names (`app/tests/sim_contract/policies/test_policies.py`), and in `sim-sweep` over the policies' runs its slice plays | the same, in the full sweep |
| a mark in every story week (`app/gotobeds_app/sim/story/marks.py`): every policy and variant at seed 1, each policy's story weeks with no mark held to its floor in `marks_floor.json`, which fails over it and under it (docs/decisions/principles.md, "Every choice leaves a mark the player can see or hear") | the count going red on a week emptied on purpose, and the floor failing both ways (`app/tests/marks_contract/test_mark_density.py`), and in `sim-sweep` over the policies' runs its slice plays | the same, in the full sweep |
| the introductions (`app/gotobeds_app/sim/branches/introduced.py`): over a steered play of the first days, each introduction comes before the first moment its control or mechanic is needed, and no state's only way forward is a greyed control | the check going red on a planted late introduction and on a state whose only way on is greyed (`app/tests/intro_contract/test_sim.py`), and in `sim-sweep` | the same, in the full sweep |
| the shop (`app/gotobeds_app/sim/branches/shop.py`): a player who never opens the back room reaches The shop on the ending day, every invariant held | the check going red on a planted forced working, over a short run (`app/tests/sim_contract/test_shop.py`); the full run is about a second, over a pull request's per-test budget | every seed, beside the seeded players (`simulate`) |
| band-keyed terms, names on Ebba's list, cases | all (`app/tests/branch_contract/`, `app/tests/sim_contract/`) | all |
| every visit and case reached by a steered run, or a pool visit by the draw over seeds 1 to 50 (`check_reached`) | the check going red on a planted gated visit no run reaches and an unplaced one, and on a pool visit whose `when` never holds, one in no bag and one the draw starves (`app/tests/branch_contract/test_reached.py`), and not judged by `sim-sweep`'s slice (counted as `unjudged`) | by the full sweep |
| the ending reached keeping to its rule (`app/gotobeds_app/sim/story/endings.py`); the endings' scenes are walked by `app/tests/ending_contract/` | every step of seeds 1 to 3, to the morning after the ending day | every step of seeds 1 to 300 |
| every scene that waits on an ending, its colouring, its door or its fiction, comes in a run steered to it (`app/gotobeds_app/sim/scenes/endings.py`), those no run reaches yet held in `app/gotobeds_app/sim/scenes/endings_held.json` | each ending reached by a route on file (`--floor`), printed as `per-scene: nightly`; the check going red on a planted scene no route brings (`app/tests/branch_contract/test_ending_scenes.py`) | every scene, as its own job (`python -m gotobeds_app.sim --endings`) |
| Cobb's stage scenes and Wat's warning (`app/gotobeds_app/sim/scenes/assessor.py`), those no run reaches yet held in `app/gotobeds_app/sim/scenes/assessor_held.json` | the first in `sim-sweep`'s slice, every one when `app/gotobeds_app/sim/scenes/assessor.py` changes, and the check going red on a stage the schedule can't bring (`app/tests/branch_contract/test_assessor_reach.py`) | by the full sweep |

The nightly's `simulate` and `reach` jobs are eight legs each (`1/8` to `8/8`), since each as one job ran past its 30-minute timeout under runner load. A leg with `--shard` plays only the seeded runs, steered runs and reach runs whose seed and name hash to it, so the legs play every run once. `simulate-check` reads the simulate legs' summaries the way `ci-ok` reads the sweep's (`tools/check_sweep_summaries.py`). The reach floor and the news ledger's `reach` holds ask about all of the sweep's runs, so a `--reach` leg writes its aimed rows' counts and the lines its runs said (`app/gotobeds_app/sim/sweep/reach_summary.py`), fails only on its own runs' invariants, and `reach-check` judges their sum once (`tools/check_reach_summaries.py`). Measured locally with `--jobs 4`, a seeded run costs about 3 s and a reach seed about 7 s, so a leg takes about 2 minutes (simulate) and 1.5 minutes (reach) locally, and well under 10 at CI's 4x. The `endings` and `imperfect` jobs are eight legs each too (#916): a leg steers the ending scenes whose name hashes to it, or plays the imperfect runs whose (seed, player) does, and writes the same summary, so `endings-check` and `imperfect-check` fail any run not played exactly once (`tools/check_sweep_summaries.py`). A held line in `endings_held.json` that names no scene is the one judgement over the whole set: each leg reports it in its summary, not as a failure, and `endings-check` fails it. Locally with `--jobs 4` the unsplit `endings` took about 570 s and 100 imperfect seeds about 5 minutes; the legs of `endings` took 44 to 326 s, since a scene's search is one run of candidates in order and the heaviest scenes (`spread_maud_changing`, `spread_maud_grey`) alone took 4 to 5 minutes, which was the floor of a leg. Those two and `spread_sedge_none` are now searched in parts (#932): `app/gotobeds_app/sim/scenes/endings_split.json` names each scene and its parts (7, 8 and 3), a sharded leg searches the parts whose name hashes to it, each part a run of the scene's candidates in order, and a part that brings nothing is no failure in its leg. Each leg writes its scenes' parts and the parts that missed, and `endings-check` fails a scene whose every part missed (`tools/check_sweep_summaries.py`). Only a sharded run cuts a scene; a whole `--endings` run searches each scene in one go. A scene is listed only when its first hit is late, since the parts after the one that brings the beat still play until their own first hit or their end. Locally with `--jobs 4` the eight legs then took 92 to 112 s. `app/tests/gates/test_nightly_legs.py` holds that the legs are every shard of one split.

A failed, cancelled or timed-out nightly job opens an issue labelled `nightly-red` (the workflow's `report` job), or
comments on the one already open, with each failed job's `sim.violation` lines. Close it once a nightly is green again.

A new kind of condition or a new patron adds a class, and so one run per pull request in `app/tests/branch_contract/test_sim.py`;
a new branch in an existing class adds none. A new kind of steered run adds one run to `sim-sweep`'s slice.

A steered run aimed `traded` at a trade leaves the other trades that want the same remedy `left` when the shop holds fewer
of it than there are trades wanting it (`app/gotobeds_app/sim/branches/rivals.py`): the one `reed_salve` goes to the trade
aimed, and the three that want it are each reached in a run of their own, never in one. A run aimed at a calling back's
outcome takes that calling's winning bottle, and passes by any other keeping or calling back that would leave too few years
for the calling-backs aimed and not yet made (`room_after_next`), since the one at day 261 would otherwise take the last
years and the walk would come first (`app/gotobeds_app/sim/branches/steer.py`).

Every run reads out its estimated `minutes`: every command it plays priced by its kind (`beat_kind` in
`app/gotobeds_app/engine/beat.py`, the one classifier the `save.command` log line names too), one `MINUTES_<KIND>` constant per kind. The kinds are the ones the play time tool
measures, in the same unit, a command: serve, make, hand-over, each kind of night working, renew, wait, a Next that saw
a scene, let a visit go or closed a terms asking, trade, and every other command by its own kind. Those prices are the model's, and `--reach` reads the 10 to 14 hour band on them (`hours_model`), as a relative pacing check between policies and across changes, never as real playtime (docs/decisions/days.md, "Every played day is worth playing"). Real play is
measured apart, in `app/gotobeds_app/sim/story/measured.py`, never blended with them: the median gap before a command (with its
quartiles and n) from the API's `save.command` log lines, which carry the command's kind, its `beat` and `seconds_since` and nothing
about the player, gaps over `AWAY_SECONDS` dropped. A kind needs 5 commands to be priced there; a line from before `beat` was logged
does not say a Next's kind (scene, let go, closes terms), so those stay unmeasured. **The sample is two players, mostly days 1 and 2,
where cases are smallest, so measured minutes understate later play: read the band on `hours_model` until measured play
covers more than the first week.** `--reach` prints that limit once as `sim.measured_sample`. Each `sim.hours` line carries
`hours_model` and `hours_measured` side by side, the second over the measured kinds only with `unpriced_kinds` the kinds
the runs applied that it leaves out. `sim.hours_kind` splits both by season and kind (a serve or let-go at an ordinary
customer's counter is `customer_<kind>`), with the mean commands beside each and `source=model`, or `source=measured`
with `n`, `median` and `iqr`; an unmeasured kind's `hours_measured` is `unpriced`. A `total` row per season adds each
column (`app/gotobeds_app/sim/story/pacing.py`).

Each seeded run and each policy run in the sweep (beside its `sim.run` or `sim.pace` line) reads out night work against
open nights over every window of days in `app/gotobeds_app/sim/story/night_windows.json`, one `sim.night_window` line a
window: per night the jobs open and whether the night is open (`-` for a night the run never reached), the distinct jobs
open on any of its nights, how many of those fall due inside it, the open nights, whether the jobs outnumber the
nights, and the tightest run of nights inside it (`tightest`, `tightest_days`): over every run a to b, the jobs whose
every workable night lies in it less its open nights, at its largest. Above 0, no way of playing finishes every job in
that run, so the player must let one go; jobs outnumbering the window's nights alone can still all fit. A job is whatever the night's listings offer: a commission owed a threading, a releasing, a calling back or a
forgetting, or a ring on the wall from its due day until it gives way. Each takes the whole night, so a job is a night;
a stay-up's extra hours are not counted as a night. A new window is a row in the data file, with no code. A readout,
never a failure (`app/gotobeds_app/sim/story/nights.py`).

Beside it each run prints one `sim.slept_mornings` line: how many mornings its stay-ups and night releasings slept
through, how many of those fall on a day with no played-day entry in the content, and each of those as `night:day`. A
readout, never a failure (`app/gotobeds_app/sim/story/slept.py`).

And one `sim.cobb_again` line: per Assessor stage with an again-list, the showings of its scene and how many were past the end
of the list, each saying the list's last scene again. A readout, never a failure (`app/gotobeds_app/sim/story/cobb/again.py`).

## Play time

How long real play takes is measured from saves, not guessed: every command's row keeps when it was committed
(`committed_at`), and `tools/play_minutes.py` turns one or more saves into minutes per command, by the kinds the
simulator's readout prices (it replays each log through `engine.beat_kind`). The gap before a command is
charged to it. A gap over `AWAY_SECONDS` (printed with the result) is time away from the game and
is dropped, with each save's count and the minutes removed; a command with no earlier time, a save's first or one
beside a row older than the column, is unmeasured. Each kind's mean is printed beside the readout constant that prices
it, so the simulator's prices ("Simulator") can be set from the owner's and testers' play. From `app/`:
`PYTHONPATH=. python ../tools/play_minutes.py --database "$DATABASE_URL" [--save ID ...]`. Its test plays the
simulator's runs on the shipped content and stamps them from the seconds the running API measured between commands
(`app/tests/tools/fixtures/capture_minutes.py` captures them), so a content change never leaves it stale. The runs are
steered to the commands the readout prices (`app/tests/tools/fixtures/minutes_runs.py`), never left to a seed that happens to reach them.

The figures in `sim/story/measured.py` come from the api's `save.command` log lines instead, and `tools/measure_play.py`
reproduces them from a site's Loki (`kubectl -n loki port-forward svc/loki 3100`): from `app/`,
`PYTHONPATH=. python ../tools/measure_play.py --loki http://127.0.0.1:3100 --from 2026-11-30 [--to 2026-12-04]`. It reads each
line's `seconds_since`, drops gaps over the same `AWAY_SECONDS`, and prints the median, quartiles (inclusive method) and n per
kind and `beat`, with the counts dropped and unmeasured. A line from before the log named a `beat` is grouped under its kind
alone. It reads and prints only ids, kinds and seconds.
