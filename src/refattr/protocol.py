"""The interface the property tests and the contract tests are written against.

Every operation is a pure function: state goes in, a new frozen value comes back.
No method writes an attribute, keeps a cache, or takes a lock, so the same tests run
against any object that satisfies this Protocol - the SUT stub shipped in this repo,
or the real S6-REF module once it is plugged in behind the same four functions.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Sequence, runtime_checkable

from .attribution import AttributionView
from .models import Adjustment, Clawback, Policy, Referral, Reward


@dataclass(frozen=True)
class RewardAmount:
    """Price of one reward: integer fen, 0 <= amount_fen <= cap_fen."""
    points_fen: int
    fixed_fen: int
    uncapped_fen: int
    cap_fen: int
    amount_fen: int


@dataclass(frozen=True)
class StatementView:
    """One monthly statement: opening balance, placed lines, and the resulting total."""
    period: str
    opening_fen: int
    lines: tuple[tuple[str, str, int], ...]   # (reference_id, kind, amount_fen)
    amount_fen: int


@runtime_checkable
class AttributionEngine(Protocol):
    """Four pure functions; this is the whole surface the tests depend on."""

    def accept_winner(self, reports: Sequence[Referral]) -> AttributionView:
        """Attribution of one customer from its full report bag."""
        ...

    def compute_reward(self, policy: Policy, base_fen: int) -> RewardAmount:
        """Reward for one settled base amount, in integer fen."""
        ...

    def clawback(self, reward_fen: int, payment_fen: int, refund_fen: int) -> int:
        """Reward to claw back for one refund; never more than reward_fen."""
        ...

    def settle(self, partner_id: str, period: str, rewards: Sequence[Reward],
               adjustments: Sequence[Adjustment],
               clawbacks: Sequence[Clawback]) -> StatementView:
        """Monthly statement for one partner and one YYYY-MM period."""
        ...
