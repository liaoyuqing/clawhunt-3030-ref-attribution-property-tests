# CI log — real GitHub Actions runs

Everything below comes from the GitHub Actions read-only API for the public repository
`liaoyuqing/clawhunt-3030-ref-attribution-property-tests` (default branch `main`), fetched 2026-12-11.
No local replay, no simulated run ids. Raw payload: `docs/evidence/ci-log.json`.

Workflow: `.github/workflows/ci.yml` — triggered on `push` to `main` and on `pull_request`;
one job `test` on `ubuntu-latest` with a `python-version: ['3.11', '3.12']` matrix (`fail-fast: false`),
so the two jobs run in parallel; `timeout-minutes: 10` on the job.

## Run #3 — the run for commit 477df68

| field | value |
| --- | --- |
| run id | 48718107541 |
| run number | 3 |
| event | push |
| head sha | 477df68 |
| status / conclusion | completed / success |
| created | 2026-12-11T05:06:00Z |
| updated | 2026-12-11T05:07:18Z |
| whole run wall clock | 78 s |
| page | https://github.com/liaoyuqing/clawhunt-3030-ref-attribution-property-tests/actions/runs/48718107541 |

| job | id | started | completed | seconds | conclusion |
| --- | --- | --- | --- | --- | --- |
| test (3.11) | 149757543909 | 05:06:03Z | 05:06:54Z | 51 | success |
| test (3.12) | 149757544254 | 05:06:04Z | 05:07:17Z | 73 | success |

Step timings of run #3, job `test (3.11)`: Set up job 1s、checkout 0s、setup-python 1s、**Install 6s**、
Property tests 14s、End-to-end 0s、Evidence 26s、Upload evidence 1s、Post steps 0s。
job `test (3.12)`: Set up job 1s、checkout 1s、setup-python 2s、**Install 7s**、Property tests 21s、
End-to-end 1s、Evidence 35s、Upload evidence 2s、Post steps 0s。

## Run #2 — the run for commit d16ab73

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

## Later runs (same workflow, later commits)

| run | id | head | whole run | job 3.11 | job 3.12 | conclusion |
| --- | --- | --- | --- | --- | --- | --- |
| #6 | 48722521698 | 369e7f1 | 70 s | 58 s | 67 s | success |
| #5 | 48721450092 | 9c5ff22 | 76 s | 64 s | 73 s | success |
| #4 | 48719831232 | 7290abb | 64 s | 60 s | 59 s | success |

Run #6 is the newest of the three: Install 6 s on both jobs, Property tests 14 s / 19 s,
Evidence 23 s / 33 s. Slowest job across all six runs is 73 s against the 600 s budget.

## Which run to look at

Every push to `main` triggers one new run and increments `run_number`. Runs #1 to #6 are recorded above for commits 4a1a303, d16ab73, 477df68, 7290abb, 9c5ff22 and 369e7f1;
run #2 and run #3 carry the full per-step tables.
This file records the runs that came before the commit that contains it. The run of that commit
itself is quoted in the delivery write-up, and the newest run on the Actions tab always belongs to
the current HEAD of `main`.

After any further push, open the repository's Actions tab — the newest run is the build of the
current HEAD: https://github.com/liaoyuqing/clawhunt-3030-ref-attribution-property-tests/actions

## Conclusions

1. All three runs finished with `conclusion: success` on both matrix entries — Python 3.11 and 3.12 run in parallel.
2. The `Install` step really executes in CI (`pip install -r requirements.txt`), 5 s on each job of run #2.
3. Slowest job overall is 73 s (run #3, Python 3.12) against `timeout-minutes: 10` (600 s) — the timeout
   never triggers; headroom is about 88%. Slowest job of run #2 is 53 s, of run #1 is 63 s.
4. Whole-run wall clock is 58 s (run #2), 68 s (run #1) and 78 s (run #3), all far below 10 minutes.
5. Step timings are computed from the `started_at` / `completed_at` values the API reports per step;
   sub-second steps are shown as 0.

## Local wall-clock reference (not the CI criterion)

`scripts/ci_local.py` replays the same steps on the development machine and is kept only as a quick
local check. It reports roughly 290-300 s, dominated by the `count_examples.py` step which runs the
property suite twice (seeds 11 and 23). It is a local measurement, not evidence about CI.