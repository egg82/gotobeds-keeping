# Engineering

How the code is built and shipped. Ostmere (https://github.com/egg82/ostmere) is the owner's earlier agent-built game
on the same stack and the same two clusters; each rule below is one it learned, so here it holds from the first line
of code. Game rules are in `docs/decisions.md`.

Each section lives in the file for its area; below is every section, a line each, under its area. Read this index, then
the area file your change touches. Cite a section by its file and heading:
`docs/engineering/writing-code.md, "Structural gates"`.

Paths in these files marked `<!--planned-->` are where code will go; the doc-citation gate fails a planned path that has
appeared and an unmarked one that hasn't.

## Shape, sites and shipping: [engineering/shipping.md](engineering/shipping.md)

- [Shape: API first, one image, pods split by what scales](engineering/shipping.md): the server decides through an HTTP
  API the page is one client of; one image runs as pods split by what scales.
- [Two sites, one database](engineering/shipping.md): both sites run against one writable Postgres, and a request that
  meets a failover is replayed once or answered 503.
- [The pipeline](engineering/shipping.md): every change lands through a pull request gated on `ci-ok`, and a push to
  `main` releases the image Flux rolls to both sites.
- [Assets](engineering/shipping.md): bought art lives on each site's assets volume, never in git or the image.
- [Shared machines](engineering/shipping.md): check who else is busy on the host, the runners and the clusters before
  heavy work.
- [Where things are](engineering/shipping.md): links to the queue, the design doc, the story bible, the mock-ups and the
  deploy repo.

## How code is written and gated: [engineering/writing-code.md](engineering/writing-code.md)

- [Patterns](engineering/writing-code.md): the fit pass before a new kind of thing, and the shapes the code already
  uses.
- [How code gets written](engineering/writing-code.md): agents write most of the code, so structural checks, not
  prompts, hold the rules.
- [Structural gates](engineering/writing-code.md): every gate `app/tools/gates.sh` runs; no limit is raised to get a
  change through.
- [Scope and test budget](engineering/writing-code.md): a pull request's CI takes about 5 minutes, and the per-test
  ceiling that keeps it there; which tests are kept, and the reasons one may go.
- [Rules from day one](engineering/writing-code.md): Postgres 18, SQL only in `db/`, strict types, one injectable clock
  and the other rules held from the first line.

## The simulator and play time: [engineering/simulator.md](engineering/simulator.md)

- [Simulator](engineering/simulator.md): seeded players play the content through the engine, and the build fails only on
  a broken invariant.
- [Play time](engineering/simulator.md): real play time is measured from the saves' command timestamps, never guessed.

## Saves, replay and tracing: [engineering/saves.md](engineering/saves.md)

- [The save check](engineering/saves.md): a new build loads every live save before it takes traffic.
- [Checkpoints](engineering/saves.md): a save's checkpoint is stored at the engine's `FORMAT`, and the gates that keep
  every format readable.
- [Replay cost](engineering/saves.md): how long a command's replay takes against a late-game save, and the 100 ms bound.
- [Tracing a playthrough](engineering/saves.md): `python -m gotobeds_app.trace` prints one save's commands and page
  reports as a timeline.
