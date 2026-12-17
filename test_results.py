import json
import unittest
from collections import Counter

from audit import trusted
from benchmark import RESULTS, candidate
from review import parse, apply


class ExperimentTests(unittest.TestCase):
    def test_published_trials(self):
        records = [json.loads(s) for s in (RESULTS/'reviews.jsonl').read_text(
            encoding='utf-8').splitlines()]
        ids = {(r['task'],r['index'],r['mode']) for r in records}
        self.assertEqual(len(ids), 130)
        self.assertEqual(len(records), 130)
        counts = Counter()
        for r in records:
            self.assertNotIn('error', r)
            task, index = r['task'], r['index']
            counts['controls' if index is None else r['mode']] += 1
            src = candidate(task,index)
            answer = parse(r['trace'][-1]['text'])
            patched = src if answer['action'] == 'accept' else apply(src,answer)
            self.assertEqual(answer['action'], r['action'])
            self.assertEqual(patched == candidate(task), r['exact'])
            self.assertIn(patched, list(trusted(task,index)))
        self.assertEqual(counts.pop('controls'), 5)
        self.assertEqual(list(counts.values()), [25]*5)
