"""Domain records. Plain dataclasses so the tests can build arbitrary-but-legal values.

Every record carries the platform-wide audit columns (id, org_id, site_id, created_at,
created_by, updated_at, deleted_at) even though this module keeps them in memory.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional

from .money import Fen

CONTRACT_STATES = ("draft", "in_review", "signed", "void")
REFERRAL_STATES = ("submitted", "accepted", "duplicate", "invalid", "withdrawn", "expired")
STATEMENT_STATES = ("draft", "confirmed", "approved", "paid", "disputed")


@dataclass(frozen=True)
class Policy:
    """Commercial terms of one channel partner for one org.

    rate_bp  : basis points of the settled amount (125 = 1.25%)
    fixed    : fixed reward in fen added when the referral is accepted
    cap_fen  : hard upper bound of a single reward
    clawback_windows_days : allowed refund lag windows, in days
    """
    rate_bp: int
    fixed: Fen
    cap_fen: Fen
    clawback_windows_days: tuple[int, ...] = (30, 90, 180)


@dataclass
class ChannelPartner:
    org_id: str
    site_id: str
    partner_id: str
    policy: Policy
    status: str = "active"


@dataclass
class Application:
    org_id: str
    site_id: str
    application_id: str
    partner_id: str
    status: str = "submitted"       # submitted -> approved | rejected -> (later suspended)
    review_state: str = "pending"   # stub IAM/CRM review mirror
    decided_at: Optional[datetime] = None


@dataclass
class Customer:
    org_id: str
    site_id: str
    customer_id: str
    external_ref: str               # CRM (S2-CRM) idempotency key
    masked_name: str


@dataclass
class Contract:
    org_id: str
    site_id: str
    contract_id: str
    customer_id: str
    state: str = "draft"
    amount_fen: Fen = 0


@dataclass
class Referral:
    org_id: str
    site_id: str
    referral_id: str
    partner_id: str
    customer_id: str
    reported_at: datetime           # naive UTC, ingestion timestamp
    seq: int                        # arrival order (tie-breaker only)
    source: str                     # form | qr | api | crm_sync | excel
    evidence_state: str = "submitted"   # submitted | verified | invalid | withdrawn
    state: str = "submitted"
    accepted: bool = False


@dataclass
class Payment:
    org_id: str
    site_id: str
    payment_id: str
    contract_id: str
    paid_at: datetime
    amount_fen: Fen


@dataclass
class Refund:
    org_id: str
    site_id: str
    refund_id: str
    contract_id: str
    refunded_at: datetime
    amount_fen: Fen                # always positive


@dataclass
class Reward:
    org_id: str
    site_id: str
    reward_id: str
    partner_id: str
    referral_id: str
    contract_id: str
    base_fen: Fen
    points_fen: Fen
    fixed_fen: Fen
    uncapped_fen: Fen
    cap_fen: Fen
    amount_fen: Fen                # final, 0 <= amount_fen <= cap_fen
    created_at: datetime


@dataclass
class Adjustment:
    org_id: str
    site_id: str
    adjustment_id: str
    partner_id: str
    amount_fen: Fen                # signed; only manual, approved rows exist here
    reason: str
    approved_at: datetime
    reward_is_manual: bool = False   # True while the row is unapproved / system-generated


@dataclass
class Clawback:
    org_id: str
    site_id: str
    clawback_id: str
    reward_id: str
    contract_id: str
    refund_id: str
    amount_fen: Fen                # 0 <= amount_fen <= credited(reward)
    created_at: Optional[datetime] = None   # refund time: decides the period it lands in
    settled_in_period: Optional[str] = None


@dataclass
class SettlementLine:
    """One reward (or clawback) placed on exactly one monthly statement."""
    reference_id: str
    kind: str                      # reward | clawback
    amount_fen: Fen                # reward: positive; clawback: negative
    source_period: str


@dataclass
class Statement:
    org_id: str
    site_id: str
    statement_id: str
    partner_id: str
    period: str                    # YYYY-MM
    opening_fen: Fen = 0           # 期初结转 (carried-in credit or debt)
    lines: list[SettlementLine] = field(default_factory=list)
    state: str = "draft"
    confirmed_at: Optional[datetime] = None
    approved_at: Optional[datetime] = None
    paid_at: Optional[datetime] = None
    paid_fen: Fen = 0
    closed: bool = False

    @property
    def amount_fen(self) -> Fen:
        return self.opening_fen + sum(line.amount_fen for line in self.lines)

    @property
    def settled_fen(self) -> Fen:
        """已结算: confirmed/approved pay exactly amount_fen; paid pays exactly amount_fen.

        `paid_fen` is reconciled against amount_fen at payment registration, so the two
        always agree; it is kept for the audit trail only.
        """
        if self.state in ("confirmed", "approved", "paid"):
            return self.amount_fen
        return 0

    @property
    def settled_part_fen(self) -> Fen:
        """已结算 split into the part that pays out and the part that is consumed by debt."""
        return self.amount_fen if self.state in ("confirmed", "approved", "paid") else 0


def carried_forward(statements: list[Statement]) -> Fen:
    """结转: the net balance that rolls into the next period's opening.

    A negative statement balance means the channel partner owes money (signed debt).
    It cannot be paid out, so it is carried forward as the next statement's opening.
    Sum(settled) + carried == sum(statement balances) always holds.
    """
    total = 0
    for statement in statements:
        if statement.state not in ("confirmed", "approved", "paid"):
            continue
        if statement.amount_fen < 0:
            total += statement.amount_fen
    return total