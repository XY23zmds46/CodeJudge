import json
import unittest

from local_eval import evaluate, jobs, key
from cases import load
from local_report import summarize


class LocalTests(unittest.TestCase):
    def test_enumeration(self):
        rows = load()
        batch = list(jobs(rows, 'full'))
        self.assertEqual(len(batch), 130)
        self.assertEqual(len({key(*job) for job in batch}), 130)
        self.assertEqual(len(list(jobs(rows, 'pilot'))), 30)

    def test_mixed_turns(self):
        rows = load()
        def generate(messages):
            output = []
            for dialog in messages:
                action = 'accept'
                if 'request the first' in dialog[0]['content'] and len(dialog) == 2:
                    action = 'small'
                output.append(dict(text=json.dumps(dict(action=action)), model='Coder-0.5B',
                                   finish='stop', usage=dict(prompt_tokens=1, completion_tokens=1)))
            return output
        results = evaluate(rows, [(rows[0], 'agent'), (rows[1], 'direct')], generate)
        self.assertEqual([len(r['trace']) for r in results], [2, 1])
        self.assertIn('|0.5B|agent|1|0|0|1|0|2|2|2|', summarize(results))
