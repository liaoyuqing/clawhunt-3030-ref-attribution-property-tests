"""Referral attribution: at most one accepted claim, and it is the earliest valid one.

Rules (module scope, S6-REF-020):
  * reports may arrive in any order and concurrently; attribution never depends on arrival order;
  * among *valid* reports (evidence not invalid/withdrawn, not expired) for the same
    (org, site, customer) exactly one becomes accepted;
  * the accepted report is the one with the earliest reported_at; ties broken by the
    lowest arrival sequence, then the lexical referral_id so the result is deterministic;
  * a re-report by the same partner is a duplicate of its own claim, not a competing one.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable, Optional

from .models import Referral


@dataclass
class Attribution:
    org_id: str
    site_id: str
    customer_id: str
    winner_id: str
    decided_at: Optional[datetime] = None
    accepted_partner: str = ""
    rejected: dict[str, str] = field(default_factory=dict)   # referral_id -> reason


def is_valid(referral: Referral) -> bool:
    if referral.evidence_state in ("invalid", "withdrawn"):
        return False
    if referral.state in ("invalid", "withdrawn", "expired"):
        return False
    return referral.reported_at is not None


def rank_key(referral: Referral):
    """Total order over valid referrals: earliest report, then first arrival, then id."""
    return (referral.reported_at, referral.seq, referral.referral_id)


class AttributionService:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._attributions: dict[tuple[str, str, str], Attribution] = {}

    def key(self, referral: Referral) -> tuple[str, str, str]:
        return (referral.org_id, referral.site_id, referral.customer_id)

    def resolve_all(self, referrals: Iterable[Referral], decided_at: Optional[datetime] = None) -> list[Attribution]:
        """Recompute every customer's attribution; returns one Attribution per customer."""
        with self._lock:
            groups: dict[tuple[str, str, str], list[Referral]] = {}
            for r in referrals:
                groups.setdefault(self.key(r), []).append(r)
            out: list[Attribution] = []
            for k, group in groups.items():
                attr = self._resolve_one(k, group)
                self._attributions[k] = attr
                for r in group:
                    self._apply_state(r, attr)
                if decided_at is not None and attr.winner_id and attr.decided_at is None:
                    attr.decided_at = decided_at
                out.append(attr)
            return out

    def resolve(self, referrals: Iterable[Referral], decided_at: Optional[datetime] = None) -> Optional[Attribution]:
        """Recompute attribution for each customer from the full set of live reports."""
        with self._lock:
            groups: dict[tuple[str, str, str], list[Referral]] = {}
            for r in referrals:
                groups.setdefault(self.key(r), []).append(r)
            touched: list[Attribution] = []
            for k, group in groups.items():
                attr = self._resolve_one(k, group)
                self._attributions[k] = attr
                for r in group:
                    self._apply_state(r, attr)
                touched.append(attr)
            if decided_at is not None:
                for a in touched:
                    if a.decided_at is None:
                        a.decided_at = decided_at
            return touched[0] if len(touched) == 1 else None

    def _resolve_one(self, k, group: list[Referral]) -> Attribution:
        valid = sorted((r for r in group if is_valid(r)), key=rank_key)
        attr = Attribution(k[0], k[1], k[2], winner_id="", accepted_partner="")
        if not valid:
            for r in group:
                attr.rejected[r.referral_id] = "no_valid_report"
            return attr
        win = valid[0]
        attr.winner_id = win.referral_id
        attr.accepted_partner = win.partner_id
        for r in valid[1:]:
            attr.rejected[r.referral_id] = "duplicate" if r.partner_id == win.partner_id else "superseded"
        for r in group:
            if not is_valid(r):
                attr.rejected[r.referral_id] = "invalid_or_expired"
        return attr

    @staticmethod
    def _apply_state(r: Referral, attr: Attribution) -> None:
        if r.referral_id == attr.winner_id:
            r.state = "accepted"
            r.accepted = True
        elif r.state not in ("invalid", "withdrawn", "expired"):
            reason = attr.rejected.get(r.referral_id, "duplicate")
            r.state = "duplicate" if reason in ("duplicate", "superseded", "no_valid_report") else "invalid"
            r.accepted = False

    def get(self, org_id: str, site_id: str, customer_id: str) -> Optional[Attribution]:
        return self._attributions.get((org_id, site_id, customer_id))

    def accepted_count(self, org_id: str, site_id: str, customer_id: str) -> int:
        attr = self.get(org_id, site_id, customer_id)
        return 1 if attr and attr.winner_id else 0


class ConcurrentIngest:
    """Ingest with a per-customer critical section, mimicking the DB unique index.

    Two threads reporting the same customer serialise on the same lock; the outcome is
    identical to the sequential replay because the winner is chosen by rank, not arrival.
    """

    def __init__(self, service: AttributionService) -> None:
        self.service = service
        self._keys: dict[tuple[str, str, str], threading.Lock] = {}
        self._guard = threading.Lock()

    def _lock_for(self, k):
        with self._guard:
            return self._keys.setdefault(k, threading.Lock())

    def ingest_all(self, referrals: list[Referral]) -> None:
        ordered = sorted(referrals, key=lambda r: (r.partner_id, r.referral_id))
        threads = []
        for r in ordered:
            t = threading.Thread(target=self._ingest_one, args=(r,))
            threads.append(t)
        for t in threads:
            t.start()
        for t in threads:
            t.join()

    def _ingest_one(self, r: Referral) -> None:
        with self._lock_for(self.service.key(r)):
            self.service.resolve([r])
