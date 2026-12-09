"""Concurrent ingest that keeps a live, shared view of the referrals (see attribution.py)."""
from __future__ import annotations

import threading

from .attribution import Attribution
from .models import Referral


class LiveConcurrentIngest:
    """All workers share one live list and re-run attribution inside a per-customer lock.

    This models the production transaction: SELECT ... FOR UPDATE on the customer row,
    then recompute the winner from every live report, then commit. The live view is kept
    for the tests and the API so `accepted_at_end` is observable at any moment.
    """

    def __init__(self, service) -> None:
        self.service = service
        self.live: list[Referral] = []
        self._state = threading.Lock()
        self._guard = threading.Lock()
        self._keys: dict[tuple[str, str, str], threading.Lock] = {}

    def _lock_for(self, k):
        with self._guard:
            return self._keys.setdefault(k, threading.Lock())

    def ingest(self, referral: Referral) -> Attribution:
        k = self.service.key(referral)
        with self._lock_for(k):
            with self._state:
                self.live.append(referral)
                snapshot = list(self.live)
            self.service.resolve_all(snapshot)
            return self.service.get(*k) or Attribution(k[0], k[1], k[2], "")

    def ingest_all(self, referrals: list[Referral]) -> list[Attribution]:
        order = sorted(referrals, key=lambda r: (r.partner_id, r.referral_id))
        out: list[Attribution | None] = [None] * len(order)
        threads = []
        for i, r in enumerate(order):
            def work(i=i, r=r):
                out[i] = self.ingest(r)
            threads.append(threading.Thread(target=work))
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        return [a for a in out if a is not None]

    def final_state(self, org_id: str, site_id: str, customer_id: str) -> Attribution:
        with self._state:
            snapshot = list(self.live)
        self.service.resolve_all(snapshot)
        return self.service.get(org_id, site_id, customer_id)
