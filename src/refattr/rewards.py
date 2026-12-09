"""Reward calculation and refund clawback.

The single rule that must hold for every legal input:

    uncapped = base * rate_bp // 10000 + fixed
    amount   = min(max(uncapped, 0), cap_fen)          -> 0 <= amount <= cap_fen, int fen

Clawback: a refund of R fen on a contract whose payments were P fen (P > 0) claws back

    by(credited_so_far) = credited_now * R // P

credited_now is the part of the reward not already clawed back, so the running clawback is
a sum of floored products of ratios <= 1 and therefore never exceeds the reward.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, Optional

from .errors import EngineError
from .models import Clawback, Contract, Policy, Refund, Reward
from .money import Fen, check_amount


@dataclass(frozen=True)
class RewardBreakdown:
    base_fen: Fen
    points_fen: Fen
    fixed_fen: Fen
    uncapped_fen: Fen
    cap_fen: Fen
    amount_fen: Fen

    def as_row(self) -> str:
        return (f"base={self.base_fen} points={self.points_fen} fixed={self.fixed_fen} "
                f"uncapped={self.uncapped_fen} cap={self.cap_fen} amount={self.amount_fen}")


def compute_reward(policy: Policy, base_fen: int) -> RewardBreakdown:
    """Pure, deterministic, total on the legal domain."""
    if isinstance(base_fen, bool) or not isinstance(base_fen, int):
        raise EngineError("base must be int fen")
    if base_fen < 0:
        raise EngineError("base must be non-negative")
    if policy.rate_bp < 0 or policy.fixed < 0 or policy.cap_fen < 0:
        raise EngineError("policy terms must be non-negative")
    points = base_fen * policy.rate_bp // 10_000
    uncapped = points + policy.fixed
    amount = min(max(uncapped, 0), policy.cap_fen)
    return RewardBreakdown(base_fen, points, policy.fixed, uncapped, policy.cap_fen, amount)


def credited_fen(reward: Reward, clawbacks: Iterable[Clawback]) -> int:
    """Reward amount not yet clawed back."""
    return reward.amount_fen - sum(c.amount_fen for c in clawbacks)


def clawback_for(refund_fen: int, payments_fen: int, credited_now: int) -> int:
    """Floored proportional clawback; exactly 0 when the reward is already fully clawed."""
    if refund_fen < 0 or payments_fen <= 0 or credited_now <= 0:
        return 0
    return min(credited_now * refund_fen // payments_fen, credited_now)


class RewardService:
    def __init__(self) -> None:
        self.rewards: list[Reward] = []
        self.clawbacks: list[Clawback] = []

    def calculate(self, org_id: str, site_id: str, partner_policy: Policy, partner_id: str,
                  referral_id: str, contract: Contract, payments: list, now: datetime) -> Reward:
        if contract.state != "signed":
            raise EngineError(f"contract {contract.contract_id} is {contract.state}, not signed")
        base = sum(check_amount(p.amount_fen) for p in payments if p.contract_id == contract.contract_id)
        if base < 0:
            raise EngineError("settled base is negative")
        bd = compute_reward(partner_policy, base)
        reward = Reward(org_id, site_id, f"rw-{len(self.rewards) + 1:05d}", partner_id, referral_id,
                        contract.contract_id, bd.base_fen, bd.points_fen, bd.fixed_fen,
                        bd.uncapped_fen, bd.cap_fen, bd.amount_fen, now)
        reward.breakdown = bd  # type: ignore[attr-defined]
        self.rewards.append(reward)
        return reward

    def reward_for(self, contract_id: str) -> Optional[Reward]:
        for r in self.rewards:
            if r.contract_id == contract_id:
                return r
        return None

    def apply_refund(self, reward: Reward, contract: Contract, refund: Refund,
                     payments: list) -> Clawback:
        payments_fen = sum(p.amount_fen for p in payments
                           if p.contract_id == contract.contract_id and p.paid_at <= refund.refunded_at)
        if payments_fen <= 0:
            # nothing had been paid before the refund, so nothing had been earned on it either:
            # the refund claws back zero instead of failing the settlement run
            payments_fen = 0
        mine = [c for c in self.clawbacks if c.reward_id == reward.reward_id]
        credited_now = credited_fen(reward, mine)
        amount = clawback_for(refund.amount_fen, payments_fen, credited_now)
        cb = Clawback(reward.org_id, reward.site_id, f"cb-{len(self.clawbacks) + 1:05d}",
                      reward.reward_id, contract.contract_id, refund.refund_id, amount,
                      created_at=refund.refunded_at)
        self.clawbacks.append(cb)
        return cb

    def clawbacks_for(self, reward_id: str) -> list[Clawback]:
        return [c for c in self.clawbacks if c.reward_id == reward_id]
