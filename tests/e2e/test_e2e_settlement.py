"""End-to-end settlement walkthrough for S6-REF-020 (AC2).

One channel partner goes through the full chain with S2-IAM / S2-CRM stubs:

   0 partner registered -> 1 application submitted -> 2 reviewed/approved
   3 referral reported -> 4 attribution accepted -> 5 contract signed
   6 payment posted -> 7 reward calculated -> 8 monthly statement generated
   9 partner confirms -> 10 finance approves -> 11 payment registered
   12 refund claws back -> 13 next period offsets the clawback
   14 finance approves adjustment -> 15 conservation check

Every step carries the id of the rule it verifies in docs/spec.md (S1..S9), its state
and its money in integer fen, and is written to docs/evidence/e2e-report.md /.json.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pytest

from refattr.engine import Engine
from refattr.models import Policy

EVIDENCE = Path(__file__).resolve().parents[2] / 'docs' / 'evidence'


def _row(rows, step, spec, actor, state, amount_fen, note):
    rows.append({'step': step, 'spec': spec, 'actor': actor, 'state': state,
                 'amount_fen': amount_fen, 'note': note})


@pytest.mark.e2e
def test_e2e_referral_reward_settlement_chain():
    ev = Engine(org_id='org-harbor', site_id='site-harbor')
    rows: list[dict] = []

    policy = Policy(rate_bp=500, fixed=2000, cap_fen=50000)
    ev.register_partner('ch-river', policy)
    _row(rows, 0, 'S1', 'system', 'partner_registered', 0, 'rate 500bp, fixed 2000, cap 50000')

    partner_tok = ev.iam.issue('u-partner-1', 'partner', ev.org_id, ev.site_id, 'ch-river')
    ops_tok = ev.iam.issue('u-ops-1', 'partner_ops', ev.org_id, ev.site_id)
    finance_tok = ev.iam.issue('u-fin-1', 'finance', ev.org_id, ev.site_id)

    app = ev.submit_application(partner_tok, 'ch-river')
    _row(rows, 1, 'S1', 'channel partner', app.status, 0, 'application ' + app.application_id)

    t = datetime(2026, 1, 6, 9, 0)
    ev.review_application(ops_tok, app.application_id, True, t)
    _row(rows, 2, 'S1', 'partner ops', app.status, 0, 'review ' + app.review_state)

    customer = ev.register_customer('ext-9001', 'Harbor Trading')
    t = datetime(2026, 1, 8, 10, 0)
    ref = ev.report('ch-river', customer, t, source='qr', evidence_state='verified')
    _row(rows, 3, 'S2', 'channel partner', 'submitted', 0, 'referral ' + ref.referral_id)

    t = datetime(2026, 1, 9, 10, 0)
    attr = ev.accept_attribution(ops_tok, customer, t)
    assert attr.accepted_count == 1 and attr.winner_id == ref.referral_id  # S2 唯一且最早
    _row(rows, 4, 'S2', 'partner ops', 'accepted', 0, 'winner ' + attr.winner_id)

    t = datetime(2026, 2, 3, 10, 0)
    contract = ev.sign_contract(customer, 'ct-1001', 0)
    _row(rows, 5, 'S1', 'sales', contract.state, contract.amount_fen, 'contract ct-1001')

    t = datetime(2026, 2, 10, 10, 0)
    pay = ev.post_payment(contract, 'pm-1', 400_000, t)
    _row(rows, 6, 'S3', 'finance', 'posted', pay.amount_fen, 'payment pm-1')

    t = datetime(2026, 2, 11, 10, 0)
    reward = ev.calculate_reward(ops_tok, ref.referral_id, contract, [pay], t)
    _row(rows, 7, 'S3', 'partner ops', 'calculated', reward.amount_fen,
         'base 400000 x 500bp + 2000')

    stmt = ev.generate_statement('ch-river', '2026-02', datetime(2026, 2, 28, 18, 0))
    _row(rows, 8, 'S6', 'system', stmt.state, stmt.amount_fen, 'statement ' + stmt.statement_id)

    t = datetime(2026, 3, 2, 10, 0)
    ev.confirm_statement(stmt, partner_tok, t)
    _row(rows, 9, 'S1', 'channel partner', stmt.state, stmt.amount_fen, 'confirmed by partner')

    t = datetime(2026, 3, 3, 10, 0)
    ev.approve_statement(stmt, finance_tok, t)
    _row(rows, 10, 'S1', 'finance', stmt.state, stmt.amount_fen, 'approved by finance')

    t = datetime(2026, 3, 5, 10, 0)
    ev.pay_statement(stmt, finance_tok, t)
    _row(rows, 11, 'S6', 'finance', stmt.state, stmt.paid_fen, 'payment registered')

    t = datetime(2026, 3, 20, 10, 0)
    refund, cb = ev.apply_refund(contract, 'rf-1', 100_000, t, [pay])
    clawed = cb.amount_fen if cb else 0
    _row(rows, 12, 'S4', 'finance', 'clawback', -clawed, 'refund 100000 of 400000')

    stmt2 = ev.generate_statement('ch-river', '2026-03', datetime(2026, 3, 31, 18, 0))
    _row(rows, 13, 'S8', 'system', stmt2.state, stmt2.amount_fen, 'offset in next period')

    adj = ev.approve_adjustment(finance_tok, 'ch-river', -3_000, 'bad evidence',
                                datetime(2026, 3, 31, 11, 0))
    _row(rows, 14, 'S7', 'finance', 'adjustment_approved', adj.amount_fen,
         'adjustment ' + adj.adjustment_id)

    stmt3 = ev.generate_statement('ch-river', '2026-04', datetime(2026, 4, 30, 18, 0))
    settled, carried, pending, rw_total, adj_total, cb_total = ev.ledger.totals('ch-river')
    _row(rows, 15, 'S7', 'system', 'conservation', settled + carried + pending,
         f'rewards {rw_total} + adjustments {adj_total} - clawbacks {cb_total}')

    # S3: 500bp of 400000 + 2000 fixed = 22000, below the 50000 cap.
    assert reward.amount_fen == 22_000 and isinstance(reward.amount_fen, int)
    assert stmt.amount_fen == 22_000
    # S4: refund 100000 of 400000 payments claws back a quarter of 22000.
    assert clawed == 5_500
    # S8: the negative balance is carried into March, then April.
    assert stmt2.amount_fen == -5_500
    assert stmt3.amount_fen == -8_500
    # S7: settled + carried + pending == rewards + approved adjustments - clawbacks.
    assert settled + carried + pending == rw_total + adj_total - cb_total

    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / 'e2e-report.json').write_text(
        json.dumps({'steps': rows, 'totals': {'settled': settled, 'carried': carried,
                                              'pending': pending, 'rewards': rw_total,
                                              'adjustments': adj_total, 'clawbacks': cb_total}},
                   ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    lines = ['# End-to-end walkthrough (S6-REF-020)', '',
             'Each step names the docs/spec.md rule it verifies. Amounts are integer fen.', '',
             '| step | spec | actor | state | amount_fen | note |',
             '| --- | --- | --- | --- | --- | --- |']
    for r in rows:
        lines.append('| {step} | {spec} | {actor} | {state} | {amount_fen} | {note} |'.format(**r))
    lines += ['', 'conservation: settled {} + carried {} + pending {} = {}'.format(
        settled, carried, pending, settled + carried + pending),
              'rewards {} + adjustments {} - clawbacks {} = {}'.format(
        rw_total, adj_total, cb_total, rw_total + adj_total - cb_total), '']
    (EVIDENCE / 'e2e-report.md').write_text('\n'.join(lines), encoding='utf-8')
