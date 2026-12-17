"""Replay model edits by matching an audited, closed set of local implementations."""
import json
from collections import defaultdict
from functools import cache

from benchmark import RESULTS, candidate, compile_batch, execute, split_pool
from cases import load
from review import apply, parse


def trusted(task, index):
    ref = candidate(task)
    yield ref
    yield candidate(task, index)
    if task == 'fenwick':
        for expr in ('sum=sum+=tree[i];', 'sum=sum += tree[i];'):
            yield ref.replace('sum+=tree[i];', expr)
        yield ref.replace('for(;i;', 'for(;i>0;')
    if task == 'lis':
        yield ref.replace('in>>x;', 'in>>x;x=x;')
        yield ref.replace('in>>x;', 'in>>x;x;')
        yield ref.replace('*pos=x;', '*pos=*pos = x;')
        yield ref.replace('auto pos=std::lower_bound(tail.begin(),tail.end(),x);',
                          'auto pos = std::lower_bound(tail.begin(), tail.end(), x);')
        yield ref.replace('return tail.size();', 'return static_cast<int>(tail.size());')
        yield ref.replace('return tail.size();', 'return (int)tail.size();')
    if task == 'lower_bound':
        yield ref.replace('L+R>>1', 'L+(R-L)/2')
        yield candidate(task, 1).replace('return L;', 'return L<n&&a[L]>=x?L:n;')


@cache
def check(task, code, seed, count):
    seen = set()
    split_pool(task, seed, count, seen)
    inputs = [x[-1] for x in split_pool(task, seed+100000, count, seen)]
    return execute(compile_batch(task, code), inputs)


def grade(event, seed, count):
    task, index = event['task'], event['index']
    source = candidate(task, index)
    if event['action'] == 'accept':
        patched = source
    elif event['action'] == 'patch':
        patched = apply(source, parse(event['trace'][-1]['text']))
    else:
        return 'invalid'
    # Only execute code generated locally, never compile arbitrary response text.
    for safe in trusted(task, index):
        if safe == patched:
            return ('pass' if check(task, safe, seed, count) ==
                    check(task, candidate(task), seed, count) else 'fail')
    return 'unreviewed'


def main():
    rows = load()
    events = [json.loads(line) for line in
              (RESULTS/'reviews.jsonl').read_text(encoding='utf-8').splitlines()]
    groups = defaultdict(list)
    for e in events:
        status = grade(e, rows[0]['seed'], rows[0]['count'])
        name = 'controls' if e['index'] is None else e['mode']
        groups[name].append((e, status))
        if status != 'pass':
            print(e['task'], e['index'], name, status)
    lines = ['# Kimi 代码评审实验', '',
             '模型 '+', '.join(sorted({t['model'] for e in events for t in e['trace']}))+
             '。单次采样，关闭思考，每轮最多生成 1536 token。五道题各五个错解，另设五份正确程序。',
             '', '|策略|样本|与标程完全相同|通过留出测试|未审查|请求轮数|输入 tokens|输出 tokens|',
             '|---|---:|---:|---:|---:|---:|---:|---:|']
    for name, group in groups.items():
        trace = [t for e, _ in group for t in e['trace']]
        p, c = [sum(t['usage'].get(k, 0) for t in trace)
                for k in ('prompt_tokens','completion_tokens')]
        exact = sum(e['exact'] for e, _ in group)
        passed = sum(s == 'pass' for _, s in group)
        unknown = sum(s == 'unreviewed' for _, s in group)
        lines.append(f'|{name}|{len(group)}|{exact}|{passed}|{unknown}|{len(trace)}|{p}|{c}|')
    lines += ['', 'controls 单列统计正确程序。每题用 256 组未反馈给模型的留出输入做逐项比较。'
              '仅运行与本地审查过的实现完全匹配的代码，未审查补丁不运行。'
              '通过测试未必全域正确。模型请求不包含同题的历史补丁或标准答案。',
              '', '每组使用相同的 25 个合成错解，样本之间共享题目。每个条件只测一次，不能据此确定因果或推广到真实仓库。'
              'agent 可以选择直接提交。多轮请求会改变输入成本。']
    (RESULTS/'model.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
