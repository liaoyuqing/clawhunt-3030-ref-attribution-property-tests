# CI log — real GitHub Actions runs

Everything below comes from the GitHub Actions read-only API for the public repository
`liaoyuqing/clawhunt-3030-ref-attribution-property-tests` (default branch `main`), fetched 2026-12-11.
No local replay, no simulated run ids. Raw payload: `docs/evidence/ci-log.json`.

Workflow: `.github/workflows/ci.yml` — triggered on `push` to `main` and on `pull_request`;
one job `test` on `ubuntu-latest` with a `python-version: ['3.11', '3.12']` matrix (`fail-fast: false`),
so the two jobs run in parallel; `timeout-minutes: 10` on the job.

## Run #2 — the run for HEAD d16ab73

| field | value |
| --- | --- |
| run id | 48375021430 |
| run number | 2 |
| event | push |
| head sha | d16ab73 |
| status / conclusion | completed / success |
| created | 2026-12-09T18:32:17Z |
| updated | 2026-12-09T18:33:15Z |
| whole run wall clock | 58 s |
| page | https://github.com/liaoyuqing/clawhunt-3030-ref-attribution-property-tests/actions/runs/48375021430 |

### Job `test (3.12)` — id 148557271880 — success

started 18:32:21Z, completed 18:33:12Z, **51 s**.

| step | seconds | conclusion |
| --- | --- | --- |
| Set up job | 1 | success |
| Run actions/checkout@v4 | 1 | success |
| Run actions/setup-python@v5 | 1 | success |
| Install | 5 | success |
| Property tests (P1 P5) | 14 | success |
| End-to-end walkthrough | 0 | success |
| Evidence | 26 | success |
| Upload evidence | 1 | success |
| Post Run actions/setup-python@v5 | 0 | success |
| Post Run actions/checkout@v4 | 0 | success |
| Complete job | 0 | success |

### Job `test (3.11)` — id 148557272346 — success

started 18:32:21Z, completed 18:33:14Z, **53 s**.

| step | seconds | conclusion |
| --- | --- | --- |
| Set up job | 1 | success |
| Run actions/checkout@v4 | 1 | success |
| Run actions/setup-python@v5 | 3 | success |
| Install | 5 | success |
| Property tests (P1 P5) | 15 | success |
| End-to-end walkthrough | 0 | success |
| Evidence | 25 | success |
| Upload evidence | 1 | success |
| Post Run actions/setup-python@v5 | 0 | success |
| Post Run actions/checkout@v4 | 1 | success |
| Complete job | 0 | success |

## Run #1 — the previous push

| field | value |
| --- | --- |
| run id | 48369614771 |
| run number | 1 |
| event | push |
| head sha | 4a1a303 |
| status / conclusion | completed / success |
| created | 2026-12-09T18:05:40Z |
| updated | 2026-12-09T18:06:48Z |
| whole run wall clock | 68 s |
| page | https://github.com/liaoyuqing/clawhunt-3030-ref-attribution-property-tests/actions/runs/48369614771 |

| job | id | started | completed | seconds | conclusion |
| --- | --- | --- | --- | --- | --- |
| test (3.11) | 148537928701 | 18:05:44Z | 18:06:37Z | 53 | success |
| test (3.12) | 148537925915 | 18:05:44Z | 18:06:47Z | 63 | success |

## Which run to look at

Every push to `main` triggers one new run and increments `run_number`. Run #2 above is the run that
built commit d16ab73 and it is recorded here with full job/step detail; run #1 built 4a1a303.
After any further push, open the repository's Actions tab — the newest run is the build of the
current HEAD: https://github.com/liaoyuqing/clawhunt-3030-ref-attribution-property-tests/actions

## Conclusions

1. Both runs finished with `conclusion: success` on both matrix entries — Python 3.11 and 3.12 run in parallel.
2. The `Install` step really executes in CI (`pip install -r requirements.txt`), 5 s on each job of run #2.
3. Slowest job of run #2 is 53 s against `timeout-minutes: 10` (600 s) — the timeout never triggers;
   headroom is about 91%. Run #1's slowest job is 63 s, same conclusion.
4. The whole run (queue + both jobs) is 58 s for run #2 and 68 s for run #1, both far below 10 minutes.
5. Step timings are computed from the `started_at` / `completed_at` values the API reports per step;
   sub-second steps are shown as 0.

## Local wall-clock reference (not the CI criterion)

`scripts/ci_local.py` replays the same steps on the development machine and is kept only as a quick
local check. It reports roughly 290-300 s, dominated by the `count_examples.py` step which runs the
property suite twice (seeds 11 and 23). It is a local measurement, not evidence about CI.