"""Integer-fen money helpers.

Every monetary value in the engine is a plain int number of fen. `Fen` is a typed alias
used only for documentation; `fen()` validates a raw configuration value.
"""
from __future__ import annotations

from typing import Union

Fen = int

_MAX_FEN = 1_000_000_000  # 1000 万元; keeps the whole test domain inside int64 sums


class MoneyError(ValueError):
    """Raised when a value is not a valid integer-fen amount."""


def fen(value: Union[int, str, "Fen"]) -> Fen:
    """Coerce a config value to int fen, rejecting booleans and non-integral input."""
    if isinstance(value, bool):
        raise MoneyError("bool is not a fen amount")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text or not text.lstrip("-").isdigit():
            raise MoneyError(f"not an integer fen amount: {value!r}")
        return int(text)
    raise MoneyError(f"not an integer fen amount: {value!r}")


def check_amount(value: Fen) -> Fen:
    """Validate an amount that enters the engine from outside (events, adjustments)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise MoneyError(f"amount must be int fen, got {type(value).__name__}")
    if abs(value) > _MAX_FEN:
        raise MoneyError(f"amount out of range: {value}")
    return value
