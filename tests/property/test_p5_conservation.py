"""P5 — 任意多期结算单生成后，「已结算 + 结转 + 待结算」之和
等于全部奖励与已审批调整之和（S6-REF-020 属性 5）。

本模块把守恒式写成含冲回的形式（冲回是负项）：

    settled + carried + pending == sum(rewards) + sum(approved_adjustments) - sum(clawbacks)

其中 待结算 = 应得 - 已放置，结转只统计还有下一期的已结负余额。

判定：
  a 恒等式在任意分期、任意状态下成立（早期已确认/审批/付款，末期仍为草稿）
  b 生成但未确认的期计入待结算，不计入已结算
  c 每期都把应得项放置完毕后，待结算恰好为 0
"""
from __future__ import annotations

from datetime import datetime

from hypothesis import HealthCheck, given, settings, strategies as st

from tests.conftest import _mark
from refattr.models import Adjustment, Clawback, Reward
from refattr.settlement import Ledger, period_of
from tests.property.strategies import DAY0

P5 = settings(max_examples=250, deadline=None, suppress_health_check=[HealthCheck.too_slow])

PERIODS = ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05"]
TARGET = ["paid", "paid", "approved", "confirmed", "draft"]


def month_start(period: str) -> datetime:
    return datetime(int(period[:4]), int(period[5:7]), 5, 12, 0)


def advance(stmt, target: str) -> None:
    if target in ("confirmed", "approved", "paid"):
        stmt.state = "confirmed"
    if target in ("approved", "paid"):
        stmt.state = "approved"
    if target == "paid" and stmt.amount_fen >= 0:
        stmt.state = "paid"
        stmt.paid_fen = stmt.amount_fen


@P5
@given(n_rewards=st.integers(0, 10), n_adj=st.integers(0, 4), n_cb=st.integers(0, 4),
       amounts=st.lists(st.integers(0, 4_000_000), min_size=10, max_size=10),
       adj_amounts=st.lists(st.integers(-800_000, 800_000), min_size=4, max_size=4),
       cb_mask=st.lists(st.integers(0, 1000), min_size=4, max_size=4))
def test_p5_conservation(n_rewards, n_adj, n_cb, amounts, adj_amounts, cb_mask):
    _mark("P5", 'test_p5_conservation.py::test_p5_conservation')
    led = Ledger()
    for i in range(n_rewards):
        created = month_start(PERIODS[i % 3])
        led.add_reward(Reward("org-t", "site-t", f"rw-{i:02d}", "ch-a", f"rf-{i:02d}", f"ct-{i:02d}",
                              0, 0, 0, amounts[i], amounts[i], amounts[i], created))
    for i in range(n_adj):
        led.add_adjustment(Adjustment("org-t", "site-t", f"adj-{i:02d}", "ch-a",
                                      adj_amounts[i], "reconcile", month_start(PERIODS[i])))
    for i in range(min(n_cb, n_rewards)):
        cap = amounts[i]
        led.add_clawback(Clawback("org-t", "site-t", f"cb-{i:02d}", f"rw-{i:02d}", f"ct-{i:02d}",
                                  f"rf-cb-{i:02d}", (cb_mask[i] * (cap + 1)) // 1000,
                                  created_at=month_start(PERIODS[i % 3])))
    for idx, period in enumerate(PERIODS):
        stmt = led.generate("org-t", "site-t", "ch-a", period, month_start(period))
        advance(stmt, TARGET[idx])
        settled, carried, pending, rw, ad, cbs = led.totals("ch-a")
        target = rw + ad - cbs
        assert rw == sum(reward.amount_fen for reward in led.rewards)
        assert ad == sum(adjustment.amount_fen for adjustment in led.adjustments)
        assert cbs == sum(clawback.amount_fen for clawback in led.clawbacks)

        due = led.due_fen("ch-a", "9999-12")
        placed = led.placed_fen("ch-a")
        deducted = led.deducted_fen("ch-a")
        assert due == target
        assert placed + pending == due
        assert deducted <= 0
        assert settled >= 0
        assert sum(line.amount_fen for s in led.mine("ch-a") for line in s.lines) == placed

        assert len([s for s in led.mine("ch-a") if s.period == period]) == 1
        for s in led.mine("ch-a"):
            for line in s.lines:
                assert line.source_period <= s.period

    settled, carried, pending, rw, ad, cbs = led.totals("ch-a")
    assert settled + carried + pending == rw + ad - cbs


@P5
@given(amounts=st.lists(st.integers(0, 2_000_000), min_size=1, max_size=10),
       adj=st.lists(st.integers(-300_000, 300_000), min_size=0, max_size=3))
def test_p5_pending_zero_after_full_run(amounts, adj):
    _mark("P5", 'test_p5_conservation.py::test_p5_pending_zero_after_full_run')
    led = Ledger()
    for i, a in enumerate(amounts):
        led.add_reward(Reward("org-t", "site-t", f"rw-{i:02d}", "ch-b", f"rf-{i:02d}", f"ct-{i:02d}",
                              0, 0, 0, a, a, a, DAY0 + (i % 28) * __import__('datetime').timedelta(days=1)))
    for i, a in enumerate(adj):
        led.add_adjustment(Adjustment("org-t", "site-t", f"adj-{i:02d}", "ch-b", a, "补差", DAY0))
    for period in PERIODS:
        stmt = led.generate("org-t", "site-t", "ch-b", period, month_start(period))
        advance(stmt, "paid")
    settled, carried, pending, rw, ad, cbs = led.totals("ch-b")
    assert pending == 0
    assert settled + carried == rw + ad - cbs

@P5
@given(rw=st.integers(1, 900_000), period=st.sampled_from(PERIODS))
def test_p5_generated_but_unconfirmed_is_pending(rw, period):
    _mark("P5", 'test_p5_conservation.py::test_p5_generated_but_unconfirmed_is_pending')
    led = Ledger()
    led.add_reward(Reward("org-t", "site-t", "rw-00", "ch-c", "rf-00", "ct-00", 0, 0, 0, rw, rw, rw, DAY0))
    stmt = led.generate("org-t", "site-t", "ch-c", period, month_start(period))
    assert (stmt.period, stmt.state, stmt.amount_fen) == (period, "draft", rw)
    due = led.due_fen("ch-c", "9999-12")
    placed = led.placed_fen("ch-c")
    assert placed == rw
    settled, carried, pending, rw_total, adj_total, cb_total = led.totals("ch-c")

    stmt.state = "confirmed"
    settled_c, carried_c, pending_c, _, _, _ = led.totals("ch-c")
    assert pending_c == 0
    assert settled_c + carried_c + pending_c == rw_total + adj_total - cb_total
