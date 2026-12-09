"""P2 — 奖励计算对任意合法输入，结果都是非负整数分且不超过 cap_fen（S6-REF-020 属性 2）。

判定：
  a 金额是 int（不是 bool、不是 float）
  b 0 <= amount <= cap_fen
  c 未封顶时 amount == points + fixed，封顶时 amount == cap_fen
  d 计算全程没有浮点（monkeypatch 把 float 运算变成异常）
"""
from __future__ import annotations


import builtins
import contextlib

from hypothesis import HealthCheck, given, settings

from tests.conftest import _mark
from refattr.models import Policy
from refattr.money import fen
from refattr.rewards import compute_reward
from tests.property.strategies import base_st, policy_st

P2 = settings(max_examples=250, deadline=None, suppress_health_check=[HealthCheck.too_slow])


@P2
@given(pol=policy_st, base=base_st)
def test_p2_non_negative_and_capped(pol, base):
    _mark("P2", 'test_p2_reward_bounds.py::test_p2_non_negative_and_capped')
    rate_bp, fixed, cap = pol
    policy = Policy(rate_bp=rate_bp, fixed=fixed, cap_fen=cap)
    bd = compute_reward(policy, base)
    assert type(bd.amount_fen) is int
    assert 0 <= bd.amount_fen <= cap
    assert 0 <= bd.points_fen
    if bd.uncapped_fen <= cap:
        assert bd.amount_fen == bd.points_fen + bd.fixed_fen
    else:
        assert bd.amount_fen == cap
    # the same value survives a round trip through the integer-fen parser
    assert fen(str(bd.amount_fen)) == bd.amount_fen


@P2
@given(pol=policy_st, base=base_st)
def test_p2_no_float(pol, base):
    _mark("P2", 'test_p2_reward_bounds.py::test_p2_no_float')
    rate_bp, fixed, cap = pol

    @contextlib.contextmanager
    def no_float():
        # any implicit or explicit float conversion inside the engine is a bug
        real = builtins.float

        def forbidden(*a, **k):
            raise AssertionError("float conversion inside reward calculation")

        builtins.float = forbidden
        try:
            yield
        finally:
            builtins.float = real

    with no_float():
        bd = compute_reward(Policy(rate_bp, fixed, cap), base)
    assert type(bd.amount_fen) is int


def test_p2_zero_cap_is_always_zero():
    _mark("P2", 'test_p2_reward_bounds.py::test_p2_zero_cap_is_always_zero')
    assert compute_reward(Policy(125, 500, 0), 12_345_678).amount_fen == 0


def test_p2_int_parser_rejects_non_fen():
    _mark("P2", 'test_p2_reward_bounds.py::test_p2_int_parser_rejects_non_fen')
    import pytest
    from refattr.money import MoneyError
    for bad in ("1.5", "abc", True, 1.0):
        with pytest.raises(MoneyError):
            fen(bad)
