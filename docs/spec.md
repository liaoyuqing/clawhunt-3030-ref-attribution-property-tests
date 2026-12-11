# S6-REF-020 被测规格（SUT spec）

本文件是验收判据的唯一规格来源。被测对象（SUT）是本仓 `src/refattr` 的桩实现；测试断言逐条对应下面的规格条目，
端到端 16 步每一步在报告里标注它验证的条目编号（S1..S9）。接入真实 S6-REF 模块时，只要该模块满足本规格，
`tests/property`、`tests/contract`、`tests/mutation` 全部零改动复跑。

金额一律为整数分（fen），任何环节不接受浮点数、布尔值或非整数串；金额可正可负（负值表示抵扣 / 冲回）。

## S1 状态机

- 申请：`pending` →(`review_application` 通过) `reviewed`；拒绝则 `rejected`。
- 报备：`submitted` → 归属受理后 `accepted`（唯一赢家）或 `superseded`；证据无效 / 过期则 `invalid_or_expired`。
- 合同：`draft` → `signed`；回款：`posted`；退款：`refunded`。
- 结算单：`draft` → `confirmed`（收款方确认）→ `approved`（财务审批）→ `paid`（登记付款）；任一状态不可回退。
- 冲回：退款事件生成 `reversed` 的冲回记录，原奖励不删除，冲回以负数结算行落入下一期。
- 非法状态迁移（如未确认直接审批）抛 `EngineError`，不得静默通过。

## S2 归属唯一且最早

- 同一 `(org_id, site_id, customer_id)` 最多一个 `accepted` 归属。
- 赢家是全部**有效**报备中 `reported_at` 最早的那一单；时间相同则按 `seq`、再按 `referral_id` 升序定序，
  即排序键为 `(reported_at, seq, referral_id)` 取最小者。
- 结果与输入到达顺序、重复提交、并发重放无关：打乱输入序列后结果必须完全相同。
- 证据状态为 `invalid` 或报备已过期的记录不参与竞争，但必须出现在决定列表里，原因是 `invalid_or_expired`。

## S3 奖励金额

- `points_fen = base_fen * rate_bp // 10000`（向下取整，整数运算）。
- `uncapped_fen = points_fen + fixed`。
- `amount_fen = min(max(uncapped_fen, 0), cap_fen)`：非负、不超过上限，且必须是 `int`。
- `cap_fen = 0` 表示本期封顶为零；`rate_bp = 0` 时只有固定部分。

## S4 冲回上界

- `clawback = min(reward_fen * min(refund_fen, payment_fen) // payment_fen, reward_fen)`。
- 退款额、回款额、原奖励任一项 <= 0 时冲回为 0（退款早于回款不产生冲回）。
- 同一次退款无论调用多少次，累计冲回不超过原奖励；多笔部分退款的冲回之和不超过原奖励。

## S5 确定性

- 同一输入在同一进程内重复调用、换新实例调用、换子进程调用，结果完全相同。
- 不依赖系统时钟、随机数、字典插入顺序或进程内可变计数器。

## S6 结算单

- 一个 `(partner_id, period)` 只生成一张结算单；`period` 取事件时间的 `YYYY-MM`。
- 结算行：奖励为正、已审批调整为带符号金额、冲回为负；每笔奖励 / 调整 / 冲回在全部结算单里恰好出现一次。
- `amount_fen = opening_fen + Σ 结算行`；`opening_fen` 只取上一期未抵扣完的负余额（不得重复抵扣）。

## S7 守恒等式

- `settled + carried + pending = Σ rewards + Σ approved adjustments − Σ clawbacks`。
- `settled`：已确认 / 已审批 / 已付款结算单里的正金额之和；`carried`：未被当期吸收、滚到下一期的负余额之和（负数）；
  `pending`：应得但尚未上账的金额（全部期间结清时为 0）。
- 冲回以负数计入 `carried`，不得再从总账里重复扣减。

## S8 期归属与抵扣

- 事件按 `created_at` 的 `YYYY-MM` 归属期间；跨期只允许抵扣上一期剩余的负余额。
- 抵扣额以 `min(上一期剩余负余额, 本期应得)` 为上限；抵扣后同一笔债务不得在后续期间重复抵扣。

## S9 审计留痕

- 每一步记录 `actor`、`state`、`amount_fen`、`note`；金额为整数分。
- 端到端报告（`docs/evidence/e2e-report.md` 与 `.json`）的每行带规格编号（`spec` 字段），可逐条对照本文件。

## 规格与测试的对应

| 规格 | 属性测试 | 契约用例 | 端到端步骤 |
| --- | --- | --- | --- |
| S1 状态机 | P1 中的非法/撤回报备 | `test_contract_*` 生命周期用例 | 0,1,2,3,5,9,10,11 |
| S2 归属唯一且最早 | `test_p1_attribution.py`（3 条） | 归属唯一 / 平手定序 | 4 |
| S3 奖励金额 | `test_p2_reward_bounds.py`（4 条） | 整数分与上限 | 6,7 |
| S4 冲回上界 | `test_p4_clawback.py`（4 条） | 冲回不超过原额 | 12 |
| S5 确定性 | `test_p3_determinism.py`（3 条） | 两次调用相同 | — |
| S6 结算单 | `test_p5_conservation.py`（3 条） | 行金额 = 期初 + 行和 | 8,11 |
| S7 守恒等式 | `test_p5_conservation.py` 守恒断言 | 多期守恒 | 13,14,15 |
| S8 期归属与抵扣 | P5 多期样例 | 上期负余额抵扣 | 13 |
| S9 审计留痕 | — | — | 全部 16 步 |

## 变异体如何验证规格

`src/refattr/mutants.py` 提供 5 个只坏一处的实现；`tests/mutation` 用 `tests/property/assertions.py` 里**同一批**
断言（只依赖 `src/refattr/protocol.py`，不读桩内部状态）跑正常桩与每个变异体：正常桩必须全部通过，
变异体必须全部被 `AssertionError` 抓住。若断言只是复述桩的实现，变异体会通过；实测 5/5 被杀。
