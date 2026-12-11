# End-to-end walkthrough (S6-REF-020)

Each step names the docs/spec.md rule it verifies. Amounts are integer fen.

| step | spec | actor | state | amount_fen | note |
| --- | --- | --- | --- | --- | --- |
| 0 | S1 | system | partner_registered | 0 | rate 500bp, fixed 2000, cap 50000 |
| 1 | S1 | channel partner | submitted | 0 | application ap-0001 |
| 2 | S1 | partner ops | approved | 0 | review approved |
| 3 | S2 | channel partner | submitted | 0 | referral rf-00001 |
| 4 | S2 | partner ops | accepted | 0 | winner rf-00001 |
| 5 | S1 | sales | signed | 0 | contract ct-1001 |
| 6 | S3 | finance | posted | 400000 | payment pm-1 |
| 7 | S3 | partner ops | calculated | 22000 | base 400000 x 500bp + 2000 |
| 8 | S6 | system | draft | 22000 | statement st-00001 |
| 9 | S1 | channel partner | confirmed | 22000 | confirmed by partner |
| 10 | S1 | finance | approved | 22000 | approved by finance |
| 11 | S6 | finance | paid | 22000 | payment registered |
| 12 | S4 | finance | clawback | -5500 | refund 100000 of 400000 |
| 13 | S8 | system | draft | -5500 | offset in next period |
| 14 | S7 | finance | adjustment_approved | -3000 | adjustment adj-0001 |
| 15 | S7 | system | conservation | 13500 | rewards 22000 + adjustments -3000 - clawbacks 5500 |

conservation: settled 22000 + carried -8500 + pending 0 = 13500
rewards 22000 + adjustments -3000 - clawbacks 5500 = 13500
