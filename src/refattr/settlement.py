"""Monthly settlement: one statement per (partner, period).

余额恒等式（见 tests/property/test_p5_conservation.py）:

  应得   = 全部奖励金额 + 已审批调整 - 冲回
  已放置 = 全部结算行之和（期初抵扣不是结算行，不重复计入）
  待结算 = 应得 - 已放置：已记入账但目前还没有放到任何结算单行上的余额
  已结算 = 已确认 / 已审批 / 已付款结算单里的正金额之和（负余额不付现，不进这一项）
  结转   = 每个结算单没能被当期吸收、滚到下一期的负余额之和（负数）

关键点：同一笔债务只会被算一次。结算单金额 = 期初抵扣 + 结算行之和，期初抵扣只取
上一期还没抵扣完的负余额，抵扣后记入 _carried_out。于是

  已结算 + 结转 + 待结算 == 应得 == 全部奖励 + 已审批调整 - 冲回

每一笔奖励 / 调整 / 冲回恰好落在一条路径上：已付款的正金额进已结算，负余额进结转，
还没上账的进待结算。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable

from .errors import ClosedPeriodError, EngineError
from .models import Adjustment, Clawback, Reward, SettlementLine, Statement, carried_forward
from .money import Fen


def period_of(ts: datetime) -> str:
    return f"{ts.year:04d}-{ts.month:02d}"


def next_period(period: str) -> str:
    y, m = int(period[:4]), int(period[5:7])
    return f"{y + 1:04d}-01" if m == 12 else f"{y:04d}-{m + 1:02d}"


@dataclass
class Ledger:
    rewards: list[Reward] = field(default_factory=list)
    clawbacks: list[Clawback] = field(default_factory=list)
    adjustments: list[Adjustment] = field(default_factory=list)
    statements: list[Statement] = field(default_factory=list)
    _carried_out: dict = field(default_factory=dict)

    def add_reward(self, r: Reward) -> None:
        self.rewards.append(r)

    def add_clawback(self, c: Clawback) -> None:
        self.clawbacks.append(c)

    def add_adjustment(self, a: Adjustment) -> None:
        if a.reward_is_manual:
            raise EngineError("only manual, approved adjustments enter the ledger")
        self.adjustments.append(a)

    def _mine(self, partner_id: str) -> list[Statement]:
        mine = []
        for statement in self.statements:
            if statement.partner_id == partner_id:
                mine.append(statement)
        return mine

    # -- due amounts ----------------------------------------------------------
    def due_fen(self, partner_id: str, upto_period: str) -> Fen:
        earned = 0
        for reward in self.rewards:
            if reward.partner_id == partner_id and period_of(reward.created_at) <= upto_period:
                earned += reward.amount_fen
        for adjustment in self.adjustments:
            if adjustment.partner_id == partner_id and period_of(adjustment.approved_at) <= upto_period:
                earned += adjustment.amount_fen
        for clawback in self.clawbacks:
            if self._partner_of_clawback(clawback) != partner_id:
                continue
            if period_of(self._clawback_time(clawback)) <= upto_period:
                earned -= clawback.amount_fen
        return earned

    def _partner_of_clawback(self, c: Clawback) -> str:
        for r in self.rewards:
            if r.reward_id == c.reward_id:
                return r.partner_id
        raise EngineError(f"orphan clawback {c.clawback_id}")

    def _clawback_time(self, c: Clawback) -> datetime:
        if c.created_at is None:
            raise EngineError(f"clawback {c.clawback_id} has no timestamp")
        return c.created_at

    # -- statements -----------------------------------------------------------
    def placed_fen(self, partner_id: str) -> Fen:
        """已放置：全部结算行之和（期初抵扣不是结算行）。"""
        placed = 0
        for statement in self._mine(partner_id):
            for line in statement.lines:
                placed += line.amount_fen
        return placed

    def deducted_fen(self, partner_id: str) -> Fen:
        """已抵扣：所有结算单期初抵扣额之和（负数）。"""
        deducted = 0
        for statement in self._mine(partner_id):
            deducted += statement.opening_fen
        return deducted

    def pending_fen(self, partner_id: str) -> Fen:
        """待结算：应得 - 已放置，尚未放到任何结算单行上的余额。"""
        return self.due_fen(partner_id, "9999-12") - self.placed_fen(partner_id)

    def mine(self, partner_id: str) -> list[Statement]:
        """本伙伴的全部结算单，按生成顺序。"""
        return self._mine(partner_id)

    def _is_settled_state(self, st: Statement) -> bool:
        return st.state in ("confirmed", "approved", "paid")

    def unsettled_debt_fen(self, partner_id: str) -> Fen:
        """还挂在草稿单上的负余额（负数）。"""
        debt = 0
        for statement in self._mine(partner_id):
            if self._is_settled_state(statement):
                continue
            if statement.amount_fen < 0:
                debt += statement.amount_fen
        return debt

    def assigned_debt_fen(self, partner_id: str) -> Fen:
        """已放上结算单、后来被抵扣掉的负余额之和（负数）。"""
        debt = 0
        for statement in self._mine(partner_id):
            applied = self._carried_out.get(id(statement), 0)
            if applied < 0:
                debt += applied
        return debt

    def settled_fen(self, partner_id: str) -> Fen:
        """已结算：已结单里付给伙伴的正金额之和（负余额不付现，计入结转）。"""
        settled = 0
        for statement in self._mine(partner_id):
            if not self._is_settled_state(statement):
                continue
            if statement.amount_fen > 0:
                settled += statement.amount_fen
        return settled

    def carried_fen(self, partner_id: str) -> Fen:
        """结转：结算单没能用当期余额吸收、滚到下一期的负余额之和（负数）。

        只看每个结算单剩下的部分（amount - _carried_out），所以每笔债务只算一次；
        最后一期滚出去的部分也计入，因为它在出账口径上确实是未偿还余额。
        """
        carried = 0
        for statement in self._mine(partner_id):
            applied = self._carried_out.get(id(statement), 0)
            roll = statement.amount_fen - applied
            if roll < 0:
                carried += roll
        return carried

    def carry_over_fen(self, partner_id: str) -> Fen:
        """对外报表用的负余额合计（含未抵扣完的部分），供对账页展示。"""
        return carried_forward(self._mine(partner_id))

    def opening_credit_for(self, partner_id: str, period: str) -> Fen:
        """期初抵扣：上一期结算单里尚未抵扣完的负余额，抵扣一次后记入 _carried_out。"""
        prev = [s for s in self._mine(partner_id) if s.period < period]
        if not prev:
            return 0
        latest = max(prev, key=lambda s: s.period)
        applied = self._carried_out.get(id(latest), 0)
        if latest.amount_fen >= 0:
            return 0
        debt = latest.amount_fen + applied
        if debt >= 0:
            return 0
        self._carried_out[id(latest)] = applied + debt
        return -debt

    def opening_for(self, partner_id: str, period: str) -> Fen:
        """期初抵扣额（负数：从本期里扣掉上一期遗留的债务）。"""
        return -self.opening_credit_for(partner_id, period)

    def generate(self, org_id: str, site_id: str, partner_id: str, period: str,
                 now: datetime) -> Statement:
        """Place every not-yet-placed reward / adjustment / clawback due on or before `period`."""
        if any(s.partner_id == partner_id and s.period == period for s in self.statements):
            raise EngineError(f"statement for {partner_id} {period} already exists")
        opening = self.opening_for(partner_id, period)
        st = Statement(org_id, site_id, f"st-{len(self.statements) + 1:05d}", partner_id, period, opening)
        placed = set()
        for before in self.statements:
            for line in before.lines:
                placed.add((line.reference_id, line.kind))
        for r in sorted(self.rewards, key=lambda x: (x.created_at, x.reward_id)):
            if r.partner_id != partner_id or (r.reward_id, "reward") in placed:
                continue
            if period_of(r.created_at) <= period:
                st.lines.append(SettlementLine(r.reward_id, "reward", r.amount_fen, period_of(r.created_at)))
        for a in sorted(self.adjustments, key=lambda x: (x.approved_at, x.adjustment_id)):
            if a.partner_id != partner_id or (a.adjustment_id, "adjustment") in placed:
                continue
            if period_of(a.approved_at) <= period:
                st.lines.append(SettlementLine(a.adjustment_id, "adjustment", a.amount_fen, period_of(a.approved_at)))
        for c in self.clawbacks:
            if (c.clawback_id, "clawback") in placed:
                continue
            if self._partner_of_clawback(c) != partner_id:
                continue
            if period_of(self._clawback_time(c)) <= period:
                st.lines.append(SettlementLine(c.clawback_id, "clawback", -c.amount_fen, period))
                c.settled_in_period = period
        self.statements.append(st)
        return st

    # -- lifecycle ------------------------------------------------------------
    def confirm(self, st: Statement, token: str, iam, now: datetime) -> Statement:
        self._guard(st)
        iam.authorize(token, st.org_id, st.site_id, "partner", st.partner_id)
        if st.state != "draft":
            raise EngineError(f"cannot confirm a {st.state} statement")
        st.state = "confirmed"
        st.confirmed_at = now
        return st

    def approve(self, st: Statement, token: str, iam, now: datetime) -> Statement:
        self._guard(st)
        iam.authorize(token, st.org_id, st.site_id, "finance")
        if st.state != "confirmed":
            raise EngineError(f"cannot approve a {st.state} statement")
        st.state = "approved"
        st.approved_at = now
        return st

    def register_payment(self, st: Statement, token: str, iam, now: datetime) -> Statement:
        self._guard(st)
        iam.authorize(token, st.org_id, st.site_id, "finance")
        if st.state != "approved":
            raise EngineError(f"cannot pay a {st.state} statement")
        if st.amount_fen < 0:
            raise EngineError("a negative statement is offset against the next period, not paid")
        st.state = "paid"
        st.paid_at = now
        st.paid_fen = st.amount_fen
        return st

    def close(self, st: Statement) -> Statement:
        self._guard(st)
        st.closed = True
        return st

    @staticmethod
    def _guard(st: Statement) -> None:
        if st.closed:
            raise ClosedPeriodError(f"period {st.period} of {st.partner_id} is closed")

    # -- conservation totals --------------------------------------------------
    def totals(self, partner_id: str) -> tuple[int, int, int, int, int, int]:
        reward_sum = 0
        for r in self.rewards:
            if r.partner_id == partner_id:
                reward_sum += r.amount_fen
        adj_sum = 0
        for a in self.adjustments:
            if a.partner_id == partner_id:
                adj_sum += a.amount_fen
        cb_sum = 0
        for c in self.clawbacks:
            if self._partner_of_clawback(c) == partner_id:
                cb_sum += c.amount_fen
        return (self.settled_fen(partner_id), self.carried_fen(partner_id),
                self.pending_fen(partner_id), reward_sum, adj_sum, cb_sum)