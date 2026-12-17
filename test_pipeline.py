import json
import unittest

from benchmark import split_pool
from corpus import reduce_rows
from cases import load
from review import apply, review


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load()

    def test_disjoint(self):
        for task in {r['task'] for r in self.rows}:
            seen = set()
            split_pool(task, 1, 10, seen)
            split_pool(task, 1, 10, seen)
            self.assertEqual(len(seen), 20)

    def test_minimize(self):
        self.assertEqual(reduce_rows('lis', [2, 1, 2, 5, 7], lambda x: x.count(2) == 2), [2, 2])
        self.assertEqual(reduce_rows('fenwick', [(1,1,2),(2,1)], lambda x: True), [(2,1)])

    def test_counterexamples(self):
        for row in self.rows:
            self.assertNotEqual(row['actual'], row['expected'])
            self.assertLessEqual(len(row['small']), len(row['raw']))

    def test_agent(self):
        row = self.rows[0]
        def fake(messages):
            if len(messages) == 2:
                self.assertNotIn('test', json.loads(messages[-1]['content']))
                return dict(text='{"action":"small"}')
            self.assertEqual(json.loads(messages[-1]['content'])['input'], row['small'])
            return dict(text=json.dumps(dict(action='patch', old=row['new'], new=row['old'])))
        result = review(self.rows, row, 'agent', fake)
        self.assertTrue(result['exact'])
        self.assertEqual(len(result['trace']), 2)

    def test_control_and_invalid(self):
        clean = dict(task='lis', index=None)
        for answer, verdict in [('{"action":"accept"}', True), ('invalid', False)]:
            result = review(self.rows, clean, 'direct', lambda _: dict(text=answer))
            self.assertEqual(result['exact'], verdict)
        self.assertIsNone(apply('aaa', dict(action='patch', old='a', new='b')))
