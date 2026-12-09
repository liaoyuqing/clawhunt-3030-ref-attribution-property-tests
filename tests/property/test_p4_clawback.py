"""P4 — 冲回金额不超过原奖励金额（S6-REF-020 属性 4）。

判定：
  a 单次冲回 0 <= amount <= reward.amount_fen，且等于按已回款比例向下取整的结果
  b 同一合同多次部分退款后，累计冲回 <= 奖励金额（剩余额度单调不增）
  c 全额退款时冲回 == 未冲回余额，再退一次冲回 0
  d 退款发生在回款之前时不产生任何冲回
"""
from __future__ import annotations

from datetime import datetime, timedelta

from hypothesis import HealthCheck, given, settings, strategies as st

from tests.conftest import _mark
from refattr.models import Contract, Payment, Refund, Reward
from refattr.rewards import RewardService, clawback_for

P4 = settings(max_examples=250, deadline=None, suppress_health_check=[HealthCheck.too_slow])
T0 = datetime(2026, 2, 1, 10, 0)


def mk(reward_fen: int, reward_id: str = 'rw-00001') -> Reward:
    return Reward('org-t', 'site-t', reward_id, 'ch-a', 'rf-1', 'ct-1', 0, 0, 0, reward_fen, reward_fen,
                  reward_fen, T0)


@P4
@given(rw=st.integers(0, 5_000_000), pay=st.integers(1, 5_000_000), refund=st.integers(0, 5_000_000))
def test_p4_single_clawback_bounded(rw, pay, refund):
    _mark("P4", 'test_p4_clawback.py::test_p4_single_clawback_bounded')
    svc = RewardService()
    reward = mk(rw)
    contract = Contract('org-t', 'site-t', 'ct-1', 'cus-1', 'signed', pay)
    pays = [Payment('org-t', 'site-t', 'pm-1', 'ct-1', T0, pay)]
    amount = min(refund, pay)          # a refund can never exceed what was paid
    cb = svc.apply_refund(reward, contract, Refund('org-t', 'site-t', 'rf-1', 'ct-1', T0, amount), pays)
    expected = clawback_for(amount, pay, rw)
    assert 0 <= cb.amount_fen <= reward.amount_fen
    assert cb.amount_fen == min(rw * amount // pay, rw)
    assert cb.amount_fen == expected


@P4
@given(rw=st.integers(0, 5_000_000), pay=st.integers(1, 5_000_000),
       refunds=st.lists(st.integers(1, 2_500_000), min_size=1, max_size=6))
def test_p4_accumulated_bounded(rw, pay, refunds):
    _mark("P4", 'test_p4_clawback.py::test_p4_accumulated_bounded')
    svc = RewardService()
    reward = mk(rw)
    contract = Contract('org-t', 'site-t', 'ct-1', 'cus-1', 'signed', pay)
    pays = [Payment('org-t', 'site-t', 'pm-1', 'ct-1', T0, pay)]
    run = 0
    total_refund = 0
    for i, amount in enumerate(refunds):
        amount = min(amount, pay - total_refund)
        if amount <= 0:
            break
        total_refund += amount
        cb = svc.apply_refund(reward, contract, Refund('org-t', 'site-t', f'rf-{i}', 'ct-1', T0, amount), pays)
        assert cb.amount_fen >= 0
        run += cb.amount_fen
        assert run <= rw
        assert sum(c.amount_fen for c in svc.clawbacks) == run


@P4
@given(rw=st.integers(0, 5_000_000), pay=st.integers(1, 5_000_000))
def test_p4_full_refund_zeroes_out(rw, pay):
    _mark("P4", 'test_p4_clawback.py::test_p4_full_refund_zeroes_out')
    svc = RewardService()
    reward = mk(rw)
    contract = Contract('org-t', 'site-t', 'ct-1', 'cus-1', 'signed', pay)
    pays = [Payment('org-t', 'site-t', 'pm-1', 'ct-1', T0, pay)]
    first = svc.apply_refund(reward, contract, Refund('org-t', 'site-t', 'rf-a', 'ct-1', T0, pay), pays)
    second = svc.apply_refund(reward, contract, Refund('org-t', 'site-t', 'rf-b', 'ct-1', T0, pay), pays)
    assert first.amount_fen == rw
    assert second.amount_fen == 0
    assert first.amount_fen + second.amount_fen == rw


@P4
@given(rw=st.integers(0, 5_000_000), pay=st.integers(1, 5_000_000), refund=st.integers(0, 5_000_000),
       lag=st.integers(1, 30))
def test_p4_refund_before_payment_claws_nothing(rw, pay, refund, lag):
    _mark("P4", 'test_p4_clawback.py::test_p4_refund_before_payment_claws_nothing')
    svc = RewardService()
    reward = mk(rw)
    contract = Contract('org-t', 'site-t', 'ct-1', 'cus-1', 'signed', pay)
    pays = [Payment('org-t', 'site-t', 'pm-1', 'ct-1', T0 + timedelta(days=lag), pay)]
    cb = svc.apply_refund(reward, contract, Refund('org-t', 'site-t', 'rf-x', 'ct-1', T0, refund), pays)
    assert cb.amount_fen == 0
