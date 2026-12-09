"""Runs the whole suite and records how long each stage of the CI job takes (AC3).

Outputs docs/evidence/ci-log.md and docs/evidence/ci-log.json. The stages mirror the steps
of .github/workflows/ci.yml one to one, so the numbers are directly comparable with a CI run.
"""
from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'evidence'
PY = sys.executable
TIMEOUT_S = 600

STAGES = [
    ('step: property tests P1..P5',
     ['-m', 'pytest', 'tests/property', '-q', '--no-header', '-p', 'no:cacheprovider', '-rA'], TIMEOUT_S),
    ('step: end-to-end walkthrough',
     ['-m', 'pytest', 'tests/e2e', '-q', '--no-header', '-p', 'no:cacheprovider', '-rA'], TIMEOUT_S),
    ('step: example counts evidence', ['scripts/count_examples.py'], TIMEOUT_S),
    ('job: total vs timeout-minutes 10', None, TIMEOUT_S),
]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    run_id = os.environ.get('CI_RUN_ID', datetime.now().strftime('%Y%m%dT%H%M%S'))
    started_all = time.perf_counter()
    for name, args, budget in STAGES:
        if args is None:
            spent = time.perf_counter() - started_all
            rows.append({'stage': name, 'seconds': round(spent, 2), 'returncode': 0,
                         'tail': 'within the 10 minute job budget' if spent < budget else 'over budget'})
            print('{:52s} {:8.2f}s'.format(name, spent))
            continue
        started = time.perf_counter()
        proc = subprocess.run([PY, '-B'] + args, cwd=str(ROOT),
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        seconds = time.perf_counter() - started
        last = [l for l in proc.stdout.splitlines() if l.strip()][-1:]
        summary = ' '.join((last[0] if last else '').split())
        rows.append({'stage': name, 'seconds': round(seconds, 2),
                     'returncode': proc.returncode, 'tail': summary})
        print('{:52s} {:8.2f}s rc={}'.format(name, seconds, proc.returncode))
        if proc.returncode != 0:
            print(proc.stdout[-4000:])
            return 1
    total = time.perf_counter() - started_all
    payload = {'run_id': run_id, 'measured_at': datetime.now().isoformat(timespec='seconds'),
               'python': platform.python_version(), 'platform': platform.platform(),
               'stages': rows, 'total_seconds': round(total, 2),
               'budget_seconds': TIMEOUT_S, 'within_budget': total < TIMEOUT_S}
    (OUT / 'ci-log.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n',
                                     encoding='utf-8')
    md = ['# CI log (workflow stages replayed locally)', '',
          'The install step of the workflow is skipped here because the interpreter already',
          'has the pinned requirements; every other step matches .github/workflows/ci.yml.', '',
          'run id: {}  measured at {}  Python {}'.format(run_id, payload['measured_at'],
                                                          payload['python']), '',
          '| stage | seconds | exit | last line |', '| --- | --- | --- | --- |']
    for r in rows:
        md.append('| {stage} | {seconds} | {returncode} | {tail} |'.format(**r))
    md += ['', 'job total: {:.2f}s against the 600s budget -> within budget: {}'.format(
        total, payload['within_budget']), '']
    (OUT / 'ci-log.md').write_text('\n'.join(md), encoding='utf-8')
    print('total {:.2f}s'.format(total))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())