"""SUT stub: one object that satisfies protocol.AttributionEngine.

The property tests and the contract tests only ever talk to this interface, so the
stub is replaceable: swap it for an adapter over the real S6-REF module and the same
assertions run unchanged. Replacement steps are in README.
"""
from __future__ import annotations

from datetime import datetime
from typing import Sequence

from .attribution import AttributionView, resolve_one
from .concurrent import key_of
from .models import Adjustment, Clawback, Policy, Referral, Reward
from .protocol import RewardAmount, StatementView
from .rewards import clawback_for, compute_reward
from .settlement import Ledger

ORG = "org-ref"
SITE = "site-ref"
JAN_2026 = datetime(2026, 1, 1, 0, 0)


class ReferenceSut:
    """Pure delegation to the reference rules; no state of its own."""

    def accept_winner(self, reports: Sequence[Referral]) -> AttributionView:
        bags: dict[tuple[str, str, str], list[Referral]] = {}
        for r in reports:
            bags.setdefault(key_of(r), []).append(r)
        if len(bags) != 1:
            raise ValueError("accept_winner takes the reports of exactly one customer")
        key, bag = next(iter(bags.items()))
        return resolve_one(key, bag)

    def compute_reward(self, policy: Policy, base_fen: int) -> RewardAmount:
        b = compute_reward(policy, base_fen)
        return RewardAmount(b.points_fen, b.fixed_fen, b.uncapped_fen, b.cap_fen, b.amount_fen)

    def clawback(self, reward_fen: int, payment_fen: int, refund_fen: int) -> int:
        return clawback_for(refund_fen, payment_fen, reward_fen)

    def settle(self, partner_id: str, period: str, rewards: Sequence[Reward],
               adjustments: Sequence[Adjustment],
               clawbacks: Sequence[Clawback]) -> StatementView:
        ledger = Ledger()
        for reward in rewards:
            ledger.add_reward(reward)
        for adjustment in adjustments:
            ledger.add_adjustment(adjustment)
        for cb in clawbacks:
            ledger.add_clawback(cb)
        st = ledger.generate(ORG, SITE, partner_id, period, JAN_2026)
        lines = tuple((line.reference_id, line.kind, line.amount_fen) for line in st.lines)
        return StatementView(period, st.opening_fen, lines, st.amount_fen)
