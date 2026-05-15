import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from fable.compiler import compile_source, emit_c, emit_ir, emit_log
from fable.parser.rule_parser import RuleParser


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples/input/magic_box.fable"


class CompilerTest(unittest.TestCase):
    def test_emit_ir_matches_reference(self):
        expected = (ROOT / "examples/generated/magic_box.ir.json").read_text(encoding="utf-8")

        self.assertEqual(emit_ir(SOURCE, parser=RuleParser()), expected)

    def test_emit_c_matches_reference(self):
        expected = (ROOT / "examples/generated/magic_box.c").read_text(encoding="utf-8")

        self.assertEqual(emit_c(SOURCE, parser=RuleParser()), expected)

    def test_emit_log_matches_reference(self):
        expected = (ROOT / "examples/generated/magic_box.log").read_text(encoding="utf-8")

        self.assertEqual(emit_log(SOURCE, parser=RuleParser()), expected)

    @unittest.skipIf(not any(shutil.which(name) for name in ("cc", "clang", "gcc")), "no C compiler found")
    def test_compile_and_run_magic_box(self):
        expected = (ROOT / "examples/generated/magic_box.output.txt").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            executable = Path(tmp) / "magic_box"

            compile_source(SOURCE, executable, parser=RuleParser())
            completed = subprocess.run(
                [str(executable)],
                input="3\nhi\n",
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )

        self.assertEqual(completed.stdout, expected)


if __name__ == "__main__":
    unittest.main()
