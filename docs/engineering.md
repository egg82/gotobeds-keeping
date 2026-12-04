# Engineering

How the code is built and shipped. Ostmere (https://github.com/egg82/ostmere) is the owner's earlier agent-built game
on the same stack and the same two clusters; each rule below is one it learned, so here it holds from the first line
of code. Game rules are in `decisions.md`.

Paths below marked `<!--planned-->` are where code will go; the doc-citation gate fails a planned path that has
appeared and an unmarked one that hasn't.

## Shape: API first, one image, pods split by what scales

The game is a server-authoritative API with the page as one client of it. Every player action is an HTTP call that
the server validates against the rules and records; the page draws what the API returns and never decides an outcome
itself. The contract is `app/client/generated/openapi.json`, committed, and the client's types are generated from it; CI fails when the
two drift.

One container image, several commands, each run by its own Kubernetes workload so each scales on its own:

| Workload | Command | Scales on | Notes |
|---|---|---|---|
| `api` Deployment | `python -m gotobeds_app.api` | requests | Stateless; replicas behind the gateway. Holds no shared state in process memory. |
| `web` Deployment | `python -m gotobeds_app.web` | page loads | Serves the page bundle and the assets volume (read-only). The only workload that mounts the volume. |
| `migrate` init container | `python -m gotobeds_app.db migrate` | n/a | Runs before `api` starts, from the same image. |
| save check init container | `python -m gotobeds_app.api.save_check` | n/a | Runs after `migrate`, before `api` starts, from the same image: see "The save check". |
| `jobs` | `python -m gotobeds_app.jobs <name>` | work queued | A worker Deployment or CronJob, added only when the first background work exists (retention, LLM lines if any). A job claims its work in Postgres before doing it. |

The web process only answers requests: no background loops in `api` or `web`. A new kind of work that would grow on
its own gets its own command and workload rather than a thread inside one that exists.

## Two sites, one database

The game runs at two sites (two clusters) at once, as Ostmere does, against one writable Postgres replicated between
them. Each site's pods list both database hosts, their own site's first; libpq keeps the writable one. A failover
turns the old primary read-only, so a request that meets one is replayed once or answered 503; Ostmere's design and
what it rejected are in its `docs/decisions/saves.md`<!--external-->, and the code ports with the database layer.

During a deploy the old and new builds answer at once and the gateway balances per request. So every response names
its build in a header, the page loads only its own build's bundle, a save is written by one request at a time and only
forward, and a pod asked for a save last written by a newer build answers `save_unavailable` and writes nothing.

Test fixtures name sites `site-a` and `site-b`, never a real one. The client's API fixtures are JSON captured from
the running API (each set's `capture.py` under `app/client/test/*/fixtures/`), never shapes written by hand. The API
deals every new save a random seed and has no field to name one, so each capture writes its `SEED` into the save's row
before the first command, and a recapture of unchanged code
writes the same bytes: a fixture moves only when the game's answer for its seed moves. A counter scenario that needs
another draw passes `seed=` to `play`. Changing `SEED` moves fixtures by design; recapture them all together.
`tools/check_capture.py` is the check: the `capture` job of `ci.yml` and of the nightly workflow (the nightly's failure
opens an issue). A set's three captures run side by side, about 25 s locally for every set. For every set in
`tools/capture_sets.py` it captures twice, each over an empty database, and requires the two and the committed files to be equal once the fields that set lets vary are normalised (save ids; the front's timestamps,
by rank, and transfer codes), so a content or contract change that moves an answer is recaptured in its own PR, with the
client expectations it moves. The sound set is outside it: it reads a cut asset set, which CI does not hold.

## The pipeline

Every change reaches `main` through a pull request, and branch protection requires a `ci-ok` job that fails unless
every job the run was meant to run passed. `.github/workflows/ci.yml` runs tests (on a `postgres:18`
service, production's version) in three shards, with a `tests-cover` job that proves the shards collect every test exactly once, strict pyright, the client's build and tests, the counter's phone layout and every screen's controls against the action vocabulary in a headless browser (`app/client/render/`, three legs), the simulator's `--seeds 0` sweep and `--floor` check (two parallel jobs), the capture check (`capture`, every set), the structural gates and an image build.
A pull request that touches only `docs/` or top-level Markdown runs the doc gates alone.

On `main` the image is pushed by digest, and once `ci-ok` is green `release` tags it `main-<sha8>-<commit ts>` in
`ghcr.io/egg82/gotobeds-keeping`. Flux image automation in the cluster repo picks the newest `main-` tag and rolls
both sites. Secrets live in the cluster's secret store, read by External Secrets, never in either repo; the workflow
names them, never their values.

## Assets

Bought art (Time Fantasy and the other packs) never enters git, the image or any public place, because this repo and
its image are public. It lives on an RWX assets volume at each site, mounted read-only by `web` and served at
`/assets/` under versioned URLs. Git holds the code that cuts and picks it (`tools/assets/`, ported from
the mock-up's cutting scripts), never its output. A cut set is `<kind>/<id>.png`, and `<kind>/<id>.mp3` for the music and ambience (cut and levelled with ffmpeg),
plus a `manifest.json`<!--external--> holding each file's sha256, a sound's loop points and a digest of the source packs. It also holds what the tooling draws in code from the packs' palette:
the 9-slice UI frames (`frames/`) and the window backdrops (`scenery/view_*`). One run of `tools/assets/seed.sh` copies it to every site in `SITES`,
checks file counts and bytes per kind, and refuses a volume that holds more files of a kind than the set unless
given `--force`. Small UI files (favicon, icons, the web fonts in `app/client/src/fonts/`: Pixelify Keeping, a
derivative of Pixelify Sans, and Atkinson Hyperlegible, each with its OFL text) stay in git, and so do the README's screenshots of
the game (`docs/screenshots/`, owner, 2026-11-30). Before any art work, load
the `sprite-catalog`<!--external--> skill. Intake of new packs follows the game-assets README on the NAS.

## Patterns

The aim behind every rule: **make bugs hard to create and easy to find.** Nystrom's *Game Programming Patterns*
(gameprogrammingpatterns.com: read the chapter, not a summary) and the Gang of Four apply; judging the fit matters more
than the pattern.

- **Fit pass before a new kind of thing** (a system, new data, a new roll or schedule): what is it an instance of,
  which row of `docs/systems.md` already does that, and how do games usually solve it? Extend or combine; build new
  only when nothing fits, and say why on the issue's "Fits into:" line. Tweaks to lines, art and numbers need none.
- **The usual shapes here:** Command for player actions (a save is its seed plus the command log, so replay and the
  simulator come free); Type Object and data files for content (a new villager, ingredient or case is data, not a
  class); one pure rules module per minigame with its solver beside it; seeded shuffle bags from one source per save.
- **Shared systems sit behind a service locator** with Null Object defaults, from the first one.
- **Don't:** singletons or module globals for shared systems; god objects; inheritance trees for content kinds;
  behaviour decided by matching words in text.

## How code gets written

Agents write most of this code, and measured evidence says prompting doesn't stop agent code from eroding; only
structural checks hold. So:

- **A rule that can be a gate is one.** A gate checks structure (paths, symbols, ids, explicit fields), never the
  wording of prose.
- **Every gate proves it can fail** in the change that adds it (a planted violation goes red), and asserts it scanned
  a non-empty input.
- **Every defect becomes a permanent guard**: the fix lands with the test that would have caught it.
- **Tests come from a different agent than the code**, written from the contract, and are proven able to fail.
- **Structure and behaviour in separate commits.** A move or port lands byte-identical first.
- **Comments where an implementer needs them**: API surfaces carry their contract; implementation code only the rare
  "looks optimizable but isn't, because…". History goes in the commit and `decisions.md`.
- **Reviewers look for correctness and contract gaps only**, never "anything that could be better".
- **The orchestrator edits the shared single-file docs** (`systems.md`, `decisions.md`, `CLAUDE.md`, this file) from
  the doc deltas its writers report.

## Structural gates

They arrive with the first code, and a new repo starts with every held list empty: nothing is grandfathered, so a
violation is fixed, never ledgered. `app/tools/gates.sh` runs every row; the Python gates are `app/tests/gates/`, each
with a planted violation proving it can fail.

| Gate | Limit |
|---|---|
| file size (Python and client source) | 300 lines |
| function size (Python and client) | 80 lines |
| directory width | 20 files per directory |
| package boundaries | package-to-package imports; a new edge fails until added to `ALLOWED`; the engine and the minigame rules import nothing but themselves and the stdlib |
| suppressions | none allowed without a rule name and a ` -- reason` on the line |
| doc citations | backticked paths in this file and `systems.md` resolve, or carry `<!--planned-->` |
| OpenAPI drift | the committed contract and generated client types match the app |
| household names | no tracked file names the household (names from a CI secret; skips locally) |
| per-test time | 4 s wall clock per test, including setup and teardown (Ostmere's ceiling; `app/tests/time_gate.py`); a test over it is run once more and fails only if it is over again; each retime is logged as a `test.retimed` line, and a test retimed on three nights turns the nightly red (`tools/retimes.py`) |
| test shards | every test id is collected by exactly one shard of `tests` (`app/tests/shards.py`; the `tests-cover` job) |
| render legs | every browser check in `app/client/render/` runs in exactly one `test:render:<leg>` script, and ci.yml's legs are those scripts (`app/tests/gates/test_render_legs.py`) |
| docs job | the `docs` job runs every test that reads a file under `docs/`, a gate that lists the tracked tree included (`app/tests/gates/test_docs_job.py`) |
| CI budget | the longest chain of pull-request jobs' `timeout-minutes` is at most 5 |

**Never raise a limit or loosen a check to get a change through; split, reduce or report.**

## Scope and test budget

A single-player web game with an API, played in sittings. **A pull request's CI takes about 5 minutes of wall clock**,
a docs-only one about a minute; each job's `timeout-minutes` is its budget. A unit test costs milliseconds. Locally,
and in every subagent, run the tests a change touches plus the gates; CI runs the rest, spread over the runner's
cores (`-n auto`), so no test may depend on another's state or order.

Each `tests` shard's limit is 3 minutes and it aims at about half that, setup included, so new content has room before
the limit. The shards are dealt by measured time: `app/tests/shards.py` names the directories of the first two, and the
last runs everything they don't, so a new test directory lands in it without a list to edit; re-deal when one shard's
measured time drifts well off the others'. Postgres is pulled and started in the background while Python installs. Each test process reads and checks
the shipped content once, through `gotobeds_app.services.shipped()`; a test calls `load_content` itself only to load
data of its own. Work that grows with the content (a whole game played per branch) runs per pull request for one
representative of each class and nightly for all ("Simulator").

**Keep each test under about 0.5 s locally** (`pytest -n 6 --durations=40`): CI runs about four times slower against the
4 s ceiling. A test that reads a played run's state (a route's end, a branch's reach, a walk to snapshot) plays it with
`play(..., checked=False)`, since the invariants of those runs are the sweep's, the route floor's and the seeded runs'
(`sim-sweep`, `sim-floor`, `test_shipped.py`); the seeded runs are checked a window of days to a test, and replayed in one
more. Reach a late state over HTTP with `tests/api/seeded.py`, never by walking commands, and wait for a lock with
`tests/pg.py`'s `wait_until_blocked`, never a guessed pause.

Test depth follows risk:

| Tier | Code | Tests |
|---|---|---|
| Logic | the engine (day, slots, commands, replay), minigame rules and solvers, the content loader and its checks, saves, anything that can lose progress | behaviour-level, written first, blind where it is a contract |
| Glue | routes, registrations, config | one smoke test per entry point |
| Page | screens and components | render and look; no snapshot assertions |
| Tools | one-off scripts | none |

## Simulator

Plays the content through the engine with seeded players. It fails only on invariants: a commission whose ingredient
never arrives in its window, a case with no solution or with a shortcut, a calendar date that doesn't hold, a
softlock, a branch no player can reach (one run per state a `when` names, steered into it). Rhythm (how full the days are, how often the horror shows) is a printed readout, never a threshold. An
invariant the engine can't express yet is printed as not checked, never passed.

A seeded run plays to the day after the last played day. A player who says yes to every working walks into the marsh
before the ending day (the obliging player at seed 3 does, on day 241) and plays on through the walk like any ending.
Since that depends on tuning, the walk is also played under the same checks from a direct state per pull request
(`app/tests/sim_contract/test_walk.py`).

`python -m gotobeds_app.sim [--seeds N] [--days D] [--jobs J] [--floor | --reach | --endings]` runs it; `--seeds 0` runs only the cases, every steered branch and
every name, Cobb's stage scenes and Wat's warning on the work-hard schedule (`app/gotobeds_app/sim/scenes/assessor.py`), then checks that every visit in content comes, and every case it carries is taken on, in one of those steered
runs (`app/gotobeds_app/sim/branches/reached.py`): the check to run before pushing content with a new `when` or a new
visit. `--jobs` plays the seeded, branch, Assessor, pace, name, floor and reach runs across that many processes
(`app/gotobeds_app/sim/branches/pool.py`), with the same output; `sim-sweep`, `sim-floor` and the nightly's `simulate`, `floor` and `reach`
pass the runner's cores, since played one by one they ran past their timeouts. A search that stops at its first hit
(the Assessor's visits; the floor's let-go routes, one more per unsaved visit a round) tries candidates in rounds, so it finds the same run. What runs where:

| Check | Pull request | Nightly (`.github/workflows/nightly-sim.yml`) |
|---|---|---|
| the cases, every steered branch and every name (`--seeds 0`), and the route floor (`--floor`) | each as its own job in `ci.yml` (`sim-sweep`, `sim-floor`), failing on any violation | the same two, beside the seeded players and as its own job |
| seeded players | seeds 1 to 3, to the morning after the ending day (`app/tests/sim_contract/test_shipped.py`, `per_pr_day`) | seeds 1 to 300, over every played day, the year after the ending included |
| steered branches (`check_branches`) | one per class, the one whose gated beat comes earliest (`app/tests/branch_contract/test_sim.py`, `_class`): every `"declined"` is one class; any other state is classed by the kind of condition steered, the patron it hangs on, and whether other conditions are steered beside it | every branch: `simulate` calls `check_branches(library)` with no filter |
| the steering itself: each ending of an ask, each trust band, a hold band, a branch out of reach going red | all (`app/tests/branch_contract/test_sim.py`) | by the full sweep |
| the route floor (`app/gotobeds_app/sim/branches/floor.py`): every ending and way reached with any one visit counting toward it, or that one of those waits on, let go | the routes on file name real content and cover every ending, the held list names real failures, and the check going red, on short runs to Lettice's coat (day 33) and Wat's way (day 152) (`app/tests/branch_contract/test_floor.py`) | every target, as its own job (`python -m gotobeds_app.sim --floor`) |
| how often each player policy's runs reach each ending, against the `reach` of the row it aims at (`app/gotobeds_app/sim/policies/`) | the policies on file name real endings and play, and the readout prints each ending beside its target (`app/tests/sim_contract/test_policies.py`) | seeds 1 to 100 of every policy and variant (the careful player's `diagnosis_error` and let-go `miss` are data in `policies.json`), as its own job (`python -m gotobeds_app.sim --reach`), printed, never a failure |
| Ebba's pace (`app/gotobeds_app/sim/story/pace.py`): the yes-to-everything policy ends at the back step with her line there played, one patron's way at post 6 to post 1, and each scene that waits on the step comes in a run that reaches it (the yes policy or a named route) or is held (`app/gotobeds_app/sim/story/pace_held.json`) | the check going red on a threshold the yes policy cannot reach and on a policy ending elsewhere than it names (`app/tests/sim_contract/test_policies.py`), and in `sim-sweep` over the policies' own runs | the same, in the full sweep |
| the introductions (`app/gotobeds_app/sim/branches/introduced.py`): over a steered play of the first days, each introduction comes before the first moment its control or mechanic is needed, and no state's only way forward is a greyed control | the check going red on a planted late introduction and on a state whose only way on is greyed (`app/tests/intro_contract/test_sim.py`), and in `sim-sweep` | the same, in the full sweep |
| the shop (`app/gotobeds_app/sim/branches/shop.py`): a player who never opens the back room reaches The shop on the ending day, every invariant held | the check going red on a planted forced working, over a short run (`app/tests/sim_contract/test_shop.py`); the full run is about a second, over a pull request's per-test budget | every seed, beside the seeded players (`simulate`) |
| band-keyed terms, names on Ebba's list, cases | all (`app/tests/branch_contract/`, `app/tests/sim_contract/`) | all |
| every visit and case reached by a steered run, or a pool visit by the draw over seeds 1 to 50 (`check_reached`) | the check going red on a planted gated visit no run reaches and an unplaced one, and on a pool visit whose `when` never holds, one in no bag and one the draw starves (`app/tests/branch_contract/test_reached.py`), and in `sim-sweep` over every steered run | by the full sweep |
| the ending reached keeping to its rule (`app/gotobeds_app/sim/story/endings.py`); the endings' scenes are walked by `app/tests/ending_contract/` | every step of seeds 1 to 3, to the morning after the ending day | every step of seeds 1 to 300 |
| every scene that waits on an ending, its colouring, its door or its fiction, comes in a run steered to it (`app/gotobeds_app/sim/scenes/endings.py`), those no run reaches yet held in `app/gotobeds_app/sim/scenes/endings_held.json` | each ending reached by a route on file (`--floor`), printed as `per-scene: nightly`; the check going red on a planted scene no route brings (`app/tests/branch_contract/test_ending_scenes.py`) | every scene, as its own job (`python -m gotobeds_app.sim --endings`) |
| Cobb's stage scenes and Wat's warning (`app/gotobeds_app/sim/scenes/assessor.py`), those no run reaches yet held in `app/gotobeds_app/sim/scenes/assessor_held.json` | every one in `sim-sweep`, and the check going red on a stage the schedule can't bring (`app/tests/branch_contract/test_assessor_reach.py`) | by the full sweep |

A failed, cancelled or timed-out nightly job opens an issue labelled `nightly-red` (the workflow's `report` job), or
comments on the one already open, with each failed job's `sim.violation` lines. Close it once a nightly is green again.

A new kind of condition or a new patron adds a class, and so one run per pull request; a new branch in an existing
class adds none.

Every run reads out its estimated `minutes`: every command it plays priced by its kind (`beat_kind` in
`app/gotobeds_app/engine/beat.py`, the one classifier the `save.command` log line names too), one `MINUTES_<KIND>` constant per kind. The kinds are the ones the play time tool
measures, in the same unit, a command: serve, make, hand-over, each kind of night working, renew, wait, a Next that saw
a scene, let a visit go or closed a terms asking, trade, and every other command by its own kind. Those prices are the model's, and `--reach` reads the 10 to 14 hour band on them (`hours_model`), as a relative pacing check between policies and across changes, never as real playtime (docs/decisions.md). Real play is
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

## The save check

A new build must carry every live save forward. The check is an init container after `migrate`, on the same image, env
and memory limit. It does what a read does with every live save (the load in `api/save_views.py`: the checkpoint,
through the upgrade chain, then the commands after it; then the summary and the state view), logging
`saves.check save= position= commands= format= outcome= reason= cause=` for each save that is not newer and
`saves.check.done total= ok= failed= newer= seconds=` at the end. `format` is the stored form of the save's checkpoint.
It never starts from a snapshot: another pod's read may have left one under the same rules after passing over the
checkpoint, which would hide what the check is for. A save whose read had to pass over its checkpoint for the whole log
fails as `outcome=fallback` even when that log replays: a missing or broken upgrade step, caught on real data before
any player meets it. The line says which: `reason=snapshot_unread` at the checkpoint's position with the chain's
`cause` ("no step for FORMAT 1->2", "UPGRADES[1] failed: KeyError", "FORMAT 3 is outside 1..2", or "the stored form
does not decode at FORMAT 2"), or `reason=tail_refused` at the refused command's position with the rules' code as
`cause`. It exits 1 when a save fails,
so the new pods stay in `Init:Error` and, with `maxUnavailable: 0`, the old pods keep serving. A save last written by a
newer release is counted in `newer`, never judged. The database session is read-only, so the check cannot write a
snapshot or anything else. It lives in `api/` because the saves package may not import the api. An unexpected error
logs its class name only: a save carries text a player typed.

## Checkpoints

A save's checkpoint is the state its last command gave, stored at the engine's `FORMAT`
(`app/gotobeds_app/engine/stored/upgrades.py`) and read by every later build (`decisions.md`, "The game is
deterministic"). The gates in `app/tests/checkpoint_contract/` keep every stored format readable, from no player data,
each with a planted control:

- **Stored form:** a hash of `State`'s stored form must be the one recorded for `FORMAT` (`test_schema.py`). A change to
  a field on `State` or anything it holds fails until `FORMAT` goes up, `UPGRADES` gains the step from the old format,
  the new hash is recorded and the new format's goldens are written.
- **Chain:** every format from `OLDEST_FORMAT` below `FORMAT` has a step (`test_chain.py`).
- **Goldens:** simulator states stored once per format under `golden/<format>/` load through the chain and render
  under the current content (`test_golden.py`). Write a new format's with
  `python -m tests.checkpoint_contract.write golden` from `app/`; a format's goldens are never rewritten.
- **Shipped ids:** `ids.json` records every content id of a kind a state can hold (`held.py`) that any release has
  shipped. It only grows: a change that adds such an id runs `python -m tests.checkpoint_contract.write ids` from
  `app/`, as it regenerates `openapi.json` for a contract change. An id it records that the content no longer has fails
  `test_ids.py` unless an `UPGRADES` step handles it and names it in `Step.removes`. Every string a `State` stores is
  classified in `held.py` as such an id or as free text with its reason, so a new field cannot slip past. Since every
  merge to `main` releases and the record only grows, it holds at least the last release's ids, with no network or
  database.

## Replay cost

Every request rebuilds the save's state by replay, from its checkpoint, or the snapshot a replaying read left, over
the commands after it (`decisions.md`, "The game is deterministic"). How long one command takes against a late-game save is measured by `tools/replay_cost.py`: it
stores each simulator log as a real save, cut at the first command on days 30, 150, 284 and 417, and sends the next
Next, make or night working over HTTP, with no snapshot (the whole log replayed, as a read now does only when it
cannot use the checkpoint) and with one. The bound is 100 ms, past which a response stops feeling instant.

To rerun: start the api alone against a scratch database in a scope holding it to the pod's memory limit (192 MiB, the
`api` container in the cluster repo's `gotobeds/api.yaml`<!--external-->; the pod sets no CPU limit, and one uvicorn
worker uses one core), e.g. `systemd-run --user --scope -p MemoryMax=192M python -m uvicorn
gotobeds_app.api.app:create_app --factory --port 8991`, then from `app/`:
`PYTHONPATH=. python ../tools/replay_cost.py --api http://127.0.0.1:8991 --database postgresql+psycopg://…`. The
nodes are slower than a desktop, so scale by each node's factor: the same in-process replay timed in a pod of the
deployed image on that node, with the api's limits, against the desktop.

Measured 2026-12-01 on a shared Ryzen 7 7800X3D, 40 samples per case, milliseconds, each cell the slowest of the three
kinds, the longest simulator log first (then a player who sat an hour in every slot, at seed 40, 320 commands by day
284; with that sit gone the longest is the random player's at seed 1, 247; seeds 1 to 3 give 144 to 206;
no run of seeds 1 to 40 plays more than nine commands after day 284, since the chapter skip passes empty days without a
command):

| Log at | Whole log: POST p50 / p95 | Snapshot: POST p50 / p95 | Seeds 1 to 3, whole log: POST p50 |
|---|---|---|---|
| day 30 | 22 / 27 | 9 / 9 | 11 to 18 |
| day 150 | 49 / 54 | 11 / 14 | 26 to 33 |
| day 284 | 63 / 69 | 10 / 11 | 25 to 42 |
| day 417 | 58 / 64 | 6 / 7 | 23 to 37 |

The nodes replay 1.6 to 1.8 times (site-a's Ryzen 9 9955HX nodes), 3.9 to 4.9 times (the Xeon E5-2697 v4 nodes) and
3.1 to 4.1 times (site-b's Ryzen 9 9955HX nodes) slower than the desktop, so without snapshots a day-284 command took about 100
to 310 ms, and
with them the slowest case's p95 is about 70 ms on the slowest node. Scaling the whole request by the CPU factor
overstates the database's share, so these are upper bounds.

Those figures ran against a local database, so they leave out the network: a request also waits once per database
round trip. Round trips are counted at the socket by `app/tests/db/wire.py`, and a command's count is pinned by
`app/tests/achievements_contract/test_keep_http.py`:

| Request | Round trips (before 2026-12-03) | What they are |
|---|---|---|
| GET of the state | 3 (3) | the pool's check (`SHOW transaction_read_only`), the session, the load |
| POST command, save holding a jar | 10 (12) | those 3; BEGIN, the lock (which reads the last command's time), the client's daily count of commands (`daily_tries`, the limit on commands below), the command's insert, the count with the checkpoint and the place, COMMIT; the jars' insert, autocommitted |
| POST command, no jar yet | 9 (9) | the same without the jars' insert, which is skipped when there is nothing to record |

The per-round-trip cost from the database's far site is `app/gotobeds_app/db/unit.py`'s figure of about 11 ms, the
repo's claim and never measured. At that figure a GET waits about 33 ms, and a command on a save holding a jar about
110 ms (132 ms before), 99 ms without a jar. **The far site's commands do not meet the 100 ms bound:** 110 ms of
waiting comes before any replay, which takes 6 to 11 ms with a snapshot on the desktop and more on the nodes.
What remains is the ten round trips by name: the pool's check, kept on every checkout so a failover's read-only
connection is never lent; the session lookup; the load; BEGIN; the lock; the daily count of commands; the command's
insert; the count with the checkpoint and the place; COMMIT; and the jars' insert. A client's first command of a UTC day pays one more, the
trim of old daily counts.

Real waits, from each site's api access lines (`http.request`, the `ms` field, status 200), over everything its Loki
held on 2026-12-03, before this change:

| Site | POST command: n, p50 / p95 / max | GET state: n, p50 / p95 / max |
|---|---|---|
| site-a | 97, 29 / 37 / 48 ms | 14, 12 / 36 / 41 ms |
| site-b | none | none |

At 8 to 12 round trips a command, site-a's p50 of 29 ms rules out 11 ms a round trip there: site-a is the database's
near site, and real play has gone through it. site-b served no command or state request (7 POSTs in 7 days, none of
them commands), so the far site's real wait is unmeasured.

A save's log is capped at `MAX_COMMANDS` (`app/gotobeds_app/saves/interface.py`), 15000 commands, set between these
figures, all measured 2026-12-03:

- **Play: 412.** The longest log of seeds 1 to 300 of the random, diligent, obliging and shut-door players and of every
  policy variant, each played to day 430 with `checked=False`: the `aims_one` policy aiming at `sent_home`, seed 51
  (405 by the day after the ending).
- **Time: about 7,300.** The most commands a year's open hours allow when every command spends the least time one can.
  Across days 1 to 429, summing `SLOT_HOURS` (morning 4, afternoon 4, night 6) over every slot `is_shut` leaves open
  gives 6,006 open hours in 1,287 open slots. One `wait` of one hour per hour, plus one `end_slot` per slot, is
  6,006 + 1,287 = 7,293. Staying up every night adds `NIGHT_WORK_HOURS` (6) and the `stay_up` itself, 7 a night, for
  about 10,300. `is_shut` was asked of a new game's state, so a slot that later state shuts or opens is not counted.
  **The bound moves with the shortest time a command can spend:** a change that adds a command spending no time, or
  steps shorter than an hour, raises it, and the cap must be checked against it again. Commands that spend no time and
  can repeat (`introduce_shop` toggles) are what the cap exists to stop.
- **Memory: about 95,000.** Before a load read only the tail, a GET of a save with a current snapshot peaked at
  132 MiB at 50,000 commands, and at 100,000 the pod was OOM-killed under its 192 MiB limit; the hunt that found it
  put the line at about 95,000.
- **At the cap,** under the pod's memory limit on the same desktop: a GET of the state with no snapshot (replaying the
  whole log) peaked at 87 MiB and took 1.5 to 1.9 s; with one, 69 MiB and 22 ms. The idle api holds 68 MiB. A load
  reads only the commands after where it starts, so that case does not grow with the log. On the slowest nodes the
  whole-log case scales by the factors above. Since every build reads the checkpoint a command left, a deploy no longer
  brings it: it comes only for a save with no checkpoint, or one the read must pass over, which the save check holds
  back. What bounds it is a per-process limit on long loads, those with more than `PEEK` commands to fetch
  (`app/gotobeds_app/saves/service.py`): each holds a permit of a gate sized to half the pool's connections
  (`app/gotobeds_app/db/gate.py`) until its request ends, waits for one holding no connection, and answers 503
  `save_unavailable` when none comes within the pool's checkout budget, so other requests always have the other half.

Change the cap only by redoing this arithmetic, never by feel.

The cap bounds one save, and nothing prunes saves (`decisions.md`, "The account is the browser"), so without a limit
on commands one client could store rows as fast as the server takes them: about 241 a second from one client to one
process on the desktop, which fills the 5 GiB Postgres volume (the cluster repo's
`postgres-ha/pg-cluster.yaml`<!--external-->) in two to eight days. A client may send `COMMANDS_PER_CLIENT`
(`app/gotobeds_app/accounts/interface.py`), 5,000, in one UTC day, counted under the same keyed hash as the account
and code limits. The count is one row per client and day (`daily_tries`), bumped by one statement inside the append's
own transaction, so a command pays one round trip for it and a refused one is rolled back uncounted; a client's first
command of a day also deletes every count from before yesterday, so the table holds at most two days. Set against:

- **Real play: 30 and 37.** The most commands any client sent in one UTC day in Loki's history, which holds lines from
  2026-11-30: 30 on the busiest day across all clients, and 37 for the busiest single save in a day (measured
  2026-12-03).
- **The simulator's fastest whole game: 124.** The shortest log of seeds 1 to 300 of the random, diligent and obliging
  players and of every policy variant, each played to the morning after the ending day with
  `checked=False`: the random player, seed 228 (measured 2026-12-03). 5,000 is about 40 such games a day, and about
  12 of the longest (403 by then).
- **Storage: about 0.56 MiB a client a day.** A command row with its indexes is about 117 bytes, so a client held at
  the limit every day would take about 25 years to fill an empty 5 GiB volume, and a hundred such clients about three
  months. A client with many addresses is that many clients (an IPv6 /64 counts once); the rate makes filling the
  volume slow and visible, not impossible.

The limit moves with play: a change that makes a whole game take many more commands must check it against this again.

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

## Tracing a playthrough

`python -m gotobeds_app.trace <save>` prints one save's playthrough as a timeline, one line per entry: its committed
commands from the database `DATABASE_URL` names, and its page reports (`decisions.md`, "A playthrough is traced by
ids") from the Loki `GOTOBEDS_LOKI_URL` names, merged in time order. A `dwell` report is sent when its line is
replaced, so it is stamped with the moment the line left the screen, and `seconds` says how long it was there, not whether anyone was looking. Deleting
a save deletes its commands, after which the reader answers "no such save"; the page reports stay in Loki. `--follow` keeps polling every few seconds and
prints what arrives; a line Loki takes in late can print after a later one. Alloy ships the api pods' stdout with the
labels `namespace="gotobeds"` and `container="api"`, which the reader selects on (`app/gotobeds_app/trace/loki.py`).
Each site has its own Loki, so name both, comma-separated, to read a player whose requests went to both. With
`kubectl -n loki port-forward svc/loki 3100` in another terminal: `GOTOBEDS_LOKI_URL=http://127.0.0.1:3100`. Its test
reads a session a live harness played, with Loki's answer to the reader's query
(`app/tests/trace/fixtures/capture.py` captures it).

## Rules from day one

- **Postgres 18 from the first table**, C collation. SQL lives only in `db/`, through SQLAlchemy Core into typed
  records; the schema changes only by a new Alembic revision, expand-then-contract, since the build already running
  must still work on the new schema.
- **Typed and checked.** Pyright strict on every Python package; the client is TypeScript from its first file, bundled,
  with API types generated from the committed contract.
- **One injectable clock.** Never `now()` in SQL or in game logic; game time is the save's own, advanced by commands.
- **Accounts are the game's own**: an anonymous cookie session per browser, joined across devices by a transfer code
  (Ostmere's design). No external sign-in.
- **A value the server and the page both need lives in one data file**, or the server serves it.
- **Generated files never share a directory with hand-edited ones.**
- **A long cache only on a URL that changes with its content.**
- **Measured smooth on a big screen before a page change ships**: frame rate at 3840×2160, pixel ratio 2.
- **Logs** are logfmt to stdout through one setup every entry point uses: each run's start, finish, counts and
  failures; ids and counts, never player text or secrets. Anything stored outside stdout has a retention limit its
  writer enforces. Each committed command writes `save.command`: the save, its position, its kind, its `beat` (what
  `engine.beat_kind` says the command advanced: a scene, a let-go, a closing terms; a lookup on the command, no query)
  and the seconds since the save's previous command (left out when that one's time is unknown), never its payload. The same time is kept on
  the command's row, for as long as the save, since measuring play needs whole saves and log retention drops them.
  The page's playthrough reports are `page.event` lines the api writes, never stored ("Tracing a playthrough").

## Shared machines

The host, the CI runners and both clusters are shared with other sessions and the household's services. Before a
suite, a test container, a pipeline or an API burst, check who else is busy (method in the `fanout-craft` skill,
`references/shared-resources.md`<!--external-->).

## Where things are

| What | Where |
|---|---|
| Repo, CI, queue | GitHub; the queue is the Gotobed's Keeping: Work board, https://github.com/users/egg82/projects/4 |
| Design doc | https://claude.ai/artifact/BBHDj4pSQ38nyPdA6FXHgc |
| Story bible | https://claude.ai/artifact/QxE5susjhirjYvgNyMwGw7 |
| Minigame mock-ups (logic and solver to port) | https://claude.ai/artifact/5TDS1JnQuVUQ8q4m13XUy9, source outside the repo |
| Screen mock-ups with the real art | https://claude.ai/artifact/HuV3YhhEYW8UPM4hvZKR2K, source and cutting scripts outside the repo |
| Deploy | the cluster repo, via Flux, at both sites |
