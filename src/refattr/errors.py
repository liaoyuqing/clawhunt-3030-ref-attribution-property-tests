"""Engine error types."""
from __future__ import annotations


class EngineError(Exception):
    """Base class for business-rule violations raised by the engine."""


class ClosedPeriodError(EngineError):
    """A settlement period was already closed; no new rows may be added to it."""


class UnauthorizedError(EngineError):
    """The stub IAM issued an anonymous or out-of-scope principal."""
