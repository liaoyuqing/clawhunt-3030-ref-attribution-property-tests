# CI log (workflow stages replayed locally)

The install step of the workflow is skipped here because the interpreter already
has the pinned requirements; every other step matches .github/workflows/ci.yml.

run id: 20261210T022304  measured at 2026-12-10T02:27:57  Python 3.11.9

| stage | seconds | exit | last line |
| --- | --- | --- | --- |
| step: property tests P1..P5 | 36.05 | 0 | PASSED tests/property/test_p5_conservation.py::test_p5_generated_but_unconfirmed_is_pending |
| step: end-to-end walkthrough | 1.39 | 0 | PASSED tests/e2e/test_e2e_settlement.py::test_e2e_referral_reward_settlement_chain |
| step: example counts evidence | 255.56 | 0 | } |
| job: total vs timeout-minutes 10 | 292.99 | 0 | within the 10 minute job budget |

job total: 292.99s against the 600s budget -> within budget: True
