"""Member-space referral attribution & reward engine (reference implementation under test).

Pure stdlib; no third-party runtime dependency. Money is always an integer amount of
fen (1 fen = 1/100 CNY); no float ever touches a monetary value.
"""
from .money import Fen, fen
from .errors import EngineError, ClosedPeriodError, UnauthorizedError
from .engine import Engine
from .models import Policy, Statement

__all__ = ["Fen", "fen", "EngineError", "ClosedPeriodError", "UnauthorizedError",
           "Engine", "Policy", "Statement"]
