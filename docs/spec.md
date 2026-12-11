# S6-REF-020 被测规格（验收不变量 + 参考实现算术说明）

本文件分两部分：

1. **S1..S9 验收不变量**：验收标准（AC）真正要求的业务规则，属性断言、契约用例与端到端检查只针对这些条目。
2. **参考实现的算术选择（非 AC）**：本仓 `src/refattr` 参考实现为了给出确定数字所做的具体选择（比例公式、
   封顶顺序、退款早于回款返回 0 等）。换实现只要满足 S1..S9 即可，**不必**复刻这些算式。

被测对象是本仓 `src/refattr` 的参考实现；它满足 S1..S9，并提供 `src/refattr/protocol.py` 定义的四个纯函数
作为替换契约。接入真实 S6-REF 模块时，只要该模块满足 S1..S9，`tests/property`、`tests/contract`、`tests/mutation`
全部零改动复跑。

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
- 赢家是全部**有效**报备中 `reported_at` 最早的那一单；时间相同则按 `seq`、再按 `referral_id` 升序定序。
- 结果与输入到达顺序、重复提交、并发重放无关：打乱输入序列后结果必须完全相同。
- 证据状态为 `invalid` 或报备已过期的记录不参与竞争，但必须出现在决定列表里，原因是 `invalid_or_expired`。

## S3 奖励金额（AC）

- `amount_fen` 必须是 `int`（不是 bool、不是 float）。
- `0 <= amount_fen <= cap_fen`。
- 输入（费率、固定额、回款额）只接受整数分；浮点、布尔、非整数文本一律拒绝。

## S4 冲回上界（AC）

- 单次冲回：`0 <= clawback <= 原奖励`。
- 同一合同多次部分退款：累计冲回不超过原奖励。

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

## 参考实现的算术选择（非 AC）

> 下面是本仓参考实现为了给出确定金额所做的选择。它们**不是**验收条件：换实现只要满足 S1..S9，
> 不要求复刻这些算式；本文档的端到端样例（22000 / 5500 / -8500 / 13500）按这些算式计算，
> 用于让 AC2 的 16 步有具体数字可核对。

```
points_fen   = base_fen * rate_bp // 10000        # 向下取整，整数运算
uncapped_fen = points_fen + fixed
amount_fen   = min(max(uncapped_fen, 0), cap_fen)  # 非负、封顶

clawback     = min(reward_fen * min(refund_fen, payment_fen) // payment_fen, reward_fen)
               # 退款额、回款额、原奖励任一项 <= 0 时为 0（退款早于回款不冲回）
```

替代实现示例：固定金额冲回表、按剩余额度线性冲回、按合同条款查表——只要单次与累计冲回都不超过
原奖励，P4 就应通过。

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
断言（只依赖 `src/refattr/protocol.py`，不读实现内部状态）跑参考实现与每个变异体：参考实现必须全部通过，
变异体必须全部被 `AssertionError` 抓住。每个变异体只违反 S1..S9 中的一条（m3 把冲回改成原奖励 + 1 分，
只违反 S4 的上界），不依赖任何比例算术细节。
