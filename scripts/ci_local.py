"""Local self-check: times each stage of the CI job on the development machine.

Writes docs/evidence/ci-local-replay.md and .json. Developer convenience only: acceptance
relies on the real GitHub Actions runs recorded in docs/evidence/ci-log.md. The Install step
is skipped here and the matrix runs sequentially, so these numbers are not a CI measurement.
"""
from __future__ import annotations

import json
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
    ('property tests P1..P5', ['-m', 'pytest', 'tests/property', '-q', '--no-header', '-p', 'no:cacheprovider', '-rA']),
    ('end-to-end walkthrough', ['-m', 'pytest', 'tests/e2e', '-q', '--no-header', '-p', 'no:cacheprovider', '-rA']),
    ('example counts evidence', ['scripts/count_examples.py']),
]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    started_all = time.perf_counter()
    for name, args in STAGES:
        started = time.perf_counter()
        proc = subprocess.run([PY, '-B'] + args, cwd=str(ROOT),
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        seconds = time.perf_counter() - started
        last = [l for l in proc.stdout.splitlines() if l.strip()][-1:]
        summary = ' '.join((last[0] if last else '').split())
        rows.append({'stage': name, 'seconds': round(seconds, 2),
                     'returncode': proc.returncode, 'tail': summary})
        print('{:34s} {:8.2f}s rc={}'.format(name, seconds, proc.returncode))
        if proc.returncode != 0:
            print(proc.stdout[-4000:])
            return 1
    total = time.perf_counter() - started_all
    rows.append({'stage': 'job total vs timeout-minutes 10', 'seconds': round(total, 2),
                 'returncode': 0, 'tail': 'under the 10 minute budget' if total < TIMEOUT_S else 'over budget'})
    payload = {'kind': 'local self-check on the development machine, not a CI run',
               'measured_at': datetime.now().isoformat(timespec='seconds'),
               'python': platform.python_version(),
               'install_step': 'skipped locally, already installed',
               'matrix': 'sequential locally, two parallel jobs in CI',
               'stages': rows, 'total_seconds': round(total, 2),
               'budget_seconds': TIMEOUT_S, 'under_budget': total < TIMEOUT_S,
               'ci_evidence': 'docs/evidence/ci-log.md'}
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    (OUT / 'ci-local-replay.json').write_text(text + '\n', encoding='utf-8')
    md = ['# Local self-check timings (not CI evidence)', '',
          'Produced by scripts/ci_local.py on the development machine. It only shortens the',
          'feedback loop while editing. The acceptance evidence for the ten minute budget is',
          'the real Actions run recorded in `ci-log.md`, fetched from the CI API.', '',
          'The Install step is skipped here and the matrix runs sequentially, so these',
          'numbers are not comparable with a CI run.', '',
          'measured at ' + payload['measured_at'] + ', Python ' + payload['python'], '',
          '| stage | seconds | exit | last line |', '| --- | --- | --- | --- |']
    for r in rows:
        md.append('| {stage} | {seconds} | {returncode} | {tail} |'.format(**r))
    md += ['', 'local total: {:.2f}s'.format(total), '']
    (OUT / 'ci-local-replay.md').write_text('\n'.join(md), encoding='utf-8')
    print('total {:.2f}s'.format(total))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
