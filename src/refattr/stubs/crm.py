"""S2-CRM stub: core objects (customer, contract, payment, refund) with idempotent upsert.

Integration point: replace `upsert_customer` / `sync_contract_signed` /
`post_payment_event` with the real S2-CRM client. Every write is keyed by
(org_id, site_id, external_ref) so replayed webhooks are no-ops.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from ..models import Contract, Customer


@dataclass
class SyncResult:
    created: bool
    customer_id: str


@dataclass
class CrmStub:
    customers: dict[tuple[str, str, str], Customer] = field(default_factory=dict)
    contracts: dict[str, Contract] = field(default_factory=dict)
    seen_payments: set[str] = field(default_factory=set)
    seen_refunds: set[str] = field(default_factory=set)
    calls: int = 0

    def upsert_customer(self, org_id: str, site_id: str, external_ref: str,
                        masked_name: str) -> SyncResult:
        self.calls += 1
        key = (org_id, site_id, external_ref)
        if key in self.customers:
            return SyncResult(False, self.customers[key].customer_id)
        customer = Customer(org_id, site_id, f"cus-{len(self.customers) + 1:04d}", external_ref, masked_name)
        self.customers[key] = customer
        return SyncResult(True, customer.customer_id)

    def sync_contract_signed(self, contract: Contract) -> Contract:
        self.calls += 1
        self.contracts[contract.contract_id] = contract
        return contract

    def post_payment_event(self, payment_id: str) -> bool:
        """Returns True when the event is new, False for a replayed webhook."""
        self.calls += 1
        if payment_id in self.seen_payments:
            return False
        self.seen_payments.add(payment_id)
        return True

    def post_refund_event(self, refund_id: str) -> bool:
        self.calls += 1
        if refund_id in self.seen_refunds:
            return False
        self.seen_refunds.add(refund_id)
        return True

    def find_recent_customer(self, org_id: str, site_id: str, phone_hash: str,
                             since: Optional[datetime] = None) -> list[Customer]:
        """Dedupe hint used when the same company is reported by two channels."""
        self.calls += 1
        return [c for c in self.customers.values()
                if c.org_id == org_id and c.site_id == site_id and c.masked_name == phone_hash]
