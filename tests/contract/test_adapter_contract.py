"""Contract cases: the minimum semantics of P1-P5, written against protocol.AttributionEngine.

Nothing here imports the SUT stub directly: a test only needs an object that satisfies
the four pure functions of the protocol, so the same file runs against the real module.
"""
from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from refattr.models import Adjustment, Clawback, Policy, Referral, Reward
from refattr.protocol import AttributionEngine
from refattr.sut import ReferenceSut

ORG, SITE, CUS = "org-c", "site-c", "cus-c"
T0 = datetime(2026, 2, 1, 9, 0)


@pytest.fixture()
def sut() -> AttributionEngine:
    """The only place the concrete engine is named; swap it here to retarget the suite."""
    return ReferenceSut()


def referral(rid: str, partner: str, minutes: int, seq: int = 1,
             evidence: str = "verified") -> Referral:
    return Referral(ORG, SITE, rid, partner, CUS, T0 + timedelta(minutes=minutes),
                    seq, "api", evidence)


def reward(amount: int, rid: str = "rw-1") -> Reward:
    return Reward(ORG, SITE, rid, "ch-a", "rf-1", "ct-1", amount, 0, 0, amount, 10**6,
                  amount, datetime(2026, 2, 10, 9, 0))


def adjustment(amount: int) -> Adjustment:
    return Adjustment(ORG, SITE, "adj-1", "ch-a", amount, "contract check",
                      datetime(2026, 2, 28, 9, 0))


def clawback(amount: int) -> Clawback:
    return Clawback(ORG, SITE, "cb-1", "rw-1", "ct-1", "rf-1", amount,
                    datetime(2026, 3, 20, 9, 0))


def test_protocol_is_satisfied(sut):
    assert isinstance(sut, AttributionEngine)


def test_accept_winner_takes_the_earliest_report(sut):
    reports = [referral("rf-3", "ch-c", 30, 3), referral("rf-1", "ch-a", 0, 1),
               referral("rf-2", "ch-b", 15, 2)]
    view = sut.accept_winner(reports)
    assert view.winner_id == "rf-1"
    assert view.accepted_partner == "ch-a"


def test_accept_winner_accepts_at_most_one(sut):
    reports = [referral(f"rf-{i}", partner, i, i) for i, partner in
               enumerate(["ch-a", "ch-b", "ch-a", "ch-c"], start=1)]
    view = sut.accept_winner(reports)
    assert view.accepted_count == 1
    assert sum(1 for r in reports if r.referral_id == view.winner_id) == 1


def test_accept_winner_without_valid_report_accepts_nothing(sut):
    reports = [referral("rf-1", "ch-a", 0, 1, "invalid"), referral("rf-2", "ch-b", 5, 2, "withdrawn")]
    view = sut.accept_winner(reports)
    assert view.winner_id == ""
    assert view.accepted_count == 0
    assert view.reason_for("rf-1")


def test_accept_winner_is_order_independent(sut):
    reports = [referral("rf-2", "ch-b", 20, 2), referral("rf-1", "ch-a", 20, 1)]
    assert sut.accept_winner(list(reports)) == sut.accept_winner(list(reversed(reports)))


def test_compute_reward_stays_between_zero_and_cap(sut):
    policy = Policy(rate_bp=500, fixed=2000, cap_fen=50000)
    for base in (0, 1, 100, 400_000, 10**9):
        amount = sut.compute_reward(policy, base).amount_fen
        assert isinstance(amount, int) and not isinstance(amount, bool)
        assert 0 <= amount <= policy.cap_fen


def test_compute_reward_is_deterministic(sut):
    policy = Policy(rate_bp=125, fixed=0, cap_fen=10**9)
    assert sut.compute_reward(policy, 123_457) == sut.compute_reward(policy, 123_457)


def test_clawback_never_exceeds_the_reward(sut):
    assert sut.clawback(10_000, 400_000, 100_000) == 2_500
    assert sut.clawback(10_000, 400_000, 400_000) == 10_000
    assert sut.clawback(10_000, 400_000, 10**9) == 10_000


def test_settle_places_every_reward_in_its_period(sut):
    view = sut.settle("ch-a", "2026-02", [reward(20_000), reward(2_000, "rw-2")], [], [])
    assert view.amount_fen == 22_000
    assert sum(amount for _ref, _kind, amount in view.lines) == 22_000


def test_settle_offsets_a_clawback_and_an_adjustment(sut):
    feb = sut.settle("ch-a", "2026-02", [reward(22_000)], [], [])
    mar = sut.settle("ch-a", "2026-03", [reward(22_000)], [adjustment(-3_000)], [clawback(5_500)])
    assert feb.amount_fen == 22_000
    assert mar.amount_fen == 22_000 - 5_500 - 3_000
    assert any(amount == -5_500 for _ref, kind, amount in mar.lines if kind == "clawback")
    assert any(amount == -3_000 for _ref, _kind, amount in mar.lines)