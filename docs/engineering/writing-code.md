# Engineering: how code is written and gated

Part of how the code is built and shipped. The index is `docs/engineering.md`.

## Patterns

The aim behind every rule: **make bugs hard to create and easy to find.** Nystrom's *Game Programming Patterns*
(gameprogrammingpatterns.com: read the chapter, not a summary) and the Gang of Four apply; judging the fit matters more
than the pattern.

- **Fit pass before a new kind of thing** (a system, new data, a new roll or schedule): what is it an instance of,
  which row under `docs/systems/` already does that, and how do games usually solve it? Extend or combine; build new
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
- **A check is throwaway unless the break would be silent or can't be undone** ("Which tests are kept"). A fix is
  proven red before and green after, by a script or a test, and the proof goes in the commit text; a fixed bug gets no
  test of its own.
- **Tests come from a different agent than the code**, written from the contract, and are proven able to fail.
- **Structure and behaviour in separate commits.** A move or port lands byte-identical first.
- **Comments where an implementer needs them**: API surfaces carry their contract; implementation code only the rare
  "looks optimizable but isn't, because…". History goes in the commit and `decisions.md`.
- **Reviewers look for correctness and contract gaps only**, never "anything that could be better".
- **Each PR updates the docs its change makes true**: the area file under `docs/decisions/` or `docs/engineering/`
  (and its router line if a heading is added or renamed), the row's area file under `docs/systems/` (and `systems.md`'s line for it) and `year.md`.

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
| suppressions | none allowed without a rule name and a ` -- reason` on the line, and none over a whole file |
| doc citations | backticked paths in `systems.md` and its area files, the three routers and the `docs/engineering/` files resolve, or carry `<!--planned-->` |
| doc headings | every `docs/<path>.md, "<heading>"` citation in the tracked tree names a heading in that file, and every router entry links a heading to the file that holds it (`app/tests/gates/test_doc_headings.py`) |
| shown dates | a date is worded only in its formatter, the page's `dayText` or the server's `day_text`, so a date in a later game year says "next year": no other client source names `day_of_month` and no other server source spells a month (`app/tests/gates/test_date_words.py`) |
| names | the client cuts no person's name (a split or search of a value named `name`): the page says the API's `called` (`app/client/gates/no-name-cut.mjs`, with controls) |
| OpenAPI drift | the committed contract and generated client types match the app |
| household names | no tracked file names the household (names from a CI secret; skips locally) |
| per-test time | 4 s wall clock per test, including setup and teardown (Ostmere's ceiling; `app/tests/time_gate.py`); a test over it is run once more and fails only if it is over again; each retime is logged as a `test.retimed` line, and a test retimed on three nights is reported on the `nightly-red` issue without failing the run (`tools/retimes.py`) |
| test shards | every test id is collected by exactly one shard of `tests` (`app/tests/shards.py`; the `tests-cover` job) |
| render legs | every browser check in `app/client/render/` runs in exactly one `test:render:<leg>` script, and ci.yml's legs are those scripts (`app/tests/gates/test_render_legs.py`) |
| docs job | the `docs` job runs every test that reads a file under `docs/`, a gate that lists the tracked tree included (`app/tests/gates/test_docs_job.py`) |
| CI budget | the longest chain of pull-request jobs' `timeout-minutes` is at most 5, and the pull-request jobs, each matrix leg counted, are at most `PULL_REQUEST_JOBS` (18), a held count that fails over it and fails stale under it (`app/tests/gates/test_ci_budget.py`) |
| counted work | on a pull request, the Python calls of the content load, of a played command and of a replayed command are at most 2 times the merge base's (`tools/work_ab.py`, in the `pyright` job; counted, not timed, so a busy runner cannot move it). The limit's measured basis is in the tool. |

**Never raise a limit or loosen a check to get a change through; split, reduce or report.** A slow test is the exception
to splitting: ask first whether to keep it ("Which tests are kept"), then make it faster. Split, it passes the ceiling
and costs the same.

## Scope and test budget

A single-player web game with an API, played in sittings. **A pull request's CI takes about 5 minutes of wall clock**,
a docs-only one about a minute; each job's `timeout-minutes` is its budget. A unit test costs milliseconds. Locally,
and in every subagent, run the tests a change touches plus the gates; CI runs the rest, spread over the runner's
cores (`-n auto`), so no test may depend on another's state or order.

Each `tests` shard's limit is 3 minutes and it aims at about half that, setup included, so new content has room before
the limit. The shards are dealt by measured time: `app/tests/shards.py` names the directories of the first three, and the
last runs everything they don't, so a new test directory lands in it without a list to edit; re-deal when one shard's
measured time drifts well off the others'. Postgres is pulled and started in the background while Python installs. Each test process reads and checks
the shipped content once, through `gotobeds_app.services.shipped()`; a test calls `load_content` itself only to load
data of its own. Work that grows with the content (a whole game played per branch) runs per pull request for one
representative of each class, plus what the change touches where `changes` can tell, and nightly for all: `sim-sweep`,
`sim-floor` and `capture` are one job each that play a slice (docs/engineering/simulator.md, "Simulator";
docs/engineering/shipping.md, "Two sites, one database"), and a red nightly holds the next release. A test, or a parameter, that plays a whole game once per case of
one class carries `pytest.mark.nightly` on every case after the first of its class (`per_class` in `app/tests/nightly.py` marks
them from a list), and `GOTOBEDS_NIGHTLY`, which the nightly's `tests` job sets, runs them. Without it they are deselected, in
the shards and in a local run alike; `-m nightly` with it is the nightly's own selection. Splitting never fits more into the
budget: each leg pays its own minute of setup and queues against the account's concurrent-job cap, so the count of
pull-request jobs is held and only shrinks. A new job or leg is paid for by cutting one; if none can go, report it.
Each `tests` shard uploads its JUnit report (`junit-<shard>`, every test's time), so a shard's growth can be put down
to its tests.

**Keep each test under about 0.5 s locally** (`pytest -n 6 --durations=40`): CI runs about four times slower against the
4 s ceiling. A test that reads a played run's state (a route's end, a branch's reach, a walk to snapshot) plays it with
`play(..., checked=False)`, since the invariants of those runs are the sweep's, the route floor's and the seeded runs'
(`sim-sweep`, `sim-floor`, `test_shipped.py`); the seeded runs are checked a window of days to a test, and replayed in one
more. Reach a late state over HTTP with `tests/api/seeded.py`, never by walking commands, and wait for a lock with
`tests/pg.py`'s `wait_until_blocked`, never a guessed pause.

### Which tests are kept

Ask what could break unnoticed if the test were gone.

| If it came back | Keep |
|---|---|
| a save that is lost, refused or replays differently; a secret or a household name in the tree; a migration or a release lock that fails; a promise, count or date shown to the player that isn't true; an ending or visit nobody can reach | always |
| a rule not followed, noticed later (a villager speaks of something that didn't happen on this route) | one test of the whole rule over all the content it covers, never one per visit |
| wording, layout, one screen, one scene's lines, one number | nothing: it is seen in play and mended in the next release |

- **When a rule changes on purpose, its tests go with it**; a new one is written only if it meets the bar above.
- **A test is removed for a reason its pull request states**, for it or for a group that shares it: below the bar; its
  rule changed; a duplicate, naming the test that covers the same thing; or a change detector, red only on intended
  changes. Never by a coverage or mutation score, and never toward a target number.
- **Never removed:** guards on saves and stored data, migrations, secrets, household names, and the release and deploy
  locks. They may be made faster.
- **This is a trial, from 2026-12-26.** #1271 lists the defects that reached the owner before and since. If more reach
  them in the weeks after a cut, put back the kind of test that would have caught them.

Depth, for the tests that are kept, follows risk:

| Tier | Code | Tests |
|---|---|---|
| Logic | the engine (day, slots, commands, replay), minigame rules and solvers, the content loader and its checks, saves, anything that can lose progress | its rules, behaviour-level, blind where it is a contract |
| Glue | routes, registrations, config | one smoke test per entry point |
| Page | screens and components | render and look; no snapshot assertions |
| Tools | one-off scripts | none |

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
- **Measured smooth on a big screen before a page change ships**: frame rate at 3840×2160, pixel ratio 2. Left
  alone, it costs next to nothing: nothing endless runs by itself (`app/client/src/shell/idle.ts` moves it).
- **Logs** are logfmt to stdout through one setup every entry point uses: each run's start, finish, counts and
  failures; ids and counts, never player text or secrets. Anything stored outside stdout has a retention limit its
  writer enforces. Each committed command writes `save.command`: the save, its position, its kind, its `beat` (what
  `engine.beat_kind` says the command advanced: a scene, a let-go, a closing terms; a lookup on the command, no query)
  and the seconds since the save's previous command (left out when that one's time is unknown), never its payload. The same time is kept on
  the command's row, for as long as the save, since measuring play needs whole saves and log retention drops them.
  The page's playthrough reports are `page.event` lines the api writes, never stored ("Tracing a playthrough").
  A failure's `tb` is its innermost frames, joined outer to inner: when they do not fit the value cap the outer ones are dropped, never the raising frame.
