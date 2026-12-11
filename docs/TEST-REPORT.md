# 测试报告 · S6-REF-020 归属与奖励计算的属性测试及端到端结算测试

结论：`python -m pytest tests` 共 33 passed（17 条属性测试 + 10 条契约用例 + 5 条变异用例 + 1 条端到端链路）。
17 条属性测试每条在两个种子上各生成 250 个样例，合计 8500 个样例；端到端链路逐步记录状态与整数分金额；
同一批不变量断言（对应 `docs/spec.md` 的 S1..S9）对 5 个故意写错的实现全部报错、对正常桩全部通过；真实 GitHub Actions 十一次 run 全部 success，
最慢 job 73 秒，远在 10 分钟硬预算之内（最新 run #11：整轮 60 秒，两个 job 57 与 49 秒）。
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

| 步骤 | 规格 | 角色 | 状态 | 金额（分） | 备注 |
| --- | --- | --- | --- | --- | --- |
| 0 | S1 | 系统 | partner_registered | 0 | 费率 500bp，固定 2000，上限 50000 |
| 1 | S1 | 渠道方 | submitted | 0 | 申请 ap-0001 |
| 2 | S1 | 渠道运营 | approved | 0 | 审核通过 |
| 3 | S2 | 渠道方 | submitted | 0 | 报备 rf-00001 |
| 4 | S2 | 渠道运营 | accepted | 0 | 归属受理，胜出者 rf-00001 |
| 5 | S1 | 销售 | signed | 0 | 合同 ct-1001 |
| 6 | S3 | 财务 | posted | 400000 | 回款 pm-1 |
| 7 | S3 | 渠道运营 | calculated | 22000 | 400000 × 500bp + 2000 |
| 8 | S6 | 系统 | draft | 22000 | 结算单 st-00001 |
| 9 | S1 | 渠道方 | confirmed | 22000 | 收款方确认 |
| 10 | S1 | 财务 | approved | 22000 | 财务审批 |
| 11 | S6 | 财务 | paid | 22000 | 登记付款 |
| 12 | S4 | 财务 | clawback | -5500 | 退款 100000 / 回款 400000，冲回 22000 × 100000 / 400000 |
| 13 | S8 | 系统 | draft | -5500 | 下一期结算单抵扣 |
| 14 | S7 | 财务 | adjustment_approved | -3000 | 已审批调整 adj-0001 |
| 15 | S7 | 系统 | conservation | 13500 | 守恒校验 |

每步的规格编号与 `docs/spec.md` 末节「规格与测试的对应」表一致（S1 状态机、S2 归属、S3 金额、S4 冲回、S6 结算单、S7 守恒、S8 期归属与抵扣）。
守恒：已结算 22000 + 结转 -8500 + 待结算 0 = 13500 = 奖励 22000 + 调整 -3000 − 冲回 5500（S7）。

## 2.5 变异测试（证明断言有杀伤力）

属性断言不是「不变量套不变量」：`tests/property/assertions.py` 里的五个断言函数只依赖
`src/refattr/protocol.py` 的四个纯函数，不读桩的内部状态。`tests/mutation/test_mutants_are_caught.py`
把同一批断言跑两遍——先在正常桩（`ReferenceSut`）上要求全部通过，再换成 `src/refattr/mutants.py`
里五个「每个只坏一处」的实现，要求必须抛 `AssertionError`。实测结果：

| 变异体 | 改动 | 违反 | 被哪条断言抓住 |
| --- | --- | --- | --- |
| `m1_last_wins` | 归属改成最后报备者赢 | S2 / P1 | 「归属必须是最早报备的那一单」 |
| `m2_float_negative` | 金额改成 float、不夹 0 与上限 | S3 / P2 | 「amount_fen 必须是整数分」 |
| `m3_over_clawback` | 冲回比已入账多 1 分（只违反上界） | S4 / P4 | 「冲回不能为负，也不能超过原奖励」 |
| `m4_drops_debt` | 结算单丢掉负数行 | S6 / P5 | 「每一笔奖励 / 调整 / 冲回必须恰好上账一次」 |
| `m5_order_dependent` | 按「余额不为负」的流水轧差，金额随上账顺序变化 | S6、S7 / P5 | 「结算单金额必须等于期初 + 结算行之和」 |

若断言只是复述实现的细节，变异体就会通过；这里 5/5 被杀，而同一个 `run_all` 在参考实现上不抛任何断言。
断言只覆盖 AC 明写的不变量（S1..S9）；按比例精确冲回等实现选择写在 `docs/spec.md`「参考实现的算术选择（非 AC）」，
不在断言里，因此固定金额冲回表之类的替代实现只要守住上界就能通过。

`python -m pytest tests/mutation` → 5 passed；逐条结果（含每个变异体被哪条断言、哪条规格抓住）见 `docs/evidence/mutation-report.json`。

## 3. CI 时间（对应验收标准 3）

真实 GitHub Actions 运行记录，不是本机模拟。仓库 public、默认分支 main，`push` 触发；
workflow `.github/workflows/ci.yml` 在 `ubuntu-latest` 上跑 `python-version: ['3.11', '3.12']` 矩阵，
两个 job 并行，`timeout-minutes: 10`。

| run | id | head | 整轮 | job 3.11 | job 3.12 | 结论 |
| --- | --- | --- | --- | --- | --- | --- |
| #11 | 48729683993 | 6fef3b4 | 60 秒 | 57 秒 | 49 秒 | success |
| #10 | 48728266413 | 6615eaa | 74 秒 | 58 秒 | 70 秒 | success |
| #9 | 48727531501 | ee088ae | 70 秒 | 60 秒 | 65 秒 | success |
| #8 | 48727318430 | 3ec6cdc | 76 秒 | 62 秒 | 73 秒 | success |
| #7 | 48725802343 | 346d356 | 76 秒 | 62 秒 | 72 秒 | success |
| #6 | 48722521698 | 369e7f1 | 70 秒 | 58 秒 | 67 秒 | success |
| #5 | 48721450092 | 9c5ff22 | 76 秒 | 64 秒 | 73 秒 | success |
| #4 | 48719831232 | 7290abb | 64 秒 | 60 秒 | 59 秒 | success |
| #3 | 48718107541 | 477df68 | 78 秒 | 51 秒 | 73 秒 | success |
| #2 | 48375021430 | d16ab73 | 58 秒 | 53 秒 | 51 秒 | success |
| #1 | 48369614771 | 4a1a303 | 68 秒 | 53 秒 | 63 秒 | success |

run #11 逐 step：job `test (3.11)` Install 8 秒、Property tests 16 秒、Evidence 27 秒；
job `test (3.12)` Install 6 秒、Property tests 15 秒、Evidence 27 秒。

结论：十一次 run 全部 success；最慢 job 73 秒对应 600 秒硬预算（`timeout-minutes: 10` 超时即判失败），余量约 88%，超时从未触发；
`Install` 步骤在 CI 里真实执行（pip install -r requirements.txt，6 至 8 秒）。
逐 job / 逐 step 原始数据见 `docs/evidence/ci-log.md` 与 `docs/evidence/ci-log.json`
（`source`: GitHub Actions API，`fetched_at`: 2026-12-11，覆盖 run #1 至 #11，逐条给出 run id、run_number、event、7 位短 sha、逐 job 逐 step 起止与耗时）。

`scripts/ci_local.py` 是开发机上的同步骤回放（约 168 秒），**不是 CI 依据**，只写入
`docs/evidence/ci-local-replay.md|json`。
## 4. 已知限制

- 被测对象是本仓的参考实现（`src/refattr/sut.py`），其验收不变量是 `docs/spec.md` 的 S1..S9，不是生产代码：状态全在内存，没有任何锁或可变全局状态，
  并发交错用操作序列的确定性重放表达；断言只依赖 `protocol.py`，接入真实模块后原样复用（替换步骤见 README）。
- S2-IAM / S2-CRM 为接口桩，真实接入时按 README 的对接点替换。
- hypothesis 使用 `derandomize=True`，样例可复现但覆盖面依赖策略本身；换种子需要显式设置 `HYPOTHESIS_SEED`。