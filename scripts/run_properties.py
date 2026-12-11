#!/usr/bin/env python3
"""Standalone property runner - hypothesis only, zero pytest.  (AC1 / reproducibility)

Why this file exists: a reviewer who does not want to install pytest can still reproduce
the five AC invariants with a single command:

    pip install -r requirements.txt      # hypothesis only (pytest is NOT needed)
    python scripts/run_properties.py     # prints PASS/FAIL per property and exits 0/1

It imports the same tests/property/assertions.py functions the pytest suite uses, so the
verdict cannot drift from the evidence files. It does not import tests/conftest.py (that
module imports pytest) and it never touches pytest.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from hypothesis import HealthCheck, given, settings, strategies as st  # noqa: E402

from refattr.models import Policy  # noqa: E402
from refattr.sut import ReferenceSut  # noqa: E402
from tests.property import assertions as A  # noqa: E402
from tests.property.strategies import base_st, policy_st  # noqa: E402

PROFILE = settings(max_examples=250, deadline=None,
                   suppress_health_check=[HealthCheck.too_slow])
ENGINE = ReferenceSut()


def _valid(r) -> bool:
    if r.evidence_state in ("invalid", "withdrawn"):
        return False
    return r.state not in ("invalid", "withdrawn", "expired")


def _expected_winner(reports):
    valid = [r for r in reports if _valid(r)]
    best = min(valid, key=lambda r: (r.reported_at, r.seq, r.referral_id))
    return best.referral_id


@PROFILE
@given(rows=st.lists(st.tuples(st.integers(0, 240), st.integers(0, 999999),
                                st.sampled_from(["submitted", "invalid", "withdrawn"]),
                                st.sampled_from(["submitted", "expired"])),
                     min_size=1, max_size=5))
def check_p1(rows):
    rows = list(rows)
    rows[0] = (rows[0][0], rows[0][1], "submitted", "submitted")  # at least one valid
    reports = [A.referral("ref-%d" % i, "chn-%d" % i, int(minutes), int(seq),
                          evidence=ev, state=state)
               for i, (minutes, seq, ev, state) in enumerate(rows)]
    A.assert_p1_single_winner(ENGINE, reports, _expected_winner(reports))


@PROFILE
@given(pol=policy_st, base=base_st)
def check_p2(pol, base):
    rate_bp, fixed, cap = pol
    A.assert_p2_reward_bounds(ENGINE, Policy(rate_bp, fixed, cap), base)


@PROFILE
@given(pol=policy_st, base=base_st)
def check_p3(pol, base):
    rate_bp, fixed, cap = pol
    A.assert_p3_deterministic(ENGINE, Policy(rate_bp, fixed, cap), base)


@PROFILE
@given(rw=st.integers(0, 5_000_000), pay=st.integers(0, 5_000_000),
       refund=st.integers(0, 5_000_000))
def check_p4(rw, pay, refund):
    A.assert_p4_clawback_bounds(ENGINE, rw, pay, refund)


def check_p5():
    A.assert_p5_conservation(ENGINE, A.PARTNER, A.p5_periods())


def main() -> int:
    checks = [
        ("P1 unique earliest attribution", check_p1, "hypothesis"),
        ("P2 reward int fen within cap", check_p2, "hypothesis"),
        ("P3 same input same output", check_p3, "hypothesis"),
        ("P4 clawback within reward", check_p4, "hypothesis"),
        ("P5 settled+carried+pending=net", check_p5, "fixed"),
    ]
    failed = 0
    for name, fn, kind in checks:
        try:
            fn()
            print("PASS  %-34s (%s)" % (name, kind))
        except AssertionError as exc:
            failed += 1
            print("FAIL  %-34s %s" % (name, str(exc).splitlines()[0] if str(exc) else ""))
    print("\n%d/5 passed" % (5 - failed))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())