"""Run blind code reviews. Never execute a model response on the host."""
import argparse
import json
import os
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from benchmark import ROOT, candidate
from cases import load

MODES = ('direct', 'verdict', 'raw', 'small', 'agent')
SYSTEM = """Review the C++17 function against the task. It might be correct.
Reply with one JSON object only. If correct: {"action":"accept"}.
Otherwise propose one minimal literal substitution:
{"action":"patch","old":"unique substring copied exactly","new":"replacement"}.
Do not rewrite unrelated code. No Markdown. No explanations."""


def evidence(row, kind):
    if row['index'] is None:
        return {'verdict': 'AC'}
    if kind == 'verdict':
        return {'verdict': 'WA'}
    prefix = 'raw_' if kind == 'raw' else ''
    return dict(input=row[kind], expected=row[prefix+'expected'], actual=row[prefix+'actual'])


def parse(text):
    fence = chr(96)*3
    text = text.strip().removeprefix(fence+'json').strip(fence).strip()
    obj = json.loads(text)
    if not isinstance(obj, dict):
        raise ValueError('object required')
    return obj


def apply(source, obj):
    old, new = obj.get('old'), obj.get('new')
    if (obj.get('action') == 'patch' and isinstance(old, str) and old
            and isinstance(new, str) and source.count(old) == 1 and new != old):
        return source.replace(old, new)
    return None


class StopRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def chat(messages):
    url = os.getenv('KIMI_BASE_URL', 'https://api.moonshot.cn/v1').rstrip('/')
    if not url.startswith('https://'):
        raise ValueError('HTTPS required')
    payload = dict(model=os.environ['KIMI_MODEL'], messages=messages, max_tokens=1536)
    if os.getenv('DISABLE_THINKING') == '1':
        payload['thinking'] = {'type':'disabled'}
    req = urllib.request.Request(url+'/chat/completions', data=json.dumps(payload).encode(),
        headers={'Content-Type':'application/json',
                 'Authorization':'Bearer '+os.environ['KIMI_API_KEY']})
    with urllib.request.build_opener(StopRedirect).open(req, timeout=90) as response:
        obj = json.load(response)
    choice = obj['choices'][0]
    return dict(text=choice['message'].get('content') or '', usage=obj.get('usage', {}),
                finish=choice.get('finish_reason'), model=obj.get('model', payload['model']))


def review(rows, row, mode, call=chat):
    task = row['task']
    source = candidate(task, row['index'])
    ref = candidate(task)
    info = dict(problem=(ROOT/'tasks'/task/'problem.md').read_text(encoding='utf-8'),
                code=source, history=[])
    system = SYSTEM
    if mode == 'agent':
        system += (' You can request the first failing test with {"action":"raw"} '
                   'or its reduced version with {"action":"small"}. One use each.')
    elif mode != 'direct':
        info['test'] = evidence(row, mode)
    messages = [dict(role='system', content=system),
                dict(role='user', content=json.dumps(info, ensure_ascii=False))]
    rec = dict(task=task, index=row['index'], mode=mode,
               trace=[], exact=False, action='invalid')
    used = set()
    for _ in range(3 if mode == 'agent' else 1):
        try:
            event = call(messages)
        except urllib.error.HTTPError as e:
            rec['error'] = f'HTTP {e.code}'
            break
        except (OSError, KeyError, ValueError, RuntimeError, IndexError) as e:
            rec['error'] = type(e).__name__
            break
        rec['trace'].append(event)
        text = event['text']
        try:
            answer = parse(text)
        except ValueError:
            break
        action = answer.get('action')
        if mode == 'agent' and action in ('raw','small') and action not in used:
            used.add(action)
            test = evidence(row, action)
            messages.extend([dict(role='assistant', content=text),
                             dict(role='user', content=json.dumps(test))])
            continue
        patched = apply(source, answer)
        if action == 'accept':
            rec.update(action='accept', exact=source == ref)
        elif patched is not None:
            rec.update(action='patch', exact=patched == ref)
        break
    return rec


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--modes', nargs='+', choices=MODES, default=['direct'])
    parser.add_argument('--limit', type=int, required=True, help='maximum requests per invocation')
    parser.add_argument('--cases', type=int, default=5)
    parser.add_argument('--controls', action='store_true')
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--out', type=Path, default=ROOT/'build'/'live.jsonl')
    args = parser.parse_args()
    rows = load()
    if not 1 <= args.cases <= len(rows) or not 1 <= args.workers <= 8:
        parser.error('Use 1-25 cases and 1-8 workers')
    tasks = sorted({r['task'] for r in rows})
    selected = sorted(rows, key=lambda r: ((r['index']-tasks.index(r['task'])) % 5,
                                          r['task']))[:args.cases]
    jobs = [(row, mode) for row in selected for mode in args.modes]
    if args.controls:
        jobs.extend((dict(task=t, index=None), 'direct') for t in tasks)
    cap = sum(3 if mode == 'agent' else 1 for _, mode in jobs)
    if cap > args.limit:
        parser.error(f'Would need at most {cap} calls, above limit')
    if not os.getenv('KIMI_API_KEY') or not os.getenv('KIMI_MODEL'):
        parser.error('Set KIMI_API_KEY and KIMI_MODEL')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('x', encoding='utf-8') as out:
        def run(job):
            return review(rows, *job)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            for rec in pool.map(run, jobs):
                print(json.dumps(rec, ensure_ascii=False), file=out, flush=True)
                print(rec['task'], rec['index'], rec['mode'], rec['action'],
                      rec['exact'], rec.get('error',''), flush=True)


if __name__ == '__main__':
    main()
