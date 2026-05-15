import json
import unittest
from pathlib import Path

from fable.backend.python_generator import generate_python
from fable.ir.schema import Program


ROOT = Path(__file__).resolve().parents[1]


class PythonGeneratorTest(unittest.TestCase):
    def test_magic_box_python_matches_reference(self):
        ir = json.loads((ROOT / "examples/generated/magic_box.ir.json").read_text(encoding="utf-8"))
        expected = (ROOT / "examples/generated/magic_box.py").read_text(encoding="utf-8")

        generated = generate_python(Program.from_dict(ir))

        self.assertEqual(generated, expected)

    def test_honest_scale_python_matches_reference(self):
        ir = json.loads((ROOT / "examples/generated/honest_scale.ir.json").read_text(encoding="utf-8"))
        expected = (ROOT / "examples/generated/honest_scale.py").read_text(encoding="utf-8")

        generated = generate_python(Program.from_dict(ir))

        self.assertEqual(generated, expected)


if __name__ == "__main__":
    unittest.main()
