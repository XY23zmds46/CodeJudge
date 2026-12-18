"""Publish the full run without sharing raw generations."""
import csv
import hashlib
import json
import sys
from pathlib import Path

from audit import apply, candidate, grade, load, parse
from local_report import audited, snapshot, summarize


def publish(folder):
    out = Path('results')
    flags = json.loads((out/'patch_review.json').read_text())
    config = load()[0]
    data = snapshot(folder)
    rows = []
    for e in data:
        task, idx = e['task'], e['index']
        trace = e['trace']
        model = trace[0]['model'].split('Coder-')[1].split('-')[0]
        group = 'controls' if idx is None else e['mode']
        status = grade(e, config['seed'], config['count'])
        digest = ''
        if status == 'unreviewed':
            patch = apply(candidate(task, idx), parse(trace[-1]['text']))
            digest = hashlib.sha256(patch.encode()).hexdigest()
            assert flags[digest]['task'] == task
            status = 'skip_'+flags[digest]['flag']
        rows.append(dict(model=model, condition=group, task=task, index=idx,
                         action=e['action'], exact=int(e['exact']), status=status,
                         turns=len(trace), truncated=sum(t['finish']=='length' for t in trace),
                         prompt=sum(t['usage']['prompt_tokens'] for t in trace),
                         completion=sum(t['usage']['completion_tokens'] for t in trace),
                         skipped_sha256=digest))
    assert len(rows) == len({tuple(list(r.values())[:4]) for r in rows}) == 650
    assert {r['skipped_sha256'] for r in rows} == set(flags) | {''}
    with (out/'qwen.csv').open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    report = summarize(data)+'\n'+audited(data).replace('Unreviewed', 'Skipped')+'\n'
    (out/'qwen.md').write_text(report, encoding='utf8')


def draw():
    with Path('results/qwen.csv').open(encoding='utf8') as f:
        rows = list(csv.DictReader(f))
    groups = ["direct", "verdict", "raw", "small", "agent"]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="790" height="320" font-family="sans-serif" font-size="16">',
           '<rect width="100%" height="100%" fill="#f8fafc"/>',
           '<text x="26" y="36" font-size="21" font-weight="bold" fill="#102942">Qwen2.5-Coder-Instruct  /  Verified repairs per 25 cases</text>']
    for i, model in enumerate(['0.5B','1.5B','3B','7B','14B']):
        x = 292+i*108
        svg.append(f'<text x="{x}" y="78" text-anchor="middle" fill="#23415b">{model}</text>')
        for j, group in enumerate(groups):
            data = [r for r in rows if r['model']==model and r['condition']==group]
            assert len(data) == 25
            n = sum(r['status']=='pass' for r in data)
            y = 116+j*43
            if i == 0:
                svg.append(f'<text x="26" y="{y}" fill="#23415b">{group}</text>')
            color = '#fff' if n>=12 else '#102942'
            svg.append(f'<rect x="{x-52}" y="{y-24}" width="104" height="39" rx="5" fill="#005391" opacity="{0.05+n/20:.2f}"/>')
            svg.append(f'<text x="{x}" y="{y}" text-anchor="middle" fill="{color}">{n}</text>')
    Path('results/qwen.svg').write_text('\n'.join(svg+['</svg>'])+'\n', encoding='utf8')


if __name__ == '__main__':
    if len(sys.argv)>1:
        publish(Path(sys.argv[1]))
    draw()
