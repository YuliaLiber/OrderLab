#!/usr/bin/env python3
"""Measure five local .NET publications; never invent missing measurements."""
from __future__ import annotations
import argparse
import csv
import datetime as dt
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
from publish_arm64 import ROOT, PROFILES, host_rid

SIGNATURE = ('count', 'seed', 'queries', 'export_count', 'checksum',
    'sort_amount_first_id', 'sort_amount_last_id', 'sort_date_first_id',
    'sort_date_last_id', 'search_found', 'filter_completed_count',
    'search_total', 'revenue', 'average', 'status_new', 'status_processing',
    'status_shipped', 'status_completed', 'csv_bytes')
METRICS = ('generation_ms','sort_amount_ms','sort_date_ms','search_ms',
    'statistics_ms','status_filter_ms','export_ms',
    'gc_heap_bytes','working_set_bytes','peak_working_set_bytes')
COLUMNS = ('profile','run','startup_ms','benchmark_process_ms') + METRICS + (
    'publication_bytes','checksum','csv_bytes','count','seed')

def invoke(app: Path, args: list[str]) -> tuple[float, dict[str,str]]:
    begin = time.perf_counter()
    result = subprocess.run([str(app), *args], capture_output=True, text=True)
    ms = (time.perf_counter() - begin) * 1000
    if result.returncode:
        raise RuntimeError(f'{app.name}: exit {result.returncode}: {result.stderr.strip()}')
    kv = dict(line.split('=', 1) for line in result.stdout.splitlines()
              if '=' in line and line.split('=', 1)[0].replace('_','').isalnum())
    return ms, kv

def measure(repeats: int, warmups: int, count: int, queries: int,
            export_count: int, seed: int) -> Path:
    rid = host_rid()
    if repeats < 3 or warmups < 0 or count < 1 or queries < 1 or export_count < 0 or export_count > count or seed < 0:
        raise ValueError('Invalid experiment parameters')
    publish = ROOT / 'artifacts' / 'publish' / rid
    reports = ROOT / 'artifacts' / 'reports' / rid
    files = reports / 'files'
    files.mkdir(parents=True, exist_ok=True)
    apps, sizes = {}, {}
    for name, *_ in PROFILES:
        folder = publish / name
        app = folder / ('OrderLab.exe' if rid == 'win-x64' else 'OrderLab')
        if not app.is_file():
            raise FileNotFoundError(f'Build {name} first: {app}')
        _, kv = invoke(app, ['selftest'])
        if kv.get('selftest') != 'passed':
            raise RuntimeError(f'Selftest failed for {name}')
        apps[name] = app
        sizes[name] = sum(f.stat().st_size for f in folder.rglob('*') if f.is_file())
    # No usernames, home paths, hostnames or other identifying machine information.
    meta = {'date_local':dt.datetime.now().astimezone().isoformat(timespec='seconds'),
            'os':platform.system(), 'os_version':platform.release(),
            'rid':rid, 'architecture':platform.machine(),
            'sdk':subprocess.check_output(['dotnet','--version'],text=True).strip(),
            'repetitions':repeats,'warmups':warmups,'count':count,
            'queries':queries,'export_count':export_count,'seed':seed,
            'startup_definition':'New smoke process wall-clock duration including creation and shutdown',
            'conditions':'Repeated runs with OS caches; rotated profile order; not a cold boot test'}
    (reports/'Умови експерименту.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    def bench_args(name: str) -> list[str]:
        return ['benchmark','--count',str(count),'--queries',str(queries),
                '--export-count',str(export_count),'--seed',str(seed),
                '--output',str(files/f'{name}.csv')]
    for name, app in apps.items():
        for _ in range(warmups):
            invoke(app,['smoke'])
            invoke(app,bench_args(name))
    output = reports / 'Вимірювання.csv'
    ref = None
    names = [p[0] for p in PROFILES]
    rows = []
    # Distinct OS reports; no cross-system mixing of values.
    with output.open('w', encoding='utf-8-sig', newline='') as out:
        writer = csv.DictWriter(out,fieldnames=COLUMNS)
        writer.writeheader()
        for run in range(1,repeats+1):
            for shift in range(len(names)):
                name = names[(shift+run-1)%len(names)]
                startup,_ = invoke(apps[name],['smoke'])
                elapsed,kv = invoke(apps[name],bench_args(name))
                missing = [k for k in SIGNATURE + METRICS if k not in kv]
                if missing:
                    raise RuntimeError(f'{name} missing result keys: {missing}')
                signature = tuple(kv[k] for k in SIGNATURE)
                if ref is None:
                    ref = signature
                if signature != ref:
                    raise RuntimeError(f'Calculation mismatch: {name}, run {run}')
                row={'profile':name,'run':run,'startup_ms':f'{startup:.4f}',
                     'benchmark_process_ms':f'{elapsed:.4f}',
                     'publication_bytes':sizes[name], 'checksum':kv['checksum'],
                     'csv_bytes':kv['csv_bytes'],'count':kv['count'],'seed':kv['seed']}
                row.update({key:kv[key] for key in METRICS})
                writer.writerow(row)
                out.flush()
                rows.append(row)
                print(f'{rid} | {name} | repeat {run}: {startup:.2f} ms',flush=True)
    print(f'Saved {len(rows)} real measurements to {output}',flush=True)
    return output

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repetitions',type=int,default=10)
    p.add_argument('--warmups',type=int,default=2)
    p.add_argument('--count',type=int,default=100000)
    p.add_argument('--queries',type=int,default=50000)
    p.add_argument('--export-count',type=int,default=10000)
    p.add_argument('--seed',type=int,default=2026)
    a=p.parse_args()
    try:
        measure(a.repetitions,a.warmups,a.count,a.queries,a.export_count,a.seed)
    except (ValueError,subprocess.CalledProcessError,OSError,RuntimeError) as exc:
        sys.exit(f'Measurement failed: {exc}')
