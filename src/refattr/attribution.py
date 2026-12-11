"""Referral attribution as a pure function of the report bag.

Rules (module scope, S6-REF-020):
  * reports may arrive in any order; attribution never depends on arrival order;
  * among *valid* reports (evidence not invalid/withdrawn, not expired) for the same
    (org, site, customer) exactly one becomes the accepted claim;
  * the accepted report is the one with the earliest reported_at; ties broken by the
    lowest arrival sequence, then the lexical referral_id so the result is deterministic;
  * a re-report by the same partner is a duplicate of that partner own claim.

Nothing in this module mutates: `resolve_one` returns a frozen AttributionView, and
`resolve_all` maps a bag of reports to one frozen view per customer.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime
from typing import Iterable, Optional

from .models import Referral

Key = tuple[str, str, str]

ACCEPTED = "accepted"
DUPLICATE = "duplicate"
SUPERSEDED = "superseded"
INVALID = "invalid_or_expired"
NO_VALID = "no_valid_report"


@dataclass(frozen=True)
class AttributionView:
    """Frozen outcome for one (org, site, customer): who won and why the rest lost."""
    org_id: str
    site_id: str
    customer_id: str
    winner_id: str = ""
    accepted_partner: str = ""
    decided_at: Optional[datetime] = None
    decisions: tuple[tuple[str, str], ...] = ()   # sorted (referral_id, reason)

    @property
    def key(self) -> Key:
        return (self.org_id, self.site_id, self.customer_id)

    @property
    def accepted_count(self) -> int:
        return 1 if self.winner_id else 0

    @property
    def rejected(self) -> dict[str, str]:
        return {rid: reason for rid, reason in self.decisions}

    def reason_for(self, referral_id: str) -> Optional[str]:
        for rid, reason in self.decisions:
            if rid == referral_id:
                return reason
        return None

    def decided(self, ts: Optional[datetime]) -> "AttributionView":
        """New view with the acceptance timestamp; the input view is left untouched."""
        if ts is None or self.decided_at is not None:
            return self
        return replace(self, decided_at=ts)


def is_valid(referral: Referral) -> bool:
    if referral.evidence_state in ("invalid", "withdrawn"):
        return False
    if referral.state in ("invalid", "withdrawn", "expired"):
        return False
    return referral.reported_at is not None


def rank_key(referral: Referral):
    """Total order over valid referrals: earliest report, then first arrival, then id."""
    return (referral.reported_at, referral.seq, referral.referral_id)


def resolve_one(key: Key, group: Iterable[Referral],
                decided_at: Optional[datetime] = None) -> AttributionView:
    """Attribution for one customer, computed from the whole bag of its reports."""
    org_id, site_id, customer_id = key
    rows = list(group)
    valid = sorted((r for r in rows if is_valid(r)), key=rank_key)
    decisions: dict[str, str] = {}
    if not valid:
        for r in rows:
            decisions[r.referral_id] = NO_VALID
        return AttributionView(org_id, site_id, customer_id, "", "", decided_at,
                               tuple(sorted(decisions.items())))
    winner = valid[0]
    for r in valid[1:]:
        decisions[r.referral_id] = DUPLICATE if r.partner_id == winner.partner_id else SUPERSEDED
    for r in rows:
        if not is_valid(r):
            decisions[r.referral_id] = INVALID
    return AttributionView(org_id, site_id, customer_id, winner.referral_id,
                           winner.partner_id, decided_at, tuple(sorted(decisions.items())))


def resolve_all(reports: Iterable[Referral],
                decided_at: Optional[datetime] = None) -> tuple[AttributionView, ...]:
    """One frozen view per customer, in a stable order."""
    groups: dict[Key, list[Referral]] = {}
    for r in reports:
        groups.setdefault((r.org_id, r.site_id, r.customer_id), []).append(r)
    return tuple(resolve_one(k, g, decided_at) for k, g in sorted(groups.items()))
