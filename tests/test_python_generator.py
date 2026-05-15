import json
import subprocess
import sys
import unittest
from pathlib import Path

from fable.backend.python_generator import generate_python
from fable.ir.schema import Program


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
REFERENCE_NAMES = sorted(path.parent.parent.name for path in EXAMPLES.glob("*/generated/ir.json"))


def generated_path(name, file_name):
    return EXAMPLES / name / "generated" / file_name


class PythonGeneratorTest(unittest.TestCase):
    def test_generated_python_matches_references(self):
        for name in REFERENCE_NAMES:
            with self.subTest(name=name):
                ir = json.loads(generated_path(name, "ir.json").read_text(encoding="utf-8"))
                expected = generated_path(name, "program.py").read_text(encoding="utf-8")

                generated = generate_python(Program.from_dict(ir))

                self.assertEqual(generated, expected)

    def test_generated_python_runs_with_reference_io(self):
        for name in REFERENCE_NAMES:
            with self.subTest(name=name):
                completed = subprocess.run(
                    [sys.executable, str(generated_path(name, "program.py"))],
                    input=generated_path(name, "stdin.txt").read_text(encoding="utf-8"),
                    check=False,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                )

                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(completed.stdout, generated_path(name, "output.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
