# CI log - real GitHub Actions runs

Everything below comes from the GitHub Actions read-only API for the public repository
`liaoyuqing/clawhunt-3030-ref-attribution-property-tests` (default branch `main`), fetched 2026-12-11. No local replay, no simulated run ids.
Raw payload: `docs/evidence/ci-log.json`.

Workflow: `.github/workflows/ci.yml` - triggered on `push` to `main` and on `pull_request`;
one job `test` on `ubuntu-latest` with a `python-version: ['3.11', '3.12']` matrix (`fail-fast: false`),
so the two jobs run in parallel. `timeout-minutes: 10` is a hard cap: any job over 600 s is
failed by GitHub itself, so the budget does not depend on machine speed.

## All runs at a glance

| run | id | head | event | wall clock | slowest job | conclusion |
| --- | --- | --- | --- | --- | --- | --- |
| #1 | 48369614771 | 4a1a303 | push | 68 s | 63 s | success |
| #2 | 48375021430 | d16ab73 | push | 58 s | 53 s | success |
| #3 | 48718107541 | 477df68 | push | 78 s | 73 s | success |
| #4 | 48719831232 | 7290abb | push | 64 s | 60 s | success |
| #5 | 48721450092 | 9c5ff22 | push | 76 s | 73 s | success |
| #6 | 48722521698 | 369e7f1 | push | 70 s | 67 s | success |
| #7 | 48725802343 | 346d356 | push | 76 s | 72 s | success |
| #8 | 48727318430 | 3ec6cdc | push | 76 s | 73 s | success |
| #9 | 48727531501 | ee088ae | push | 70 s | 65 s | success |
| #10 | 48728266413 | 6615eaa | push | 74 s | 70 s | success |
| #11 | 48729683993 | 6fef3b4 | push | 60 s | 57 s | success |

Budget is 600 s per job (`timeout-minutes: 10`); the slowest job across all 11 runs is 73 s, so the timeout never triggered.

## Run #11 - the run for commit 6fef3b4

| field | value |
| --- | --- |
| run id | 48729683993 |
| run number | 11 |
| event | push |
| head sha | 6fef3b4 |
| status / conclusion | completed / success |
| created | 2026-12-11T06:36:51Z |
| updated | 2026-12-11T06:37:51Z |
| whole run wall clock | 60 s |
| page | https://github.com/liaoyuqing/clawhunt-3030-ref-attribution-property-tests/actions/runs/48729683993 |

| job | id | started | completed | seconds | conclusion |
| --- | --- | --- | --- | --- | --- |
| test (3.11) | 149795685564 | 06:36:54Z | 06:37:51Z | 57 | success |
| test (3.12) | 149795685863 | 06:36:54Z | 06:37:43Z | 49 | success |

Steps of `test (3.11)` (seconds): **Set up job 1**、**Run actions/checkout@v4 1**、**Run actions/setup-python@v5 2**、**Install 8**、**Property tests (P1 P5) 16**、**End-to-end walkthrough 0**、**Evidence 27**、**Upload evidence 0**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 1**、**Complete job 0**.

Steps of `test (3.12)` (seconds): **Set up job 0**、**Run actions/checkout@v4 1**、**Run actions/setup-python@v5 3**、**Install 6**、**Property tests (P1 P5) 13**、**End-to-end walkthrough 0**、**Evidence 22**、**Upload evidence 1**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 0**、**Complete job 0**.

## Run #10 - the run for commit 6615eaa

| field | value |
| --- | --- |
| run id | 48728266413 |
| run number | 10 |
| event | push |
| head sha | 6615eaa |
| status / conclusion | completed / success |
| created | 2026-12-11T06:26:07Z |
| updated | 2026-12-11T06:27:21Z |
| whole run wall clock | 74 s |
| page | https://github.com/liaoyuqing/clawhunt-3030-ref-attribution-property-tests/actions/runs/48728266413 |

| job | id | started | completed | seconds | conclusion |
| --- | --- | --- | --- | --- | --- |
| test (3.11) | 149791033348 | 06:26:10Z | 06:27:08Z | 58 | success |
| test (3.12) | 149791033844 | 06:26:10Z | 06:27:20Z | 70 | success |

Steps of `test (3.11)` (seconds): **Set up job 1**、**Run actions/checkout@v4 1**、**Run actions/setup-python@v5 2**、**Install 5**、**Property tests (P1 P5) 16**、**End-to-end walkthrough 0**、**Evidence 27**、**Upload evidence 2**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 0**、**Complete job 0**.

Steps of `test (3.12)` (seconds): **Set up job 1**、**Run actions/checkout@v4 0**、**Run actions/setup-python@v5 1**、**Install 7**、**Property tests (P1 P5) 21**、**End-to-end walkthrough 0**、**Evidence 37**、**Upload evidence 0**、**Post Run actions/setup-python@v5 1**、**Post Run actions/checkout@v4 0**、**Complete job 0**.

## Run #9 - the run for commit ee088ae

| field | value |
| --- | --- |
| run id | 48727531501 |
| run number | 9 |
| event | push |
| head sha | ee088ae |
| status / conclusion | completed / success |
| created | 2026-12-11T06:20:31Z |
| updated | 2026-12-11T06:21:41Z |
| whole run wall clock | 70 s |
| page | https://github.com/liaoyuqing/clawhunt-3030-ref-attribution-property-tests/actions/runs/48727531501 |

| job | id | started | completed | seconds | conclusion |
| --- | --- | --- | --- | --- | --- |
| test (3.11) | 149788596586 | 06:20:35Z | 06:21:35Z | 60 | success |
| test (3.12) | 149788597090 | 06:20:35Z | 06:21:40Z | 65 | success |

Steps of `test (3.11)` (seconds): **Set up job 0**、**Run actions/checkout@v4 1**、**Run actions/setup-python@v5 2**、**Install 6**、**Property tests (P1 P5) 16**、**End-to-end walkthrough 1**、**Evidence 29**、**Upload evidence 1**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 0**、**Complete job 0**.

Steps of `test (3.12)` (seconds): **Set up job 3**、**Run actions/checkout@v4 5**、**Run actions/setup-python@v5 7**、**Install 6**、**Property tests (P1 P5) 15**、**End-to-end walkthrough 0**、**Evidence 23**、**Upload evidence 2**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 0**、**Complete job 0**.

## Run #8 - the run for commit 3ec6cdc

| field | value |
| --- | --- |
| run id | 48727318430 |
| run number | 8 |
| event | push |
| head sha | 3ec6cdc |
| status / conclusion | completed / success |
| created | 2026-12-11T06:18:53Z |
| updated | 2026-12-11T06:20:09Z |
| whole run wall clock | 76 s |
| page | https://github.com/liaoyuqing/clawhunt-3030-ref-attribution-property-tests/actions/runs/48727318430 |

| job | id | started | completed | seconds | conclusion |
| --- | --- | --- | --- | --- | --- |
| test (3.11) | 149787890339 | 06:18:56Z | 06:19:58Z | 62 | success |
| test (3.12) | 149787890724 | 06:18:56Z | 06:20:09Z | 73 | success |

Steps of `test (3.11)` (seconds): **Set up job 1**、**Run actions/checkout@v4 1**、**Run actions/setup-python@v5 2**、**Install 7**、**Property tests (P1 P5) 16**、**End-to-end walkthrough 1**、**Evidence 31**、**Upload evidence 1**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 1**、**Complete job 0**.

Steps of `test (3.12)` (seconds): **Set up job 1**、**Run actions/checkout@v4 1**、**Run actions/setup-python@v5 2**、**Install 7**、**Property tests (P1 P5) 20**、**End-to-end walkthrough 1**、**Evidence 36**、**Upload evidence 1**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 0**、**Complete job 0**.

## Run #7 - the run for commit 346d356

| field | value |
| --- | --- |
| run id | 48725802343 |
| run number | 7 |
| event | push |
| head sha | 346d356 |
| status / conclusion | completed / success |
| created | 2026-12-11T06:07:16Z |
| updated | 2026-12-11T06:08:32Z |
| whole run wall clock | 76 s |
| page | https://github.com/liaoyuqing/clawhunt-3030-ref-attribution-property-tests/actions/runs/48725802343 |

| job | id | started | completed | seconds | conclusion |
| --- | --- | --- | --- | --- | --- |
| test (3.11) | 149782883076 | 06:07:19Z | 06:08:21Z | 62 | success |
| test (3.12) | 149782883484 | 06:07:19Z | 06:08:31Z | 72 | success |

Steps of `test (3.11)` (seconds): **Set up job 0**、**Run actions/checkout@v4 1**、**Run actions/setup-python@v5 1**、**Install 7**、**Property tests (P1 P5) 17**、**End-to-end walkthrough 0**、**Evidence 33**、**Upload evidence 1**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 0**、**Complete job 0**.

Steps of `test (3.12)` (seconds): **Set up job 1**、**Run actions/checkout@v4 1**、**Run actions/setup-python@v5 2**、**Install 7**、**Property tests (P1 P5) 20**、**End-to-end walkthrough 0**、**Evidence 36**、**Upload evidence 1**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 1**、**Complete job 0**.

## Run #6 - the run for commit 369e7f1

| field | value |
| --- | --- |
| run id | 48722521698 |
| run number | 6 |
| event | push |
| head sha | 369e7f1 |
| status / conclusion | completed / success |
| created | 2026-12-11T05:41:09Z |
| updated | 2026-12-11T05:42:19Z |
| whole run wall clock | 70 s |
| page | https://github.com/liaoyuqing/clawhunt-3030-ref-attribution-property-tests/actions/runs/48722521698 |

| job | id | started | completed | seconds | conclusion |
| --- | --- | --- | --- | --- | --- |
| test (3.12) | 149772143953 | 05:41:12Z | 05:42:19Z | 67 | success |
| test (3.11) | 149772144241 | 05:41:12Z | 05:42:10Z | 58 | success |

Steps of `test (3.12)` (seconds): **Set up job 1**、**Run actions/checkout@v4 1**、**Run actions/setup-python@v5 2**、**Install 6**、**Property tests (P1 P5) 19**、**End-to-end walkthrough 0**、**Evidence 33**、**Upload evidence 1**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 0**、**Complete job 0**.

Steps of `test (3.11)` (seconds): **Set up job 2**、**Run actions/checkout@v4 2**、**Run actions/setup-python@v5 5**、**Install 6**、**Property tests (P1 P5) 14**、**End-to-end walkthrough 1**、**Evidence 23**、**Upload evidence 1**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 1**、**Complete job 0**.

## Run #5 - the run for commit 9c5ff22

| field | value |
| --- | --- |
| run id | 48721450092 |
| run number | 5 |
| event | push |
| head sha | 9c5ff22 |
| status / conclusion | completed / success |
| created | 2026-12-11T05:32:34Z |
| updated | 2026-12-11T05:33:50Z |
| whole run wall clock | 76 s |
| page | https://github.com/liaoyuqing/clawhunt-3030-ref-attribution-property-tests/actions/runs/48721450092 |

| job | id | started | completed | seconds | conclusion |
| --- | --- | --- | --- | --- | --- |
| test (3.11) | 149768580380 | 05:32:37Z | 05:33:41Z | 64 | success |
| test (3.12) | 149768580844 | 05:32:37Z | 05:33:50Z | 73 | success |

Steps of `test (3.11)` (seconds): **Set up job 1**、**Run actions/checkout@v4 1**、**Run actions/setup-python@v5 2**、**Install 6**、**Property tests (P1 P5) 18**、**End-to-end walkthrough 0**、**Evidence 31**、**Upload evidence 2**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 0**、**Complete job 0**.

Steps of `test (3.12)` (seconds): **Set up job 1**、**Run actions/checkout@v4 0**、**Run actions/setup-python@v5 2**、**Install 7**、**Property tests (P1 P5) 22**、**End-to-end walkthrough 0**、**Evidence 37**、**Upload evidence 1**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 0**、**Complete job 0**.

## Run #4 - the run for commit 7290abb

| field | value |
| --- | --- |
| run id | 48719831232 |
| run number | 4 |
| event | push |
| head sha | 7290abb |
| status / conclusion | completed / success |
| created | 2026-12-11T05:19:42Z |
| updated | 2026-12-11T05:20:46Z |
| whole run wall clock | 64 s |
| page | https://github.com/liaoyuqing/clawhunt-3030-ref-attribution-property-tests/actions/runs/48719831232 |

| job | id | started | completed | seconds | conclusion |
| --- | --- | --- | --- | --- | --- |
| test (3.11) | 149763255028 | 05:19:45Z | 05:20:45Z | 60 | success |
| test (3.12) | 149763255434 | 05:19:45Z | 05:20:44Z | 59 | success |

Steps of `test (3.11)` (seconds): **Set up job 1**、**Run actions/checkout@v4 1**、**Run actions/setup-python@v5 3**、**Install 8**、**Property tests (P1 P5) 15**、**End-to-end walkthrough 0**、**Evidence 27**、**Upload evidence 1**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 0**、**Complete job 0**.

Steps of `test (3.12)` (seconds): **Set up job 3**、**Run actions/checkout@v4 2**、**Run actions/setup-python@v5 3**、**Install 7**、**Property tests (P1 P5) 15**、**End-to-end walkthrough 0**、**Evidence 25**、**Upload evidence 1**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 0**、**Complete job 0**.

## Run #3 - the run for commit 477df68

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

Steps of `test (3.11)` (seconds): **Set up job 1**、**Run actions/checkout@v4 0**、**Run actions/setup-python@v5 1**、**Install 6**、**Property tests (P1 P5) 14**、**End-to-end walkthrough 0**、**Evidence 26**、**Upload evidence 1**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 0**、**Complete job 0**.

Steps of `test (3.12)` (seconds): **Set up job 1**、**Run actions/checkout@v4 1**、**Run actions/setup-python@v5 2**、**Install 7**、**Property tests (P1 P5) 21**、**End-to-end walkthrough 1**、**Evidence 35**、**Upload evidence 2**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 0**、**Complete job 0**.

## Run #2 - the run for commit d16ab73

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

| job | id | started | completed | seconds | conclusion |
| --- | --- | --- | --- | --- | --- |
| test (3.12) | 148557271880 | 18:32:21Z | 18:33:12Z | 51 | success |
| test (3.11) | 148557272346 | 18:32:21Z | 18:33:14Z | 53 | success |

Steps of `test (3.12)` (seconds): **Set up job 1**、**Run actions/checkout@v4 1**、**Run actions/setup-python@v5 1**、**Install 5**、**Property tests (P1 P5) 14**、**End-to-end walkthrough 0**、**Evidence 26**、**Upload evidence 1**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 0**、**Complete job 0**.

Steps of `test (3.11)` (seconds): **Set up job 1**、**Run actions/checkout@v4 1**、**Run actions/setup-python@v5 3**、**Install 5**、**Property tests (P1 P5) 15**、**End-to-end walkthrough 0**、**Evidence 25**、**Upload evidence 1**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 1**、**Complete job 0**.

## Run #1 - the run for commit 4a1a303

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
| test (3.12) | 148537925915 | 18:05:44Z | 18:06:47Z | 63 | success |
| test (3.11) | 148537928701 | 18:05:44Z | 18:06:37Z | 53 | success |

Steps of `test (3.12)` (seconds): **Set up job 1**、**Run actions/checkout@v4 1**、**Run actions/setup-python@v5 1**、**Install 6**、**Property tests (P1 P5) 17**、**End-to-end walkthrough 0**、**Evidence 32**、**Upload evidence 1**、**Post Run actions/setup-python@v5 1**、**Post Run actions/checkout@v4 0**、**Complete job 0**.

Steps of `test (3.11)` (seconds): **Set up job 1**、**Run actions/checkout@v4 4**、**Run actions/setup-python@v5 4**、**Install 5**、**Property tests (P1 P5) 12**、**End-to-end walkthrough 1**、**Evidence 21**、**Upload evidence 1**、**Post Run actions/setup-python@v5 0**、**Post Run actions/checkout@v4 1**、**Complete job 0**.

