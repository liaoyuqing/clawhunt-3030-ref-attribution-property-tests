"""Shared strategies for the reward / settlement properties."""
from __future__ import annotations

from datetime import datetime, timedelta

from hypothesis import strategies as st

FEN_INTS = st.integers(min_value=0, max_value=300_000_000)
RATE_BP = st.integers(min_value=0, max_value=3000)
FIXED = st.integers(min_value=0, max_value=500_000)
CAP = st.integers(min_value=0, max_value=5_000_000)

policy_st = st.builds(lambda r, f, c: (r, f, c), RATE_BP, FIXED, CAP)
base_st = st.integers(min_value=0, max_value=200_000_000)
signed_st = st.integers(min_value=-2_000_000, max_value=2_000_000)
DAY0 = datetime(2026, 1, 1)


def ts(day: int, hour: int = 10) -> datetime:
    return DAY0 + timedelta(days=day, hours=hour)
