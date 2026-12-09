"""P1 — 同一客户的多条报备，任意顺序 / 任意并发到达，最终最多一单 accepted，
且其 reported_at 是全部有效报备中最早的（S6-REF-020 属性 1）。

判定：
  a 有有效报备时恰好 1 条 accepted；没有有效报备时 0 条；任何记录都不会既 accepted 又被判重复
  b 被接受的 reported_at == 全部有效报备的最早 reported_at
  c 被接受的伙伴与「最早有效报备」的伙伴一致（同刻按到达序，再按 id）
  d 并发乱序投递与顺序逐步投递得到同一归属（winner 与每条的处置完全相同）
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta

from hypothesis import HealthCheck, given, settings, strategies as st

from tests.conftest import _mark
from refattr.attribution import AttributionService
from refattr.concurrent import LiveConcurrentIngest
from refattr.models import Referral

BASE = datetime(2026, 3, 1, 8, 0)
PARTNERS = ("ch-a", "ch-b", "ch-c", "ch-d")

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


def sequential(rows: list[Referral]):
    """Attribution computed by replaying reports one by one in arrival order."""
    svc = AttributionService()
    by_arrival = sorted(rows, key=lambda r: r.seq)
    for i in range(1, len(by_arrival) + 1):
        svc.resolve_all(by_arrival[:i])
    return svc.get("org-t", "site-t", "cus-0001")


def concurrent(rows: list[Referral]):
    svc = AttributionService()
    ing = LiveConcurrentIngest(svc)
    ing.ingest_all(rows)
    return ing.final_state("org-t", "site-t", "cus-0001")


P1 = settings(max_examples=250, deadline=None, suppress_health_check=[HealthCheck.too_slow])


@P1
@given(evidence=st.lists(evidence_st, min_size=1, max_size=8), offsets=offsets_st, partners=partners_st)
def test_p1_single_accept(evidence, offsets, partners):
    _mark("P1", 'test_p1_attribution.py::test_p1_single_accept')
    rows = build(evidence, offsets, partners, sum(offsets))
    attr = concurrent(rows)
    accepted = [r for r in rows if r.accepted]
    valid = [r for r in rows if r.evidence_state not in ("invalid", "withdrawn")]
    assert len(accepted) <= 1
    assert len(accepted) == (1 if valid else 0)
    assert sum(1 for r in rows if r.state == "accepted") == len(accepted)
    if accepted:
        assert accepted[0].referral_id == attr.winner_id


@P1
@given(evidence=st.lists(evidence_st, min_size=1, max_size=8), offsets=offsets_st, partners=partners_st)
def test_p1_earliest_wins(evidence, offsets, partners):
    _mark("P1", 'test_p1_attribution.py::test_p1_earliest_wins')
    rows = build(evidence, offsets, partners, 7 * len(offsets))
    attr = concurrent(rows)
    valid = [r for r in rows if r.evidence_state not in ("invalid", "withdrawn")]
    if not valid:
        assert attr.winner_id == ""
        return
    best = min(valid, key=lambda r: (r.reported_at, r.seq, r.referral_id))
    winner = next(r for r in rows if r.referral_id == attr.winner_id)
    assert winner.state == "accepted"
    assert winner.reported_at == min(r.reported_at for r in valid)
    assert winner.referral_id == best.referral_id
    assert attr.accepted_partner == best.partner_id


@P1
@given(evidence=st.lists(evidence_st, min_size=1, max_size=8), offsets=offsets_st, partners=partners_st)
def test_p1_order_and_concurrency_agree(evidence, offsets, partners):
    _mark("P1", 'test_p1_attribution.py::test_p1_order_and_concurrency_agree')
    rows = build(evidence, offsets, partners, 13 * len(evidence))
    seq_attr = sequential([Referral(**{**r.__dict__}) for r in rows])
    conc_attr = concurrent(rows)
    assert seq_attr.winner_id == conc_attr.winner_id
    assert seq_attr.rejected == conc_attr.rejected

