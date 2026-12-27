# Gotobed's Keeping

A single-player cozy-dark apothecary game for the browser (PWA first), hosted on a `yggdrasil.pub` subdomain.
Read `docs/decisions.md` (an index, a line per decision), then the area file under `docs/decisions/` your change touches,
before designing anything. The design doc and the bibles are in `docs/story/`, indexed by `docs/story.md`; where the story
bible and the design doc differ, the bible wins. How code is built and shipped: `docs/engineering.md`. The inventory of
systems: `docs/systems.md`. Each is an index over files of its own.
The queue is the Gotobed's Keeping: Work board (https://github.com/users/egg82/projects/4): issues, top first; a PR that
finishes one says `Closes #n`, or `Part of #n` when it finishes only part.
**Load the `agentic-engineering` skill before changing anything here**, and name it in every writer's brief.
Every change reaches `main` through a pull request, and the session that made it merges it once CI's `ci-ok` is green, and
seeds the sites' assets with `tools/assets/seed.sh` as needed (the owner's standing approvals). A push to `main` releases
the image, and Flux deploys it to both sites.

## The same in every repo

<!-- From agentic-engineering's templates/project-docs/CLAUDE.md. Change a line here only where this repo really differs;
a change that holds everywhere goes there first. -->
- **A new kind of thing starts with a fit pass, not a design** (a system, new data, a new schedule): what is it an instance
  of, what in `docs/systems.md` already does that, and which known pattern solves it? Extend or combine; build new only when
  nothing fits, and say why. Its issue has a "Fits into:" line. Tweaks need none.
- **Never raise a held count or loosen a check to get a change through**: fix the cause, or report it.
- **A refactor, port or move lands first and changes nothing**; a change in behaviour is its own commit after it.
- **Run the tests your change touches plus the structural gates**; CI runs the rest. A skipped test is not a pass.
- **A test is kept only where the break would be silent or can't be undone.** Any other test you write is throwaway: see it
  fail without the change, then delete it. A fixed bug's case joins the rule's one test, or there is none. A rule's tests go
  when the rule does. Ask of a slow test whether to keep it; never split it to fit. A removal says why (`docs/engineering.md`).
- **Behaviour keys on fields, never on words in text.**
- **Logs carry ids and counts, never people's content.** Household names are never committed.
- **A secret comes from the environment or the secret store**, never from a file in git or a command line; print that it is
  set, never its value.
- **Small files, each doing one thing**; the limits are in `docs/engineering.md`.

## Only here

- **The bought art never enters git, the image or any public place**; this repo and its image are public. The README's
  screenshots are the one exception (`docs/engineering/shipping.md`, "Assets").
- **No household names in any tracked file, commit, issue or PR**; fixtures name sites `site-a` and `site-b`.
- **Every line the player sees gets a `writing-craft` pass before it ships**: no LLM tells, one voice across the UI, each
  character in their own voice from the story bible. That pass is the review; the owner judges the bible, not the lines.
- **Nothing is timed, and chance never decides progress** (`docs/decisions/days.md`, "Time is spent, never raced" and "The
  game is deterministic; chance decides flavour only").
