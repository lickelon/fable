import json
import unittest
from pathlib import Path

from fable.backend.c_generator import generate_c
from fable.ir.schema import Program


ROOT = Path(__file__).resolve().parents[1]


class CGeneratorTest(unittest.TestCase):
    def test_magic_box_c_matches_reference(self):
        ir = json.loads((ROOT / "examples/generated/magic_box.ir.json").read_text(encoding="utf-8"))
        expected = (ROOT / "examples/generated/magic_box.c").read_text(encoding="utf-8")

        generated = generate_c(Program.from_dict(ir))

        self.assertEqual(generated, expected)


if __name__ == "__main__":
    unittest.main()
