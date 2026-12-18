"""Named player policies for the reach readout (docs/decisions/trust.md, "Every way and ending has two routes"). The
readout asks how often a player who aims at an ending reaches it, so each policy is a player a person could be, played
with seeded noise, and reach is counted per policy and per ending it aims at (`runs.py`), a readout that never fails a
build against its target, and held to a floor that only tightens (`reach_floor.py`).

`policies.json`:

```
{"policies": [policy, ...]}
policy: {"name": text,
         "aims_at"?: an ending kind (one variant of the policy per ending row of that kind; with `serves`),
         "serves"?: "trust" (the row's patrons' visits served for the most trust) or "real_problems" (each patron's real
                    problem met by an outcome that owes no keeping, calling back or forgetting), both with `aims_at`;
                    or "workings", with none (every visit served by an outcome that owes a keeping, calling back or
                    forgetting and writes no name on Ebba's list, `branches/workings.py`),
         "miss"?: chance 0..1 (an aimed visit slips and is let go), "neglect"?: chance 0..1 (a visit it does not aim at is
         let go), "diagnosis_error"?: chance 0..1 (an aimed diagnosis is served a plausible wrong outcome of its case),
         "harmless"?: true (it never threads, renews, calls back or burns), "waits"?: true (it lets days go by
         waiting), "light"?: true (the endings' `light_reach` is held against its runs),
         "player"?: a seeded player of `players.PLAYERS`, which plays it with no aims,
         "ebba"?: "back_step" or "partway" (where its runs leave Ebba's figure; `story/pace.py` fails the sweep when they
                  do not),
         "walks"?: false (it never takes the working that brings the years to the limit), "stocks"?: true (it makes each
         recipe once, so a forgetting has memories), "lets_down"?: a patron (their asks promised and left to lapse, their
         diagnoses served so as to earn no trust), "seeds"?: how many seeds the pace check plays it with, "scene"?: a
         scene on the back step the pace check holds it to bringing, "about"?: how it plays, in words,
         "chooses"?: {visit: outcome} (served so, in place of what `serves` gives them), "stage"?: a stage of Cobb's
         ladder (the Assessor check climbs to it with this policy's `chooses`, `scenes/assessor.py`),
         "pays"?: what it pays a cart lot with, "fodder_first", "remedy_first" or "protects_owed" (`players/paying.py`),
         "delays"?: true (it sets a held remedy aside for a commission only on its due day),
         "lets_go"?: true (it lets an ordinary customer's promise go when a squeeze leaves it unable to finish it by its
                     due day, `players/letting_go.py`),
         "secures"?: true (it buys from the cart as the seeded players do and pays for the way each promised remedy's
                     missing inputs arrive before its due day, `players/securing.py`),
         "explores"?: true (with `player`: it answers each visit with the answer its seed turns to and finds each shelf's
                     clue, `players/exploring.py`),
         "misreads"?: chance 0..1 (a diagnosis it does not aim at, whose replies meet a real problem, is served one of the
                      outcomes that do not meet it; `serves` real_problems may leave out `aims_at`, so it has no target and
                      no reach floor, `aims.py`),
         "coverage"?: true (a named walker that brings a scene or route, not a player model: left out of the squeeze
                     readouts),
         "spends_from"?: a season id (it pays no years before that season's first day, `players/holding.py`),
         "tends"?: true (it tends the herb bed on the first afternoon of each week it is not yet tended, before anything
                   else, `players/tending.py`)}
```

An aimed player is the steered player (`branches/steer.py`) given aims drawn from the run's seed (`aims.py`); every
policy plays through the same engine commands the invariant runs check, so the previews each reads are the ones checked
there. The invariant runs keep the `random`, `diligent` and `obliging` players."""

from .load import Policy, load_policies, variants
from .answers import Taken, unfound, unpicked
from .runs import Measured, measure

__all__ = ["Measured", "Policy", "Taken", "load_policies", "measure", "unfound", "unpicked", "variants"]
