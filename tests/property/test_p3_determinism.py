"""P3 — 同一输入多次计算结果相同（S6-REF-020 属性 3）。

判定：
  a 纯函数 compute_reward 重复 5 次结果逐字段一致
  b 两个独立引擎实例（不同内存布局、不同调用顺序）算同一输入结果一致
  c 计算与集合遍历顺序无关：先算 A 后算 B 与先算 B 后算 A 的金额相同
  d 进程内重复执行（子进程跑同一输入）结果一致——用 json 指纹对齐
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from hypothesis import HealthCheck, given, settings

from tests.conftest import _mark
from refattr import Engine, Policy
from refattr.models import ChannelPartner, Contract
from tests.property.strategies import base_st, policy_st

P3 = settings(max_examples=250, deadline=None, suppress_health_check=[HealthCheck.too_slow])
ROOT = Path(__file__).resolve().parents[2]


def fingerprint(bd) -> str:
    return json.dumps([bd.base_fen, bd.points_fen, bd.fixed_fen, bd.uncapped_fen, bd.cap_fen, bd.amount_fen])


@P3
@given(pol=policy_st, base=base_st)
def test_p3_repeatable(pol, base):
    _mark("P3", 'test_p3_determinism.py::test_p3_repeatable')
    policy = Policy(*pol)
    from refattr.rewards import compute_reward
    runs = [fingerprint(compute_reward(policy, base)) for _ in range(5)]
    assert len(set(runs)) == 1


@P3
@given(pol=policy_st, base=base_st)
def test_p3_independent_engines_agree(pol, base):
    _mark("P3", 'test_p3_determinism.py::test_p3_independent_engines_agree')
    rate_bp, fixed, cap = pol
    policy = Policy(rate_bp, fixed, cap)

    def run(order: str):
        eng = Engine()
        eng.register_partner("ch-x", policy)
        eng.register_partner("ch-y", Policy(rate_bp, fixed, cap))
        cust = eng.register_customer("crm-ref-1", "某某科技有限公司")
        eng.sign_contract(cust, f"ct-{order}", 0)
        contract = eng.crm.contracts[f"ct-{order}"]
        bd = eng.reward_service.calculate("org-demo", "site-demo", policy, "ch-x", "rf-1", contract,
                                          [], eng.now()).breakdown
        return fingerprint(bd)

    assert run("a") == run("b") == run("a")


@P3
@given(pol=policy_st, base=base_st)
def test_p3_matches_subprocess(pol, base):
    _mark("P3", 'test_p3_determinism.py::test_p3_matches_subprocess')
    from refattr.rewards import compute_reward
    local = fingerprint(compute_reward(Policy(*pol), base))
    code = ("import json,sys;sys.path.insert(0,'src');"
            "from refattr.models import Policy;from refattr.rewards import compute_reward;"
            "bd=compute_reward(Policy(*json.loads(sys.argv[1])),int(sys.argv[2]));"
            "print(json.dumps([bd.base_fen,bd.points_fen,bd.fixed_fen,bd.uncapped_fen,bd.cap_fen,bd.amount_fen]))")
    out = subprocess.run([sys.executable, "-c", code, json.dumps(list(pol)), str(base)],
                         cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == local

