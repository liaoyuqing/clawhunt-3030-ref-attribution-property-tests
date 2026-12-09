"""Outbox stub: records domain events instead of publishing them.

Integration point: swap the list for the real outbox table + relay worker.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Event:
    name: str
    payload: dict


@dataclass
class EventBusStub:
    events: list[Event] = field(default_factory=list)

    def emit(self, name: str, **payload) -> None:
        self.events.append(Event(name, payload))

    def names(self) -> list[str]:
        return [e.name for e in self.events]
