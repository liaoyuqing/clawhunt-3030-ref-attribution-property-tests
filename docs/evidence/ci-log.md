# CI log (workflow stages replayed locally)

The install step of the workflow is skipped here because the interpreter already
has the pinned requirements; every other step matches .github/workflows/ci.yml.

run id: 20261210T014222  measured at 2026-12-10T01:46:37  Python 3.11.9

| stage | seconds | exit | last line |
| --- | --- | --- | --- |
| step: property tests P1..P5 | 65.72 | 0 | PASSED tests/property/test_p5_conservation.py::test_p5_generated_but_unconfirmed_is_pending |
| step: end-to-end walkthrough | 2.08 | 0 | PASSED tests/e2e/test_e2e_settlement.py::test_e2e_referral_reward_settlement_chain |
| step: example counts evidence | 187.41 | 0 | } |
| job: total vs timeout-minutes 10 | 255.2 | 0 | within the 10 minute job budget |

job total: 255.20s against the 600s budget -> within budget: True
