# Local self-check timings (not CI evidence)

Produced by scripts/ci_local.py on the development machine. It only shortens the
feedback loop while editing. The acceptance evidence for the ten minute budget is
the real Actions run recorded in `ci-log.md`, fetched from the CI API.

The Install step is skipped here and the matrix runs sequentially, so these
numbers are not comparable with a CI run.

measured at 2026-12-11T12:58:10, Python 3.11.9

| stage | seconds | exit | last line |
| --- | --- | --- | --- |
| property tests P1..P5 | 51.29 | 0 | PASSED tests/property/test_p2_reward_bounds.py::test_p2_non_negative_and_capped |
| end-to-end walkthrough | 3.23 | 0 | PASSED tests/e2e/test_e2e_settlement.py::test_e2e_referral_reward_settlement_chain |
| example counts evidence | 113.86 | 0 | } |
| job total vs timeout-minutes 10 | 168.38 | 0 | under the 10 minute budget |

local total: 168.38s
