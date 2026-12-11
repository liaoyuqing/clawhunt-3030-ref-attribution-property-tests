# 测试报告 · S6-REF-020 归属与奖励计算的属性测试及端到端结算测试

结论：17 条属性测试全部通过，每条测试在两个种子上各生成 250 个样例，合计 8500 个样例；
端到端链路 1 条测试通过并逐步记录状态与整数分金额；真实 GitHub Actions 运行（run #2，HEAD d16ab73）整轮 58 秒、两个 job 51/53 秒，远在 10 分钟预算之内。
以下数字都来自本仓 `docs/evidence/` 下的真实运行记录。

## 1. 属性测试（对应验收标准 1）

统一 profile：`max_examples=250`、`deadline=None`、`derandomize=True`；两个种子 11 与 23 各回放一遍。
17 条测试全部是 hypothesis 属性测试（`@given`），没有普通用例凑数。

| 属性 | 测试数 | 每测试每次样例 | 两个种子合计 | 结果 |
| --- | --- | --- | --- | --- |
| P1 归属唯一且最早 | 3 | 250 | 1500 | 全部通过 |
| P2 奖励非负且不超上限 | 4 | 250 | 2000 | 全部通过 |
| P3 同输入同结果 | 3 | 250 | 1500 | 全部通过 |
| P4 冲回不超原奖励 | 4 | 250 | 2000 | 全部通过 |
| P5 多期结算守恒 | 3 | 250 | 1500 | 全部通过 |
| 合计 | 17 | 250 | 8500 | 全部通过 |

逐测试明细见 `docs/evidence/property-examples.md`（含每条测试在种子 11 与 23 下的样例数），
原始记录见 `docs/evidence/property-marks-11.log` 与 `property-marks-23.log`。

复跑：`python -m pytest tests/property -q` 只跑一遍；要复现 8500 的样例计数须跑
`python scripts/count_examples.py`（两个种子各回放一遍）。

## 2. 端到端结算链路（对应验收标准 2）

`tests/e2e/test_e2e_settlement.py` 用虚构数据跑完全链路，逐步写入 `docs/evidence/e2e-report.md`：

| 步骤 | 角色 | 状态 | 金额（分） | 备注 |
| --- | --- | --- | --- | --- |
| 0 | 系统 | partner_registered | 0 | 费率 500bp，固定 2000，上限 50000 |
| 1 | 渠道方 | submitted | 0 | 申请 ap-0001 |
| 2 | 渠道运营 | approved | 0 | 审核通过 |
| 3 | 渠道方 | submitted | 0 | 报备 rf-00001 |
| 4 | 渠道运营 | accepted | 0 | 归属受理，胜出者 rf-00001 |
| 5 | 销售 | signed | 0 | 合同 ct-1001 |
| 6 | 财务 | posted | 400000 | 回款 pm-1 |
| 7 | 渠道运营 | calculated | 22000 | 400000 × 500bp + 2000 |
| 8 | 系统 | draft | 22000 | 结算单 st-00001 |
| 9 | 渠道方 | confirmed | 22000 | 收款方确认 |
| 10 | 财务 | approved | 22000 | 财务审批 |
| 11 | 财务 | paid | 22000 | 登记付款 |
| 12 | 财务 | clawback | -5500 | 退款 100000 / 回款 400000，冲回 22000 × 100000 / 400000 |
| 13 | 系统 | draft | -5500 | 下一期结算单抵扣 |
| 14 | 财务 | adjustment_approved | -3000 | 已审批调整 adj-0001 |
| 15 | 系统 | conservation | 13500 | 守恒校验 |

守恒：已结算 22000 + 结转 -8500 + 待结算 0 = 13500 = 奖励 22000 + 调整 -3000 − 冲回 5500。

## 3. CI 时间（对应验收标准 3）

真实 GitHub Actions 运行记录，不是本机模拟。仓库 public、默认分支 main，`push` 触发；
workflow `.github/workflows/ci.yml` 在 `ubuntu-latest` 上跑 `python-version: ['3.11', '3.12']` 矩阵，
两个 job 并行，`timeout-minutes: 10`。

**Run #2**（当前 HEAD d16ab73）

| 项 | 值 |
| --- | --- |
| run id | 48375021430 |
| run number | 2 |
| event | push |
| head sha | d16ab73 |
| conclusion | success |
| 整轮耗时 | 58 秒 |
| 页面 | https://github.com/liaoyuqing/clawhunt-3030-ref-attribution-property-tests/actions/runs/48375021430 |

| job | 结论 | 起止（UTC） | 耗时 |
| --- | --- | --- | --- |
| test (3.11) | success | 18:32:21 → 18:33:14 | 53 秒 |
| test (3.12) | success | 18:32:21 → 18:33:12 | 51 秒 |

run #2 的 job `test (3.12)` 步骤耗时：Set up job 1s、checkout 1s、setup-python 1s、**Install 5s**、
Property tests 14s、End-to-end 0s、Evidence 26s、Upload evidence 1s、Post steps 0s。
job `test (3.11)`：Set up job 1s、checkout 1s、setup-python 3s、**Install 5s**、Property tests 15s、
End-to-end 0s、Evidence 25s、Upload evidence 1s、Post steps 0–1s。

**Run #1**：id 48369614771，run number 1，head 4a1a303，conclusion success，整轮 68 秒，
job test (3.11) 53 秒、test (3.12) 63 秒。

结论：最慢 job 53 秒，对应 `timeout-minutes: 10`（600 秒）预算，余量约 91%，超时从未触发；
`Install` 步骤在 CI 里真实执行（pip install -r requirements.txt，各 5 秒）。
逐 job / 逐 step 的原始数据见 `docs/evidence/ci-log.md` 与 `docs/evidence/ci-log.json`
（`source`: GitHub Actions API，`fetched_at`: 2026-12-11）。

`scripts/ci_local.py` 是开发机上的同步骤回放，约 290–300 秒，大头是 `count_examples.py` 把属性套件按两个种子各跑一遍；
**该数字只是本机回放，非 CI 依据**，验收以上面 Actions 的 run 为准。
## 4. 已知限制

- 被测引擎是参考实现，不是生产代码：数据库、事务隔离、Redis 都以进程内锁与纯内存状态模拟，
  并发测试用线程复现「同一客户行加锁后重算归属」的事务语义；替换点见 README。
- S2-IAM / S2-CRM 为接口桩，真实接入时按 README 的对接点替换。
- hypothesis 使用 `derandomize=True`，样例可复现但覆盖面依赖策略本身；换种子需要显式设置 `HYPOTHESIS_SEED`。