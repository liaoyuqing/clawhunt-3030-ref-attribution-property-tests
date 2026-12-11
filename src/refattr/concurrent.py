"""Deterministic replay of report sequences (no lock, no thread, no shared container).

Attribution is a pure function of the reports it is given, so "concurrent ingestion"
is exactly the set of interleavings of the same operation sequence: hypothesis draws
the order, the replay folds it, and every interleaving must land on the same view.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

from .attribution import AttributionView, Key, resolve_one
from .models import Referral


def key_of(referral: Referral) -> Key:
    return (referral.org_id, referral.site_id, referral.customer_id)


@dataclass(frozen=True)
class Replay:
    """Final views of one replay, one entry per customer touched by the sequence."""
    views: tuple[AttributionView, ...] = ()

    def for_customer(self, org_id: str, site_id: str, customer_id: str) -> AttributionView:
        for view in self.views:
            if view.key == (org_id, site_id, customer_id):
                return view
        return AttributionView(org_id, site_id, customer_id)

    @property
    def winner_ids(self) -> tuple[str, ...]:
        return tuple(v.winner_id for v in self.views if v.winner_id)


def replay(ops: Sequence[Referral]) -> Replay:
    """Fold an operation sequence into its final attribution, order-independently."""
    bags: dict[Key, list[Referral]] = {}
    for r in ops:
        bags.setdefault(key_of(r), []).append(r)
    return Replay(tuple(resolve_one(k, bag) for k, bag in sorted(bags.items())))


def replay_prefix(ops: Iterable[Referral], key: Key) -> tuple[AttributionView, ...]:
    """Successive views for one customer, one entry after each report of that customer.

    A caller that interleaves reports from several customers still sees the same last
    element as `replay(ops).for_customer(*key)`, because the fold only depends on the set.
    """
    views: list[AttributionView] = []
    bag: list[Referral] = []
    for r in ops:
        if key_of(r) != key:
            continue
        bag.append(r)
        views.append(resolve_one(key, bag))
    return tuple(views)
