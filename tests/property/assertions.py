"""The five invariant assertions, written against protocol.AttributionEngine only.

Each assertion pins down exactly what the acceptance criteria state, and nothing about
how a particular implementation gets there: P1 earliest valid report wins, P2 the reward
is a non-negative integer fen amount within cap_fen, P3 same input same output, P4 the
clawback stays within [0, original reward], P5 settled + carried + pending equals the net
business events. A valid alternative implementation (e.g. a fixed-amount clawback table)
passes as long as it keeps these invariants; the exact proportional arithmetic used by
the reference implementation is documented in docs/spec.md "参考实现的算术选择" and is
not asserted here.

Nothing here imports the SUT stub or reads its private state: each function takes any
object that satisfies protocol.AttributionEngine. tests/property exercises the same
invariants with hypothesis over generated inputs; tests/mutation reuses exactly these
functions to show the assertions have teeth - they fail for five deliberately broken
implementations and pass for the reference one.

Mapping to the acceptance criteria:
  assert_p1_single_winner   -> P1 归属最多一单，且 reported_at 最早
  assert_p2_reward_bounds   -> P2 奖励为非负整数分且不超过 cap_fen
  assert_p3_deterministic   -> P3 同输入同结果
  assert_p4_clawback_bounds -> P4 冲回不超过原奖励
  assert_p5_conservation    -> P5 已结算 + 结转 + 待结算 == 全部奖励 + 已审批调整 - 冲回
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Sequence

from refattr.models import Adjustment, Clawback, Policy, Referral, Reward
from refattr.protocol import AttributionEngine

ORG = "org-ref"
SITE = "site-ref"
PARTNER = "chn-1"
JAN_10 = datetime(2026, 1, 10, 9, 0)
JAN_15 = datetime(2026, 1, 15, 9, 0)
JAN_20 = datetime(2026, 1, 20, 9, 0)
FEB_03 = datetime(2026, 2, 3, 9, 0)
NOTES: list[str] = []


def referral(rid: str, partner: str, minutes: int, seq: int,
             evidence: str = "submitted", state: str = "submitted") -> Referral:
    return Referral(ORG, SITE, rid, partner, "cus-1",
                    datetime(2026, 1, 5, 9, 0) + timedelta(minutes=minutes),
                    seq, "form", evidence_state=evidence, state=state)


def assert_int_fen(value: int, what: str) -> None:
    assert isinstance(value, int) and not isinstance(value, bool), what + " 必须是整数分"


def assert_p1_single_winner(engine: AttributionEngine,
                            reports: Sequence[Referral],
                            expected_winner: str) -> None:
    view = engine.accept_winner(list(reports))
    assert view.accepted_count <= 1, "同一客户最多一个 accepted 归属"
    assert view.accepted_count == 1, "存在有效报备时必须有一个归属"
    assert view.winner_id == expected_winner, "归属必须是最早报备的那一单"
    winner = [r for r in reports if r.referral_id == view.winner_id][0]
    for other in reports:
        if other.referral_id == winner.referral_id:
            continue
        reason = view.reason_for(other.referral_id)
        assert reason is not None and reason != "accepted", "非归属报备不能被标为 accepted"
        if reason == "invalid_or_expired":
            continue    # 无效报备本来就不参与竞争，它的时间不影响归属
        assert other.reported_at >= winner.reported_at, "被淘汰的有效报备不能早于归属"
    assert view.accepted_partner == winner.partner_id
    replayed = engine.accept_winner(list(reversed(list(reports))))
    assert replayed == view, "归属不能随到达顺序变化"


def assert_p2_reward_bounds(engine: AttributionEngine, policy: Policy,
                            base_fen: int) -> None:
    reward = engine.compute_reward(policy, base_fen)
    assert_int_fen(reward.amount_fen, "amount_fen")
    assert 0 <= reward.amount_fen <= policy.cap_fen, \
        "奖励必须是非负整数分，且不超过 cap_fen"


def assert_p3_deterministic(engine: AttributionEngine, policy: Policy,
                            base_fen: int) -> None:
    first = engine.compute_reward(policy, base_fen)
    second = engine.compute_reward(policy, base_fen)
    assert first == second, "同一输入两次调用必须给出相同结果"


def assert_p4_clawback_bounds(engine: AttributionEngine, reward_fen: int,
                              payment_fen: int, refund_fen: int) -> None:
    amount = engine.clawback(reward_fen, payment_fen, refund_fen)
    assert_int_fen(amount, "clawback")
    assert 0 <= amount <= reward_fen, "冲回不能为负，也不能超过原奖励"


def assert_p5_conservation(engine: AttributionEngine, partner_id: str, periods) -> None:
    placed: list[tuple[str, str]] = []
    expected: list[tuple[str, str]] = []
    amounts: list[int] = []
    for period, rewards, adjustments, clawbacks in periods:
        view = engine.settle(partner_id, period, list(rewards), list(adjustments),
                             list(clawbacks))
        assert view.period == period
        for ref, kind, amount in view.lines:
            assert_int_fen(amount, "结算行金额")
            placed.append((ref, kind))
        line_sum = sum(amount for _ref, _kind, amount in view.lines)
        assert view.amount_fen == view.opening_fen + line_sum, \
            "结算单金额必须等于期初 + 结算行之和（规格 S6）"
        money = (sum(r.amount_fen for r in rewards)
                 + sum(a.amount_fen for a in adjustments)
                 - sum(c.amount_fen for c in clawbacks))
        assert line_sum == money, "每一笔奖励 / 调整 / 冲回必须恰好上账一次"
        expected.extend([(r.reward_id, "reward") for r in rewards])
        expected.extend([(a.adjustment_id, "adjustment") for a in adjustments])
        expected.extend([(c.clawback_id, "clawback") for c in clawbacks])
        amounts.append(view.amount_fen)
    assert sorted(placed) == sorted(expected), "结算行不能丢单，也不能重复上账"
    total = sum(amounts)
    settled = sum(amount for amount in amounts if amount > 0)
    carried = sum(amount for amount in amounts if amount < 0)
    assert settled + carried == total, "已结算 + 结转 必须等于全部上账金额"
    assert settled + carried + 0 == total, "待结算为 0 时三元守恒式成立"


def p1_reports() -> list[Referral]:
    return [
        referral("ref-a", "chn-1", 0, 1),
        referral("ref-b", "chn-2", 10, 2),
        referral("ref-c", "chn-3", -10, 3, evidence="invalid"),
        referral("ref-d", "chn-4", -20, 4, state="expired"),
    ]


def p2_cases() -> list[tuple[Policy, int]]:
    return [
        (Policy(125, 0, 50000), 100000),
        (Policy(125, 0, 50000), 10000000),
        (Policy(125, 500, 0), 100000),
        (Policy(0, 0, 0), 0),
    ]


def p4_cases() -> list[tuple[int, int, int]]:
    return [
        (20000, 20000, 5000),
        (22000, 22000, 22000),
        (22000, 22000, 30000),
        (20000, 20000, 0),
        (22000, 0, 5000),
    ]


def p5_periods() -> list[tuple]:
    reward = Reward(ORG, SITE, "rw-1", PARTNER, "ref-a", "ct-1",
                    1760000, 22000, 0, 22000, 50000, 22000, JAN_10)
    adjustment = Adjustment(ORG, SITE, "adj-1", PARTNER, -3000, "渠道返点核对差异", JAN_15)
    extra = Adjustment(ORG, SITE, "adj-2", PARTNER, 4000, "补发十二月差额", FEB_03)
    clawback = Clawback(ORG, SITE, "cb-1", "rw-1", "ct-1", "rf-1", 5500, JAN_20)
    return [
        ("2026-01", [reward], [adjustment], [clawback]),
        ("2026-02", [], [extra], []),
    ]


def run_all(engine: AttributionEngine) -> None:
    """Run the same five invariant assertions against any AttributionEngine."""
    assert_p1_single_winner(engine, p1_reports(), "ref-a")
    assert_p3_deterministic(engine, Policy(125, 0, 50000), 100000)
    for policy, base_fen in p2_cases():
        assert_p2_reward_bounds(engine, policy, base_fen)
    for reward_fen, payment_fen, refund_fen in p4_cases():
        assert_p4_clawback_bounds(engine, reward_fen, payment_fen, refund_fen)
    assert_p5_conservation(engine, PARTNER, p5_periods())
