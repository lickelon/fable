import json
import unittest
from pathlib import Path

from fable.parser.rule_parser import RuleParser


ROOT = Path(__file__).resolve().parents[1]


class RuleParserTest(unittest.TestCase):
    def test_magic_box_ir_matches_reference(self):
        source = (ROOT / "examples/input/magic_box.fable").read_text(encoding="utf-8")
        expected = json.loads((ROOT / "examples/generated/magic_box.ir.json").read_text(encoding="utf-8"))

        result = RuleParser().parse(source)

        self.assertEqual(result.ir.to_dict(), expected)

    def test_magic_box_log_matches_reference(self):
        source = (ROOT / "examples/input/magic_box.fable").read_text(encoding="utf-8")
        expected = (ROOT / "examples/generated/magic_box.log").read_text(encoding="utf-8").splitlines()

        result = RuleParser().parse(source)

        self.assertEqual(result.logs, expected)


if __name__ == "__main__":
    unittest.main()
