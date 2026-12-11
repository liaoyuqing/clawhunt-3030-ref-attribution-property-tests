"""Deliberately broken implementations of protocol.AttributionEngine.

Each mutant satisfies the same four-function interface as the SUT stub but violates
exactly one of the five acceptance-criteria invariants. tests/mutation runs the very
same assertion functions (tests/property/assertions.py) over the reference stub and
over every mutant: they must pass on the stub and blow up on each mutant. That is the
executable argument that the property assertions are not a tautology of the stub design -
they pin down behaviour, not a particular implementation.

M1 LastWinsSut             : attributes the customer to the *latest* report (breaks P1).
M2 UnboundedAmountSut      : returns the uncapped amount, so a reward can exceed cap (P2).
M3 OverClawbackSut         : claws back one fen more than the credited reward (P4).
M4 DropsDebtSut            : drops the negative lines, i.e. the carried debt (P5).
M5 JitterSut               : perturbs every second compute_reward call (P3).
"""
from __future__ import annotations

from typing import Sequence

from .attribution import AttributionView, is_valid, rank_key
from .models import Adjustment, Clawback, Policy, Referral, Reward
from .protocol import RewardAmount, StatementView
from .sut import ReferenceSut


class LastWinsSut(ReferenceSut):
    """M1: the report that arrives last wins, instead of the earliest one."""

    def accept_winner(self, reports: Sequence[Referral]) -> AttributionView:
        rows = [r for r in reports if is_valid(r)]
        if not rows:
            return super().accept_winner(reports)
        latest = max(rows, key=rank_key)
        losers = tuple(sorted((r.referral_id, "superseded") for r in rows if r is not latest))
        return AttributionView(latest.org_id, latest.site_id, latest.customer_id,
                               latest.referral_id, latest.partner_id, None, losers)


class UnboundedAmountSut(ReferenceSut):
    """M2: clamps neither the floor (0) nor the cap, so the reward can exceed cap_fen."""

    def compute_reward(self, policy: Policy, base_fen: int) -> RewardAmount:
        good = super().compute_reward(policy, base_fen)
        return RewardAmount(good.points_fen, good.fixed_fen, good.uncapped_fen,
                            good.cap_fen, good.uncapped_fen)


class OverClawbackSut(ReferenceSut):
    """M3: one fen too greedy - a clawback can now exceed what was credited."""

    def clawback(self, reward_fen: int, payment_fen: int, refund_fen: int) -> int:
        return super().clawback(reward_fen, payment_fen, refund_fen) + 1


class DropsDebtSut(ReferenceSut):
    """M4: keeps only the positive lines, so carried debt silently disappears."""

    def settle(self, partner_id: str, period: str, rewards: Sequence[Reward],
               adjustments: Sequence[Adjustment],
               clawbacks: Sequence[Clawback]) -> StatementView:
        good = super().settle(partner_id, period, rewards, adjustments, clawbacks)
        lines = tuple(line for line in good.lines if line[2] > 0)
        amount = good.opening_fen + sum(line[2] for line in lines)
        return StatementView(good.period, good.opening_fen, lines, amount)


class JitterSut(ReferenceSut):
    """M5: same input, different result every second call."""

    def __init__(self) -> None:
        self._seen = 0

    def compute_reward(self, policy: Policy, base_fen: int) -> RewardAmount:
        self._seen += 1
        good = super().compute_reward(policy, base_fen)
        if self._seen % 2 == 0:
            return RewardAmount(good.points_fen, good.fixed_fen, good.uncapped_fen,
                                good.cap_fen, good.amount_fen + 1)
        return good


MUTANTS = (
    ("m1_last_wins", "P1", LastWinsSut),
    ("m2_over_cap", "P2", UnboundedAmountSut),
    ("m3_over_clawback", "P4", OverClawbackSut),
    ("m4_drops_debt", "P5", DropsDebtSut),
    ("m5_jitter", "P3", JitterSut),
)

__all__ = ["MUTANTS", "LastWinsSut", "UnboundedAmountSut", "OverClawbackSut",
           "DropsDebtSut", "JitterSut"]
