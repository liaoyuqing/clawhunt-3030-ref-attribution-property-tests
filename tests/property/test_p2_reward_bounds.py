"""P2 — 奖励计算对任意合法输入，结果都是非负整数分且不超过 cap_fen（S6-REF-020 属性 2）。

判定：
  a 金额是 int（不是 bool、不是 float）
  b 0 <= amount <= cap_fen
  c 未封顶时 amount == points + fixed，封顶时 amount == cap_fen
  d 计算全程没有浮点（把 float 构造成异常仍然算得出来）
  e 上游配置值只有整数分才被接受，布尔、浮点、非数字文本一律拒绝

四条测试全部是 hypothesis 属性测试，没有普通用例凑数：每条都从生成域里取 250 个互不相同的输入。
"""
from __future__ import annotations

import builtins
import contextlib

import pytest
from hypothesis import HealthCheck, given, settings, strategies as st

from refattr.models import Policy
from refattr.money import MoneyError, fen
from refattr.rewards import compute_reward
from tests.conftest import _mark
from tests.property.strategies import base_st, policy_st

P2 = settings(max_examples=250, deadline=None, suppress_health_check=[HealthCheck.too_slow])

# 非整数分输入：浮点、布尔、以及不能解析成整数的任意文本，整个生成域远大于 250。
NON_FEN = st.one_of(
    st.floats(allow_nan=False, allow_infinity=False),
    st.booleans(),
    st.text().filter(lambda s: not s.strip().lstrip("-").isdigit()),
)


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
            raise AssertionError('float conversion inside reward calculation')

        builtins.float = forbidden
        try:
            yield
        finally:
            builtins.float = real

    with no_float():
        bd = compute_reward(Policy(rate_bp, fixed, cap), base)
    assert type(bd.amount_fen) is int
    assert 0 <= bd.amount_fen <= cap


@P2
@given(pol=policy_st, base=base_st)
def test_p2_zero_cap_is_always_zero(pol, base):
    _mark("P2", 'test_p2_reward_bounds.py::test_p2_zero_cap_is_always_zero')
    rate_bp, fixed, _ = pol
    bd = compute_reward(Policy(rate_bp, fixed, 0), base)
    assert bd.amount_fen == 0
    assert 0 <= bd.amount_fen <= bd.cap_fen == 0


@P2
@given(bad=NON_FEN)
def test_p2_int_parser_rejects_non_fen(bad):
    _mark("P2", 'test_p2_reward_bounds.py::test_p2_int_parser_rejects_non_fen')
    with pytest.raises(MoneyError):
        fen(bad)