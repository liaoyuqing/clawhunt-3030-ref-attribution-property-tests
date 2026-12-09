"""Shared fixtures, settings profile and evidence helpers for the test report."""
from __future__ import annotations

import json
import time
import os
from datetime import datetime
from pathlib import Path

import pytest
from hypothesis import HealthCheck, settings

# Every property test in this suite runs under this profile: >= 200 examples,
# no wall-clock deadline, and a printable seed blob so any failure reproduces.
settings.register_profile("ci", max_examples=250, deadline=None,
                          suppress_health_check=[HealthCheck.too_slow], print_blob=True)
settings.load_profile("ci")

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_DIR = Path(os.environ.get("EVIDENCE_DIR", ROOT / "docs" / "evidence"))


def utc(y: int, m: int, d: int, h: int = 9, mi: int = 0) -> datetime:
    return datetime(y, m, d, h, mi)


def write_json(name: str, payload) -> Path:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    path = EVIDENCE_DIR / name
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n",
                    encoding="utf-8")
    return path


def write_text(name: str, text: str) -> Path:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    path = EVIDENCE_DIR / name
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def evidence_dir() -> Path:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    return EVIDENCE_DIR

_CURRENT: dict = {'pid': 'P0', 'test': '', 'n': 0, 'start': time.perf_counter()}


def _mark(pid: str, test_name: str) -> None:
    """Called once per generated example from inside each property test."""
    if os.environ.get('PROPERTY_MARKERS') != '1':
        return
    if _CURRENT['test'] != test_name:
        _CURRENT.update(pid=pid, test=test_name, n=0, start=time.perf_counter())
        print(f'PROPERTY-TEST {pid} {test_name}', flush=True)
    _CURRENT['n'] += 1


def pytest_runtest_logreport(report):
    if os.environ.get('PROPERTY_MARKERS') != '1':
        return
    if report.when != 'call' or not _CURRENT['test']:
        return
    elapsed = time.perf_counter() - _CURRENT['start']
    test = _CURRENT["test"].split("::")[-1]
    log = Path(os.environ.get('PROPERTY_LOG', str(ROOT / 'docs' / 'evidence' / 'property-marks.log')))
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open('a', encoding='utf-8') as fh:
        seed = os.environ.get('PROPERTY_SEED', '')
        fh.write(f'PROPERTY-EXAMPLES {_CURRENT["pid"]} {test} {_CURRENT["n"]} '
                 f'{elapsed:.3f} {report.outcome} seed={seed}\n')
    _CURRENT.update(pid='P0', test='', n=0)