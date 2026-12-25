# Engineering: shape, sites and shipping

Part of how the code is built and shipped. The index is `docs/engineering.md`.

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
forward, and a pod asked for a save last written by a newer build answers `save_unavailable` and writes nothing, logging one `save.refused` line with the save id, its
stored release, its own release and the reason.

Test fixtures name sites `site-a` and `site-b`, never a real one. The client's API fixtures are JSON captured from
the running API (each set's `capture.py` under `app/client/test/*/fixtures/`), never shapes written by hand. The API
deals every new save a random seed and has no field to name one, so each capture writes its `SEED` into the save's row
before the first command, and a recapture of unchanged code
writes the same bytes: a fixture moves only when the game's answer for its seed moves. A counter scenario that needs
another draw passes `seed=` to `play`. Changing `SEED` moves fixtures by design; recapture them all together.
`tools/check_capture.py` is the check: the `capture` job of `ci.yml` and of the nightly workflow (the nightly's failure
opens an issue, and a red nightly holds the next release). A set's three captures run side by side, and the counter's captures are five sets (its `capture.py`'s parts). In `ci.yml` the job is one leg that plays a slice (`--slice`, `slice_sets` in
`tools/capture_sets.py`, which `app/tests/tools/test_capture_slice.py` holds): the cheapest set of each kind (edge, process, engine), plus each set whose capture folder the change touched, cheapest first while the slice's measured `seconds` stay within `SLICE_SECONDS`, so the leg aims at about half its 3-minute timeout; it names the touched sets it leaves to the nightly. The nightly runs every set in one job, and only it runs the check for committed files no set writes. A new set gives its measured `seconds`. For every set in
`tools/capture_sets.py` it captures twice, each over an empty database, and requires the two and the committed files to be equal once the fields that set lets vary are normalised (save ids; the front's timestamps,
by rank, and transfer codes), so a content or contract change that moves an answer in a set the slice plays is recaptured in its own PR, with the
client expectations it moves, and one in any other set is found by the nightly. A JSON file committed anywhere under `app/client/test` that no set's capture writes fails too, named; one that
is generated elsewhere and held there goes in `BY_HAND` in `tools/capture_sets.py` with its reason. The sound set is outside it: it reads a cut asset set, which CI does not hold.

## The pipeline

Every change reaches `main` through a pull request, and branch protection requires a `ci-ok` job that fails unless
every job the run was meant to run passed. `.github/workflows/ci.yml` runs tests (on a `postgres:18`
service, production's version) in four shards, with a `tests-cover` job that proves the shards collect every test exactly once, strict pyright with the counted-work check against the merge base (`tools/work_ab.py`), the client's build and tests, the counter's phone layout and every screen's controls against the action vocabulary in a headless browser (`app/client/render/`, three legs), a slice of the simulator's `--seeds 0` sweep and `--floor` check (two parallel jobs, `--slice`; docs/engineering/simulator.md, "Simulator"), a slice of the capture check (`capture`), the structural gates and an image build.
A pull request that touches only `docs/` or top-level Markdown runs the doc gates alone.

On `main` the image is pushed by digest, and once `ci-ok` is green `release` tags it `main-<sha8>-<commit ts>` in
`ghcr.io/egg82/gotobeds-keeping`, unless the last completed nightly on `main` (`.github/workflows/nightly-sim.yml`, every simulator run and capture set) did not succeed: then `release` holds. Once the fix is on `main`, dispatch the nightly, and re-run the held `release` when it is green. Flux image automation in the cluster repo picks the newest `main-` tag and rolls
both sites. Secrets live in the cluster's secret store, read by External Secrets, never in either repo; the workflow
names them, never their values.

## Assets

Bought art (Time Fantasy and the other packs) never enters git, the image or any public place, because this repo and
its image are public. It lives on an RWX assets volume at each site, mounted read-only by `web` and served at
`/assets/` under fixed names, which the browser revalidates by ETag since a reseed replaces them. Git holds the code that cuts and picks it (`tools/assets/`, ported from
the mock-up's cutting scripts), never its output. A cut set is `<kind>/<id>.png`, and `<kind>/<id>.mp3` for the music and ambience (cut and levelled with ffmpeg),
plus a `manifest.json`<!--external--> holding each file's sha256, a sound's loop points and a digest of the source packs. It also holds what the tooling draws in code from the packs' palette:
the 9-slice UI frames (`frames/`) and the window backdrops (`scenery/view_*`). One run of `tools/assets/seed.sh` copies it to every site in `SITES`,
checks file counts and bytes per kind, and refuses a volume that holds more files of a kind than the set unless
given `--force`. Small UI files (favicon, icons, the web fonts in `app/client/src/fonts/`: Pixelify Keeping, a
derivative of Pixelify Sans, and Atkinson Hyperlegible, each with its OFL text) stay in git, and so do the README's screenshots of
the game (`docs/screenshots/`, owner, 2026-11-30). Before any art work, load
the `sprite-catalog`<!--external--> skill. Intake of new packs follows the game-assets README on the NAS.

## Shared machines

The host, the CI runners and both clusters are shared with other sessions and the household's services. Before a
suite, a test container, a pipeline or an API burst, check who else is busy (method in the `fanout-craft` skill,
`references/shared-resources.md`<!--external-->).

## Where things are

| What | Where |
|---|---|
| Repo, CI, queue | GitHub; the queue is the Gotobed's Keeping: Work board, https://github.com/users/egg82/projects/4 |
| Design doc and story bible | `docs/story.md` |
| Minigame mock-ups (logic and solver to port) | https://claude.ai/artifact/5TDS1JnQuVUQ8q4m13XUy9, source outside the repo |
| Screen mock-ups with the real art | https://claude.ai/artifact/HuV3YhhEYW8UPM4hvZKR2K, source and cutting scripts outside the repo |
| Deploy | the cluster repo, via Flux, at both sites |
