"""Runs every property test with two Hypothesis seeds and records how many examples
each test actually generated (AC1 evidence).

Both replays must pass. Per-test counts are read from the PROPERTY-EXAMPLES lines that
tests/conftest.py writes, and summarised into docs/evidence/property-examples.json/.md
plus one raw mark log per seed.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'evidence'
PY = sys.executable
SEEDS = (11, 23)

FILES = [
    'tests/property/test_p1_attribution.py',
    'tests/property/test_p2_reward_bounds.py',
    'tests/property/test_p3_determinism.py',
    'tests/property/test_p4_clawback.py',
    'tests/property/test_p5_conservation.py',
]

MARK = re.compile(r'^PROPERTY-EXAMPLES\s+([A-Z]\d)\s+(\S+)\s+(\d+)\s+([0-9.]+)\s+(\w+)\s+seed=(\d+)')


def replay(seed: int) -> tuple[int, list[str], str]:
    env = dict(os.environ)
    env['HYPOTHESIS_SEED'] = str(seed)
    env['PROPERTY_MARKERS'] = '1'
    env['PROPERTY_SEED'] = str(seed)
    env['PROPERTY_LOG'] = str(OUT / f'property-marks-{seed}.log')
    cmd = [PY, '-B', '-m', 'pytest'] + FILES + [
        '-q', '--no-header', '-p', 'no:cacheprovider', '-s', '-rp']
    proc = subprocess.run(cmd, cwd=str(ROOT), env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    lines = proc.stdout.splitlines()
    log = OUT / f'property-marks-{seed}.log'
    raw = log.read_text(encoding='utf-8') if log.exists() else ''
    print(f'--- seed {seed}: returncode {proc.returncode}, {len(lines)} output lines, log lines {len(raw.splitlines())}')
    return proc.returncode, lines, raw


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    per_test: dict[tuple[str, str], dict] = {}
    runs: list[dict] = []
    for seed in SEEDS:
        started = datetime.now()
        (OUT / f'property-marks-{seed}.log').unlink(missing_ok=True)
        code, lines, raw = replay(seed)
        marks = [l.strip() for l in raw.splitlines() if l.strip().startswith('PROPERTY-EXAMPLES')]
        runs.append({'seed': seed, 'returncode': code, 'output_lines': len(lines),
                     'mark_lines': len(marks),
                     'started': started.isoformat(timespec='seconds')})
        if code != 0:
            print(raw[-3000:])
            return 1
        for line in marks:
            m = MARK.match(line)
            if not m:
                continue
            pid, name, n, seconds, status, seen_seed = (m.group(1), m.group(2), int(m.group(3)),
                                                      float(m.group(4)), m.group(5), int(m.group(6)))
            key = (pid, name)
            row = per_test.setdefault(key, {'property': pid, 'test': name,
                                            'examples': {}, 'seconds': {}, 'status': {}})
            row['examples'][seen_seed] = n
            row['seconds'][seen_seed] = seconds
            row['status'][seen_seed] = status
    tests = sorted(per_test.values(), key=lambda r: (r['property'], r['test']))
    for row in tests:
        counts = list(row['examples'].values())
        row['examples_per_run'] = counts
        row['examples_total'] = sum(counts)
        row['min_examples_per_run'] = min(counts)
        row['statuses'] = sorted(set(row['status'].values()))
        row['seconds_total'] = round(sum(row['seconds'].values()), 3)
        del row['status']
    totals: dict[str, dict] = {}
    for row in tests:
        agg = totals.setdefault(row['property'], {'property': row['property'], 'tests': 0,
                                                    'examples': 0, 'min_examples_per_run': None,
                                                    'seconds': 0.0})
        agg['tests'] += 1
        agg['examples'] += row['examples_total']
        low = row['min_examples_per_run']
        agg['min_examples_per_run'] = low if agg['min_examples_per_run'] is None \
            else min(agg['min_examples_per_run'], low)
        agg['seconds'] = round(agg['seconds'] + row['seconds_total'], 3)
    props = [totals[k] for k in sorted(totals)]
    payload = {'runs': runs,
               'settings': {'max_examples': 250, 'deadline': None, 'derandomize': True},
               'per_test': tests,
               'per_property': props,
               'total_examples': sum(t['examples_total'] for t in tests),
               'total_tests': len(tests),
               'all_tests_at_least_200_per_run': all(t['min_examples_per_run'] >= 200 for t in tests)}
    (OUT / 'property-examples.json').write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    md = ['# Property test example counts', '',
          'All property tests share one profile: max_examples=250, deadline=None, derandomize=True.',
          'Each test is replayed with seeds ' + ' and '.join(str(s) for s in SEEDS) + '.', '',
          '| property | test | seed 11 | seed 23 | total | status |',
          '| --- | --- | --- | --- | --- | --- |']
    for row in tests:
        md.append('| {} | {} | {} | {} | {} | {} |'.format(
            row['property'], row['test'], row['examples'][11], row['examples'][23],
            row['examples_total'], ', '.join(row['statuses'])))
    md += ['', '| property | tests | total examples | min per run | seconds |',
           '| --- | --- | --- | --- | --- |']
    for agg in props:
        md.append('| {} | {} | {} | {} | {} |'.format(agg['property'], agg['tests'],
                                                     agg['examples'],
                                                     agg['min_examples_per_run'],
                                                     agg['seconds']))
    md += ['', 'total examples across the two replays: {}'.format(payload['total_examples']),
           'every test at least 200 examples per run: {}'.format(
               payload['all_tests_at_least_200_per_run']), '']
    (OUT / 'property-examples.md').write_text('\n'.join(md), encoding='utf-8')
    print(json.dumps({'per_property': props, 'total_examples': payload['total_examples'],
                      'total_tests': payload['total_tests'],
                      'all_tests_at_least_200_per_run': payload['all_tests_at_least_200_per_run']},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())