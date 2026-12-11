# Property test example counts

All property tests share one profile: max_examples=250, deadline=None, derandomize=True.
Each test is replayed with seeds 11 and 23.

| property | test | seed 11 | seed 23 | total | status |
| --- | --- | --- | --- | --- | --- |
| P1 | test_p1_earliest_wins | 250 | 250 | 500 | passed |
| P1 | test_p1_order_and_concurrency_agree | 250 | 250 | 500 | passed |
| P1 | test_p1_single_accept | 250 | 250 | 500 | passed |
| P2 | test_p2_int_parser_rejects_non_fen | 250 | 250 | 500 | passed |
| P2 | test_p2_no_float | 250 | 250 | 500 | passed |
| P2 | test_p2_non_negative_and_capped | 250 | 250 | 500 | passed |
| P2 | test_p2_zero_cap_is_always_zero | 250 | 250 | 500 | passed |
| P3 | test_p3_independent_engines_agree | 250 | 250 | 500 | passed |
| P3 | test_p3_matches_subprocess | 250 | 250 | 500 | passed |
| P3 | test_p3_repeatable | 250 | 250 | 500 | passed |
| P4 | test_p4_accumulated_bounded | 250 | 250 | 500 | passed |
| P4 | test_p4_full_refund_stays_bounded | 250 | 250 | 500 | passed |
| P4 | test_p4_refund_before_payment_keeps_bounds | 250 | 250 | 500 | passed |
| P4 | test_p4_single_clawback_bounded | 250 | 250 | 500 | passed |
| P5 | test_p5_conservation | 250 | 250 | 500 | passed |
| P5 | test_p5_generated_but_unconfirmed_is_pending | 250 | 250 | 500 | passed |
| P5 | test_p5_pending_zero_after_full_run | 250 | 250 | 500 | passed |

| property | tests | total examples | min per run | seconds |
| --- | --- | --- | --- | --- |
| P1 | 3 | 1500 | 250 | 2.019 |
| P2 | 4 | 2000 | 250 | 0.947 |
| P3 | 3 | 1500 | 250 | 61.945 |
| P4 | 4 | 2000 | 250 | 1.812 |
| P5 | 3 | 1500 | 250 | 3.093 |

total examples across the two replays: 8500
every test at least 200 examples per run: True
