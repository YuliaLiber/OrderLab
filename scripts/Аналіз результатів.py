#!/usr/bin/env python3
"""Analyze measured OrderLab CSV and create CSV summaries and SVG figures.
Uses Python's standard library only. Does not generate synthetic metrics.
"""
import argparse
import csv
import math
import statistics
import html
from collections import defaultdict
from pathlib import Path

PROFILES = ('Framework-dependent', 'Self-contained', 'Single-file', 'ReadyToRun', 'Native-AOT')
METRICS = ('startup_ms', 'benchmark_process_ms', 'generation_ms', 'sort_amount_ms',
           'sort_date_ms', 'search_ms', 'status_filter_ms', 'statistics_ms', 'export_ms',
           'gc_heap_bytes', 'working_set_bytes', 'peak_working_set_bytes',
           'publication_bytes')
PLOTS = (
    ('startup_ms', 'Медіанний час запуску', 'мс', 1),
    ('benchmark_process_ms', 'Медіанний час виконання завдання', 'мс', 1),
    ('publication_bytes', 'Розмір публікації', 'МіБ', 1024 ** 2),
    ('peak_working_set_bytes', 'Піковий робочий набір', 'МіБ', 1024 ** 2),
    ('search_ms', 'Медіанний час пошуку', 'мс', 1),
    ('export_ms', 'Медіанний час CSV-експорту', 'мс', 1),
)

def load(path):
    with path.open('r', encoding='utf-8-sig', newline='') as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise ValueError('Порожній CSV: вимірювань немає')
    for index, row in enumerate(rows, 2):
        if row.get('profile') not in PROFILES:
            raise ValueError(f'Невідомий профіль у рядку {index}: {row.get("profile")}')
        for k in METRICS:
            if k not in row or row[k] is None or row[k].strip() == '':
                raise ValueError(f'У рядку {index} немає метрики {k}')
            val = float(row[k].replace(',', '.'))
            if not math.isfinite(val) or val < 0:
                raise ValueError(f'Неправильна метрика {k} у рядку {index}: {row[k]}')
        if int(row['run']) < 1:
            raise ValueError(f'Неправильна повторність у рядку {index}')
    return rows

def svg_plot(path, header, units, data, scale):
    width, height = 1060, 390
    margin = 330
    maxval = max(v / scale for _, v in data)
    area = 620
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
             '<rect width="1060" height="390" fill="white"/>',
             f'<text x="22" y="31" font-family="Arial" font-size="23" font-weight="bold">{html.escape(header)}</text>',
             f'<text x="22" y="56" font-family="Arial" font-size="14">Одиниця виміру: {units}. Медіана за повторними вимірюваннями.</text>']
    for i, (name, num) in enumerate(data):
        y = 89 + i * 55
        v = num / scale
        ww = (v / maxval) * area if maxval else 0
        parts += [f'<text x="22" y="{y+19}" font-size="17" font-family="Arial">{html.escape(name)}</text>',
                  f'<rect x="{margin}" y="{y}" width="{ww:.2f}" height="28" fill="#466a8c"/>',
                  f'<text x="{margin+ww+11:.2f}" y="{y+20}" font-size="15" font-family="Arial">{v:.3f}</text>']
    parts.append('</svg>')
    path.write_text('\n'.join(parts), encoding='utf-8')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', default='artifacts/reports/Вимірювання.csv')
    parser.add_argument('--output', default='artifacts/reports/Підсумок')
    a = parser.parse_args()
    source = Path(a.input)
    target = Path(a.output)
    target.mkdir(parents=True, exist_ok=True)
    rows = load(source)
    grouped = defaultdict(list)
    signatures = set()
    for row in rows:
        grouped[row['profile']].append(row)
        signatures.add((row['checksum'], row['csv_bytes'], row['count'], row['seed']))
    missing = set(PROFILES) - set(grouped)
    if missing:
        raise ValueError('Немає результатів для профілів: ' + ', '.join(sorted(missing)))
    if len(signatures) != 1:
        raise ValueError('Контрольні результати між профілями відрізняються')
    # In a complete experiment, all profiles must have the same repetition numbers.
    iterations = [{int(row['run']) for row in grouped[p]} for p in PROFILES]
    if any(s != iterations[0] for s in iterations):
        raise ValueError('Нерівномірні повторності між профілями')
    if len(iterations[0]) < 3:
        raise ValueError('Потрібні щонайменше 3 повтори кожного профілю')
    summary = []
    for profile in PROFILES:
        part = grouped[profile]
        if len(part) != len(iterations[0]):
            raise ValueError('Повторні номери запусків у профілі ' + profile)
        for metric in METRICS:
            values = [float(x[metric].replace(',', '.')) for x in part]
            summary.append(dict(profile=profile, metric=metric,
                                observations=len(values), median=statistics.median(values),
                                mean=statistics.mean(values), minimum=min(values), maximum=max(values),
                                sd=statistics.stdev(values) if len(values) > 1 else 0))
    path = target / 'Підсумкові показники.csv'
    with path.open('w', encoding='utf-8-sig', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    med = {(r['profile'], r['metric']): r['median'] for r in summary}
    for i, (metric, title, unit, scale) in enumerate(PLOTS, 1):
        svg_plot(target / f'Графік {i}.svg', title, unit,
                 [(p, med[p, metric]) for p in PROFILES], scale)
    base = med['Framework-dependent', 'startup_ms']
    txt = ['Результати експерименту OrderLab', '',
           'Для всіх профілів контрольна сума та службові результати CSV збігаються.',
           f'Кількість повторень для кожного профілю: {len(iterations[0])}.', '',
           'Медіана запуску та відношення до Framework-dependent:']
    for profile in PROFILES:
        v = med[profile, 'startup_ms']
        txt.append(f'{profile}: {v:.3f} мс; {v / base:.3f} × базового часу' if base else f'{profile}: {v:.3f} мс')
    txt += ['', 'Розмір публікації:']
    for profile in PROFILES:
        txt.append(f'{profile}: {med[profile,"publication_bytes"] / 1024**2:.3f} МіБ')
    (target / 'Підсумок вимірювань.txt').write_text('\n'.join(txt) + '\n', encoding='utf-8')
    print('Створено: ' + str(path))
    print('Шість графіків SVG і текстовий підсумок: ' + str(target))

if __name__ == '__main__':
    main()
