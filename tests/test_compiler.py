import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from fable.backend.python_generator import generate_python
from fable.compiler import build_source, emit_ir, emit_log, emit_python, run_source
from fable.ir.schema import Program
from fable.parser.llm_parser import LlmParser


ROOT = Path(__file__).resolve().parents[1]
MAGIC_SOURCE = ROOT / "examples/input/magic_box.fable"
HONEST_SOURCE = ROOT / "examples/input/honest_scale.fable"


class FakeClient:
    def __init__(self, response):
        self.response = response

    def generate(self, model, prompt, options=None):
        return self.response


def fake_parser(reference_name):
    return LlmParser(
        model="fake-model",
        client=FakeClient((ROOT / f"examples/generated/{reference_name}.ir.json").read_text(encoding="utf-8")),
    )


class CompilerTest(unittest.TestCase):
    def test_emit_ir_matches_reference(self):
        expected = (ROOT / "examples/generated/magic_box.ir.json").read_text(encoding="utf-8")

        self.assertEqual(emit_ir(MAGIC_SOURCE, parser=fake_parser("magic_box")), expected)

    def test_emit_python_matches_reference(self):
        expected = (ROOT / "examples/generated/magic_box.py").read_text(encoding="utf-8")

        self.assertEqual(emit_python(MAGIC_SOURCE, parser=fake_parser("magic_box")), expected)

    def test_emit_log_matches_reference(self):
        expected = (ROOT / "examples/generated/magic_box.log").read_text(encoding="utf-8")

        self.assertEqual(emit_log(MAGIC_SOURCE, parser=fake_parser("magic_box")), expected)

    def test_build_python_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "magic_box.py"

            result = build_source(MAGIC_SOURCE, output_path=output, parser=fake_parser("magic_box"))

            self.assertEqual(result.python_path, output)
            self.assertEqual(output.read_text(encoding="utf-8"), (ROOT / "examples/generated/magic_box.py").read_text(encoding="utf-8"))

    def test_run_magic_box(self):
        expected = (ROOT / "examples/generated/magic_box.output.txt").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            result = run_source(
                MAGIC_SOURCE,
                parser=fake_parser("magic_box"),
                output_path=Path(tmp) / "magic_box.py",
                input_text="3\nhi\n",
                capture_output=True,
            )

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, expected)

    def test_run_honest_scale(self):
        expected = (ROOT / "examples/generated/honest_scale.output.txt").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            result = run_source(
                HONEST_SOURCE,
                parser=fake_parser("honest_scale"),
                output_path=Path(tmp) / "honest_scale.py",
                input_text="3\n",
                capture_output=True,
            )

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, expected)

    def test_reference_python_runs_directly(self):
        completed = subprocess.run(
            [sys.executable, str(ROOT / "examples/generated/honest_scale.py")],
            input="3\n",
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

        self.assertEqual(completed.returncode, 0)
        self.assertEqual(completed.stdout, (ROOT / "examples/generated/honest_scale.output.txt").read_text(encoding="utf-8"))

    def test_generate_python_from_reference_ir(self):
        ir = Program.from_json((ROOT / "examples/generated/magic_box.ir.json").read_text(encoding="utf-8"))
        expected = (ROOT / "examples/generated/magic_box.py").read_text(encoding="utf-8")

        self.assertEqual(generate_python(ir), expected)


if __name__ == "__main__":
    unittest.main()
