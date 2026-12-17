import sys
import tempfile
import unittest
from pathlib import Path

from judge import compile_cpp, run_case


class JudgeTests(unittest.TestCase):
    def test_verdicts(self):
        # A trusted Python interpreter reads these fixed programs from stdin.
        for script, expected in [
            ("print(' 3 ')", "AC"),
            ("print(3, 3)", "WA"),
            ("import sys; print('log', file=sys.stderr); print(3)", "AC"),
            ("print(3); raise SystemExit(7)", "RE"),
        ]:
            with self.subTest(script=script):
                self.assertEqual(run_case(Path(sys.executable), script, "3"), expected)

    def test_timeout(self):
        self.assertEqual(run_case(Path(sys.executable), "import time; time.sleep(5)", "3", 0.3), "TLE")

    def test_cache(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            folder = Path(tmp)
            source = folder / "test.cpp"
            source.write_text("int main(){return 0;}", encoding="utf-8")
            exe, hit = compile_cpp(source, folder)
            self.assertFalse(hit)
            self.assertEqual(compile_cpp(source, folder), (exe, True))
            source.write_text("int main(){return 1;}", encoding="utf-8")
            changed, hit = compile_cpp(source, folder)
            self.assertFalse(hit)
            self.assertNotEqual(exe, changed)
            self.assertEqual(run_case(changed, "", ""), "RE")
            self.assertFalse(compile_cpp(source, folder, ("-O0",))[1])

