# Engineering: saves, replay and tracing

Part of how the code is built and shipped. The index is `docs/engineering.md`.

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
(`app/gotobeds_app/engine/stored/upgrades.py`) and read by every later build (`docs/decisions/days.md`, "The game is
deterministic; chance decides flavour only"). The gates in `app/tests/checkpoint_contract/` keep every stored format readable, from no player data,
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
the commands after it (`docs/decisions/days.md`, "The game is deterministic; chance decides flavour only"). How long one command takes against a late-game save is measured by `tools/replay_cost.py`: it
stores each simulator log as a real save, cut at the first command on days 30, 150, 284 and 417, and sends the next
Next, make or night working over HTTP, with no snapshot (the whole log replayed, as a read now does only when it
cannot use the checkpoint) and with one. The bound is 100 ms, past which a response stops feeling instant.

One read is the exception. While a walk-through is open (a guided First's, for the few moments it is up), reading the
place replays the save's whole log from the seed, bounded by the limit on long loads below. It is drawn by today's
rules, so after a rules change it can differ from what the player was shown.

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
  (405 by the day after the ending). Content added since makes games longer: on 2026-12-24 a part of that run (seeds 1
  to 15, without the shut-door player) reached 836, so the longest is at least that.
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

The cap bounds one save, and nothing prunes saves (`docs/decisions/account.md`, "The account is the browser"), so without a limit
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

## Tracing a playthrough

`python -m gotobeds_app.trace <save>` prints one save's playthrough as a timeline, one line per entry: its committed
commands from the database `DATABASE_URL` names, and its page reports (`docs/decisions/account.md`, "A playthrough is traced by
ids") from the Loki `GOTOBEDS_LOKI_URL` names, merged in time order. A `dwell` report is sent when its line is
replaced, so it is stamped with the moment the line left the screen, and `seconds` says how long it was there, not whether anyone was looking. Deleting
a save deletes its commands, after which the reader answers "no such save"; the page reports stay in Loki. `--follow` keeps polling every few seconds and
prints what arrives; a line Loki takes in late can print after a later one. Alloy ships the api pods' stdout with the
labels `namespace="gotobeds"` and `container="api"`, which the reader selects on (`app/gotobeds_app/trace/loki.py`).
Each site has its own Loki, so name both, comma-separated, to read a player whose requests went to both. With
`kubectl -n loki port-forward svc/loki 3100` in another terminal: `GOTOBEDS_LOKI_URL=http://127.0.0.1:3100`. Its test
reads a session a live harness played, with Loki's answer to the reader's query
(`app/tests/trace/fixtures/capture.py` captures it).
