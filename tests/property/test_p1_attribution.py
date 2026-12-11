"""P1 - 同一客户的多条报备，任意到达顺序，最终恰好一单 accepted，
且其 reported_at 是全部有效报备中最早的（S6-REF-020 属性 1）。

归属在这里是纯函数：`replay(ops)` 把一串报备折成冻结视图，不起线程、不加锁。
「并发到达」= 同一操作序列的任意交错，由 hypothesis 直接生成。

判定：
  a 有有效报备时恰好 1 条 accepted；没有有效报备时 0 条
  b 被接受的 reported_at == 全部有效报备的最早 reported_at
  c 被接受的伙伴与「最早有效报备」的伙伴一致（同刻按到达序，再按 id）
  d 任意交错顺序、逐条折入的前缀终态，与一次性重放得到同一视图
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta

from hypothesis import HealthCheck, given, settings, strategies as st

from tests.conftest import _mark
from refattr.attribution import is_valid, rank_key
from refattr.concurrent import replay, replay_prefix
from refattr.models import Referral

BASE = datetime(2026, 3, 1, 8, 0)
PARTNERS = ("ch-a", "ch-b", "ch-c", "ch-d")
KEY = ("org-t", "site-t", "cus-0001")

partner_st = st.sampled_from(list(PARTNERS))
evidence_st = st.sampled_from(["submitted", "verified", "invalid", "withdrawn"])
offsets_st = st.lists(st.integers(min_value=0, max_value=60 * 24 * 30), min_size=1, max_size=8)
partners_st = st.lists(partner_st, min_size=8, max_size=8)
seed_st = st.integers(min_value=0, max_value=2**31 - 1)


def build(evidence: list[str], offsets: list[int], partners: list[str], seed: int) -> list[Referral]:
    rows: list[Referral] = []
    for i, (ev, off) in enumerate(zip(evidence, offsets)):
        rows.append(Referral("org-t", "site-t", f"rf-{i:02d}", partners[i], "cus-0001",
                             BASE + timedelta(minutes=off), i + 1, "api", ev))
    random.Random(seed).shuffle(rows)
    for arrival, r in enumerate(rows, start=1):
        r.seq = arrival
    return rows


def view_of(rows: list[Referral]):
    return replay(rows).for_customer(*KEY)


P1 = settings(max_examples=250, deadline=None, suppress_health_check=[HealthCheck.too_slow])


@P1
@given(evidence=st.lists(evidence_st, min_size=1, max_size=8), offsets=offsets_st, partners=partners_st)
def test_p1_single_accept(evidence, offsets, partners):
    _mark("P1", 'test_p1_attribution.py::test_p1_single_accept')
    rows = build(evidence, offsets, partners, sum(offsets))
    view = view_of(rows)
    valid = [r for r in rows if is_valid(r)]
    assert view.accepted_count <= 1
    assert view.accepted_count == (1 if valid else 0)
    if valid:
        assert view.reason_for(view.winner_id) is None
        for r in rows:
            if r.referral_id != view.winner_id:
                assert view.reason_for(r.referral_id) is not None


@P1
@given(evidence=st.lists(evidence_st, min_size=1, max_size=8), offsets=offsets_st, partners=partners_st)
def test_p1_earliest_wins(evidence, offsets, partners):
    _mark("P1", 'test_p1_attribution.py::test_p1_earliest_wins')
    rows = build(evidence, offsets, partners, 7 * len(offsets))
    view = view_of(rows)
    valid = [r for r in rows if is_valid(r)]
    if not valid:
        assert view.winner_id == ""
        return
    best = min(valid, key=rank_key)
    winner = next(r for r in rows if r.referral_id == view.winner_id)
    assert is_valid(winner)
    assert winner.reported_at == min(r.reported_at for r in valid)
    assert winner.referral_id == best.referral_id
    assert view.accepted_partner == best.partner_id


@P1
@given(evidence=st.lists(evidence_st, min_size=1, max_size=8), offsets=offsets_st,
       partners=partners_st, seed=seed_st)
def test_p1_order_and_concurrency_agree(evidence, offsets, partners, seed):
    _mark("P1", 'test_p1_attribution.py::test_p1_order_and_concurrency_agree')
    rows = build(evidence, offsets, partners, seed)
    by_arrival = sorted(rows, key=lambda r: r.seq)
    folded = view_of(rows)
    assert view_of(by_arrival) == folded
    assert view_of(list(reversed(rows))) == folded
    prefixes = replay_prefix(rows, KEY)
    assert prefixes[-1] == folded
    assert all(p.accepted_count <= 1 for p in prefixes)
